"""Run: python -m unittest discover tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import storage

NOON = 1798441200  # 2026-12-28 12:00 in Almaty


def msg(**kw):
    return dict(temp_c=22, humidity=45, lux=100, motion=1) | kw


class Rules(unittest.TestCase):
    def setUp(self):
        self.db = storage.connect(":memory:")

    def test_boundary_is_not_an_alert(self):
        self.assertEqual(storage.save(self.db, "r", NOON, msg(temp_c=18.0)), [])

    def test_alert_opens_and_closes(self):
        self.assertEqual(storage.save(self.db, "r", NOON, msg(temp_c=17.9))[0][:2], ("OPEN", "Too cold"))
        self.assertEqual(storage.save(self.db, "r", NOON + 60, msg())[0][:2], ("CLOSED", "Too cold"))

    def test_no_motion_after_two_hours(self):
        storage.save(self.db, "r", NOON, msg())
        self.assertEqual(storage.save(self.db, "r", NOON + 7200, msg(motion=0)), [])
        self.assertEqual(storage.save(self.db, "r", NOON + 7260, msg(motion=0))[0][1], "No motion")

    def test_bad_and_duplicate_messages(self):
        with self.assertRaises(ValueError):
            storage.save(self.db, "r", NOON, msg(temp_c=200))
        storage.save(self.db, "r", NOON, msg())
        self.assertEqual(storage.save(self.db, "r", NOON, msg(temp_c=5)), [])


if __name__ == "__main__":
    unittest.main()
