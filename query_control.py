"""Choose among fixed typed query plans. Execute only allowlisted SQL."""
import json
import random
import sqlite3
import sys
import time
from pathlib import Path

from local_model import GRAMMARS, MODELS, local_model
from study import digest
from transfer import TABLE, QUERIES, cool

PLANS={
    "TOTAL_ROWS":"SELECT count(*) FROM sample",
    "NON_NULL":"SELECT count(score) FROM sample",
    "UNIQUE":"SELECT count(distinct score) FROM sample",
    "SUM_A":"SELECT sum(score) FROM sample WHERE grp='A'",
    "MAXIMUM":"SELECT max(score) FROM sample",
    "SIZE_B":"SELECT count(*) FROM sample WHERE grp='B'",
    "FIVES":"SELECT count(*) FROM sample WHERE score=5",
    "MISSING":"SELECT count(*) FROM sample WHERE score IS NULL",
    "TOP_ID":"SELECT id FROM sample ORDER BY score DESC, id LIMIT 1",
    "SUM_B":"SELECT sum(score) FROM sample WHERE grp='B'",
}


def execute(name):
    sql=PLANS[name]
    db=sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE sample(id INTEGER,grp TEXT,score INTEGER)")
        db.executemany("INSERT INTO sample VALUES(?,?,?)",TABLE)
        db.execute("PRAGMA query_only=ON")
        return db.execute(sql).fetchone()[0]
    finally:
        db.close()


def prompts():
    names=list(PLANS)
    random.Random(205).shuffle(names)
    for i,(question,_,gold) in enumerate(QUERIES):
        for keys in (names,names[::-1]):
            menu="\n".join(f"{k} = {PLANS[k]}" for k in keys)
            yield i,gold,f"Choose the query matching the question. {question}\n{menu}\nReply with one query name."


def run(path,model):
    GRAMMARS["plans"]="root ::= "+" | ".join(json.dumps(k) for k in PLANS)
    rows=[]
    with local_model(path,model) as (ask,info):
        for j,(i,_,msg) in enumerate(prompts()):
            cool(j)
            reply=ask(msg,41,"plans")
            rows.append([i,digest(msg),reply["choice"],reply["tokens"]])
            time.sleep(.12)
    with path.open("x") as f:
        json.dump(dict(model=info["model_sha256"],table=digest(TABLE),rows=rows),f,indent=1)


def report(path,model):
    obj=json.loads(path.read_text())
    if obj["model"]!=MODELS[model][1] or obj["table"]!=digest(TABLE):
        raise ValueError("Model or fixture changed")
    answers=[]
    for (i,gold,msg),(idx,h,name,tok) in zip(prompts(),obj["rows"],strict=True):
        if idx!=i or digest(msg)!=h:
            raise ValueError("Prompt changed")
        answers.append((name,execute(name)==gold))
    pairs=list(zip(answers[::2],answers[1::2]))
    return dict(single_correct=sum(v for _,v in answers),
                agreed=sum(a==b for a,b in pairs),
                paired_correct=sum(a==b and a[1] for a,b in pairs))


if __name__=="__main__":
    model=sys.argv[1]
    path=Path(f"results/plans-{model}.json")
    if "--run" in sys.argv:
        run(path,model)
    print(report(path,model))
