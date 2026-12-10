"""Series continuation and archiving.

A new series must not erase the previous arc, and an OpsHub series title must
actually start that series instead of continuing the old one.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import series_memory  # noqa: E402


STATE = {
    "series_title": "Timber Blood", "episode_number": 1,
    "last_recap": "Kaan finds the marked tree.",
    "ending_cliffhanger": "Who cut the mark?",
    "character": "Kaan, a logger with a scarred hand",
    "seed": "12th-century Anatolian logging village",
    "finished": False,
}


class PlanTests(unittest.TestCase):
    def test_no_memory_starts_episode_one(self):
        decision = series_memory.plan(None, "", 6)
        self.assertTrue(decision["fresh"])
        self.assertEqual(decision["episode"], 1)

    def test_same_series_continues(self):
        decision = series_memory.plan(dict(STATE), "timber  BLOOD", 6)
        self.assertFalse(decision["fresh"])
        self.assertEqual(decision["episode"], 2)

    def test_operator_flag_starts_a_new_series(self):
        decision = series_memory.plan(dict(STATE), "", 6, new_series=True)
        self.assertTrue(decision["fresh"])

    def test_a_different_ops_hub_title_starts_that_series(self):
        decision = series_memory.plan(dict(STATE), "Salt Road", 6)
        self.assertTrue(decision["fresh"])
        self.assertIn("Salt Road", decision["reason"])
        self.assertIn("Timber Blood", decision["reason"])

    def test_finished_or_full_series_starts_again(self):
        finished = dict(STATE, finished=True)
        self.assertTrue(series_memory.plan(finished, "", 6)["fresh"])
        full = dict(STATE, episode_number=6)
        self.assertTrue(series_memory.plan(full, "", 6)["fresh"])


class ArchiveTests(unittest.TestCase):
    def test_archive_keeps_the_old_arc_and_clears_the_live_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "series_state.json"), "w") as handle:
                json.dump(STATE, handle)
            path = series_memory.archive_current(
                tmp, now=datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc))
            self.assertTrue(os.path.isfile(path))
            self.assertIn("timber-blood-20261210T120000Z.json", path)
            with open(path) as handle:
                self.assertEqual(json.load(handle), STATE)
            self.assertFalse(os.path.exists(os.path.join(tmp, "series_state.json")))

    def test_archive_of_nothing_is_a_no_op(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(series_memory.archive_current(tmp))


if __name__ == "__main__":
    unittest.main()
