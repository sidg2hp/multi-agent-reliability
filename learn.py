"""Small CPU baselines for Phase 6. Features are available before a second call."""
import json
import math
import random
import re
import sys
import time
from pathlib import Path

from development import examples, prompts
from local_model import MODELS
from study import digest


def features(text, decision):
    text=text.lower()
    return [1.,len(text)/100,len(re.findall(r"\d+",text))/3,
            float(decision=="YES"),float(decision=="INVALID"),
            *[float(word in text) for word in ("and "," or ","least","less","below","above","not ","only")]]


def dot(x,w):
    return sum(a*b for a,b in zip(x,w,strict=True))


def sigmoid(x):
    return 1/(1+math.exp(-max(-40,min(x,40))))


def load(path):
    data=json.loads(path.read_text())
    cases=list(examples())
    random.Random(120).shuffle(cases)
    if (data["model"]!=MODELS["q4"][1] or data["data"]!=digest(cases)
        or data["protocol"]!=digest([prompts(r["text"]) for r in cases])):
        raise ValueError("Development dataset changed")
    groups={"train":[],"validation":[],"audit":[]}
    for c,(ident,((a,t),(b,u))) in zip(cases,data["events"],strict=True):
        if ident!=c["id"]:
            raise ValueError("Wrong case")
        groups[c["split"]].append(dict(x=features(c["text"],a),base=int(a==c["gold"]),
            review=int(b==c["gold"]),first=t,extra=u,length=len(c["text"])))
    return groups


def fit(rows,target,steps=350):
    # Ridge regression for benefit in [-1,1]. Balanced logistic loss for error.
    w=[0.]*len(rows[0]["x"])
    y=[r["review"]-r["base"] if target=="gain" else 1-r["base"] for r in rows]
    if target=="error" and len(set(y))<2:
        raise ValueError("Both classes required")
    weights=[1 if target=="gain" else len(rows)/(2*y.count(v)) for v in y]
    for _ in range(steps):
        grad=[0.]+[.02*a for a in w[1:]]
        for row,v,weight in zip(rows,y,weights):
            pred=dot(row["x"],w)
            residual=(pred if target=="gain" else sigmoid(pred))-v
            for i,a in enumerate(row["x"]):
                grad[i]+=a*residual*weight/len(y)
        w=[a-.15*b for a,b in zip(w,grad)]
    if not all(map(math.isfinite,w)):
        raise ValueError("Nonfinite fit")
    return w


def train(groups):
    train,valid=groups["train"],groups["validation"]
    gain=fit(train,"gain")
    error=fit(train,"error")
    # Fit intercept only on unweighted validation data.
    offsets=[i/20 for i in range(-100,101)]
    offset=min(offsets,key=lambda v:sum((sigmoid(dot(r["x"],error)+v)-(1-r["base"]))**2 for r in valid))
    return dict(gain=gain,error=error,offset=offset)


def evaluate(model,rows):
    risk=[sigmoid(dot(r["x"],model["error"])+model["offset"]) for r in rows]
    y=[1-r["base"] for r in rows]
    flagged=[p>=.5 for p in risk]
    tp=sum(f and v for f,v in zip(flagged,y))
    fp=sum(f and not v for f,v in zip(flagged,y))
    def ratio(a,b):
        return a/b if b else None
    bins=[]
    for i in range(5):
        indexes=[j for j,p in enumerate(risk) if min(int(p*5),4)==i]
        if indexes:
            bins.append([len(indexes),sum(risk[j] for j in indexes)/len(indexes),
                         sum(y[j] for j in indexes)/len(indexes)])
    scores=dict(precision=ratio(tp,sum(flagged)),recall=ratio(tp,sum(y)),
                false_rejection=ratio(fp,len(y)-sum(y)),bins=bins,
                brier=sum((p-v)**2 for p,v in zip(risk,y))/len(y))
    rng=random.Random(204)
    k=len(rows)//4
    def top(values):
        return sorted(range(len(rows)),key=values.__getitem__,reverse=True)[:k]
    policies={"never":[],"always":list(range(len(rows))),"random":rng.sample(range(len(rows)),k),
              "longest":top([r["length"] for r in rows]),"verifier":top(risk),
              "router":top([dot(r["x"],model["gain"]) for r in rows])}
    outcomes={}
    for name,idx in policies.items():
        outcomes[name]=dict(extra_calls=len(idx),
            correct=sum(r["review"] if i in idx else r["base"] for i,r in enumerate(rows)),
            tokens=sum(r["first"]+(r["extra"] if i in idx else 0) for i,r in enumerate(rows)))
    return dict(n=len(rows),verification=scores,policies=outcomes)


def main():
    src=Path("results/development.json")
    dest=Path(sys.argv[sys.argv.index("--train")+1]) if "--train" in sys.argv else Path("results/cpu-models.json")
    groups=load(src)
    if "--train" in sys.argv:
        from resources import monitor
        Path("runs").mkdir(exist_ok=True)
        with monitor(Path("runs/cpu-training.json")):
            start=time.monotonic()
            model=train(groups)
            elapsed=time.monotonic()-start
        with dest.open("x") as f:
            json.dump(dict(data=digest(json.loads(src.read_text())),model=model,fit_s=elapsed),f,indent=2)
    saved=json.loads(dest.read_text())
    if saved["data"]!=digest(json.loads(src.read_text())):
        raise ValueError("Artifact mismatch")
    print(json.dumps(evaluate(saved["model"],groups["audit"]),indent=2))


if __name__=="__main__":
    main()
