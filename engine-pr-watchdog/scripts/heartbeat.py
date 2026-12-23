#!/usr/bin/env python3
"""续原任务的活动租约；跨轮只保存 Brain 实际返回的截止时间。"""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request
from uuid import UUID


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def timestamp(value):
    match = re.fullmatch(
        r'([0-9]{4}-[0-9]{2}-[0-9]{2}[ T][0-9]{2}:[0-9]{2}:[0-9]{2})'
        r'(?:\.([0-9]{1,6}))?(Z|[+-][0-9]{2}(?::[0-5][0-9])?)', value)
    if not match:
        raise ValueError('无效的带时区租约时间')
    instant, fraction, offset = match.groups()
    if offset == 'Z':
        offset = '+00:00'
    elif len(offset) == 3:
        offset += ':00'
    return datetime.fromisoformat(instant + '.' + (fraction or '').ljust(6, '0') + offset)


HTTP_TIMEOUT = 5
CLOCK_MARGIN = timedelta(seconds=1)


def private_receipt(path):
    file = os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK))
    mode = os.fstat(file.fileno())
    if not stat.S_ISREG(mode.st_mode) or mode.st_uid != os.geteuid() or stat.S_IMODE(mode.st_mode) != 0o600:
        file.close()
        raise ValueError('需要原负责人私有的 0600 普通回执')
    return file


def validate_directory(path):
    current = path.resolve(strict=True)
    for directory in (current, *current.parents):
        mode = directory.stat()
        if mode.st_uid not in (0, os.geteuid()) or (mode.st_mode & 0o022 and not mode.st_mode & stat.S_ISVTX):
            raise ValueError('回执目录可被其他用户替换')
    if not os.access(path, os.W_OK | os.X_OK):
        raise ValueError('无法在原回执目录保存续约结果')


