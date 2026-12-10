#!/usr/bin/env python3
"""续原任务的活动租约；跨轮只保存 Brain 实际返回的截止时间。"""
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request
from uuid import UUID


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def timestamp(value):
    normalized = re.sub(r'([+-]\d{2})$', r'\1:00', value.replace('Z', '+00:00'))
    result = datetime.fromisoformat(normalized)
    if result.tzinfo is None:
        raise ValueError('缺少时区')
    return result


def save_deadline(path, record):
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as tmp:
        try:
            json.dump(record, tmp)
            tmp.flush()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def heartbeat(receipt, marker, repo, pr, head, branch, first, brain):
    with os.fdopen(os.open(receipt, os.O_RDONLY | os.O_NOFOLLOW)) as file:
        mode = os.fstat(file.fileno())
        if not stat.S_ISREG(mode.st_mode) or mode.st_uid != os.getuid() or mode.st_mode & 0o022:
            raise ValueError('原领单回执不可验证')
        fcntl.flock(file, fcntl.LOCK_EX)
        claim = json.load(file)
        if claim.get('lease_until') is None and claim.get('lease_seconds') is None:
            return 'LEGACY'
        actor, epoch, seconds = claim['claimed_by'], claim['claim_epoch'], claim['lease_seconds']
        task_id = claim['id']
        if (str(UUID(task_id)) != task_id or not isinstance(actor, str) or not actor
                or claim['executor_kind'] != 'headed-session'
                or type(seconds) is not int or not 30 <= seconds <= 14400):
            raise ValueError('原领取身份或租期无效')
        original = timestamp(epoch)
        deadline = timestamp(claim['lease_until'])
        marker_text = Path(marker).read_text()
        if (re.findall(r'^task_id:[ \t]*(\S+)[ \t]*$', marker_text, re.M) != [task_id]
                or re.findall(r'^branch:[ \t]*(\S+)[ \t]*$', marker_text, re.M) != [branch]):
            return 'LOST'

        identity = {'id': task_id, 'claimed_by': actor, 'claim_epoch': epoch}
        history = Path(str(receipt) + '.heartbeat')
        if history.exists():
            with history.open() as saved:
                previous = json.load(saved)
            if any(previous.get(k) != v for k, v in identity.items()):
                return 'LOST'
            deadline = timestamp(previous['lease_until'])

        url = brain.rstrip('/') + '/api/brain/tasks/' + task_id
        http = build_opener(NoRedirect())
        with http.open(url, timeout=5) as response:
            task = json.load(response)
        candidate = (task.get('result') or {}).get('ship_candidate') or {}
        expected = {'task_id': task_id, 'actor': actor, 'repo': repo, 'pr_number': int(pr),
                    'pr_url': f'https://github.com/{repo}/pull/{pr}', 'head_sha': head, 'pr_state': 'OPEN'}
        if (task.get('id') != task_id or task.get('status') != 'in_progress'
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
        if first or remaining <= seconds / 2:
            body = json.dumps({'claimer': actor, 'claim_epoch': epoch}).encode()
            req = Request(url + '/heartbeat', data=body, headers={'Content-Type': 'application/json'})
            try:
                with http.open(req, timeout=min(5, remaining)) as response:
                    renewed = json.load(response)
            except HTTPError as exc:
                if exc.code == 409:
                    return 'LOST'
                raise
            if (renewed.get('ok') is not True or renewed.get('lease_seconds') != seconds
                    or timestamp(renewed['lease_until']) <= datetime.now(timezone.utc)):
                raise ValueError('无法核实续约回执')
            save_deadline(history, {**identity, 'lease_until': renewed['lease_until']})
        return str(min(30, seconds // 3))


if __name__ == '__main__':
    try:
        receipt, marker, repo, pr, head, branch, first, brain = sys.argv[1:]
        path = Path(receipt)
        if not path.is_absolute():
            raise ValueError('需要本次原始领单回执的绝对路径')
        print(heartbeat(path, marker, repo, pr, head, branch, first == '1', brain))
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as error:
        sys.exit('原负责人续租无法确认：' + str(error))
