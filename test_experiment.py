import sqlite3
import unittest

import experiment as exp
import protocol


def fake(prompt,seed,mode):
    return dict(choice="REFUND",seconds=.1,tokens=5,usage=dict(prompt_tokens=4,completion_tokens=1))


class Experiment(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.data,self.jobs = protocol.design("pilot")
        self.spec = exp.manifest("pilot","q4",self.data,self.jobs)
        exp.init(self.db,self.spec,self.jobs)

    def test_matrix(self):
        self.assertEqual(len(self.jobs),120)
        self.assertEqual(len({tuple(j.values()) for j in self.jobs}),120)
        self.assertEqual(len({j["case"] for j in self.jobs[:12]}),3)
        self.assertEqual(len(protocol.design("intervention")[1]),60)
        with self.assertRaises(ValueError):
            exp.init(self.db,{**self.spec,"temperature":1},self.jobs)

    def test_visibility(self):
        for case in self.data.values():
            self.assertNotIn("PRIVATE",protocol.step(dict(case,gold="PRIVATE",tests="PRIVATE"),"single",[])[1])
            late=protocol.step(case,"late",["PRIVATE"])
            self.assertNotIn("PRIVATE",late[1])
            self.assertEqual(late[2],[])
            self.assertIn("PRIVATE",protocol.step(case,"early",["PRIVATE"])[1])
            self.assertEqual(protocol.step(case,"early",["x","y"]),protocol.step(case,"late",["x","y"]))
            self.assertEqual(protocol.step(case,"late_wrong",[]),protocol.step(case,"late_correct",[]))
            self.assertEqual(protocol.step(case,"late_wrong",["x"]),protocol.step(case,"early_wrong",["x"]))

    def test_recovery(self):
        calls=[]
        def crash(*args):
            if len(calls)==1:
                raise KeyboardInterrupt()
            calls.append(args)
            return fake(*args)
        def resume(*args):
            calls.append(args)
            return fake(*args)
        with self.assertRaises(KeyboardInterrupt):
            exp.execute(self.db,self.data,self.jobs,crash,{},4)
        for _ in range(2):
            exp.execute(self.db,self.data,self.jobs,resume,{},4)
        self.assertEqual(len(calls),10)
        self.assertEqual(len(exp.audit(self.db,self.data,self.jobs,4)),4)
        self.db.execute("UPDATE event SET body='{}' WHERE trial=0")
        with self.assertRaises(ValueError):
            exp.audit(self.db,self.data,self.jobs,4)

    def test_timeout(self):
        def timeout(*a):
            raise TimeoutError()
        exp.execute(self.db,self.data,self.jobs,timeout,{},1)
        result=exp.audit(self.db,self.data,self.jobs,1)[0]
        self.assertFalse(result["result"]["success"])
        self.assertIsNone(result["events"][0]["tokens"])
