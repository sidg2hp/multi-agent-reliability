"""Prospective format sensitivity check on reused reconstruction cases."""
import argparse
import json
import random
import re
import time
from pathlib import Path

from independent import problems
from local_model import GRAMMARS, MODELS, local_model
from study import digest
from transfer import cool


def schedule():
    jobs=[]
    for domain,family,task,gold,foil in problems():
        prompt=task+"\nGive only the final result as Answer: <integer>."
        for mode in ("framed_integer","free"):
            jobs.append((domain,family,prompt,mode,gold,foil))
    random.Random(5702).shuffle(jobs)
    return jobs


def parse(text):
    match=re.fullmatch(r"Answer: (-?[0-9]{1,6})\.",text.strip())
    return int(match[1]) if match else None


def measure(model,run=False):
    path=Path(f"results/number-{model}.json")
    jobs=schedule()
    meta=dict(source=digest(Path(__file__).read_text()),model=MODELS[model][1],schedule=digest(jobs),seed=79)
    obj=json.loads(path.read_text()) if path.exists() else dict(meta=meta,events=[])
    if obj["meta"]!=meta:
        raise ValueError("Protocol changed")
    events=obj["events"]
    if run and len(events)<len(jobs):
        GRAMMARS["framed_integer"]='root ::= "Answer: " "-"? [0-9]{1,6} "."'
        with local_model(Path(f"runs/number-{model}-{time.time_ns()}.json"),model) as (infer,_):
            for i,(_,_,prompt,mode,_,_) in enumerate(jobs[len(events):]):
                cool(i)
                answer=infer(prompt,79,mode)
                # Keep only parsed outputs, never store unconstrained generations.
                events.append([digest(prompt),mode,parse(answer["choice"]),answer["tokens"],answer["seconds"]])
                tmp=path.with_suffix(".partial")
                tmp.write_text(json.dumps(obj))
                for attempt in range(6):
                    try:
                        tmp.replace(path)
                        break
                    except PermissionError:
                        if attempt==5:
                            raise
                        time.sleep(.15*(attempt+1))
                time.sleep(.1)
    totals={}
    for (domain,family,prompt,mode,gold,foil),(h,m,y,t,s) in zip(jobs,events,strict=True):
        if (h,m)!=(digest(prompt),mode) or t<=0 or s<0 or (y is not None and
           (type(y) is not int or abs(y)>999999)):
            raise ValueError("Bad event")
        r=totals.setdefault(domain+"_"+mode,dict(solved=0,good=0,bad=0,deferred=0,tokens=0))
        r["solved"]+=0 if y is None else (y==gold)+(y!=foil)
        r["deferred"]+=2*(y is None)
        r["good"]+=y==gold
        r["bad"]+=y==foil
        r["tokens"]+=t
    return totals


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",choices=("q4","phi"))
    parser.add_argument("--run",action="store_true")
    args=parser.parse_args()
    print(measure(args.model,args.run))
