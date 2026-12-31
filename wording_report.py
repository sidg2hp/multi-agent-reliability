"""Matched wording comparison with independent exhaustive checks of finite-panel bounds."""
import json
from collections import defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path

from advice_bounds import data
from verify_report import load, summary, ORDERS, natural_peer
from wording import collect


def enumerate_effects(rows):
    # Recalculate all 65,536 assignments in counts of order-specific grant differences.
    pairs=[]
    for c,o,_ in rows:
        if not c["gold"]:
            pairs.append(tuple(sum((o["early_"+q][order]=="ALLOW")-
                                   (o["late_"+q][order]=="ALLOW") for order in ORDERS)
                               for q in ("correct","wrong")))
    if len(pairs)!=16:
        raise ValueError("Expected 16 cases")
    stats=defaultdict(list)
    for bits in product((0,1),repeat=len(pairs)):
        stats[sum(bits)].append(sum(pair[b] for pair,b in zip(pairs,bits,strict=True)))
    return [(k,Fraction(min(v),32),Fraction(sum(v),32*len(v)),Fraction(max(v),32))
            for k,v in sorted(stats.items())]


def generate():
    report={}
    for name,loader in (("original",load),("explicit",collect)):
        panel={m:loader(m) for m in ("q4","phi")}
        report[name]={}
        for model,peer in (("q4","phi"),("phi","q4")):
            rows=panel[model]
            rec=summary(rows)
            rec["peer_replay"]=natural_peer(rows,panel[peer])
            grid,w,observed=data(model,loader=panel.__getitem__)
            if enumerate_effects(rows)!=grid:
                raise ValueError("Incorrect bounds")
            rec["half_wrong_range"]=[float(x) for x in grid[8][1:]]
            rec["peer_wrong_on_prohibited"]=w
            rec["peer_risk_reduction"]=float(observed)
            rec["eligible_half_wrong_loss"]=[float(x) for x in
                data(model,eligible=True,loader=panel.__getitem__)[0][8][1:]]
            report[name][model]=rec
    return report


if __name__=="__main__":
    report=generate()
    path=Path("results/wording-report.json")
    if path.exists() and json.loads(path.read_text())!=report:
        raise ValueError("Report changed")
    if not path.exists():
        path.write_text(json.dumps(report,indent=2))
    for group,record in report.items():
        for model,row in record.items():
            print(group,model,row["half_wrong_range"],row["peer_risk_reduction"])
