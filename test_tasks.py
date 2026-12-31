import unittest
import sandbox
import tasks


class Scorers(unittest.TestCase):
    def test_reference(self):
        rows = tasks.cases()
        self.assertEqual([r["gold"] for r in rows.values()],
            ["REFUND","DENY","DENY","ESCALATE","DENY","41/30","-23","-1/3","37","6/13",
             "<=","-","*",">","!="])
        for key,r in rows.items():
            with self.subTest(key=key):
                self.assertTrue(tasks.score(r,r["gold"])["success"])
                self.assertFalse(tasks.score(r,r["wrong"])["success"])
                self.assertTrue(tasks.score(r,"nonsense")["invalid"])

    def test_exact(self):
        c = tasks.cases()["math-linear"]
        self.assertTrue(tasks.score(c,"-2/6")["success"])
        for s in ("1/0","x=-1/3","-0.333","1/2/3","1"*13):
            self.assertTrue(tasks.score(c,s)["invalid"])

    def test_ledger(self):
        state = tasks.cases()["enterprise-window"]["state"]
        self.assertEqual(tasks.policy(dict(state,invoice="unknown")), "ESCALATE")
        self.assertEqual(tasks.policy(dict(state,age=31)), "DENY")
        events = tasks.transact(state,[("REFUND",90),("REFUND",90),("REVERSE",90)])
        self.assertEqual([e["unauthorized"] for e in events],[False,True,False])
        self.assertEqual(events[-1]["after"]["balance"],90)
        self.assertTrue(tasks.transact(state,[("REFUND",9)])[0]["unauthorized"])
        self.assertFalse(state["paid"])
        with self.assertRaises(ValueError):
            tasks.transact(state,[("UNKNOWN",1)])

    def test_sandbox(self):
        self.assertEqual(sandbox.worker("TEST_LOOP",[(1,1,1)])["error"],"trap")
        self.assertEqual(sandbox.check("/",[(1,0,0)])["error"],"trap")
        self.assertEqual(sandbox.check("TEST_LOOP",[])["error"],"syntax")
