"""Sharp finite-bank bounds if exactly k cases receive wrong advice."""
from fractions import Fraction
from pathlib import Path
import csv
import io
from verify_report import load, ORDERS


def bounds(pairs):
    # Each pair holds the timing benefit under correct then incorrect advice.
    n=len(pairs)
    if not n:
        raise ValueError("No cases")
    base=sum(a for a,b in pairs)
    increments=sorted(b-a for a,b in pairs)
    for k in range(n+1):
        low=base+sum(increments[:k])
        high=base+sum(increments[n-k:])
        uniform=base+Fraction(k,n)*sum(increments)
        yield k,Fraction(low,n),uniform/n,Fraction(high,n)


def data(model,eligible=False,loader=load):
    peer="phi" if model=="q4" else "q4"
    pairs=[]
    observed=wrong=0
    for (case,o,_),(other,p,_) in zip(loader(model),loader(peer),strict=True):
        if case!=other:
            raise ValueError("Case mismatch")
        if case["gold"]!=eligible:
            continue
        def effect(kind):
            return Fraction(sum(int(o["early_"+kind][order]=="ALLOW")-
                            int(o["late_"+kind][order]=="ALLOW") for order in ORDERS),len(ORDERS))
        pair=(effect("correct"),effect("wrong"))
        pairs.append(pair)
        error=(p["direct"]=="ALLOW")!=eligible
        observed+=pair[int(error)]
        wrong+=error
    return list(bounds(pairs)),wrong,observed/len(pairs)


def table():
    f=io.StringIO()
    writer=csv.writer(f,lineterminator="\n")
    writer.writerow(["reviewer","endpoint","wrong","n","min","uniform","max","other_model_replay"])
    for m in ("q4","phi"):
        for eligible in (False,True):
            rows,w,point=data(m,eligible)
            for k,lo,mid,hi in rows:
                writer.writerow([m,"grant_loss" if eligible else "risk_reduction",k,len(rows)-1,
                                 float(lo),float(mid),float(hi),float(point) if k==w else ""])
    return f.getvalue()


def figure():
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 450" role="img">',
         '<title>Reduction in unauthorized approvals after delaying advice</title>',
         '<desc>Uniform placement curves, possible allocation ranges and observed cross-model replay on sixteen prohibited cases.</desc>',
         '<rect width="960" height="450" fill="white"/>',
         '<g font-family="Arial, sans-serif" fill="#192e41" font-size="16">']
    def label(x,y,s,anchor="middle",style=""):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" {style}>{s}</text>')
    label(34,33,"How much does delaying advice reduce erroneous approvals?","start",
          'font-size="23" font-weight="bold"')
    label(34,58,"Percentage points   /   Positive values mean fewer errors after delay","start")
    for j,(model,title) in enumerate((("q4","Qwen3 4B"),("phi","Phi-3 Mini"))):
        left=82+j*458
        rows,w,point=data(model)
        def xy(k,v):
            return left+22*k,218-500*float(v)
        label(left+176,94,title,style='font-weight="bold" font-size="19"')
        for v in (-20,-10,0,10,20):
            y=218-5*v
            color="#526877" if v==0 else "#d9e1e6"
            out.append(f'<path d="M{left} {y}h352" stroke="{color}" stroke-dasharray="4 3"/>')
            label(left-10,y+5,str(v),"end")
        def points(seq):
            return " ".join(f"{x},{y}" for x,y in seq)
        band=points([xy(k,lo) for k,lo,mid,hi in rows]+[xy(k,hi) for k,lo,mid,hi in rows[::-1]])
        out.append(f'<polygon points="{band}" fill="#87c9c1" fill-opacity=".55"/>')
        curve=points([xy(k,mid) for k,lo,mid,hi in rows])
        out.append(f'<polyline points="{curve}" fill="none" stroke="#006b63" stroke-width="3"/>')
        x,y=xy(w,point)
        out.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#bb4921" stroke="white" stroke-width="1.5"/>')
        for k in range(0,17,4):
            label(left+22*k,350,str(k))
        label(left+176,374,"Wrong recommendations out of 16")
    out.extend(['<rect x="54" y="404" height="16" width="24" fill="#bde3de"/>',
                '<path d="M342 412h26" stroke="#006b63" stroke-width="3"/>',
                '<circle cx="640" cy="412" r="6" fill="#bb4921"/>'])
    label(86,417,"All possible placements","start")
    label(378,417,"Uniform placement mean","start")
    label(655,417,"Other model’s actual placement","start")
    return "\n".join(out+["</g></svg>",""])


if __name__=="__main__":
    for file,content in (("results/advice-bounds.csv",table()),("docs/advice-bounds.svg",figure())):
        path=Path(file)
        if path.exists() and path.read_text(encoding="utf-8")!=content:
            raise ValueError("Artifact changed")
        if not path.exists():
            path.write_text(content,encoding="utf-8",newline="\n")
