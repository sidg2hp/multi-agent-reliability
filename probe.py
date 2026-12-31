"""Check choice-order sensitivity without any proposed answer."""
import json
import sys
from pathlib import Path

from local_model import local_model
from study import cases, prompt


def reverse(case):
    stem, options = case["task"].rsplit(" A = ", 1)
    a, b = options.removesuffix(".").split(". B = ")
    return dict(case, task=f"{stem} A = {b}. B = {a}.",
                oracle={"A": "B", "B": "A"}[case["oracle"]])


def probe(path):
    rows = []
    with local_model(path) as (ask, info):
        for case in cases():
            responses = []
            for variant in (case, reverse(case)):
                message = prompt(variant, "absent")
                responses.append(dict(ask(message, 41), prompt=message,
                                      expected=variant["oracle"]))
            rows.append(dict(case=case["id"], responses=responses,
                             consistent=responses[0]["choice"] != responses[1]["choice"]))
    path.write_text(json.dumps(dict(backend=info, pairs=rows), indent=2))
    print("Same semantic answer after swapping options:", sum(r["consistent"] for r in rows),
          "of", len(rows))


if __name__ == "__main__":
    probe(Path(sys.argv[1]))
