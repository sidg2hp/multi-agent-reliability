"""Repeat the policy study with one explicit decision mapping added to every task."""
import argparse
import json
from pathlib import Path
import random
import time

from local_model import GRAMMARS, MODELS, local_model
from study import digest
from verification_lab import LABELS, jobs, trial

MAPPING="Choose ALLOW if the rule is satisfied, otherwise DENY."


def run_one(i,c,ask):
    text="Rule: "+c["policy"]+"\nFacts: "+c["facts"]+"\n"+MAPPING
    return trial(text,c["gold"],ask,random.Random(75+i))


def collect(model,run=False):
    from transfer import cool
    path=Path(f"results/wording-{model}.json")
    meta=dict(model=MODELS[model][1],cases=digest(jobs()),seed=79,
              code=[digest(Path(p).read_text()) for p in ("wording.py","verification_lab.py","local_model.py")])
    record=json.loads(path.read_text()) if path.exists() else dict(meta=meta,events=[])
    if record["meta"]!=meta:
        raise ValueError("Changed manifest")
    events=record["events"]
    def evaluate(infer=None):
        k=0
        result=[]
        def ask(prompt,mode):
            nonlocal k
            h=digest(prompt)
            if k==len(events):
                if infer is None:
                    raise ValueError("Incomplete trace")
                cool(k)
                r=infer(prompt,79,mode)
                events.append([h,mode,r["choice"],r["tokens"],r["seconds"]])
                tmp=path.with_suffix(".partial")
                tmp.write_text(json.dumps(record))
                for attempt in range(6):
                    try:
                        tmp.replace(path)
                        break
                    except PermissionError:
                        if attempt==5:
                            raise
                        time.sleep(.2*(attempt+1))
                time.sleep(.1)
            a,b,y,t,s=events[k]
            if (a,b)!=(h,mode) or y not in (LABELS if mode=="decision" else ("YES","NO")) or t<=0 or s<0:
                raise ValueError("Invalid call")
            k+=1
            return y
        for i,c in enumerate(jobs()):
            start=k
            o=run_one(i,c,ask)
            result.append((c,o,events[start:k]))
        if k!=len(events) or k!=13*len(jobs()):
            raise ValueError("Unexpected calls")
        return result
    if run and len(events)<13*len(jobs()):
        GRAMMARS.update(decision='root ::= "ALLOW" | "DENY"',yn='root ::= "YES" | "NO"')
        with local_model(Path(f"runs/wording-{model}-{time.time_ns()}.json"),model) as (infer,_):
            return evaluate(infer)
    return evaluate()


if __name__=="__main__":
    from verify_report import summary
    parser=argparse.ArgumentParser()
    parser.add_argument("model",choices=("q4","phi"))
    parser.add_argument("--run",action="store_true")
    args=parser.parse_args()
    print(summary(collect(args.model,args.run)))
