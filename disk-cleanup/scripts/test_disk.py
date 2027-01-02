import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
import fleet
import mac


class DiskTests(unittest.TestCase):
    def test_nas_never_writes(self):
        with patch.object(fleet, 'remote', return_value='h\n/dev/fs 99 88 11 89% /volume1\nm\nm') as ssh:
            self.assertEqual(fleet.inspect(fleet.NAS, 'daily')['status'], '只读')
            self.assertEqual(ssh.call_count, 2)
            for call in ssh.call_args_list:
                self.assertEqual(call.args[1].split(';')[1].strip(), 'df -Pk /volume1')
                self.assertNotIn('sudo', call.args[1])

    def test_failure_isolation(self):
        with patch.object(fleet, 'sample', side_effect=TimeoutError), patch.object(fleet, 'remote') as op:
            self.assertEqual(fleet.inspect('HK-VPS', 'daily')['status'], '未完成')
            op.assert_not_called()

    def test_hk_hz(self):
        for name in fleet.HEALTH:
            with patch.object(fleet, 'sample', return_value={'free_KiB': 0}), \
                    patch.object(fleet, 'healthy') as health, patch.object(fleet, 'checked', return_value=b'fake'), \
                    patch.object(fleet, 'remote', return_value='System disk available bytes before=1 after=3 difference=2') as op:
                self.assertEqual(fleet.inspect(name, 'daily')['status'], '成功')
                self.assertEqual(health.call_count, 2)
                self.assertEqual(op.call_args.args[1], 'sudo -n bash -s -- --apply-safe')
                health.side_effect = ValueError
                self.assertEqual(fleet.inspect(name, 'daily')['status'], '未完成')
                self.assertEqual(op.call_count, 1)

    def test_mac(self):
        with TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            folder = home / mac.ROOTS[0]
            folder.mkdir(parents=True)
            old, other = folder / 'old', home / 'other'
            old.write_text('cache')
            other.write_text('keep')
            (folder / 'link').symlink_to(other)
            (folder / 'locked.lock').touch()
            os.link(other, folder / 'hard')
            self.assertEqual(mac.inspect_cache(home, True)['eligible'], 0)
            with patch.object(mac.time, 'time', return_value=4e9), patch.object(mac.subprocess, 'run') as check:
                self.assertEqual(mac.inspect_cache(home, False)['eligible'], 1)
                check.assert_not_called()
                check.return_value = Mock(returncode=0)
                self.assertEqual(mac.inspect_cache(home, True)['busy'], 1)
                self.assertTrue(old.exists())
                check.return_value = Mock(returncode=1, stdout=b'', stderr=b'')
                self.assertEqual(mac.inspect_cache(home, True)['removed'], 1)
                self.assertTrue(other.exists())
                self.assertTrue((folder / 'locked.lock').exists())

    def test_us(self):
        with patch.object(fleet, 'sample', side_effect=[{'free_KiB':9}, {'free_KiB':7}]), \
                patch.object(fleet, 'remote') as op:
            self.assertEqual(fleet.inspect('US-Speed','audit')['delta_KiB'], -2)
            op.assert_not_called()

    def test_partial_receipts(self):
        for response in ['System disk available bytes before=1',
                         'System disk available bytes before=1 after=2 difference=4']:
            with self.assertRaises(ValueError):
                fleet.vps_receipt(response)
        for response in [dict(errors=0), dict(eligible=2,removed=1,busy=0,errors=0),
                         dict(eligible=1,removed=-1,busy=2,errors=0)]:
            with self.assertRaises(ValueError):
                fleet.mac_receipt(response, True)

    def test_studio(self):
        with patch.object(fleet, 'sample', return_value={'free_KiB':0}), \
                patch.object(fleet, 'janitor') as j, patch.object(fleet, 'remote', return_value='{"eligible":0,"removed":0,"busy":0,"errors":0}'):
            fleet.inspect(fleet.STUDIO, 'apply')
            j.assert_called_once_with(False)

    def test_two_volumes(self):
        sample = ('Filesystem blocks used available capacity mounted\n'
                  '/dev/sda 10000000 4000000 6000000 40% /mnt/openclaw_data\n'
                  'full avg10=1.0 avg60=6.0 avg300=1.0 total=200\noom_kill 86\n'
                  'backup cecelia-studio-20261231T000000Z.dump 1073741824\n'
                  'backup cecelia-studio-20270101T000000Z.dump 536870912\nimage 4096\n')
        data = fleet.brain.parse(sample)
        self.assertEqual(data['fits_before_pruning'], 0)
        self.assertEqual(data['estimate_next_KiB'], 1048576)
        self.assertEqual(len(fleet.brain.warnings(data)), 2)
        with self.assertRaises(ValueError):
            fleet.brain.parse(sample.replace('/mnt/openclaw_data', '/'))
        with self.assertRaises(ValueError):
            fleet.brain.parse(sample.split('backup')[0])

    def test_brain_mount_lost(self):
        root = 'h\n/dev/root 10000 7000 3000 70% /\nm1\nm2'
        with patch.object(fleet, 'remote', side_effect=[root, TimeoutError]) as op:
            data = fleet.inspect('US-Brain','daily')
            self.assertEqual(data['status'],'未完成')
            self.assertEqual(op.call_count, 2)
            for call in op.call_args_list:
                self.assertNotIn('autoclean', call.args[1])

    def test_apt_unknown(self):
        sampled = dict(free_KiB=60,data_disk=dict(free_KiB=25,used_pct=50,
                       headroom_after_next_KiB=4,fits_before_pruning=4,io_full_avg60_pct=0))
        with patch.object(fleet,'sample',return_value=sampled), patch.object(fleet,'remote',side_effect=TimeoutError):
            row = fleet.inspect('US-Brain','apply')
            self.assertEqual(row['action'],'APT 执行未确认')
            self.assertEqual(row['status'],'未完成')
            self.assertNotIn('apt_net_bytes',row)

    def test_lost_reply(self):
        with patch.object(fleet, 'sample', side_effect=[{'free_KiB':1},TimeoutError]), \
                patch.object(fleet, 'remote') as op:
            self.assertEqual(fleet.inspect('US-Brain', 'daily')['status'],'未完成')
            op.assert_called_once()


if __name__ == '__main__':
    unittest.main()
