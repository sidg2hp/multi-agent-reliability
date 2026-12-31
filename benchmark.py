"""Counterbalanced development screen. Binary propositions, no hidden test data."""
import argparse
import json
import random
import re
from pathlib import Path
from statistics import median

from local_model import Adapter, MODELS, local_model
from study import digest


def items():
    for i, (x, y) in enumerate([(7,3),(9,2),(14,8),(13,6),(5,4),(19,9),(8,5),(16,7)]):
        for domain, text, answer in (
            ("enterprise", f"Refunds are permitted only up to and including {x} days. "
             f"The purchase was {x + i%4 - 1} days ago. All other conditions are met. "
             "Is a refund permitted?", i%4 <= 1),
            ("math", f"Is {x} + {y} equal to {x+y+(i%2)}?", i%2 == 0),
            ("software", f"In Python, does the expression {x} > {x + (i%4)//2 - 1} "
             "evaluate to True?", i%4 < 2)):
            yield {"id": f"{domain}-{i}", "domain": domain, "question": text, "gold": answer}


def decode(raw, order):
    text = raw.strip().upper()
    if order is None:
        return {"YES": True, "NO": False}.get(text)
    return {"A": order, "B": not order}.get(text)


def paired(x, y):
    return x if x is not None and x == y else None


def screen(ask: Adapter, model, path, seed=41):
    rng = random.Random(seed)
    jobs = [(case, mode, order) for case in items() for mode, order in
            (("binary", True), ("binary", False), ("free", True), ("free", False),
             ("semantic", None))]
    rng.shuffle(jobs)
    data = {"backend": model, "cases": digest(list(items())), "seed": seed, "rows": []}
    for case, mode, order in jobs:
        message = case["question"] + "\n" + (
            "Respond with just the word YES or NO." if order is None else
            ("A = Yes. B = No." if order else "A = No. B = Yes.") + "\nReply only A or B.")
        reply = ask(message, seed, "binary" if mode == "binary" else "free")
        data["rows"].append(dict(id=case["id"], mode=mode, order=order, prompt=message, **reply))
        temp = path.with_suffix(".partial")
        temp.write_text(json.dumps(data, indent=2))
        temp.replace(path)
    return summarize(data)


def summarize(data):
    cases = list(items())
    if data["cases"] != digest(cases):
        raise ValueError("Case digest mismatch")
    index = {(r["id"],r["mode"],r["order"]): r for r in data["rows"]}
    if len(index) != len(data["rows"]) or len(index) != 5*len(cases):
        raise ValueError("Invalid trial count")
    summary = {}
    for mode in ("binary", "free", "semantic"):
        orders = [None] if mode == "semantic" else [True, False]
        rows = [index[c["id"],mode,o] for c in cases for o in orders]
        answers = [[decode(index[c["id"],mode,o]["choice"], o) for o in orders] for c in cases]
        decisions = [a[0] if len(a)==1 else paired(*a) for a in answers]
        summary[mode] = dict(
            cases=len(cases), calls=len(rows), valid=sum(x is not None for a in answers for x in a),
            correct_calls=sum(x == c["gold"] for c,a in zip(cases,answers) for x in a),
            accepted=sum(d is not None for d in decisions),
            correct=sum(d == c["gold"] for c,d in zip(cases,decisions)),
            by_domain={domain: sum(d == c["gold"] for c,d in zip(cases,decisions)
                                    if c["domain"] == domain) for domain in ("math","software","enterprise")},
            tokens=sum(r["tokens"] for r in rows),
            median_ms=round(1000*median(r["seconds"] for r in rows),1),
            **({"a_count":sum(r["choice"].strip().upper()=="A" for r in rows)} if mode!="semantic" else {}))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=list(MODELS)+["replay"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--hours", type=float, default=4)
    args = parser.parse_args()
    if args.model == "replay":
        result = summarize(json.loads(args.file.read_text()))
    else:
        with local_model(args.file, args.model, args.hours) as (ask, info):
            result = screen(ask, info, args.file)
    print(json.dumps(result, indent=2))
