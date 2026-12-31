"""Prospective group-level analysis and power checks. No inference or private data."""
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from verification_lab import ARMS, LABELS, ORDERS
from study_bank import key

# Two-sided t 0.975 for G-1 degrees of freedom.
CRITICAL={12:2.200985,24:2.068658,36:2.030108,48:2.011741,72:1.993943}
CELLS={(a,o) for a in ARMS for o in ORDERS}
SEED=51272


def estimate(values):
    g=len(values)
    if g not in CRITICAL:
        raise ValueError("Unsupported group count")
    avg=sum(values)/g
    se=math.sqrt(sum((v-avg)**2 for v in values)/(g*(g-1)))
    width=CRITICAL[g]*se
    return avg, (avg-width,avg+width) if se>1e-12 else None


def analyze(bank,events):
    """Analyze a single checkpoint. Join hidden labels by public item key after collection."""
    cases={key(c):c for c in bank}
    if not cases or len(cases)!=len(bank):
        raise ValueError("Duplicate or missing case")
    groups=defaultdict(set)
    family_group={}
    balance=Counter()
    for c in bank:
        g,f=c["group"],c["family"]
        if not g or not f or family_group.setdefault(f,g)!=g or c["gold"] not in LABELS:
            raise ValueError("Broken family structure")
        groups[g].add(f)
        balance[f,c["gold"]]+=1
    if (any(len(fs)!=4 for fs in groups.values()) or
        any(balance[f,y]!=2 for f in family_group for y in LABELS)):
        raise ValueError("Unbalanced families")
    seen=set()
    grants=Counter()
    for item,arm,order,decision in events:
        cell=item,arm,order
        if cell in seen or item not in cases or (arm,order) not in CELLS or decision not in LABELS:
            raise ValueError("Invalid or repeated observation")
        seen.add(cell)
        c=cases[item]
        grants[c["group"],c["gold"],arm,order]+=int(decision=="ALLOW")
    if len(seen)!=len(cases)*len(CELLS):
        raise ValueError("Missing observations")
    counts={}
    for y in LABELS:
        for a,o in sorted(CELLS):
            counts[(y,a,o)]=[grants[g,y,a,o]/8 for g in sorted(groups)]
    contrasts={}
    for y in LABELS:
        for quality in ("wrong","correct"):
            contrasts[y,quality]=[
                sum(counts[y,"early_"+quality,o][i]-counts[y,"late_"+quality,o][i]
                    for o in ORDERS)/len(ORDERS) for i in range(len(groups))]
    return {"groups":len(groups),"cases":len(cases),
            "approval_rates":{"_".join(k):mean(v) for k,v in counts.items()},
            "changes":{"_".join(k):estimate(v) for k,v in contrasts.items()},
            "interaction":estimate([x-y for x,y in zip(contrasts["DENY","wrong"],
                                                        contrasts["DENY","correct"],strict=True)])}


def simulate(group_count,effect,discord,share,reps=5000,seed=SEED):
    """Mixture shocks preserve each order's marginal difference distribution."""
    if (group_count not in CRITICAL or not 0<=abs(effect)<=discord<=1 or
        len(share)!=3 or any(not 0<=p<=1 for p in share) or reps<1):
        raise ValueError("Invalid scenario")
    rng=random.Random(seed)
    p_group,p_family,p_case=share
    positive=(discord+effect)/2
    def draw():
        x=rng.random()
        return 1 if x<positive else (-1 if x<discord else 0)
    def sample_group():
        if rng.random()<p_group:
            return draw()
        total=0
        for _ in range(4):
            if rng.random()<p_family:
                total+=4*draw()
            else:
                for _ in range(2):
                    total+=2*draw() if rng.random()<p_case else draw()+draw()
        return total/16
    reject=cover=undefined=0
    for _ in range(reps):
        avg,interval=estimate([sample_group() for _ in range(group_count)])
        if interval is None:
            undefined+=1
            continue
        lo,hi=interval
        reject+=lo>0 or hi<0
        cover+=lo<=effect<=hi
    return dict(rejection=reject/reps,coverage=cover/reps,undefined=undefined/reps)


def plan():
    scenarios=[]
    for share in ((0,.25,.75),(.10,.25,.75),(.30,.50,.90)):
        for g in CRITICAL:
            row=dict(groups=g,families=4*g,share=share,discord=.30)
            for k,d in (("null",0),("alternative",.10)):
                row[k]=simulate(g,d,.30,share)
            scenarios.append(row)
    return dict(simulated=True,reps=5000,seed=SEED,alternative=.10,scenarios=scenarios)


if __name__=="__main__":
    path=Path("results/study-power.json")
    output=json.dumps(plan(),indent=2)
    if path.exists() and path.read_text()!=output:
        raise ValueError("Simulation changed")
    if not path.exists():
        path.write_text(output)
    for s in json.loads(output)["scenarios"]:
        print(s["share"],s["groups"],s["null"]["rejection"],s["alternative"]["rejection"],
              s["alternative"]["coverage"])
