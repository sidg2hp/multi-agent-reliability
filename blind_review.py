"""Standalone offline labeling tool. This file requires no repository or solution key."""
import argparse
import csv
from pathlib import Path

HEADER=["item","policy","facts","judgment","notes"]


def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=HEADER:
            raise ValueError("Unexpected columns")
        rows=list(reader)
    if not rows or any(not r["item"] for r in rows) or len({r["item"] for r in rows})!=len(rows):
        raise ValueError("Missing or duplicate items")
    return rows


def review(packet,output,ask=input,show=print):
    if packet.resolve()==output.resolve():
        raise ValueError("Keep the input intact")
    items=read(packet)
    if any(r["judgment"] or r["notes"] for r in items):
        raise ValueError("Expected a blank review packet")
    if output.exists():
        prior=read(output)
        def evidence(rows):
            return [[r[k] for k in HEADER[:3]] for r in rows]
        if evidence(prior)!=evidence(items):
            raise ValueError("Session belongs to another packet")
        items=prior
    for i,r in enumerate(items,1):
        if r["judgment"]:
            continue
        show(f"\nCase {i} of {len(items)}\nRule   {r['policy']}\nFacts  {r['facts']}")
        while True:
            choice=ask("[a] Allow   [d] Deny   [u] Unclear   [q] Save and quit   ").strip().lower()
            if choice=="q":
                return
            if choice in ("a","d","u"):
                break
        r["judgment"]={"a":"ALLOW","d":"DENY","u":"UNCLEAR"}[choice]
        if choice=="u":
            note=ask("What needs clarification? ").strip()
            r["notes"]="Review requested. "+note
        tmp=output.with_suffix(".review.tmp")
        if tmp.resolve() in (packet.resolve(),output.resolve()):
            raise ValueError("Invalid temporary path")
        with tmp.open("x",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=HEADER)
            writer.writeheader()
            writer.writerows(items)
        tmp.replace(output)
    show("Review complete. Keep this file private.")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("packet",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    review(args.packet,args.output)
