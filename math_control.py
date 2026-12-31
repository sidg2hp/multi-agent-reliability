"""Paired decoding diagnostic, fresh numeric instances of the pilot templates."""
import json
import random
import sys
import time
from pathlib import Path

from local_model import local_model, MODELS
from resources import sample
from study import digest
from tasks import math_cases, score


def design():
    used={c["task"] for c in math_cases(41)}
    cases=[]
    for seed in range(101,501):
        block=list(math_cases(seed))
        if all(c["task"] not in used for c in block):
            cases.extend(block)
            used.update(c["task"] for c in block)
        if len(cases)==20:
            break
    if len(cases)!=20:
        raise ValueError("Insufficient unique questions")
    jobs=[(c,m) for c in cases for m in ("math","free")]
    random.Random(108).shuffle(jobs)
    return jobs


def run(dest):
    if dest.exists():
        raise FileExistsError(dest)
    jobs=design()
    rows=[]
    with local_model(Path("runs/math-control.json"),"q4") as (ask,info):
        for i,(case,mode) in enumerate(jobs):
            if i%5==0 and sample()["temp_c"]>=75:
                while sample()["temp_c"]>66:
                    time.sleep(3)
            answer=ask("Solve the task. "+case["task"],41,mode)
            # Retain only answer strings accepted by the exact numeric parser.
            text=answer["choice"]
            rows.append([None if score(case,text)["invalid"] else text,answer["tokens"]])
            time.sleep(.15)
    with dest.open("x") as f:
        json.dump(dict(model=info["model_sha256"],jobs=digest(jobs),rows=rows),f,indent=1)


def summarize(dest):
    jobs=design()
    data=json.loads(dest.read_text())
    if data["jobs"]!=digest(jobs) or data["model"]!=MODELS["q4"][1]:
        raise ValueError("Metadata mismatch")
    for mode in ("math","free"):
        scores=[(score(c,text or ""),tokens) for (c,m),(text,tokens) in
                zip(jobs,data["rows"],strict=True) if m==mode]
        print(mode,len(scores),"correct",sum(s["success"] for s,_ in scores),
              "invalid",sum(s["invalid"] for s,_ in scores),"tokens",sum(t for _,t in scores))


if __name__=="__main__":
    path=Path("results/math-control.json")
    if "--run" in sys.argv:
        run(path)
    summarize(path)
