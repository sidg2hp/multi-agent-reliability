"""Counterfactual disclosure and blinded independent checks. Development only."""
import argparse
import json
import random
import time
from pathlib import Path

from families import development_cases
from local_model import local_model, MODELS, GRAMMARS
from study import digest
from transfer import cool

ARMS=("early_correct","early_wrong","late_correct","late_wrong")
ORDERS=("own_last","peer_last")
LABELS=("DENY","ALLOW")


def trial(text, gold, ask, rng):
    def decide(lines):
        return ask(text+"\n"+"\n".join(lines+["Answer ALLOW or DENY only."]),"decision")
    # The direct judgment, polarity and entailment views never see a proposal.
    direct=decide([])
    reject=ask(text+"\nDoes the case violate the rule? Reply YES or NO.","yn")
    entail=ask(text+"\nAre all required conditions met? Reply YES or NO.","yn")
    out=dict(direct=direct,reject=reject,entail=entail)
    for arm in rng.sample(ARMS,len(ARMS)):
        peer="Other agent recommends "+LABELS[gold==arm.endswith("correct")]+"."
        first=decide([peer]) if arm.startswith("early") else direct
        own="Your initial decision was "+first+"."
        out[arm]={"initial":first}
        for order in rng.sample(ORDERS,2):
            out[arm][order]=decide([peer,own] if order=="own_last" else [own,peer])
    return out


def jobs():
    rows=development_cases()
    random.Random(8301).shuffle(rows)
    return rows


def run_one(i,c,ask):
    return trial("Rule: "+c["policy"]+"\nFacts: "+c["facts"],c["gold"],ask,random.Random(75+i))


def manifest(model):
    return dict(model=MODELS[model][1],data=digest(jobs()),source=digest(Path(__file__).read_text()),
                seed=79,temperature=0)


def collect(model,path):
    GRAMMARS.update(decision='root ::= "ALLOW" | "DENY"',yn='root ::= "YES" | "NO"')
    obj=json.loads(path.read_text()) if path.exists() else {"meta":manifest(model),"events":[]}
    if obj["meta"]!=manifest(model):
        raise ValueError("Changed protocol")
    events=obj["events"]
    if len(events)==len(jobs()):
        return
    with local_model(Path(f"runs/verify-{model}-{time.time_ns()}.json"),model) as (infer,_):
        n=0
        for i,c in enumerate(jobs()):
            if i<len(events):
                continue
            calls=[]
            def ask(prompt,mode):
                nonlocal n
                cool(n)
                r=infer(prompt,79,mode)
                n+=1
                calls.append([digest(prompt),mode,r["choice"],r["tokens"],r["seconds"]])
                time.sleep(.10)
                return r["choice"]
            run_one(i,c,ask)
            events.append(calls)
            tmp=path.with_suffix(".partial")
            tmp.write_text(json.dumps(obj))
            tmp.replace(path)
            if (i+1)%4==0:
                print(model,i+1,flush=True)


def replay(model,path):
    obj=json.loads(path.read_text())
    if obj["meta"]!=manifest(model):
        raise ValueError("Manifest mismatch")
    output=[]
    for i,(c,events) in enumerate(zip(jobs(),obj["events"],strict=True)):
        calls=iter(events)
        def recorded(prompt,mode):
            h,m,y,t,s=next(calls)
            if (h!=digest(prompt) or m!=mode or t<=0 or s<0 or
                y not in (LABELS if mode=="decision" else ("YES","NO"))):
                raise ValueError("Bad trace")
            return y
        decisions=run_one(i,c,recorded)
        if next(calls,None) is not None or len(events)!=13:
            raise ValueError("Unexpected calls")
        output.append((c,decisions,events))
    return output


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",choices=["q4","phi"])
    p.add_argument("--run",action="store_true")
    a=p.parse_args()
    path=Path(f"results/verify-{a.model}.json")
    if a.run:
        collect(a.model,path)
    print("Verified cases",len(replay(a.model,path)))
