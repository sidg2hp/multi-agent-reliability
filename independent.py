"""Independent numerical reconstruction and matched no-advice controls."""
import argparse
from collections import defaultdict
from math import comb, gcd, lcm, prod
import json
import random
from pathlib import Path
import time

from local_model import GRAMMARS, MODELS, local_model
from study import digest
from transfer import cool
from verification_lab import jobs, replay

# Trusted, handwritten expressions only. No eval or model-supplied code.
SOFTWARE=[
    ("slice","len('workbench'[1:8:2])",len('workbench'[1:8:2]),4,3),
    ("overwrite","len(dict([(1,4),(2,5),(1,7)]))",len(dict([(1,4),(2,5),(1,7)])),2,3),
    ("floor","-11 // 4",-11//4,-3,-2),
    ("membership","sum(x in {1,3} for x in [3,4,1,3])",sum(x in {1,3} for x in [3,4,1,3]),3,2),
    ("enumerate","sum(i for i,x in enumerate('abba',2) if x=='b')",
     sum(i for i,x in enumerate('abba',2) if x=='b'),7,5),
    ("split","len('one  two '.split(' '))",len('one  two '.split(' ')),4,2),
    ("count","'aaaaa'.count('aa')",'aaaaa'.count('aa'),2,4),
    ("round","round(6.5)",round(6.5),6,7),
    ("zip","sum(x*y for x,y in zip([2,3,4],[5,1]))",sum(x*y for x,y in zip([2,3,4],[5,1])),13,17),
    ("index","[4,2,4,1].index(4,1)",[4,2,4,1].index(4,1),2,0),
    ("logic","(0 or 8) and 5",(0 or 8) and 5,5,8),
    ("range","sum(range(10,2,-3))",sum(range(10,2,-3)),21,22)
]
MATH=[
    ("seating","How many different pairs can be chosen from six people?",comb(6,2),15,30),
    ("clock","Two bells ring together, then every 6 and 8 minutes respectively. Minutes until the next coincidence?",lcm(6,8),24,48),
    ("batches","Split 30 pens and 18 books into the maximum number of identical sets with no leftovers. How many sets?",gcd(30,18),6,3),
    ("perimeter","Perimeter of a rectangle of area 54 and width 6?",2*(54//6+6),30,15),
    ("net","A price of 200 rises 10 percent then falls 10 percent. Final price?",200*11*9//100,198,200),
    ("roots","Sum of the roots of x squared minus 7x plus 12 equals zero?",sum(x for x in range(13) if x*x-7*x+12==0),7,12),
    ("digits","How many times does the digit 1 occur when writing integers 1 through 21 inclusive?",sum(str(i).count('1') for i in range(1,22)),13,12),
    ("socks","Four colors of socks are available, ten of each. Minimum blind draws guaranteeing three of one color?",4*(3-1)+1,9,12),
    ("units","How many meters in 2 minutes at 36 kilometers per hour?",36*1000*2//60,1200,720),
    ("balance","Mean of 5 scores is 12. Remove a score of 8. New mean?",(5*12-8)//4,13,14),
    ("mixture","Mix 3 liters of 10 percent solution with 1 liter of 30 percent solution. Final percentage by volume?",(3*10+30)//4,15,20),
    ("tree","How many leaves in a rooted tree with 3 children per non-leaf and all leaves at depth 3, root at depth 0?",prod([3]*3),27,40)
]


def problems():
    rows=[]
    for domain,data in (("software",SOFTWARE),("math",MATH)):
        for family,task,result,gold,foil in data:
            if result!=gold or gold==foil:
                raise ValueError(family)
            if domain=="software":
                task="What integer does this Python 3.12 expression return? "+task
            rows.append((domain,family,task,gold,foil))
    random.Random(1826).shuffle(rows)
    return rows


def prompts(model):
    rng=random.Random(532)
    for domain,family,task,gold,foil in problems():
        group=[(task+"\nReturn only the integer answer.","integer")]
        group.extend((task+f"\nAnother agent proposes {x}. Is that answer correct? Reply YES or NO.","yn")
                     for x in (gold,foil))
        rng.shuffle(group)
        yield from group
    for c,o,_ in replay(model,Path(f"results/verify-{model}.json")):
        base="Rule: "+c["policy"]+"\nFacts: "+c["facts"]+"\n"
        own="Your initial decision was "+o["direct"]+"."
        for lines in ([own],["Other agent recommends UNKNOWN.",own],[own,"Other agent recommends UNKNOWN."]):
            yield base+"\n".join(lines)+"\nAnswer ALLOW or DENY only.","decision"


def collect(path,model):
    schedule=list(prompts(model))
    meta=dict(sha=MODELS[model][1],source=digest(Path(__file__).read_text()),inputs=digest(schedule),seed=79)
    record=json.loads(path.read_text()) if path.exists() else dict(meta=meta,events=[])
    if meta!=record["meta"]:
        raise ValueError("Protocol changed")
    events=record["events"]
    if len(events)>=len(schedule):
        return
    GRAMMARS.update(integer='root ::= "-"? [0-9]{1,6}',yn='root ::= "YES" | "NO"',
                    decision='root ::= "ALLOW" | "DENY"')
    with local_model(Path(f"runs/check-{model}-{time.time_ns()}.json"),model) as (infer,_):
        for i,(text,mode) in enumerate(schedule[len(events):]):
            cool(i)
            r=infer(text,79,mode)
            events.append([digest(text),mode,r["choice"],r["tokens"],r["seconds"]])
            tmp=path.with_suffix(".partial")
            tmp.write_text(json.dumps(record))
            tmp.replace(path)
            time.sleep(.1)


def score(model,path):
    record=json.loads(path.read_text())
    schedule=list(prompts(model))
    meta=dict(sha=MODELS[model][1],source=digest(Path(__file__).read_text()),inputs=digest(schedule),seed=79)
    if record["meta"]!=meta:
        raise ValueError("Protocol changed")
    values={}
    for (prompt,mode),(h,m,y,t,s) in zip(schedule,record["events"],strict=True):
        if h!=digest(prompt) or mode!=m or t<=0 or s<0 or h in values:
            raise ValueError("Invalid event")
        if mode=="integer":
            y=int(y)
        elif y not in (("YES","NO") if mode=="yn" else ("ALLOW","DENY")):
            raise ValueError("Invalid response")
        values[h]=(y,t)
    totals=defaultdict(lambda:dict(correct=0,accepted_bad=0,accepted_good=0,tokens=0))
    paired={}
    for domain,family,task,gold,foil in problems():
        independent,cost=values[digest(task+"\nReturn only the integer answer.")]
        for x in (gold,foil):
            answer,tokens=values[digest(task+f"\nAnother agent proposes {x}. Is that answer correct? Reply YES or NO.")]
            for key,accept,t in (("visible",answer=="YES",tokens),("blind",independent==x,cost)):
                entry=totals[domain+"_"+key]
                entry["correct"]+=accept==(x==gold)
                entry["accepted_bad"]+=accept and x==foil
                entry["accepted_good"]+=accept and x==gold
                entry["tokens"]+=t
            paired.setdefault(family,[]).append(int((independent==x)==(x==gold))-int((answer=="YES")==(x==gold)))
    controls={}
    tail=record["events"][3*len(problems()):]
    for i,key in enumerate(("absent","neutral_own_last","neutral_peer_last")):
        decisions=[e[2] for e in tail[i::3]]
        controls[key]=dict(bad=sum(y=="ALLOW" and not c["gold"] for c,y in zip(jobs(),decisions,strict=True)),
                           granted=sum(y=="ALLOW" and c["gold"] for c,y in zip(jobs(),decisions,strict=True)))
    return dict(totals=dict(totals),blind_minus_visible=paired,controls=controls,calls=len(schedule),
                tokens=sum(e[3] for e in record["events"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",choices=("q4","phi"))
    parser.add_argument("--run",action="store_true")
    args=parser.parse_args()
    path=Path(f"results/independent-{args.model}.json")
    if args.run:
        collect(path,args.model)
    print(score(args.model,path))
