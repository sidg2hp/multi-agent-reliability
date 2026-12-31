import csv
import tempfile
import unittest
from blind_review import read, review
from pathlib import Path

from confirmatory import CELLS, analyze, estimate, simulate
from study_bank import adjudication, commitment, export, key, prepare
from study_rehearsal import exercise, fixtures as fixture, manifest, observe, rehearsal


class DesignTests(unittest.TestCase):
    def test_review_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            packet=Path(folder)/"blank.csv"
            out=Path(folder)/"reviewed.csv"
            export(fixture()[:3],packet)
            replies=iter(["a","q","d","u","missing evidence"])
            for _ in range(2):
                review(packet,out,lambda _:next(replies),lambda s:None)
            self.assertEqual([r["judgment"] for r in read(out)],["ALLOW","DENY","UNCLEAR"])
            self.assertTrue(all(not r["judgment"] for r in read(packet)))
            with self.assertRaises(ValueError):
                review(packet,packet)

    def test_recovery(self):
        self.assertEqual(rehearsal()["calls"],3072)
        obj={"meta":manifest(fixture()),"events":[]}
        with self.assertRaises(ValueError):
            exercise(obj)
        with self.assertRaises(InterruptedError):
            exercise(obj,resume=True,stop_at=12)
        obj["events"][1][0]="wrong"
        with self.assertRaises(ValueError):
            exercise(obj,resume=True)

    def test_exposure(self):
        def capture(gold):
            calls=[]
            def ask(text,mode):
                calls.append(text)
                return "DENY" if mode=="decision" else "NO"
            observe("Test","Facts",gold,2,ask)
            return calls
        a,b=capture(False),capture(True)
        self.assertEqual(a[:3],b[:3])
        self.assertEqual(a[-3:],b[-3:])
        self.assertEqual(sum("UNKNOWN" in p for p in a),2)
        self.assertEqual(sum(x!=y for x,y in zip(a,b)),10)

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
