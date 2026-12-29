import json
import os
import re
import secrets
import stat
import sys
from contextlib import ExitStack
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from uuid import UUID

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence
from window_proof import TZ


def require(condition):
    if not condition:
        raise ValueError()


def parse(result, scope, reasons):
    require(not result.stderr and result.returncode in (0, 1))
    data = json.loads(result.stdout.decode('utf8'), object_pairs_hook=evidence.unique_fields)
    require(set(data) == {'mode', 'scope', 'items', 'healthy', 'verdict', 'side_effects'})
    healthy = result.returncode == 0
    require(data['mode'] == 'check' and data['scope'] == scope and data['side_effects'] == [])
    require(data['healthy'] is healthy and data['verdict'] == ('通过' if healthy else '业务阻断'))
    invalid = {'范围格式错误', '本机范围不符', '缺角色回执', '来源格式错误', '独立窗口范围不符'}
    for item in data['items']:
        role = item['role']
        flow, activity, _ = evidence.TARGETS[role]
        require(item['workflow'] == evidence.FLOWS[flow]['workflow'] and item['activity'] == activity)
        require(item['side_effects'] == [] and item['healthy'] is (not item['diff']))
        require(item.get('issue') in (None, 'stale', 'market_window', 'market_record', 'market_unknown'))
        if role in evidence.WORKERS:
            require(set(item['workers']) == set(evidence.WORKERS[role]))
            require('read_error' not in item['workers'].values())
        require(item['state'] in ('ok', 'waiting', 'blocked', None))
        require((item['state'] in ('blocked', None)) == ('角色状态阻断或未知' in item['diff']))
        require((item['state'] == 'waiting') == ('角色仍在等待' in item['diff']))
        require(set(item['diff']) <= reasons - invalid)
    return data


def save(receipt):
    name = receipt['task_id'] + '.json'
    raw = json.dumps(receipt, ensure_ascii=False).encode('utf8')
    home = Path.home()
    require(home.resolve() == home)
    with ExitStack() as stack:
        directory = None
        for part in (home, '运营监察', '部门经营', '电商只读核验', 'check'):
            if directory is not None:
                try:
                    os.mkdir(part, 0o700, dir_fd=directory)
                except FileExistsError:
                    pass
            directory = os.open(part, os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            stack.callback(os.close, directory)
            info = os.fstat(directory)
            require(info.st_uid == os.getuid() and not info.st_mode & (0o077 if part == 'check' else 0o022))

        temp = '.' + secrets.token_hex(16)
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(fd)
            try:
                os.link(temp, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
            except FileExistsError:
                pass
        finally:
            os.unlink(temp, dir_fd=directory)
        os.fsync(directory)
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1)
            require(stat.S_IMODE(info.st_mode) == 0o600 and stream.read(len(raw) + 1) == raw)


def local_time(value):
    at = datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
    require(at.utcoffset() is not None)
    return at.astimezone(TZ)


def summarize(lines, start, end):
    from activity import CHECK_REASONS, FLOW_CHECKS

    require(start < end)
    scope = None
    tasks = {}
    for line in lines:
        require(len(line) <= 16384)
        row = json.loads(line, object_pairs_hook=evidence.unique_fields)
        require(set(row) == {'scope', 'at', 'receipt'})
        if scope is None:
            scope = row['scope']
            require(re.fullmatch('[0-9]{10,}(/[0-9]{10,}){2}', scope))
        require(row['scope'] == scope)
        at = local_time(row['at'])
        receipt = row['receipt']
        task = receipt['task_id']
        require(str(UUID(task)) == task and receipt['activity'] == 'check'
                and receipt['status'] == '业务阻断' and type(receipt['exit']) is int and receipt['exit'] == 1)
        blockers = receipt['blockers']
        require(isinstance(blockers, dict) and blockers and blockers.keys() <= FLOW_CHECKS.keys())
        for reasons in blockers.values():
            require(isinstance(reasons, list) and reasons and set(reasons) <= CHECK_REASONS)
        diagnostics = receipt['diagnostics']
        require(isinstance(diagnostics['business'], dict) and diagnostics['business'].keys() == blockers.keys()
                and isinstance(diagnostics['workers'], dict))
        raw = json.dumps([scope, blockers, diagnostics], sort_keys=True).encode()
        key = sha256(raw).hexdigest()
        item = at, key, blockers
        require(tasks.setdefault(task, item) == item)

    groups = {}
    for task, (at, key, blockers) in sorted(tasks.items(), key=lambda item: (item[1][0], item[0])):
        if start <= at < end:
            group = groups.setdefault(key, dict(key=key, first=at.isoformat(), blockers=blockers, count=0))
            group.update(last=at.isoformat(), latest_task_id=task, count=group['count'] + 1)
    return dict(blocked_tasks=sum(g['count'] for g in groups.values()), groups=list(groups.values()))


if __name__ == '__main__':
    try:
        first, last = sys.argv[1:]
        summary = summarize(sys.stdin, local_time(first), local_time(last))
        print(json.dumps(summary, ensure_ascii=False))
    except (ValueError, KeyError, AttributeError, TypeError, RecursionError, OverflowError):
        sys.exit(2)
