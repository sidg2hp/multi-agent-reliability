import csv
import tempfile
import unittest
from pathlib import Path

from confirmatory import CELLS, analyze, estimate, simulate
from study_bank import adjudication, commitment, export, key, prepare


def fixture():
    source="\n".join(f"G{i//4}|Fixture {i}|AA|AB|BA|BB" for i in range(48))
    return prepare(source,lambda n,s:s.startswith("A"))


class DesignTests(unittest.TestCase):
    def test_lock(self):
        rows=fixture()
        self.assertEqual(commitment(rows,"test")["cases"],192)
        with self.assertRaises(ValueError):
            prepare("group|rule|1|2|3|4",lambda n,s:False)
        with self.assertRaises(ValueError):
            commitment(rows[:-1],"test")

    def test_blinding(self):
        rows=fixture()
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/"review.csv"
            export(rows,target)
            with self.assertRaises(FileExistsError):
                export(rows,target)
            self.assertEqual(len(adjudication(rows,target)),192)
            with target.open(newline="") as f:
                header,*answers=csv.reader(f)
            self.assertEqual(header,["item","policy","facts","judgment","notes"])
            def write():
                with target.open("w",newline="") as f:
                    csv.writer(f).writerows([header]+answers)
            for r in answers:
                r[3]="ALLOW" if r[2].startswith("A") else "DENY"
            write()
            self.assertFalse(adjudication(rows,target))
            answers[0][-1]="unclear"
            write()
            self.assertEqual(adjudication(rows,target),[answers[0][0]])
            answers[0]=answers[1]
            write()
            with self.assertRaises(ValueError):
                adjudication(rows,target)

    def test_complete_factorial(self):
        bank=fixture()
        # Exactly half the groups benefit in one order of the wrong arm.
        events=[(key(c),arm,order,"ALLOW" if c["gold"]=="ALLOW" or
                 (arm=="early_wrong" and order=="peer_last" and int(c["group"][1:])<6)
                 else "DENY") for c in bank for arm,order in CELLS]
        report=analyze(bank,events)
        self.assertEqual(report["changes"]["DENY_wrong"][0],.25)
        self.assertEqual(report["changes"]["ALLOW_wrong"],(0,None))
        self.assertEqual(report["interaction"],report["changes"]["DENY_wrong"])
        for invalid in (events[:-1],events+[events[0]],events[:-1]+[(*events[-1][:3],"INVALID")]):
            with self.assertRaises(ValueError):
                analyze(bank,invalid)
        with self.assertRaises(ValueError):
            analyze(bank[:-1],events)

    def test_sparse(self):
        self.assertEqual(estimate([0]*12),(0,None))
        self.assertEqual(simulate(12,0,0,(0,0,0),reps=10)["undefined"],1)
        with self.assertRaises(ValueError):
            simulate(12,.4,.3,(0,0,0))
