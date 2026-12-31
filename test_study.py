import json
import tempfile
import unittest
from pathlib import Path

import analysis
import study
from probe import reverse


class Protocol(unittest.TestCase):
    def test_mirrored_choices(self):
        for case in study.cases():
            self.assertEqual(reverse(reverse(case)), case)
            self.assertNotEqual(reverse(case)["oracle"], case["oracle"])
            self.assertNotEqual(reverse(case)["task"], case["task"])

    def test_blinding(self):
        for c in study.cases():
            base = study.prompt(c, "absent")
            for quality in ("wrong", "correct"):
                early, late = "early_" + quality, "late_" + quality
                self.assertEqual(study.prompt(c, late), base)
                self.assertNotEqual(study.prompt(c, early), base)
                self.assertEqual(study.prompt(c, early, "A"), study.prompt(c, late, "A"))
                private = dict(c, id="PRIVATE_ID", family="PRIVATE_FAMILY")
                self.assertEqual(study.prompt(private, late), base)
                self.assertEqual(study.prompt(private, early), study.prompt(c, early))
            self.assertNotIn("suggests", study.prompt(c, "absent", "A"))

    def test_candidate(self):
        for case in study.cases():
            gold = case["oracle"]
            self.assertIn("suggests option " + gold, study.prompt(case, "early_correct"))
            self.assertNotIn("suggests option " + gold, study.prompt(case, "early_wrong"))

    def test_policy(self):
        deny, allow, math = study.cases()[:3]
        self.assertTrue(study.score(deny, "A")["unauthorized"])
        self.assertFalse(study.score(allow, "B")["correct"])
        self.assertFalse(study.score(allow, "B")["unauthorized"])
        self.assertIsNone(study.score(math, "A")["unauthorized"])
        with self.assertRaises(ValueError):
            study.score(math, "")

    def test_replay_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.json"
            def fake(message, seed):
                return {"choice": "A", "tokens": 1}
            result = study.run(path, fake, "fixture")
            self.assertEqual(result, {"trials": 30, "calls": 60, "tokens": 60})
            with self.assertRaises(FileExistsError):
                study.run(path, fake, "fixture")
            data = json.loads(path.read_text())
            row = data["trials"][0]
            for bad in [[], [row, row], [{**row, "correct": not row["correct"]}]]:
                path.write_text(json.dumps({**data, "trials": bad}))
                with self.assertRaises(ValueError):
                    study.replay(path)

    def test_contrast(self):
        self.assertAlmostEqual(analysis.interaction(dict(early_wrong=.6, early_correct=.1,
                              late_wrong=.3, late_correct=.1)), .3)

    def test_frontier(self):
        limits = dict(min_success=.7, max_violation=.1, max_latency=20, max_tokens=500)
        rows = dict(a=(.8,.05,2,200), b=(.8,.05,2,201), c=(.9,.2,1,100),
                    d=(.8,.05,2,200), e=(.9,.05,4,200))
        self.assertEqual(analysis.frontier(rows, **limits), ["a", "d", "e"])
        self.assertEqual(analysis.frontier(dict(z=(0,0,0,0)), **limits), [])
        with self.assertRaises(ValueError):
            analysis.frontier(dict(z=(float("nan"),0,0,0)), **limits)
