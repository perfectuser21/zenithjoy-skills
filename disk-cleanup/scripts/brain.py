"""US-Brain: constant-cost mount/pressure checks and shallow archive metadata only."""
import re

MOUNT = '/mnt/openclaw_data'
RESERVE = 5 * 1024 * 1024  # backup-cecelia-studio.mjs, KiB
PROBE = r'''set -eu
export LC_ALL=C
mountpoint -q /mnt/openclaw_data
test "$(readlink -f /root/cecelia-backups-offsite)" = /mnt/openclaw_data/cecelia-backups-offsite
test "$(stat -c %d /mnt/openclaw_data)" != "$(stat -c %d /)"
test "$(stat -c %d /mnt/openclaw_data)" = "$(stat -c %d /mnt/openclaw_data/cecelia-backups-offsite)"
df -Pk /mnt/openclaw_data
grep '^full ' /proc/pressure/io
grep '^oom_kill ' /proc/vmstat
find /mnt/openclaw_data/cecelia-backups-offsite -maxdepth 1 -type f -name 'cecelia-studio-*.dump' -printf 'backup %f %s\n'
find /root/cecelia-release-archives/release-v1 -mindepth 2 -maxdepth 2 -type f -name 'image.tar.gz' -printf 'image %s\n'
find /var/cache/apt/archives -maxdepth 1 -type f -name '*.deb' -printf 'apt %s\n'
'''


def parse(text):
    lines = text.splitlines()
    row = lines[1].split()
    if len(row) != 6 or row[-1] != MOUNT:
        raise ValueError('数据盘挂载不符')
    free = int(row[3])
    pct = int(row[4].rstrip('%'))
    io = float(re.fullmatch(r'full avg10=[0-9.]+ avg60=([0-9.]+) avg300=[0-9.]+ total=\d+', lines[2])[1])
    oom = int(re.fullmatch(r'oom_kill (\d+)', lines[3])[1])
    sizes = {}
    totals = {'image': 0, 'apt': 0}
    for line in lines[4:]:
        match = re.fullmatch(r'backup cecelia-studio-(\d{8}T\d{6}Z)\.dump (\d+)', line)
        if match:
            sizes[match[1]] = int(match[2])
        else:
            tag, n = line.split()
            totals[tag] += int(n)
    recent = [sizes[k] for k in sorted(sizes)[-3:]]
    if not recent or min(recent) <= 0 or free < 0 or not 0 <= pct <= 100:
        raise ValueError('缺少备份基准或空间读数')
    estimate = (max(recent) + 1023) // 1024
    return dict(mount=MOUNT, free_KiB=free, used_pct=pct,
                io_full_avg60_pct=io, oom_kill_since_boot=oom,
                backup_count=len(sizes), backup_bytes=sum(sizes.values()),
                estimate_next_KiB=estimate, reserve_KiB=RESERVE,
                headroom_after_next_KiB=free-RESERVE-estimate,
                fits_before_pruning=max(0, (free-RESERVE)//estimate),
                root_release_images_bytes=totals['image'], root_apt_bytes=totals['apt'])


def warnings(data):
    result = []
    if data['used_pct'] >= 85:
        result.append('数据盘使用率≥85%')
    if data['headroom_after_next_KiB'] < 0:
        result.append('预计下一份异地备份无法满足保留空间要求')
    elif data['fits_before_pruning'] <= 2:
        result.append('按近期体积、不计清退，最多再放两份异地备份')
    if data['io_full_avg60_pct'] >= 5:
        result.append('数据读写等待较高（全机 IO PSI）')
    return result
