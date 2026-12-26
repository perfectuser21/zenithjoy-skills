from datetime import datetime, timedelta, timezone
import hmac
import json
import unittest

import test_window
from test_activity import ENTRY, SCOPE, TASK


class Comparison(unittest.TestCase):
    setUp = test_window.Window.setUp
    roles = test_window.Window.roles
    cli = test_window.Window.cli
    collect = test_window.Window.collect

    def report(self):
        self.cli(ENTRY, 'review', '--task-id', TASK)
        path = max((self.folder.parent / 'review').glob('*.json'), key=lambda f: f.stat().st_mtime_ns)
        return json.loads(path.read_text())['live']

    def test_two_batches(self):
        a = self.collect('batch1', 1)
        b = self.collect('batch2', 1)
        for path in (a, b):
            self.assertEqual(json.loads(path.read_text())['pending'], 10)
        live = self.report()
        self.assertFalse(live['valid'])
        diff = live['comparison']
        self.assertTrue(diff['available'])
        self.assertEqual(len(diff['pending_both']), 9)
        for field in ('pending_before_only', 'pending_after_only', 'only_before', 'only_after',
                      'recovered', 'new_missing', 'audit_changes'):
            self.assertEqual(len(diff[field]), 1, field)
        change, = diff['audit_changes']
        self.assertEqual((change['before'], change['after']), ('审核通过可优化', '审核通过'))
        self.assertEqual(diff['recovered'], {'audit': diff['pending_before_only']})
        self.assertEqual(diff['new_missing'], {'product': diff['pending_after_only']})

    def test_snapshot_precision(self):
        a, b = self.collect(), self.collect('rejected')
        key = bytes.fromhex((self.folder / '.scope-key').read_text())
        base = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=123456) - timedelta(seconds=2)

        def retime(path, when):
            row = json.loads(path.read_text())
            del row['receipt_mac']
            at = when.astimezone(timezone.utc).isoformat()
            row.update(started=when.isoformat(), finished=when.isoformat(), day=str(when.date()), at=at)
            body = 'receipt-v1:' + json.dumps(row, sort_keys=True)
            row['receipt_mac'] = hmac.digest(key, body.encode(), 'sha256').hex()
            path.write_text(json.dumps(row))
            return path.rename(path.with_name(f'A-{when.strftime("%FT%T%z")}-{when.microsecond:06d}-'
                                              + row['scope_tag'] + '-sample.json'))

        retime(a, base)
        b = retime(b, base + timedelta(milliseconds=1))
        diff = self.report()['comparison']
        self.assertEqual(diff['before'], base.astimezone(timezone.utc).isoformat())
        self.assertEqual(diff['snapshots']['before'], dict(at=base.isoformat(timespec='milliseconds'),
                         pages=2, total=11, unique=11, pending=0, rejected=0))
        self.assertEqual(diff['snapshots']['after']['rejected'], 1)
        retime(b, base + timedelta(microseconds=1))
        self.assertFalse(self.report()['comparison']['available'])

    def test_private_and_complete(self):
        first = self.collect()
        second = self.collect('rejected')
        live = self.report()
        self.assertTrue(live['valid'])
        key = (self.folder / '.scope-key').read_text()
        derived = hmac.digest(bytes.fromhex(key), ('material-v1:' + SCOPE).encode(), 'sha256')
        tag = hmac.digest(derived, b'4000000000000010', 'sha256').hex()
        change, = live['comparison']['audit_changes']
        self.assertEqual(change, dict(tag=tag, before='审核通过可优化', after='审核不通过'))
        for output in (first.read_text(), second.read_text(), json.dumps(live)):
            for token in (key, derived.hex(), '40000000000000', 'PRIVATE'):
                self.assertNotIn(token, output)

    def test_fail_closed(self):
        a = self.collect('unknown', 1)
        b = self.collect()
        self.assertTrue(self.report()['comparison']['available'])
        original = json.loads(a.read_text())
        for patch in (dict(pages=1), dict(unique=10), dict(id_hash='0'*64),
                      dict(material_hash='0'*64), dict(materials=original['materials'][:1]*11),
                      dict(scope_tag='0'*64), dict(pending=2)):
            a.write_text(json.dumps(dict(original, **patch)))
            live = self.report()
            self.assertTrue(live['valid'])
            self.assertFalse(live['comparison']['available'])
        a.write_text(json.dumps(original))
        latest = json.loads(b.read_text())
        latest['materials'][0]['tag'] = 'f'*64
        b.write_text(json.dumps(latest))
        self.assertFalse(self.report()['valid'])
        for field in ('material_hash', 'materials', 'receipt_mac'):
            del latest[field]
        b.write_text(json.dumps(latest))
        legacy = self.report()
        self.assertTrue(legacy['valid'])
        self.assertFalse(legacy['comparison']['available'])

    def test_stale_or_other_scope(self):
        a = self.collect()
        self.collect()
        row = json.loads(a.read_text())
        other = a.rename(a.with_name(a.name.replace(row['scope_tag'], '0'*64)))
        self.assertFalse(self.report()['comparison']['available'])
        for hours in (2, 24):
            start = datetime.fromisoformat(row['started']) - timedelta(hours=hours)
            row.update(started=start.isoformat(), finished=start.isoformat(), day=str(start.date()))
            other = other.rename(a.with_name(f'A-{start.strftime("%FT%T%z")}-{start.microsecond:06d}-'
                                             + row['scope_tag'] + '-old.json'))
            other.write_text(json.dumps(row))
            self.assertFalse(self.report()['comparison']['available'])

    def test_partial_does_not_fall_back(self):
        self.collect()
        self.collect()
        for scenario in ('changed', 'close', 'repeat'):
            path = self.collect(scenario, 1)
            self.assertNotIn('materials', json.loads(path.read_text()))
            self.assertFalse(self.report()['comparison']['available'])


if __name__ == '__main__':
    unittest.main()
