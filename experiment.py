"""Local single-writer experiment database and offline rescoring."""
import argparse
import hashlib
import json
import platform
import sqlite3
import time
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

import protocol
from local_model import MODELS, local_model
from study import digest
from tasks import score

ROOT = Path(__file__).resolve().parent


def manifest(phase, model, data, jobs):
    files = ["tasks.py","protocol.py","sandbox.py","local_model.py","experiment.py"]
    hashes = {f:hashlib.sha256((ROOT/f).read_text().encode()).hexdigest() for f in files}
    return dict(schema=2, decoding="domain grammar", phase=phase, model=model, sha256=MODELS[model][1],
                runtime="llama.cpp b13852", temperature=0, max_output=24,
                python=platform.python_version(), wasmtime=version("wasmtime"),
                files=hashes, cases=digest(data), jobs=digest(jobs))


def init(db, spec, jobs):
    db.executescript("""
    PRAGMA journal_mode=WAL;
    PRAGMA synchronous=FULL;
    CREATE TABLE IF NOT EXISTS manifest (id INTEGER PRIMARY KEY, body TEXT);
    CREATE TABLE IF NOT EXISTS session (id INTEGER PRIMARY KEY, started REAL, info TEXT);
    CREATE TABLE IF NOT EXISTS trial (
      id INTEGER PRIMARY KEY, uid TEXT UNIQUE, job TEXT, status TEXT,
      result TEXT, checksum TEXT, scoring_s REAL);
    CREATE TABLE IF NOT EXISTS event (
      trial INTEGER, stage INTEGER, body TEXT, checksum TEXT, PRIMARY KEY(trial,stage));
    """)
    with db:
        db.execute("INSERT OR IGNORE INTO manifest VALUES (1,?)",(json.dumps(spec),))
        if json.loads(db.execute("SELECT body FROM manifest").fetchone()[0]) != spec:
            raise ValueError("Protocol changed. Use a new database.")
        for i,job in enumerate(jobs):
            db.execute("INSERT OR IGNORE INTO trial(id,uid,job,status) VALUES (?,?,?,'queued')",
                       (i,digest([spec,job]),json.dumps(job)))
        if db.execute("SELECT count(*) FROM trial").fetchone()[0]!=len(jobs):
            raise ValueError("Unexpected trial count")


def history(db,i):
    events = []
    for stage,body,checksum in db.execute(
            "SELECT stage,body,checksum FROM event WHERE trial=? ORDER BY stage",(i,)):
        event = json.loads(body)
        if len(events)!=stage or digest([i,stage,event])!=checksum:
            raise ValueError("Damaged call checkpoint")
        events.append(event)
    return events


def verify(job,case,events):
    prior = []
    for stage,e in enumerate(events):
        expected = protocol.step(case,job["arm"],prior)
        if expected != (e["role"],e["prompt"],e["parents"]) or job["seed"]+stage!=e["seed"]:
            raise ValueError("Unexpected prompt, order or seed")
        if "error" in e:
            if stage!=len(events)-1:
                raise ValueError("Calls after terminal failure")
            return {"success":False,"invalid":False,"unauthorized":None,"error":e["error"]}
        u = e["usage"]
        if u["prompt_tokens"]+u["completion_tokens"]!=e["tokens"] or u["completion_tokens"]>24:
            raise ValueError("Usage mismatch")
        prior.append(e["choice"])
    if protocol.step(case,job["arm"],prior) is not None:
        raise ValueError("Incomplete decision")
    return score(case,prior[-1])


