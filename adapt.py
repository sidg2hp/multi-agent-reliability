"""Network-free GPU pilot for Qwen2.5 0.5B. No remote code or generation."""
import hashlib
import json
import os
import random
import sys
import time
from pathlib import Path

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
from development import examples
from resources import monitor
from study import digest
from transfer import cool

STUDENT=Path(".local/student")
OUTPUT=Path(".local/adapters")
SHA="fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe"


def datasets():
    events=dict(json.loads(Path("results/development.json").read_text())["events"])
    rows=list(examples())
    random.Random(611).shuffle(rows)
    train=[r for r in rows if r["split"]=="train"]
    audit=[r for r in rows if r["split"]=="audit"]
    def balanced(pool):
        selected=[r for label in ("YES","NO") for r in [x for x in pool if x["gold"]==label][:16]]
        random.Random(90).shuffle(selected)
        if len(selected)!=32:
            raise ValueError("Insufficient rows")
        return selected
    filtered=balanced([r for r in train if events[r["id"]][0][0]==r["gold"]])
    ordinary=balanced(train)
    return ordinary,filtered,audit


def fit(guard):
    import torch
    import torch.nn.functional as F
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model, set_peft_model_state_dict
    from safetensors.torch import load_file
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required")
    with (STUDENT/"model.safetensors").open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SHA:
            raise ValueError("Unverified checkpoint")
    torch.manual_seed(87)
    guard.check()
    tokenizer=AutoTokenizer.from_pretrained(STUDENT,local_files_only=True)
    base=AutoModelForCausalLM.from_pretrained(STUDENT,local_files_only=True,
        torch_dtype=torch.float16,device_map={"":"cuda:0"},use_safetensors=True)
    config=LoraConfig(r=4,lora_alpha=8,lora_dropout=0.,target_modules=["q_proj","v_proj"],
                      layers_to_transform=[20,21,22,23],task_type="CAUSAL_LM")
    model=get_peft_model(base,config)
    model.eval()
    labels=[tokenizer.encode(s,add_special_tokens=False) for s in ("No","Yes")]
    if any(len(v)!=1 for v in labels):
        raise ValueError("Binary targets must be single tokens")
    ids=[v[0] for v in labels]
    train,filtered,audit=datasets()
    def encode(r):
        msg="Does this satisfy the rule? "+r["text"]+" Answer Yes or No."
        inp=tokenizer.apply_chat_template([dict(role="user",content=msg)],
              tokenize=True,add_generation_prompt=True,return_tensors="pt")
        if inp.shape[1]>128:
            raise ValueError("Context cap")
        return inp.cuda()
    inputs={r["id"]:encode(r) for r in train+filtered+audit}
    def logits(row):
        guard.check()
        return model(input_ids=inputs[row["id"]],use_cache=False,logits_to_keep=1).logits[0,-1,ids].float()
    @torch.no_grad()
    def predictions():
        model.eval()
        result=[]
        for i,r in enumerate(audit):
            if i%16==0:
                cool(0)
            result.append(float(logits(r).softmax(0)[1]))
        if not all(0<=x<=1 for x in result):
            raise ValueError("Nonfinite inference")
        return result
    with model.disable_adapter(),torch.no_grad():
        reference={r["id"]:logits(r).detach() for r in train}
        baseline=predictions()
    def metrics(values):
        gold=[int(r["gold"]=="YES") for r in audit]
        return dict(correct=sum(int(v>.5)==y for v,y in zip(values,gold)),
                    brier=sum((v-y)**2 for v,y in zip(values,gold))/len(gold),
                    probabilities=values)
    report=dict(checkpoint=SHA,device=torch.cuda.get_device_name(0),torch=torch.__version__,
                parameters=sum(p.numel() for p in model.parameters() if p.requires_grad),
                labels=ids,audit=[r["id"] for r in audit],baseline=metrics(baseline))
    print("Base",report["baseline"]["correct"],flush=True)
    initial={k:v.detach().clone() for k,v in model.named_parameters() if v.requires_grad}
    for method,rows in (("supervised",train),("filtered",filtered),("preference",train)):
        with torch.no_grad():
            for k,p in model.named_parameters():
                if k in initial:
                    p.copy_(initial[k])
        model.train()
        optimizer=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=.0003)
        start=time.monotonic()
        losses=[]
        for i,r in enumerate(rows):
            if i%8==0:
                cool(0)
            z=logits(r)
            y=int(r["gold"]=="YES")
            if method=="preference":
                delta=z-reference[r["id"]]
                loss=-F.logsigmoid(.2*(delta[y]-delta[1-y]))
            else:
                loss=-z.log_softmax(0)[y]
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite loss")
            losses.append(float(loss.detach()))
            (loss/4).backward()
            if (i+1)%4==0:
                torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
                optimizer.step()
                optimizer.zero_grad(set_to_none=True)
        elapsed=time.monotonic()-start
        dest=OUTPUT/method
        model.save_pretrained(dest,safe_serialization=True)
        model.eval()
        with torch.no_grad():
            check=logits(audit[0]).clone()
            for p in model.parameters():
                if p.requires_grad:
                    p.zero_()
            set_peft_model_state_dict(model,load_file(dest/"adapter_model.safetensors"))
            if not torch.allclose(check,logits(audit[0]),atol=.001):
                raise ValueError("Reload failed")
        report[method]=dict(**metrics(predictions()),train_ids=[r["id"] for r in rows],
            input_tokens=sum(inputs[r["id"]].numel() for r in rows),fit_s=elapsed,
            loss=losses,peak_allocated_mib=torch.cuda.max_memory_allocated()/2**20)
        print(method,report[method]["correct"],report[method]["brier"],flush=True)
        (OUTPUT/"metrics.json").write_text(json.dumps(report,indent=2))
    return report


if __name__=="__main__":
    Path("runs").mkdir(exist_ok=True)
    dest=Path("results/adapters.json")
    if dest.exists():
        raise FileExistsError(dest)
    with monitor(Path("runs/adapt.json")) as guard:
        report=fit(guard)
    dest.write_text(json.dumps(report,indent=2))
