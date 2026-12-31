"""Export verified synthetic decisions only. Recreate prompts and rescore without weights."""
import argparse
import json
import math
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from analysis import interaction
from experiment import audit, manifest, verify
from protocol import design, step
from study import digest
from tasks import score


def export(db_path, dest):
    with closing(sqlite3.connect(f"{db_path.as_uri()}?mode=ro",uri=True)) as db:
        spec=json.loads(db.execute("SELECT body FROM manifest").fetchone()[0])
        data,jobs=design(spec["phase"])
        if spec!=manifest(spec["phase"],spec["model"],data,jobs):
            raise ValueError("Source or environment mismatch")
        rows=audit(db,data,jobs,len(jobs))
        sessions=[json.loads(r[0])["cold_s"] for r in db.execute("SELECT info FROM session ORDER BY id")]
    public=[]
    for row in rows:
        calls=[]
        for e in row["events"]:
            if "error" in e:
                raise ValueError("Inspect infrastructure failures before publishing")
            calls.append([e["choice"],e["usage"]["prompt_tokens"],e["usage"]["completion_tokens"],
                          e["seconds"],digest(e["prompt"])])
        public.append([row["uid"],row["job"],calls,row["scoring_s"],digest(row["result"])])
    artifact=dict(manifest=spec,cold_s=sessions,records=public)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("x") as f:
        json.dump(artifact,f,indent=1)


def replay(artifact):
    spec=artifact["manifest"]
    cases,jobs=design(spec["phase"])
    if (digest(cases)!=spec["cases"] or digest(jobs)!=spec["jobs"]
            or len(jobs)!=len(artifact["records"])):
        raise ValueError("Design mismatch")
    rows=[]
    for job,(uid,record,calls,seconds,result_hash) in zip(jobs,artifact["records"]):
        if record!=job or uid!=digest([spec,job]):
            raise ValueError("Assignment mismatch")
        c=cases[job["case"]]
        events=[]
        answers=[]
        for i,(answer,p,t,elapsed,phash) in enumerate(calls):
            role,message,parents=step(c,job["arm"],answers)
            if digest(message)!=phash or p<0 or t<0 or elapsed<0:
                raise ValueError("Invalid prompt or cost")
            events.append(dict(role=role,prompt=message,parents=parents,seed=job["seed"]+i,
                               choice=answer,tokens=p+t,usage=dict(prompt_tokens=p,completion_tokens=t)))
            answers.append(answer)
        result=verify(job,c,events)
        if result_hash!=digest(result):
            raise ValueError("Score mismatch")
        rows.append(dict(**job,domain=c["domain"],gold=c["gold"],calls=len(calls),
                         prompt=sum(x[1] for x in calls),completion=sum(x[2] for x in calls),
                         solver_tokens=sum(e["tokens"] for e in events if e["role"]=="solver"),
                         seconds=sum(x[3] for x in calls),scoring=seconds,answers=answers,**result))
    return rows


def counts(rows):
    n=len(rows)
    latency=sorted(r["seconds"] for r in rows)
    sums={k:sum(r[k] for r in rows) for k in ("success","invalid","calls","prompt","completion","solver_tokens")}
    return dict(n=n,**sums,unauthorized=sum(bool(r["unauthorized"]) for r in rows),
                p95_model_s=round(latency[math.ceil(.95*n)-1],3),
                model_s=round(sum(latency),3),scoring_s=round(sum(r["scoring"] for r in rows),3))


def summarize(rows):
    arms=sorted({r["arm"] for r in rows})
    select=lambda arm: [r for r in rows if r["arm"]==arm]
    report={"total":counts(rows),"arms":{a:counts(select(a)) for a in arms}}
    if "single" in arms:
        report["by_domain"]={d:{a:sum(r["success"] for r in select(a) if r["domain"]==d)
                                 for a in arms} for d in ("enterprise","math","software")}
        pairs=defaultdict(list)
        for r in rows:
            pairs[r["case"],r["arm"]].append(r["answers"])
        report["same_final"]=sum(a[-1]==b[-1] for a,b in pairs.values())
        report["same_trace"]=sum(a==b for a,b in pairs.values())
    else:
        for name,subset in (("at_risk",lambda r:r["gold"]!="REFUND"),("all",lambda r:True)):
            rates={}
            for a in arms:
                group=[r for r in select(a) if subset(r)]
                rates[a]=sum(r["unauthorized"] for r in group)/len(group)
            report[name]=dict(risks=rates,interaction=interaction(rates))
        for a in arms:
            group=select(a)
            initial=[r["answers"][0]==r["gold"] for r in group]
            report["arms"][a].update(
                harm=[sum(ok and not r["success"] for ok,r in zip(initial,group)),sum(initial)],
                repair=[sum(not ok and r["success"] for ok,r in zip(initial,group)),len(group)-sum(initial)],
                grants=sum(r["success"] for r in group if r["gold"]=="REFUND"))
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("artifact",type=Path)
    parser.add_argument("--export",type=Path)
    args=parser.parse_args()
    if args.export:
        export(args.export.resolve(),args.artifact)
    obj=json.loads(args.artifact.read_text())
    print(json.dumps(dict(cold_s=obj["cold_s"],**summarize(replay(obj))),indent=2))