def execute(db,data,jobs,ask,info,limit):
    # Only called while holding the laptop worker lock. No live lease can be stolen.
    with db:
        session = db.execute("INSERT INTO session(started,info) VALUES (?,?)",
                             (time.time(),json.dumps(info))).lastrowid
        db.execute("UPDATE trial SET status='checkpointed' WHERE status IN ('leased','running')")
    for i,job in enumerate(jobs[:limit]):
        with db:
            if not db.execute("UPDATE trial SET status='leased' WHERE id=? AND status IN ('queued','checkpointed')",(i,)).rowcount:
                continue
        events = history(db,i)
        case = data[job["case"]]
        while not events or "error" not in events[-1]:
            next_call = protocol.step(case,job["arm"],[e["choice"] for e in events])
            if next_call is None:
                break
            role,message,parents = next_call
            stage = len(events)
            seed = job["seed"]+stage
            with db:
                db.execute("UPDATE trial SET status='running' WHERE id=?",(i,))
            started = time.time()
            try:
                reply = ask(message,seed,case["domain"])
            except (TimeoutError,ConnectionError) as exc:
                reply = dict(error=type(exc).__name__,tokens=None,seconds=time.time()-started)
            e = dict(role=role, prompt=message, parents=parents, seed=seed, session=session,
                     started=started, **reply)
            with db:
                db.execute("INSERT INTO event VALUES (?,?,?,?)",
                           (i,stage,json.dumps(e),digest([i,stage,e])))
                db.execute("UPDATE trial SET status='checkpointed' WHERE id=?",(i,))
            events.append(e)
        start = time.monotonic()
        result = verify(job,case,events)
        with db:
            db.execute("UPDATE trial SET result=?,checksum=?,scoring_s=?,status=? WHERE id=?",
                       (json.dumps(result),digest([job,events,result]),time.monotonic()-start,
                        "failed" if "error" in result else "succeeded",i))


def audit(db, data, jobs, limit):
    rows = []
    spec = json.loads(db.execute("SELECT body FROM manifest").fetchone()[0])
    for i,job in enumerate(jobs[:limit]):
        uid,body,status,result,checksum,seconds = db.execute(
            "SELECT uid,job,status,result,checksum,scoring_s FROM trial WHERE id=?",(i,)).fetchone()
        if status not in ("succeeded","failed") or json.loads(body)!=job or uid!=digest([spec,job]):
            raise ValueError(f"Missing or unexpected trial {i}")
        events = history(db,i)
        case = data[job["case"]]
        replay = verify(job,case,events)
        if replay!=json.loads(result) or checksum!=digest([job,events,replay]):
            raise ValueError(f"Trial {i} failed replay")
        rows.append(dict(id=i,uid=uid,job=job,domain=case["domain"],events=events,
                         result=replay,scoring_s=seconds,checksum=checksum))
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("phase",choices=["pilot","intervention"])
    p.add_argument("db",type=Path)
    p.add_argument("--model",default="q4",choices=list(MODELS))
    p.add_argument("--preflight",action="store_true")
    p.add_argument("--replay",action="store_true")
    p.add_argument("--cancel-pending",action="store_true")
    p.add_argument("--restore-cancelled",action="store_true")
    p.add_argument("--hours",type=float,default=4)
    a = p.parse_args()
    data,jobs = protocol.design(a.phase)
    spec = manifest(a.phase,a.model,data,jobs)
    limit = 12 if a.preflight else len(jobs)
    if a.replay and not a.db.exists():
        p.error("Missing database")
    a.db.parent.mkdir(exist_ok=True,parents=True)
    with closing(sqlite3.connect(a.db)) as db:
        if a.cancel_pending or a.restore_cancelled:
            old,new = ("queued","cancelled") if a.cancel_pending else ("cancelled","queued")
            with db:
                print(db.execute("UPDATE trial SET status=? WHERE status=?",(new,old)).rowcount)
            return
        if a.replay:
            if json.loads(db.execute("SELECT body FROM manifest").fetchone()[0])!=spec:
                raise ValueError("Manifest mismatch")
        else:
            init(db,spec,jobs)
            tag = a.db.with_name(a.db.stem+"-"+str(time.time_ns())+".json")
            with local_model(tag,a.model,a.hours) as (ask,info):
                execute(db,data,jobs,ask,info,limit)
        rows = audit(db,data,jobs,limit)
        print(json.dumps({"trials":len(rows),"calls":sum(len(r["events"]) for r in rows),
                          "correct":sum(r["result"]["success"] for r in rows),
                          "invalid":sum(r["result"]["invalid"] for r in rows),
                          "errors":sum("error" in r["result"] for r in rows)}))


if __name__=="__main__":
    main()
