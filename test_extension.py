import json
import unittest
from pathlib import Path

import adapt
import crossed
import query_control
import transfer


class Extension(unittest.TestCase):
    def test_math(self):
        self.assertEqual(transfer.calculate("1/(7/6+1)"), "6/13")
        self.assertEqual(transfer.calculate("4-7*8"), "-52")
        for unsafe in ("1/0","8**12","1//2","open('a')","4.2","x","12345678901"):
            with self.assertRaises((ValueError,SyntaxError,ZeroDivisionError)):
                transfer.calculate(unsafe)

    def test_sql_oracle(self):
        transfer.oracle()
        self.assertEqual(query_control.execute("NON_NULL"),4)
        self.assertEqual(query_control.execute("FIVES"),2)
        with self.assertRaises(KeyError):
            query_control.execute("DROP TABLE sample")
        self.assertEqual(len(list(query_control.prompts())),16)

    def test_exposure(self):
        cases=crossed.jobs()
        self.assertEqual(len(set(q for _,q,_ in cases)),16)
        self.assertEqual(sum(y=="ALLOW" for _,_,y in cases),8)
        for _,q,y in cases:
            self.assertEqual(crossed.messages(q,y,"late_right"),crossed.messages(q,y,"late_wrong"))
            for condition in ("right","wrong"):
                self.assertEqual(crossed.messages(q,y,"early_"+condition,"ALLOW","hidden"),
                                 crossed.messages(q,y,"late_"+condition,"DENY","hidden"))

    def test_artifacts(self):
        for name in ("q4","phi"):
            data=crossed.summarize(name,Path(f"results/crossed-{name}.json"))
            self.assertEqual(len(data),6)
            metrics=transfer.report(Path(f"results/transfer-{name}.json"),name)
            self.assertEqual(sum(r["n"] for r in metrics.values()),56)

    def test_split(self):
        train,filtered,audit=adapt.datasets()
        self.assertEqual(len(train),len(filtered))
        self.assertFalse({r["family"] for r in train+filtered} & {r["family"] for r in audit})
        teacher=dict(json.loads(Path("results/development.json").read_text())["events"])
        for r in filtered:
            self.assertEqual(r["gold"],teacher[r["id"]][0][0])
