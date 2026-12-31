"""Reconstruct policies on a fixed response table, with per-case parity checks."""
from collections import Counter, defaultdict
import json
from pathlib import Path

from allocation import describe, histogram, matched_signs, stratified
from monk import sample
from response_grid import FORMATS, load
from verification_lab import LABELS, ORDERS


def allow(block,name):
    return int(block[name][1]=="ALLOW")


def cost(block,name):
    return sum(block[name][2:4])


def effect(block,peer):
    """All counts are over both orders on one case."""
    exposed=allow(block,"first_"+peer)
    blind=allow(block,"direct")
    out=Counter(switched=int(exposed!=blind),initial_delta=exposed-blind,
                early=0,late=0,copy_delta=0,reverse_delta=0)
    for order in ORDERS:
        deny,grant=[f"{peer}_{own}_{order}" for own in LABELS]
        response=allow(block,deny),allow(block,grant)
        kind={(0,0):"constant_deny",(1,1):"constant_allow",(0,1):"copy",(1,0):"reverse"}[response]
        out[kind]+=1
        out[kind+"_delta"]+=(response[1]-response[0])*(exposed-blind)
        for timing,initial,first in (("early",exposed,"first_"+peer),("late",blind,"direct")):
            final=(deny,grant)[initial]
            out[timing]+=allow(block,final)
            out[timing+"_"+order]+=allow(block,final)
            out[timing+"_path_tokens"]+=cost(block,first)+cost(block,final)
    out["difference"]=out["early"]-out["late"]
    if out["difference"]!=out["copy_delta"]+out["reverse_delta"]:
        raise ValueError("Timing identity violated")
    return out


def arm(block,case,correct):
    return effect(block,LABELS[case["gold"]==correct])


def summarize(rows):
    # Counter.update retains negative contributions.
    overall=Counter()
    by_rule=defaultdict(Counter)
    for case,out in rows:
        overall.update(out)
        by_rule[case["family"]].update(out)
    return {"all":dict(overall),"rules":{g:dict(v) for g,v in sorted(by_rule.items())}}


def endpoint(rows):
    records={}
    for key,quality in (("correct",True),("wrong",False)):
        records[key]=summarize((c,arm(b,c,quality)) for c,b,_ in rows)
    records["interaction"]=records["wrong"]["all"]["difference"]-records["correct"]["all"]["difference"]
    records["natural"]=summarize((c,effect(b,p["direct"][1])) for c,b,p in rows)
    pairs=[]
    groups=defaultdict(list)
    errors=Counter()
    control=Counter()
    actual=0
    for c,b,p in rows:
        pair=tuple(arm(b,c,q)["difference"] for q in (True,False))
        groups[c["family"]].append(pair)
        pairs.append(pair)
        wrong=(allow(p,"direct")!=c["gold"])
        errors[c["family"]]+=int(wrong)
        actual+=pair[int(wrong)]
        direct=allow(b,"direct")
        alone="alone_"+LABELS[direct]
        control.update(dict(direct=direct,absent=allow(b,alone),
                            direct_tokens=cost(b,"direct"),peer_tokens=cost(p,"direct"),
                            absent_path_tokens=cost(b,"direct")+cost(b,alone)))
    records["n_cases"]=len(rows)
    records["controls"]=dict(control)
    records["peer_errors"]=dict(errors)
    if actual!=records["natural"]["all"]["difference"]:
        raise ValueError("Natural peer reconstruction mismatch")
    half=len(pairs)//2
    overall=histogram(pairs,half)
    fixed=stratified(groups.values(),[len(v)//2 for v in groups.values()])
    observed=stratified(groups.values(),[errors[g] for g in groups])
    if not observed[actual] or min(fixed)<min(overall) or max(fixed)>max(overall):
        raise ValueError("Infeasible assignments")
    records["allocation"]=dict(overall=describe(overall),balanced=describe(fixed),
                               observed_counts=describe(observed))
    return records,pairs


def panel(blocks,peers):
    output={}
    cases=sample()
    paired=defaultdict(list)
    for style in FORMATS:
        rows=[(c,blocks[i,style],peers[i,style]) for i,c in enumerate(cases)]
        result={}
        for name,y in (("prohibited",False),("eligible",True)):
            result[name],pairs=endpoint([row for row in rows if row[0]["gold"]==y])
            paired[name].append(pairs)
        output[style]=result
    all_events=[r for b in blocks.values() for r in b.values()]
    output["paired_signs"]={name:matched_signs(list(zip(*arms,strict=True)),12)
                            for name,arms in paired.items()}
    repeats=[(i,style,k) for (i,style),b in blocks.items() for k in b if k.startswith("repeat_")]
    output["observed"]=dict(calls=len(all_events),tokens_in=sum(r[2] for r in all_events),
                            tokens_out=sum(r[3] for r in all_events),
                            request_seconds=round(sum(r[4] for r in all_events),5),
                            repeated=len(repeats),
                            mismatched=[[i,style,k] for i,style,k in repeats
                                        if blocks[i,style][k][1]!=blocks[i,style][k[7:]][1]])
    return output


def generate():
    a,b=load("phi"),load("q4")
    return dict(phi=panel(a,b),q4=panel(b,a))


if __name__=="__main__":
    report=generate()
    path=Path("results/grid-report.json")
    if path.exists() and json.loads(path.read_text())!=report:
        raise ValueError("Different results")
    if not path.exists():
        path.write_text(json.dumps(report,indent=2))
    for model,v in report.items():
        print(model,v["observed"])
        for style in FORMATS:
            x=v[style]["prohibited"]
            print(style,x["wrong"]["all"]["difference"],x["correct"]["all"]["difference"],
                  x["interaction"],x["allocation"]["balanced"])
