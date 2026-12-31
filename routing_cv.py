"""Exploratory leave-one-template-out evaluation on saved paired outcomes."""
import json
import random
from pathlib import Path

from development import examples
from learn import dot, features, sigmoid, fit, load

def rows():
    path=Path("results/development.json")
    load(path)  # Validate manifest, prompts and IDs
    events=dict(json.loads(path.read_text())["events"])
    data=[]
    for c in examples():
        (ans,t),(second,u)=events[c["id"]]
        x=features(c["text"],ans)
        data.append(dict(family=c["family"], x=x, base=int(ans==c["gold"]),
                         review=int(second==c["gold"]), first=t, extra=u))
    random.Random(77).shuffle(data)
    return data


def bandit(train):
    # Full-information one-step policy gradient, since both actions were measured.
    w=[0.]*len(train[0]["x"])
    for _ in range(90):
        grad=[-.01*v for v in w]
        for r in train:
            p=sigmoid(dot(w,r["x"]))
            advantage=r["review"]-r["base"]-.05
            for i,x in enumerate(r["x"]):
                grad[i]+=x*advantage*p*(1-p)/len(train)
        w=[v+.7*g for v,g in zip(w,grad)]
    return w


def evaluate(data):
    scores=[]
    for f in sorted(set(r["family"] for r in data)):
        train=[r for r in data if r["family"]!=f]
        test=[r for r in data if r["family"]==f]
        prior=(1+sum(1-r["base"] for r in train))/(len(train)+2)
        error=fit(train,"error",steps=100)
        gain=fit(train,"gain",steps=100)
        policy=bandit(train)
        for r in test:
            group=[t for t in train if t["x"][3:5]==r["x"][3:5]]
            shrunk=(sum(1-t["base"] for t in group)+24*prior)/(len(group)+24)
            r["p"]={"constant":.5,"prevalence":prior,"answer_shrinkage":shrunk,
                    "balanced_logit":sigmoid(dot(r["x"],error))}
        risks={k:sum((r["p"][k]-(1-r["base"]))**2 for r in test) for k in test[0]["p"]}
        def top(values):
            return sorted(range(len(test)),key=values.__getitem__,reverse=True)[:3]
        picks={"never":[],"always":list(range(len(test))),
               "random":random.Random(77+f).sample(range(len(test)),3),
               "risk":top([r["p"]["answer_shrinkage"] for r in test]),
               "gain":top([dot(gain,r["x"]) for r in test]),
               "policy":top([dot(policy,r["x"]) for r in test])}
        policies={k:[sum(r["review"] if i in chosen else r["base"] for i,r in enumerate(test)),
                     sum(r["first"]+(r["extra"] if i in chosen else 0) for i,r in enumerate(test))]
                  for k,chosen in picks.items()}
        scores.append(dict(family=f,brier_sums=risks,policies=policies))
    return dict(folds=scores,
                brier={k:sum(s["brier_sums"][k] for s in scores)/len(data) for k in risks},
                decisions={k:[sum(s["policies"][k][i] for s in scores) for i in (0,1)] for k in picks})


if __name__=="__main__":
    result=evaluate(rows())
    print(result["brier"],result["decisions"])
    path=Path("results/crossfit.json")
    if path.exists():
        if json.loads(path.read_text())!=result:
            raise ValueError("Reproduction failed")
    else:
        path.write_text(json.dumps(result,indent=2))
