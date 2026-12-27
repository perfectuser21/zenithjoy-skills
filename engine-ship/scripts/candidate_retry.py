"""核对原始证据并串行登记候选，重试复用 Brain 已确认的输入。"""
import datetime
import fcntl
import hashlib
import json
import urllib.parse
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


DIGEST = re.compile(r'[0-9a-f]{64}')


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def evidence_item(item):
    required = {'path', 'sha256', 'command', 'result'}
    return (isinstance(item, dict) and required.issubset(item)
            and all(has_text(item[key]) for key in required)
            and DIGEST.fullmatch(item['sha256'].lower()) is not None)


def validate_evidence(items):
    artifacts = {}
    for item in items:
        if not isinstance(item, dict) or not has_text(item.get('path')):
            raise ValueError('证据路径无效')
        location = item['path']
        if not location.startswith('https://'):
            if location not in artifacts:
                artifacts[location] = artifact_digest(location)
            item.setdefault('sha256', artifacts[location])
        if not evidence_item(item):
            raise ValueError('证据必须有location/hash/真实command与result')
        if location.startswith('https://'):
            url = urllib.parse.urlsplit(location)
            if (not url.hostname or url.username or url.password
                    or (url.port is not None and url.port < 1)
                    or any(c.isspace() for c in location)):
                raise ValueError('HTTPS证据引用结构无效')
            # 只确认引用结构；不下载、不声称URL的远端产物或业务效果已经验收。
            continue
        if artifacts[location] != item['sha256'].lower():
            raise ValueError('本地产物实际SHA256不符')
    return artifacts


def artifact_digest(location):
    artifact = Path(location)
    if not artifact.is_absolute() or not artifact.is_file():
        raise ValueError('本地证据必须是存在的绝对文件路径')
    digest = hashlib.sha256()
    with artifact.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def distinct_keys(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError('证据JSON有重复键')
    return value


def facts_report(value):
    path = Path(value)
    if not path.is_absolute():
        raise ValueError('事实证据文件必须绝对路径')
    report = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=distinct_keys)
    if (not isinstance(report, dict)
            or set(report) not in ({'facts', 'evidence'}, {'facts', 'evidence', 'dod_evidence'})
            or not isinstance(report['facts'], list) or not report['facts']
            or not all(map(has_text, report['facts']))
            or not isinstance(report['evidence'], list) or not report['evidence']):
        raise ValueError('必须提供具体事实与证据引用')
    artifacts = validate_evidence(report['evidence'])
    covered = report.get('dod_evidence')
    if isinstance(covered, dict):
        for criterion, value in covered.items():
            if isinstance(value, str) and value in artifacts:
                covered[criterion] = artifacts[value]
    return report
