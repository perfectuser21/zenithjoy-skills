"""Run with isolated Python on the target Mac. No traversal through links."""
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOTS = ('Library/Caches/pip/http', 'Library/Caches/pip/http-v2',
         '.npm/_logs', 'Library/Caches/Homebrew/downloads')


def inspect_cache(home, apply, studio=False):
    cutoff = time.time() - 30 * 86400
    counts = dict(eligible=0, removed=0, busy=0, errors=0)
    uid = os.getuid()
    for rel in ROOTS:
        if studio and 'Homebrew' in rel:  # Janitor owns Studio brew.
            continue
        root = home / rel
        if not root.exists():
            continue
        if not root.is_dir() or root.resolve() != root or root.is_mount():
            counts['errors'] += 1
            continue
        dev = home.stat().st_dev
        if root.stat().st_dev != dev:
            counts['errors'] += 1
            continue

        def onerror(_):
            counts['errors'] += 1

        for folder, dirs, files, fd in os.fwalk(root, onerror=onerror):
            dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(folder, d))
                       and os.stat(d, dir_fd=fd, follow_symlinks=False).st_dev == dev]
            for name in files:
                if name.endswith(('.incomplete', '.part', '.lock')):
                    continue
                if 'Homebrew' in rel and '--' not in name:
                    continue
                if rel == '.npm/_logs' and not ('-debug-' in name and name.endswith('.log')):
                    continue
                try:
                    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    if (not stat.S_ISREG(info.st_mode) or info.st_uid != uid or info.st_nlink != 1
                            or max(info.st_mtime, info.st_atime, info.st_ctime) >= cutoff):
                        continue
                    counts['eligible'] += 1
                    if not apply:
                        continue
                    check = subprocess.run(['/usr/sbin/lsof', '-t', '--', os.path.join(folder, name)],
                                           capture_output=True, timeout=10)
                    if check.returncode == 0:
                        counts['busy'] += 1
                        continue
                    if check.returncode != 1 or check.stderr or check.stdout:
                        counts['errors'] += 1
                        continue
                    current = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    if (current != info or current.st_ctime_ns != info.st_ctime_ns
                            or current.st_atime_ns != info.st_atime_ns
                            or not os.path.samestat(os.stat(folder), os.fstat(fd))):
                        counts['busy'] += 1
                        continue
                    os.unlink(name, dir_fd=fd)
                    counts['removed'] += 1
                except (OSError, subprocess.TimeoutExpired):
                    counts['errors'] += 1
    return counts


if __name__ == '__main__':
    import json
    print(json.dumps(inspect_cache(Path.home(), sys.argv[1] == 'apply', sys.argv[2] == 'studio')))
