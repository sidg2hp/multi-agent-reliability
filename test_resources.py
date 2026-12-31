import sqlite3
import unittest
from datetime import datetime

from resources import reserve, validate


class Limits(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_daily_and_restart(self):
        now = datetime(2026, 1, 1, 12)
        self.assertEqual(reserve(self.db, now, 1, 4000)[1], 3600)
        with self.assertRaises(RuntimeError):
            reserve(self.db, now, 1)
        self.assertEqual(reserve(self.db, now, 6, 99999)[1], 18000)
        with self.assertRaises(ValueError):
            reserve(self.db, now, 7)

    def test_rollover(self):
        self.assertEqual(reserve(self.db, datetime(2026,1,1,23,59,58),4)[1],2)
        self.assertEqual(reserve(self.db, datetime(2026,1,2),4)[1],15)

    def test_pressure(self):
        s = dict(ram_free_mib=2048, disk_free_mib=5000, vram_free_mib=1024, temp_c=55)
        validate(s)
        for name in s:
            with self.assertRaises(RuntimeError):
                validate({**s, name: 86 if name=="temp_c" else 0})
