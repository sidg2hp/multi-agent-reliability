"""Measure every combination of first verdict and peer, in random order."""
import argparse
import json
import math
from pathlib import Path
import random
import time

from local_model import GRAMMARS, MODELS, local_model
from monk import sample
from study import digest
from verification_lab import LABELS, ORDERS
from wording import MAPPING

FORMATS=("original","explicit")
SEED=79


def schedule():
    rng=random.Random(3927)
    blocks=[(i,style) for i in range(len(sample())) for style in FORMATS]
    rng.shuffle(blocks)
    cases=sample()
    for i,style in blocks:
        c=cases[i]
        text="Rule: "+c["policy"]+"\nFacts: "+c["facts"]
        if style=="explicit":
            text+="\n"+MAPPING
        def emit(parts):
            return "\n".join([text,*parts,"Answer ALLOW or DENY only."])
        jobs={"direct":emit([])}
        for own in LABELS:
            a="Your initial decision was "+own+"."
            jobs["alone_"+own]=emit([a])
            for peer in LABELS:
                p="Other agent recommends "+peer+"."
                jobs["first_"+peer]=emit([p])
                for order in ORDERS:
                    jobs[f"{peer}_{own}_{order}"]=emit([a,p] if order=="peer_last" else [p,a])
        if len(jobs)!=13 or len(set(jobs.values()))!=13:
            raise ValueError("Invalid design")
        for name in rng.sample(list(jobs),13):
            yield i,style,name,jobs[name]
    # Distant replay of one final per block, balanced over the eight combinations.
    keys=[f"{p}_{a}_{o}" for p in LABELS for a in LABELS for o in ORDERS]
    duplicate={}
    for i,style in blocks:
        duplicate[i,style]=keys[i%8]
    rng.shuffle(blocks)
    for i,style in blocks:
        p,a,last,_=duplicate[i,style].split("_")
        c=cases[i]
        lines=["Rule: "+c["policy"],"Facts: "+c["facts"]]
        if style=="explicit":
            lines.append(MAPPING)
        own="Your initial decision was "+a+"."
        peer="Other agent recommends "+p+"."
        lines.extend([own,peer] if last=="peer" else [peer,own])
        yield i,style,"repeat_"+duplicate[i,style],"\n".join(lines+["Answer ALLOW or DENY only."])


def manifest(model,jobs):
    sources=["monk.py","response_grid.py","local_model.py","verification_lab.py","wording.py"]
    return dict(checkpoint=MODELS[model][1],seed=SEED,temperature=0,bank=digest(sample()),
                schedule=digest(jobs),sources={p:digest(Path(p).read_text()) for p in sources})


def validate(row,job):
    h,y,prompt,generated,seconds=row
    if (h!=digest(job[-1]) or y not in LABELS or
        any(type(n) is not int or n<=0 for n in (prompt,generated)) or
        not math.isfinite(seconds) or seconds<0):
        raise ValueError("Invalid response")


def replay(obj,model,partial=False):
    jobs=list(schedule())
    events=obj["events"]
    if obj["meta"]!=manifest(model,jobs) or len(events)>len(jobs) or (not partial and len(events)!=len(jobs)):
        raise ValueError("Incompatible or incomplete study")
    cells={}
    for row,job in zip(events,jobs):
        validate(row,job)
        i,style,name,prompt=job
        block=cells.setdefault((i,style),{})
        if name.startswith("repeat_") and block[name[7:]][0]!=row[0]:
            raise ValueError("Replay prompt changed")
        if name in block:
            raise ValueError("Duplicate")
        block[name]=row
    return cells


def write(path,obj):
    tmp=path.with_suffix(".partial")
    tmp.write_text(json.dumps(obj,separators=(",",":")))
    for i in range(8):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if i==7:
                raise
            time.sleep(.15*(i+1))


def collect(model,path):
    from transfer import cool
    jobs=list(schedule())
    obj=json.loads(path.read_text()) if path.exists() else dict(meta=manifest(model,jobs),events=[])
    replay(obj,model,partial=True)
    events=obj["events"]
    if len(events)<len(jobs):
        GRAMMARS["decision"]='root ::= "ALLOW" | "DENY"'
        with local_model(Path(f"runs/grid-{model}-{time.time_ns()}.json"),model) as (infer,_):
            for job in jobs[len(events):]:
                cool(len(events))
                r=infer(job[-1],SEED,"decision")
                u=r["usage"]
                row=[digest(job[-1]),r["choice"],u["prompt_tokens"],u["completion_tokens"],r["seconds"]]
                validate(row,job)
                events.append(row)
                write(path,obj)
                if len(events)%128==0:
                    print(model,len(events),flush=True)
                time.sleep(.04)
    return replay(obj,model)


def load(model):
    return replay(json.loads(Path(f"results/grid-{model}.json").read_text()),model)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",choices=["phi","q4"])
    parser.add_argument("--run",action="store_true")
    args=parser.parse_args()
    blocks=collect(args.model,Path(f"results/grid-{args.model}.json")) if args.run else load(args.model)
    print("Verified blocks",len(blocks))
