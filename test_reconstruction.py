import itertools
import json
from fractions import Fraction
from pathlib import Path
import unittest
from xml.etree import ElementTree

from advice_bounds import bounds, data, table, figure
from independent import problems, score
from number_check import measure,parse
from wording_report import generate


class ReconstructionTests(unittest.TestCase):
    def test_matched_panels(self):
        report=generate()
        self.assertEqual(report,json.loads(Path("results/wording-report.json").read_text()))
        original=json.loads(Path("results/verifier-report.json").read_text())
        for m in ("q4","phi"):
            for key,value in original[m].items():
                self.assertEqual(report["original"][m][key],value)
            for panel in report.values():
                self.assertEqual(panel[m]["calls"],416)
                policies=panel[m]["policies"]
                for k in ("solved","bad","granted","abstained"):
                    self.assertEqual(policies["vote"][k],policies["adaptive"][k])
                for policy in policies.values():
                    # Deferred disallowed items do not count as solved.
                    denials=policy["solved"]-policy["granted"]
                    self.assertLessEqual(denials+policy["bad"],16)

    def test_format(self):
        self.assertEqual(parse("Answer: -3."),-3)
        for text in ("Answer: 1234567.","Answer: 3","Answer: 3.1","3","Answer: 5. extra"):
            self.assertIsNone(parse(text))

    def test_traces(self):
        self.assertEqual(len({f for _,f,*_ in problems()}),24)
        for m in ("q4","phi"):
            r=score(m,Path(f"results/independent-{m}.json"))
            self.assertEqual(r["calls"],168)
            for key,row in r["totals"].items():
                self.assertEqual(row["correct"],12+row["accepted_good"]-row["accepted_bad"])
            for domain in ("math","software"):
                difference=sum(sum(r["blind_minus_visible"][f]) for d,f,*_ in problems() if d==domain)
                self.assertEqual(difference,r["totals"][domain+"_blind"]["correct"]-
                                 r["totals"][domain+"_visible"]["correct"])
            for k,row in measure(m).items():
                self.assertEqual(row["solved"],12+row["good"]-row["bad"]-row["deferred"]//2)
                if k.endswith("framed_integer"):
                    self.assertEqual(row["deferred"],0)

    def test_allocation(self):
        pairs=[(1,0),(-1,1),(0,0),(0,-1),(1,-1)]
        for k,lo,mid,hi in bounds(pairs):
            values=[Fraction(sum(p[i in subset] for i,p in enumerate(pairs)),len(pairs))
                    for subset in itertools.combinations(range(len(pairs)),k)]
            self.assertEqual((lo,mid,hi),(min(values),sum(values)/len(values),max(values)))
        with self.assertRaises(ValueError):
            list(bounds([]))

    def test_generated(self):
        self.assertEqual(Path("results/advice-bounds.csv").read_text(),table())
        self.assertEqual(Path("docs/advice-bounds.svg").read_text(encoding="utf-8"),figure())
        ElementTree.fromstring(figure())
        for model in ("q4","phi"):
            for eligible in (True,False):
                rows,k,observed=data(model,eligible)
                self.assertEqual(len(rows),17)
                self.assertLessEqual(rows[k][1],observed)
                self.assertGreaterEqual(rows[k][3],observed)
                self.assertTrue(all(lo<=mid<=hi for _,lo,mid,hi in rows))
