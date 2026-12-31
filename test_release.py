import csv
import io
import json
import unittest
from pathlib import Path

import dashboard
import query_control
import tiny
from development import examples


class Release(unittest.TestCase):
    def test_csv(self):
        snapshot = dashboard.snapshot()
        output = list(csv.DictReader(io.StringIO(dashboard.download(snapshot).decode())))
        self.assertEqual(len(output),512)
        self.assertEqual(len({(r["model"],r["case"],r["arm"],r["order"]) for r in output}),512)
        self.assertTrue(all(int(r["tokens"])>0 for r in output))

    def test_queries(self):
        for model in ("q4","phi"):
            r=query_control.report(Path(f"results/plans-{model}.json"),model)
            self.assertLessEqual(r["paired_correct"],r["agreed"])
            self.assertLessEqual(2*r["paired_correct"],r["single_correct"])

    def test_adapters(self):
        stored=json.loads(Path("results/adapters.json").read_text())
        index={c["id"]:c for c in examples()}
        targets=[index[key]["gold"]=="YES" for key in stored["audit"]]
        self.assertEqual(len(targets),48)
        for k in ("baseline","supervised","filtered","preference"):
            r=stored[k]
            scores=r["probabilities"]
            self.assertEqual(r["correct"],sum((p>.5)==y for p,y in zip(scores,targets,strict=True)))
            self.assertAlmostEqual(r["brier"],sum((p-y)**2 for p,y in zip(scores,targets))/48)
            for key in r.get("train_ids",[]):
                self.assertEqual(index[key]["split"],"train")

    def test_toy_split(self):
        train,test=tiny.dataset()
        self.assertEqual((len(train),len(test)),(3000,1000))
        self.assertTrue(all(x[1]==11 and x[3]==13 for x,_ in test))
        self.assertFalse(any(x[1]==11 and x[3]==13 for x,_ in train))
