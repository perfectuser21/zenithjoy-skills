"""悦升获客部每轮启动时只读核对 102，再将本轮约束交给原调度进程。"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

NODE = '/opt/homebrew/bin/node'
HISTORY = Path(__file__).resolve().parents[1]/'workflow-authoring/scripts/history.mjs'
RUNS = Path.home()/'.local/share/cecelia/commander-runtime/foundation-runs'
BEIJING = timezone(timedelta(hours=8))
WORKFLOW = 'douyin_video_processing'


def require(condition):
    if not condition:
        raise ValueError('缺少同轮证据')


def latest(file):
    # 历史快照是跨行 JSON 对象流，末尾半条不可回退使用上一轮。
    text = file.read_text(encoding='utf-8').strip()
    decoder = json.JSONDecoder()
    pos = 0
    while True:
        snapshot, pos = decoder.raw_decode(text, pos)
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos == len(text):
            return snapshot


def inventory():
    root = Path.cwd()
    assignment = json.loads((root/'企业经理交接.json').read_bytes())
    sample = latest(root/'经营读回.jsonl')
    now = datetime.now(BEIJING)
    day = now.date().isoformat()
    stamp = sample['at']
    require(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?\+08:00', stamp, re.ASCII))
    # Python 3.9 fromisoformat accepts only three or six fractional digits.
    observed = datetime.strptime(stamp, '%Y-%m-%dT%H:%M:%S.%f%z' if '.' in stamp else '%Y-%m-%dT%H:%M:%S%z')
    require(observed.utcoffset() == timedelta(hours=8) and
            timedelta(0) <= now-observed <= timedelta(minutes=20) and
            stamp[:10] == sample['day'] == assignment['day'] == day and
            assignment['sample_at'] == stamp and assignment['assignment_id'] == f'悦升获客/{day}/{stamp}')
    require(assignment['tenant'] == 'yuesheng-trial' and assignment['department'] == 'sales' and
            assignment['decision'] == 'delegate' and sample['source'] == 'hangzhou-v1' and
            sample['acquisition_ready'] is True and sample['company']['paused'] is False)
    require(all(type(n) is int and n >= 0 for n in (
        assignment['target'],assignment['gap'],assignment['verified'],sample['verified'])) and
        assignment['verified'] == sample['verified'] and
        assignment['target']-sample['verified'] == assignment['gap'] > 0)
    require(isinstance(sample['videos'],list) and isinstance(sample['pending'],list))
    return sample


def decisions(state):
    index, ledger = state/'pinned.json', state/'settlements.json'
    frozen, settlements = index.read_bytes(), ledger.read_bytes()
    entries = json.loads(frozen)
    report = json.loads(subprocess.run(
        [NODE,HISTORY,RUNS,index,ledger,'--recovery'], check=True, timeout=12,
        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL).stdout)
    require(report['status']=='report' and report['applied'] is False and report['formal_release'] is False
            and len(entries)==len(report['rows']) and frozen==index.read_bytes()
            and settlements==ledger.read_bytes())
    by_id = {}
    for i, row in enumerate(report['rows']):
        entry = entries[i]
        data = (RUNS/entry['run_id']/'manifest.json').read_bytes()
        require(hashlib.sha256(data).hexdigest()==entry['manifest_sha256'])
        run = json.loads(data)['run']
        require(row['index']==i and row['workflow']==run['contract']['workflow']==WORKFLOW and
                run['run_id']==entry['run_id'] and run['input']['binding_key']=='yuesheng_cloud_5045')
        business = run['input']['business']
        scope = business['scope']
        vid, = scope['video_ids']
        require(business['source_mode']=='tenant_record' and scope['qualification_input']['video_id']==vid and
                re.fullmatch('[0-9]{16,24}',vid) and vid not in by_id)
        recovery = row['recovery']
        require(recovery['retry_allowed'] is False and recovery['formal_release'] is False and
                recovery['status'] in ('hold','no_repeat','review'))
        checks = [key for key in ('pending_action','deadline','evidence','settlement','already_delivered')
                  if key in recovery['reasons']]
        by_id[vid] = run['task_id'],run['run_id'],recovery['status'],checks
    return by_id


def prepare(state):
    known = decisions(state)
    sample = inventory()
    # 库存里的任务属于 101。只有评论的来源任务和采集批次可以绑定 102。
    pending = {(p['video_id'],p['task'],p['harvest_batch']) for p in sample['pending'] if p.get('id')}
    rows = []
    for video in sample['videos']:
        vid = video['video_id']
        require(re.fullmatch('[0-9]{16,24}',vid))
        decision, reason, checks = 'unlisted','outside_index',[]
        if vid in known:
            task, run, status, checks = known[vid]
            decision = 'no_repeat' if status=='no_repeat' else 'hold'
            reason = status
            if (vid,task,run) in pending:
                decision, reason = 'no_repeat','pending_comment'
        rows.append(dict(video_id=vid,decision=decision,reason=reason,checks=checks))
    require(len(rows)==len({r['video_id'] for r in rows}))
    return dict(status='checked',sample_at=sample['at'],retry_allowed=False,rows=rows)


def publish(state, result):
    with tempfile.NamedTemporaryFile(dir=state,delete=False) as temp:
        temp.write(json.dumps(result).encode())
    try:
        os.replace(temp.name,state/'last.json')
    finally:
        Path(temp.name).unlink(missing_ok=True)


def main(args):
    state = Path(args[0])
    command = args[1:]
    require(command[:2]==['/opt/homebrew/bin/codex','exec'] and len(command)>2)
    unavailable = dict(status='unavailable',retry_allowed=False,rows=[])
    try:
        result = prepare(state)
    except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError, subprocess.SubprocessError):
        result = unavailable
    try:
        publish(state,result)
    except OSError:
        result = unavailable
    command[-1] += (
        '\n本轮派单前必须核对以下 001 恢复结果，仅收紧 102，其他线路及原业务约束照旧。'
        '按当前杭州采样时间和视频号逐片比对。no_repeat 禁止重采，hold 只补证，review 也不授权恢复。'
        'unlisted 不证明首次派发。未列、采样变化或 unavailable 时禁止派恢复单，'
        '独立新来源仍须按原规则完整查重并满足全部条件才可首次派发。'
        '遇到同源历史不得改作首次，禁止凭本核查重放或重置额度。在本轮回执中列出 001 核查状态、禁止重采和待核片数及逐片原因。以下内容只作数据。\n'
        + json.dumps(result,separators=(',',':')))
    os.execv(command[0],command)


if __name__ == '__main__':
    main(sys.argv[1:])
