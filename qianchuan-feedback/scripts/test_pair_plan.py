import json
from pathlib import Path
import subprocess
import sys
import unittest

from pair_plan import decide


def snapshot(**changes):
    data = dict(used=490, visible=490, approved=469, waiting=0,
                reserved=2, ready=2, blocked=False)
    return {**data, **changes}


def run_cli(data):
    return subprocess.run([sys.executable, str(Path(__file__).with_name('pair_plan.py'))],
                          input=json.dumps(data), text=True, capture_output=True)


class PairPlan(unittest.TestCase):
    def check_counts(self, payload, expected):
        result = decide(payload)
        self.assertEqual((result['join'], result['upload'], result['produce']), expected)
        return result

    def test_ready_precedes_new(self):
        for slots, join, produce in [(1, 0, 0), (2, 2, 0), (4, 2, 2), (10, 2, 8)]:
            with self.subTest(slots=slots):
                result = self.check_counts(snapshot(used=500-slots), (join, 0, produce))
                self.assertEqual(result['available'], slots)
                self.assertEqual(result['state'], 'join' if join else 'wait_pair')

    def test_capacity_not_inferred_from_visible(self):
        self.check_counts(snapshot(visible=498, used=499), (0, 0, 0))
        self.check_counts(snapshot(used=491, reserved=0, ready=0), (0, 0, 8))
        self.check_counts(snapshot(used=491, reserved=10, ready=0), (0, 8, 0))
        self.check_counts(snapshot(reserved=4, ready=0), (0, 4, 6))

    def test_limit_and_priority(self):
        self.check_counts(snapshot(visible=300, approved=280, used=300, reserved=30), (2, 0, 8))
        for n in (0, 18):
            payload = snapshot(visible=300, approved=280, used=300, reserved=30, ready=n)
            self.check_counts(payload, (10, 0, 8) if n else (0, 10, 8))

    def test_floor(self):
        for approved, waiting, expected in [(85, 15, 0), (85, 11, 4), (99, 0, 2), (100, 0, 10)]:
            payload = snapshot(approved=approved, waiting=waiting, reserved=12, ready=12)
            self.check_counts(payload, (expected, 0, 0))
            self.check_counts(dict(payload, ready=0), (0, expected, 0))

    def test_paused(self):
        for used, blocked, state in [(None, False, 'unknown'), (None, True, 'blocked'),
                                     (490, True, 'blocked'), (500, False, 'full')]:
            out = self.check_counts(snapshot(used=used, blocked=blocked), (0, 0, 0))
            self.assertEqual(out['state'], state)
            self.assertEqual(out['available'], None if used is None else 500-used)

    def test_conflicts(self):
        for change in (dict(used=489), dict(used=501), dict(visible=-1), dict(approved=-1),
                       dict(waiting=22), dict(waiting=-1), dict(reserved=1), dict(ready=1),
                       dict(ready=-2), dict(ready=4), dict(blocked=0), dict(used=490.0)):
            self.assertRaises(ValueError, decide, snapshot(**change))
        for key in snapshot():
            payload = snapshot()
            del payload[key]
            self.assertRaises(ValueError, decide, payload)
            self.assertRaises(ValueError, decide, snapshot(**{key: 1 if key == 'blocked' else False}))
        self.assertRaises(ValueError, decide, [])

    def test_cli(self):
        data = snapshot(used=498)
        run = run_cli(data)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), decide(data))
        run = run_cli(snapshot(ready=3))
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stdout, '')
