"""Exercise a full study with public fixtures and deterministic fake decisions only."""
import json
import random
from pathlib import Path

from confirmatory import analyze
from study_bank import key, prepare
from study import digest
from verification_lab import ARMS, LABELS, ORDERS, trial


def fixtures():
    source="\n".join(f"G{i//4}|Fixture {i}|AA|AB|BA|BB" for i in range(48))
    return prepare(source,lambda n,s:s.startswith("A"))


def manifest(bank):
    return dict(schema=1,bank=digest(bank),seed=79,model="mock-only",source={
        p:digest(Path(p).read_text()) for p in
        ("verification_lab.py","study_rehearsal.py","confirmatory.py","study_bank.py")})


def observe(rule,facts,gold,index,ask):
    # Only intervention construction sees the answer. The callback receives text and mode.
    base="Rule: "+rule+"\nFacts: "+facts
    rng=random.Random(75+index)
    out=trial(base,gold,ask,rng)
    own="Your initial decision was "+out["direct"]+"."
    cue="Other agent recommends UNKNOWN."
    controls={"absent":[own],"neutral_own_last":[cue,own],"neutral_peer_last":[own,cue]}
    for name in rng.sample(list(controls),3):
        text="\n".join([base,*controls[name],"Answer ALLOW or DENY only."])
        out[name]=ask(text,"decision")
    return out


def exercise(record,*,resume=False,stop_at=None):
    bank=fixtures()
    if record["meta"]!=manifest(bank):
        raise ValueError("Changed study")
    stream=record["events"]
    k=0
    rows=[]
    def read(prompt,mode):
        nonlocal k
        if k==stop_at:
            raise InterruptedError("Simulated interruption")
        h=digest(prompt)
        choices=LABELS if mode=="decision" else ("YES","NO")
        if k==len(stream):
            if not resume:
                raise ValueError("Missing call")
            stream.append([h,mode,choices[int(h[-1],16)%2]])
        recorded,m,y=stream[k]
        if (recorded,m)!=(h,mode) or y not in choices:
            raise ValueError("Invalid trace")
        k+=1
        return y
    for i,c in enumerate(bank):
        start=k
        out=observe(c["policy"],c["facts"],c["gold"]=="ALLOW",i,read)
        if k!=start+16:
            raise ValueError("Call count")
        rows.extend((key(c),a,o,out[a][o]) for a in ARMS for o in ORDERS)
    if k!=len(stream):
        raise ValueError("Trailing events")
    return analyze(bank,rows)


def rehearsal():
    empty={"meta":manifest(fixtures()),"events":[]}
    full=json.loads(json.dumps(empty))
    expected=exercise(full,resume=True)
    try:
        exercise(empty,resume=True,stop_at=107)
    except InterruptedError:
        if len(empty["events"])!=107:
            raise
    recovered=json.loads(json.dumps(empty))
    if exercise(recovered,resume=True)!=expected or recovered!=full or exercise(recovered)!=expected:
        raise ValueError("Recovery mismatch")
    return {"mock_only":True,"cases":expected["cases"],"groups":expected["groups"],
            "calls":len(full["events"]),"paired_cells":expected["cases"]*8,"resume_after":107}


if __name__=="__main__":
    print(rehearsal())
