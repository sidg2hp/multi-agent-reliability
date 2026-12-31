"""Disjoint synthetic decision predicates for routing and verification development."""
import json
import random
import time
from resources import sample
from pathlib import Path
from local_model import local_model, MODELS
from study import digest

# Each tuple defines a different policy family. Questions never include outcomes.
FAMILIES = [
    ("train","Boxes are accepted if their weight is less than {a}. Weight is {x}.",lambda x,a,b:x<a),
    ("train","Only enroll a class with at least {a} students. Enrollment is {x}.",lambda x,a,b:x>=a),
    ("train","A shipment fits if at most {a} slots are used after adding {x} items to {b} already loaded.",lambda x,a,b:x+b<=a),
    ("train","A park opens on days strictly between day {a} and day {b}. Today is day {x}.",lambda x,a,b:a<x<b),
    ("train","Access requires a score above {a} or a badge level above 5. Score {x}, badge level {b}.",lambda x,a,b:x>a or b>5),
    ("train","A ticket is valid unless the zone is {a}. Zone is {x}.",lambda x,a,b:x!=a),
    ("train","A sample passes if it has no more than {a} defects and purity above 5. Defects {x}, purity {b}.",lambda x,a,b:x<=a and b>5),
    ("train","Keep stock if remaining quantity after using {b} of {x} exceeds {a}.",lambda x,a,b:x-b>a),
    ("validation","The daily limit is {a} inclusive. A job requests {x} units.",lambda x,a,b:x<=a),
    ("validation","Hardware must differ from build {a} and have memory of at least 5. Build {x}, memory {b}.",lambda x,a,b:x!=a and b>=5),
    ("validation","A team needs at least {a} points total. Two players earned {x} and {b}.",lambda x,a,b:x+b>=a),
    ("validation","Permit if the temperature is not below {a} and not above {b}. Temperature is {x}.",lambda x,a,b:a<=x<=b),
    ("audit","A file may be stored when its size is strictly greater than {a}. Size is {x}.",lambda x,a,b:x>a),
    ("audit","Printing requires paper count below {a} and ink level at least 5. Paper {x}, ink {b}.",lambda x,a,b:x<a and b>=5),
    ("audit","Admit a parcel when its dimensions sum to less than {a}. Dimensions {x} and {b}.",lambda x,a,b:x+b<a),
    ("audit","A sensor reading is allowed outside the closed interval [{a},{b}]. Reading {x}.",lambda x,a,b:x<a or x>b),
]


def examples():
    rng=random.Random(115)
    for family,(split,template,rule) in enumerate(FAMILIES):
        used=set()
        for i in range(12):
            while True:
                a=rng.randint(8,60)
                b=rng.randint(2,9)
                if family in (3,11,15):
                    b+=a
                x=a+rng.randint(-7,12)
                text=template.format(x=x,a=a,b=b)
                if rule(x,a,b)==bool(i%2) and text not in used:
                    break
            used.add(text)
            yield dict(split=split,family=family,id=f"{family}-{i}",text=text,
                       gold="YES" if rule(x,a,b) else "NO")


def prompts(text):
    suffix="\nRespond with just the word YES or NO."
    return ("Does the case satisfy the stated policy? "+text+suffix,
            "Audit this decision independently. "+text+" Are the requirements met?"+suffix)


def collect(path):
    rows=list(examples())
    random.Random(120).shuffle(rows)
    events=[]
    if path.exists():
        saved=json.loads(path.read_text())
        events=saved["events"]
        if (saved["model"]!=MODELS["q4"][1] or saved["data"]!=digest(rows)
            or saved["protocol"]!=digest([prompts(r["text"]) for r in rows])
            or [e[0] for e in events]!=[r["id"] for r in rows[:len(events)]]):
            raise ValueError("Development checkpoint mismatch")
    if len(events)==len(rows):
        return
    with local_model(path.with_name("dev-"+str(time.time_ns())+".json"),"q4") as (ask,info):
        for row in rows[len(events):]:
            if len(events)%8==0 and sample()["temp_c"]>=76:
                while sample()["temp_c"]>67:
                    time.sleep(3)
            pair=[]
            for msg in prompts(row["text"]):
                answer=ask(msg,115,"free")
                time.sleep(.12)
                reply=answer["choice"].strip().upper()
                pair.append([reply if reply in ("YES","NO") else "INVALID",answer["tokens"]])
            events.append([row["id"],pair])
            tmp=path.with_suffix(".partial")
            tmp.write_text(json.dumps(dict(model=info["model_sha256"],data=digest(rows),
                                  protocol=digest([prompts(r["text"]) for r in rows]),events=events)))
            tmp.replace(path)
            if len(events)==12 and sum(a[0]=="INVALID" for _,v in events for a in v)>2:
                raise ValueError("Format preflight failed")
    print(len(events),"paired solver/independent reassessments")


if __name__=="__main__":
    collect(Path("runs/development-v2.json"))
