"""同一工作树的候选交付串行执行，重复交付沿用 Brain 已确认的完整冻结输入。"""
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import tempfile
from contextlib import contextmanager


@contextmanager
def worktree_lock():
    # 标记文件会被原子替换，工作树目录 inode 在整个交付期间保持不变。
    fd = os.open('.', os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def reuse_candidate(previous, patch):
    existing = previous.get('ship_candidate')
    if not isinstance(existing, dict):
        return False
    recorded = existing.get('recorded_at')
    if not isinstance(recorded, str):
        return False
    try:
        when = datetime.datetime.fromisoformat(recorded.replace('Z', '+00:00'))
    except ValueError:
        return False
    if when.tzinfo is None:
        return False
    proposed = {**patch, 'ship_candidate': {**patch['ship_candidate'], 'recorded_at': recorded}}
    original = {key: previous.get(key) for key in proposed}
    # JSON 精确比较还区分布尔值与整数，并保留数组顺序。
    if json.dumps(original, sort_keys=True) != json.dumps(proposed, sort_keys=True):
        return False
    patch['ship_candidate'] = existing
    return True


def complete_marker(mode, mode_bytes, mode_text):
    if mode.is_symlink() or mode.read_bytes() != mode_bytes:
        raise ValueError('dev-mode并发改变，未标候选done')
    updated = re.sub(r'^(step_4_ship:[ \t]*)pending(?=[ \t]*\r?$)', r'\g<1>done', mode_text, flags=re.M)
    if updated != mode_text:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=mode.parent,
                    prefix='.ship-candidate-', delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(updated)
            os.chmod(temporary, mode.stat().st_mode & 0o777)
            os.replace(temporary, mode)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
