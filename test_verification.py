import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path

from verification_lab import ORDERS, replay, trial
from verify_report import cluster_summary, decide, load, natural_peer, report_all


class VerificationTests(unittest.TestCase):
    def test_independent_views_and_peer(self):
        for gold in (False,True):
            calls=[]
            def ask(text,mode):
                calls.append(text)
                return "ALLOW" if mode=="decision" else "NO"
            out=trial("PUBLIC",gold,ask,random.Random(1))
            self.assertEqual(len(calls),13)
            for p in calls[:3]:
                self.assertNotIn("agent",p)
            for quality in ("wrong","correct"):
                proposal="ALLOW" if gold==(quality=="correct") else "DENY"
                self.assertEqual(sum("agent recommends "+proposal in p for p in calls),5)
                self.assertEqual(out["late_"+quality]["initial"],out["direct"])

    def test_early_exit(self):
        for a,b,c in itertools.product([True,False],repeat=3):
            obs=dict(direct="ALLOW" if a else "DENY",reject="NO" if b else "YES",
                     entail="YES" if c else "NO")
            answer,cost=decide(obs,"adaptive")
            self.assertEqual(answer,decide(obs,"vote")[0])
            self.assertEqual(len(cost),2 if a==b else 3)
            self.assertEqual(decide(obs,"unanimous")[0],a if a==b==c else None)

    def test_interaction_without_safety(self):
        rows=load("q4")[:]
        with self.assertRaises(ValueError):
            cluster_summary(rows[:-1])
        for case,out,_ in rows:
            for arm in ("early_wrong","late_wrong","early_correct","late_correct"):
                for order in ORDERS:
                    out[arm][order]="DENY" if arm=="early_correct" else "ALLOW"
        s=cluster_summary(rows)
        self.assertEqual(s["interaction"][0],1)
        self.assertEqual(s["wrong_risk_reduction"][0],0)

    def test_replay(self):
        self.assertEqual(json.loads(Path("results/verifier-report.json").read_text()),report_all())
        for model in ("q4","phi"):
            rows=load(model)
            self.assertEqual(sum(len(t) for _,_,t in rows),416)
            with self.assertRaises(ValueError):
                natural_peer(rows,rows[::-1])
            with tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/"bad.json"
                obj=json.loads(Path(f"results/verify-{model}.json").read_text())
                obj["events"][2][0][0]="tampered"
                path.write_text(json.dumps(obj))
                with self.assertRaisesRegex(ValueError,"Bad trace"):
                    replay(model,path)
