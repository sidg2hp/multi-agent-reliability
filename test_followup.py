import unittest
from collections import Counter

import development
import sensitivity
import learn
import math_control
import planning_power


class Followup(unittest.TestCase):
    def test_diagnostics(self):
        self.assertEqual(len(set(c["task"] for c,_ in math_control.design())),20)
        self.assertEqual(len(math_control.design()),40)
        with self.assertRaises(ValueError):
            planning_power.simulate(5,.5,.5,discord=.1)
        self.assertEqual(planning_power.simulate(5,0,.1,discord=0,repeats=5),
                         {"rejection":0,"coverage":1})

    def test_fit(self):
        rows=[dict(x=[1.,i%2],base=i%2,review=1-i%2,first=3,extra=2,length=2)
              for i in range(16)]
        model=learn.train(dict(train=rows,validation=rows))
        result=learn.evaluate(model,rows)
        self.assertLess(result["verification"]["brier"],.05)
        self.assertEqual(result["policies"]["router"]["correct"],12)
        self.assertEqual(result["policies"]["router"]["tokens"],56)
        with self.assertRaises(ValueError):
            learn.fit(rows[::2],"error")

    def test_cue_order(self):
        data=sensitivity.tasks()
        self.assertEqual(len(set(c["task"] for c in data)),12)
        for c in data:
            first=sensitivity.prompt(c,"late_wrong")
            self.assertEqual(first,sensitivity.prompt(c,"absent"))
            for a in ("early_correct","late_wrong","neutral"):
                one=sensitivity.prompt(c,a,"DENY","own_last").splitlines()
                two=sensitivity.prompt(c,a,"DENY","peer_last").splitlines()
                self.assertEqual(one,[two[0],two[2],two[1],two[3]])

    def test_training_split(self):
        rows=list(development.examples())
        self.assertEqual(len(set(x["text"] for x in rows)),192)
        self.assertEqual(Counter(r["split"] for r in rows),
                         {"train":96,"validation":48,"audit":48})
        for i in range(16):
            group=[r for r in rows if r["family"]==i]
            self.assertEqual(len({r["split"] for r in group}),1)
            self.assertEqual(sum(r["gold"]=="YES" for r in group),6)
