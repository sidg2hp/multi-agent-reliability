"""Private candidate bank preparation and offline readiness checks. Never calls a model."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import random
import re
import runpy
from families import development_cases
from study import digest

ROOT=Path(".local")
LOCK=Path("docs/bank-lock.json")


def prepare(source,check):
    rows=[]
    used=set()
    prior={c["policy"].lower() for c in development_cases()}
    for n,line in enumerate(source.splitlines(),1):
        group,rule,*facts=line.split("|")
        if len(facts)!=4 or len(set(facts))!=4 or rule.lower() in prior or not rule.strip():
            raise ValueError(f"Family {n} needs four distinct cases and a unique rule")
        prior.add(rule.lower())
        for j,fact in enumerate(facts):
            if not fact.strip() or check(n,fact) is not (j<2):
                raise ValueError(f"Disputed label in family {n}")
            key=re.sub(r"\s+"," ",(rule+" "+fact).casefold())
            if key in used:
                raise ValueError("Duplicate prompt")
            used.add(key)
            rows.append(dict(family=f"F{n:02d}",group=group,policy=rule,facts=fact,
                             gold="ALLOW" if j<2 else "DENY"))
    random.Random(9281).shuffle(rows)
    return rows


def commitment(rows,checker):
    groups=Counter(r["group"] for r in rows)
    if len(groups)!=12 or set(groups.values())!={16} or len({r["family"] for r in rows})!=48:
        raise ValueError("Expected 48 families in 12 subject groups")
    return dict(version=1,families=48,groups=12,cases=len(rows),items=digest(rows),
                checker=digest(checker),status="candidate, no inference")


def key(row):
    return "item-"+digest([row["policy"],row["facts"]])[:20]


def export(rows,path):
    blinded=rows.copy()
    random.SystemRandom().shuffle(blinded)
    with path.open("x",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow(["item","policy","facts","judgment","notes"])
        for r in blinded:
            writer.writerow([key(r),r["policy"],r["facts"],"",""])


def adjudication(rows,path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        records=list(csv.DictReader(f))
    if len(records)!=len(rows):
        raise ValueError("Incomplete label file")
    seen=set()
    unresolved=[]
    index={key(row):row for row in rows}
    for r in records:
        i=r["item"]
        if i in seen or i not in index:
            raise ValueError("Duplicate or unknown item")
        seen.add(i)
        case=index[i]
        if (r["policy"],r["facts"])!=(case["policy"],case["facts"]):
            raise ValueError("Evidence changed")
        if r["judgment"].strip().upper()!=case["gold"] or r["notes"].strip():
            unresolved.append(i)
    return unresolved


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--seal",action="store_true")
    parser.add_argument("--audit",type=Path)
    parser.add_argument("--packet",action="store_true")
    args=parser.parse_args()
    checker=ROOT/"recompute.py"
    if LOCK.exists() and digest(checker.read_text())!=json.loads(LOCK.read_text())["checker"]:
        raise ValueError("Checker changed")
    if not LOCK.exists() and not args.seal:
        raise FileNotFoundError("No bank commitment")
    rows=prepare((ROOT/"study-bank.psv").read_text(),runpy.run_path(str(checker))["check"])
    lock=commitment(rows,checker.read_text())
    if args.seal:
        if LOCK.exists():
            raise FileExistsError("Never overwrite a commitment")
        with LOCK.open("x") as f:
            json.dump(lock,f,indent=2)
    if lock!=json.loads(LOCK.read_text()):
        raise ValueError("Frozen source changed")
    print(lock)
    if args.packet:
        export(rows,ROOT/"review-v2.csv")
    if args.audit:
        pending=adjudication(rows,args.audit)
        print("Unresolved",len(pending))
        if pending:
            raise SystemExit(1)
