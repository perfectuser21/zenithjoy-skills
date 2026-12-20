import json
from pathlib import Path
import subprocess
import sys
import unittest

from feedback import decide


def sample(n=101):
    rows = [dict(id=str(i), audit='通过可优化', views=0, clicks=0, cost=0,
                 orders=0, net=0, protected=False, age_hours=72) for i in range(n)]
    rows[-1]['audit'] = '审核不通过'
    return dict(scope=dict(account='1', plan='2', product='3'), total=n,
                capacity=dict(scope=dict(account='1', plan='2', product='3'),
                              fresh=True, used=n, selected=0, available=500-n),
                fresh=True, stage='early', limit=200, rows=rows)


class Feedback(unittest.TestCase):
    def test_smoke(self):
        s = sample()
        s['rows'][0].update(cost=2, views=20)
        out = subprocess.check_output([sys.executable, str(Path(__file__).with_name('feedback.py'))],
                                      input=json.dumps(s), text=True)
        result = json.loads(out)
        self.assertEqual(result, decide(s))
        self.assertEqual(result['review_ids'], ['100'])
        self.assertEqual(result['spent'], 1)
        self.assertEqual(result['zero_views'], 99)
        self.assertEqual(result['allocation'], dict(derive=60, compare=60, untested=50, new=30))
        self.assertEqual(len(result['actions']), 4)

    def test_floor_and_protection(self):
        self.assertEqual(decide(sample(100))['review_ids'], [])
        s = sample()
        for field in ('orders', 'net', 'views', 'clicks', 'cost', 'protected'):
            row = sample()['rows'][-1]
            row[field] = True if field == 'protected' else 1
            s['rows'][-1] = row
            result = decide(s)
            self.assertEqual(result['protected_ids'], ['100'])
            self.assertEqual(result['review_ids'], [])
        for age in (None, 71.99):
            s = sample()
            s['rows'][-1]['age_hours'] = age
            self.assertEqual(decide(s)['review_ids'], [])
        s = sample(110)
        for row in s['rows'][99:-1]:
            row['audit'] = '审核中'
        self.assertEqual(decide(s)['review_ids'], [])

    def test_quota(self):
        for n in [1, 479, 496, 499, 500]:
            s = sample(n)
            for stage in ('cold','early','stable','mature'):
                result = decide(dict(s, stage=stage))
                self.assertEqual(sum(result['allocation'].values()), min(200,500-n))
                if stage == 'cold':
                    self.assertEqual(result['allocation']['derive'], 0)

    def test_video_slots(self):
        s = sample(490)
        cap = dict(s['capacity'], used=491, available=9)
        def seats(c):
            return sum(decide(dict(s, capacity=c))['allocation'].values())
        self.assertEqual(seats(cap), 9)
        for patch in [dict(scope={}), dict(fresh=False), dict(available=10),
                      dict(used=489, available=11), dict(selected=1), dict(selected=False),
                      dict(used=500, available=0), dict(used=501, available=-1)]:
            self.assertEqual(seats(dict(cap, **patch)), 0)
        del s['capacity']
        self.assertEqual(sum(decide(s)['allocation'].values()), 0)
        self.assertIn('待核对', decide(s)['actions'][2])

    def test_invalid(self):
        s = sample()
        for patch in [dict(fresh=False), dict(total=102), dict(scope={}), dict(limit=-1),
                      dict(stage='unknown'), dict(rows=[])]:
            with self.assertRaises(ValueError):
                decide(dict(s, **patch))
        for patch in [dict(id='0'),dict(cost=float('nan')),dict(audit='未知'),
                      dict(age_hours=-1),dict(protected=0),dict(orders=True)]:
            s = sample()
            s['rows'][-1].update(patch)
            with self.assertRaises(ValueError):
                decide(s)


if __name__ == '__main__':
    unittest.main()
