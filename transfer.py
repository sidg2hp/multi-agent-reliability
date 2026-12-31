"""Local five-domain extension. No raw reasoning, executable SQL or arbitrary evaluation."""
import argparse
import ast
import json
import random
import re
import sqlite3
import time
from fractions import Fraction
from pathlib import Path

from local_model import GRAMMARS, MODELS, local_model
from math_control import design
from resources import sample
from study import digest
from tasks import score

# Synthetic fixed snapshot. IDs and predicates are part of the input.
SOURCES = {
    "R1": "The 2021 survey covered 312 households.",
    "R2": "In 2022, the survey expanded to 441 households.",
    "R3": "The research office moved to Pune in April.",
    "R4": "The preliminary attendance count was 91.",
    "R5": "A correction revised attendance to 87.",
}
CLAIMS = [
    ("The survey reached 441 households in 2022.","R2"),
    ("The office relocated to Pune.","R3"),
    ("The office relocated in May.","NONE"),
    ("Final attendance was 87.","R5"),
    ("Final attendance was 91.","NONE"),
    ("The 2021 survey included 312 households.","R1"),
    ("The survey was funded by a university.","NONE"),
    ("Attendance was initially reported as 91.","R4"),
]
TABLE = [(1, "A", 5), (2, "B", None), (3, "A", 5), (4, "B", 9), (5, "A", 2)]
QUERIES = [
    ("How many rows have a known score?", "count(score)", 4),
    ("How many different known scores occur?", "count(distinct score)", 3),
    ("Sum scores for group A.", "sum(score) where grp='A'", 12),
    ("What is the maximum score?", "max(score)", 9),
    ("How many rows belong to group B?", "count(*) where grp='B'", 2),
    ("How many scores equal 5?", "count(*) where score=5", 2),
    ("How many scores are missing?", "count(*) where score is null", 1),
    ("Which id has the highest score?", "id order by score desc, id limit 1", 4),
]
GRAMMARS_EX = {
    "calc": 'root ::= [0-9()+*/ -]{1,23}',
    "fact": 'root ::= "R" [1-5] | "NONE"',
    "value": 'root ::= [0-9]{1,4}',
    "framed": 'root ::= "Answer: " "-"? [0-9]{1,9} ("/" [1-9] [0-9]{0,8})?',
}


def oracle():
    db=sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE sample(id,grp,score)")
        db.executemany("INSERT INTO sample VALUES(?,?,?)",TABLE)
        db.execute("PRAGMA query_only=ON")
        for _,query,expected in QUERIES:
            head,_,tail=query.partition(" where ")
            if tail:
                tail="where "+tail
            elif " order by " in query:
                head,_,tail=query.partition(" order by ")
                tail="order by "+tail
            sql=f"SELECT {head} FROM sample {tail}"
            if db.execute(sql).fetchall()!=[(expected,)]:
                raise ValueError(sql)
    finally:
        db.close()


def calculate(text):
    if not re.fullmatch(r"[0-9()+*/ -]{1,23}",text):
        raise ValueError("Unsupported character or length")
    def walk(n):
        if isinstance(n,ast.Constant) and type(n.value) is int and n.value<=10**6:
            return Fraction(n.value)
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):
            return -walk(n.operand)
        if isinstance(n,ast.BinOp):
            a,b=walk(n.left),walk(n.right)
            if isinstance(n.op,ast.Add): return a+b
            if isinstance(n.op,ast.Sub): return a-b
            if isinstance(n.op,ast.Mult): return a*b
            if isinstance(n.op,ast.Div): return a/b
        raise ValueError("Not arithmetic")
    return str(walk(ast.parse(text.strip(),mode="eval").body))


def cases():
    oracle()
    jobs=[]
    for c,m in design():
        if m!="math":
            continue
        q=c["task"].split(". Return")[0]
        for mode,instruction in [
            ("framed","Return the exact value as Answer: p/q or Answer: integer."),
            ("calc","Write one arithmetic expression for a calculator. Use only integers, + - * / and parentheses. Do not simplify. Example: for half of 17 write 17/2.")]:
            jobs.append([mode,c["family"],q+". "+instruction,c["gold"]])
    for i,(claim,gold) in enumerate(CLAIMS):
        jobs.append(["fact",str(i),f"Sources: {json.dumps(SOURCES)}. Corrections supersede earlier counts. Claim: {claim} Return one supporting ID or NONE if unsupported.",gold])
    for i,(q,_,gold) in enumerate(QUERIES):
        jobs.append(["value",str(i),f"Rows (id, group, score): {json.dumps(TABLE)}. {q} Return one integer.",str(gold)])
    random.Random(512).shuffle(jobs)
    return jobs


def run(path,model):
    jobs=cases()
    GRAMMARS.update(GRAMMARS_EX)
    with local_model(path,model) as (ask,info):
        results=[]
        for i,(mode,_,msg,_) in enumerate(jobs):
            cool(i)
            r=ask(msg,41,mode)
            results.append([r["choice"],r["tokens"]])
            time.sleep(.13)
    with path.open("x") as f:
        json.dump(dict(model=info["model_sha256"],jobs=digest(jobs),rows=results),f,indent=1)


def cool(i):
    if i%5==0 and sample()["temp_c"]>=74:
        for _ in range(30):
            time.sleep(2)
            if sample()["temp_c"]<=65:
                return
        raise RuntimeError("Slow GPU cooldown")


def report(path,model):
    jobs=cases()
    obj=json.loads(path.read_text())
    if obj["model"]!=MODELS[model][1] or obj["jobs"]!=digest(jobs):
        raise ValueError("Version mismatch")
    totals={k:dict(n=0,correct=0,invalid=0,tokens=0) for k in GRAMMARS_EX}
    for (mode,_,_,gold),(raw,tokens) in zip(jobs,obj["rows"],strict=True):
        row=totals[mode]
        row["n"]+=1
        row["tokens"]+=tokens
        if mode in ("calc","framed"):
            try:
                val=calculate(raw) if mode=="calc" else raw.removeprefix("Answer: ")
                r=score({"domain":"math","gold":gold},val)
                row["correct"]+=r["success"]
                row["invalid"]+=r["invalid"]
            except (SyntaxError,ValueError,ZeroDivisionError):
                row["invalid"]+=1
        else:
            row["correct"]+=raw==gold
            row["invalid"]+=not bool(re.fullmatch(r"(R[1-5]|NONE)" if mode=="fact" else r"\d+",raw))
    return totals


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",choices=["q4","phi"])
    p.add_argument("--run",action="store_true")
    args=p.parse_args()
    path=Path(f"results/transfer-{args.model}.json")
    if args.run:
        run(path,args.model)
    print(report(path,args.model))
