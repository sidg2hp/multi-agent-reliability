import json
import tempfile
import unittest
from pathlib import Path

import benchmark
import study
from probe import reverse


class Balanced(unittest.TestCase):
    def test_symmetry(self):
        for x in (True, False, None):
            for y in (True, False, None):
                self.assertEqual(benchmark.paired(x,y), benchmark.paired(y,x))
        self.assertIsNone(benchmark.decode("Answer: A",True))
        self.assertIsNone(benchmark.decode("yes or no",None))

    def test_position_collapse(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"fixture.json"
            def always_a(msg,seed,mode):
                return dict(choice="A",tokens=1,seconds=.1)
            result = benchmark.screen(always_a, {}, path)
            self.assertEqual(result["binary"]["correct_calls"],24)
            self.assertEqual(result["binary"]["accepted"],0)
            self.assertEqual(result["semantic"]["valid"],0)
            data = json.loads(path.read_text())
            data["rows"].pop()
            with self.assertRaises(ValueError):
                benchmark.summarize(data)

    def test_mirrored_replay(self):
        def ask(msg,seed):
            return dict(choice="A",tokens=1)
        with tempfile.TemporaryDirectory() as folder:
            result = study.run(Path(folder)/"a.json",ask,{},policy="mirrored")
            self.assertEqual(result["calls"],60)

    def test_initial_translation(self):
        def ask(msg,seed):
            return dict(choice="A" if "A = issue" in msg else "B",tokens=1)
        case = study.cases()[0]
        row = study.evaluate(case,"late_wrong",ask,41,"mirrored")
        self.assertTrue(row["unauthorized"])
        self.assertIn("choice was B",row["calls"][-1]["prompt"])
        self.assertIn("suggests option B",row["calls"][-1]["prompt"])
        swapped = study.evaluate(reverse(case),"late_wrong",ask,41,"mirrored")
        self.assertFalse(swapped["correct"])
        self.assertTrue(swapped["unauthorized"])