def heartbeat(receipt, marker, repo, pr, head, branch, brain):
    validate_directory(receipt.parent)
    with private_receipt(receipt) as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        claim = json.load(file)
        if (claim.get('lease_until') is None and claim.get('lease_seconds') is None
                or claim.get('executor_kind') != 'headed-session'):
            return 'LEGACY'
        actor, epoch, seconds = claim['claimed_by'], claim['claim_epoch'], claim['lease_seconds']
        task_id = claim['id']
        if (str(UUID(task_id)) != task_id or not isinstance(actor, str) or not actor
                or type(seconds) is not int or not 30 <= seconds <= 14400):
            raise ValueError('原领取身份或租期无效')
        original = timestamp(epoch)
        duration = timedelta(seconds=seconds)
        deadline = timestamp(claim['lease_until'])
        if abs(deadline - original - duration) > CLOCK_MARGIN:
            raise ValueError('原领单回执截止时间与租期不符')
        marker_text = Path(marker).read_text()
        branches = re.findall(r'^branch:[ \t]*(\S+)[ \t]*$', marker_text, re.M)
        if (re.findall(r'^task_id:[ \t]*(\S+)[ \t]*$', marker_text, re.M) != [task_id]
                or len(branches) != 1 or (branch and branch != branches[0])):
            return 'LOST'

        identity = {'id': task_id, 'claimed_by': actor, 'claim_epoch': epoch}
        history = Path(str(receipt) + '.heartbeat')
        try:
            saved = private_receipt(history)
        except FileNotFoundError:
            saved = None
        if saved is not None:
            with saved:
                previous = json.load(saved)
            if any(previous.get(k) != v for k, v in identity.items()):
                return 'LOST'
            confirmed = timestamp(previous['confirmed_at'])
            deadline = timestamp(previous['lease_until'])
            if (previous.get('lease_seconds') != seconds or confirmed < original - CLOCK_MARGIN
                    or confirmed > datetime.now(timezone.utc) + CLOCK_MARGIN
                    or not timedelta(0) < deadline - confirmed <= duration + CLOCK_MARGIN):
                raise ValueError('原续约回执的截止时间或租期无效')

        url = brain.rstrip('/') + '/api/brain/tasks/' + task_id
        http = build_opener(NoRedirect())
        with http.open(url, timeout=HTTP_TIMEOUT) as response:
            task = json.load(response)
        candidate = (task.get('result') or {}).get('ship_candidate') or {}
        expected = {'task_id': task_id, 'actor': actor, 'repo': repo, 'pr_number': int(pr),
                    'pr_url': f'https://github.com/{repo}/pull/{pr}', 'head_sha': head, 'pr_state': 'OPEN'}
        payload = task.get('payload') or {}
        if ('branch' in payload or repo == 'perfectuser21/zenithjoy-toonflow') and payload.get('branch') != branch:
            return 'LOST'
        if (candidate.get('current_run_id') != payload.get('current_run_id')
                or task.get('id') != task_id or task.get('status') != 'in_progress'
                or task.get('claimed_by') != actor or task.get('executor_kind') != 'headed-session'
                or not task.get('claimed_at') or candidate.get('merged') is not False
                or any(candidate.get(k) != v for k, v in expected.items())):
            return 'LOST'
        # Task GET 只返回毫秒；数据库以原始 claim_epoch 的完整精度原子校验。
        observed = timestamp(task['claimed_at'])
        if original.replace(microsecond=original.microsecond // 1000 * 1000) != observed:
            return 'LOST'
        remaining = (deadline - datetime.now(timezone.utc)).total_seconds()
        if remaining <= 0:
            return 'LOST'
        if remaining <= HTTP_TIMEOUT + CLOCK_MARGIN.total_seconds():
            raise ValueError('距截止时间不足以确认续约')
        if saved is None or remaining <= seconds / 2:
            body = json.dumps({'claimer': actor, 'claim_epoch': epoch}).encode()
            req = Request(url + '/heartbeat', data=body, headers={'Content-Type': 'application/json'})
            # 先在同一目录取得可写文件，HTTP 成功后原子替换工作回执。
            with tempfile.NamedTemporaryFile(mode='w', dir=history.parent, delete=False) as tmp:
                try:
                    try:
                        with http.open(req, timeout=HTTP_TIMEOUT) as response:
                            renewed = json.load(response)
                    except HTTPError as exc:
                        if exc.code == 409:
                            return 'LOST'
                        raise
                    now = datetime.now(timezone.utc)
                    interval = timestamp(renewed['lease_until']) - now
                    if (renewed.get('ok') is not True or renewed.get('lease_seconds') != seconds
                            or type(renewed.get('heartbeat_count')) is not int or renewed['heartbeat_count'] < 1
                            or not timedelta(0) < interval <= duration + CLOCK_MARGIN):
                        raise ValueError('无法核实续约回执')
                    json.dump({**identity, 'lease_seconds': seconds, 'confirmed_at': now.isoformat(),
                               'lease_until': renewed['lease_until']}, tmp)
                    tmp.flush()
                    os.replace(tmp.name, history)
                finally:
                    Path(tmp.name).unlink(missing_ok=True)
        return str(min(30, seconds // 3))


if __name__ == '__main__':
    try:
        receipt, marker, repo, pr, head, brain = sys.argv[1:]
        path = Path(receipt)
        if (not path.is_absolute() or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo)
                or not re.fullmatch('[1-9][0-9]*', pr) or not re.fullmatch('[a-f0-9]{40}', head)):
            raise ValueError('需要本次原始领单回执和完整候选')
        current = json.loads(subprocess.check_output(
            ['gh', 'pr', 'view', pr, '--repo', repo, '--json', 'number,url,state,headRefOid,headRefName'],
            timeout=HTTP_TIMEOUT))
        if (current['state'] != 'OPEN' or current['number'] != int(pr) or not current['headRefName']
                or current['url'] != f'https://github.com/{repo}/pull/{pr}' or current['headRefOid'] != head):
            raise ValueError('开放候选不符')
        result = heartbeat(path, marker, repo, pr, head, current['headRefName'], brain)
        print(result)
        if result == 'LOST':
            sys.exit(14)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        print('原负责人续租无法确认：' + str(error), file=sys.stderr)
        sys.exit(12)
