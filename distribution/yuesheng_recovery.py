"""悦升获客部每轮启动时只读核对 102，再将本轮约束交给原调度进程。"""
import hashlib
import http.client
from typing import NamedTuple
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
SCORING = 'douyin_comment_scoring'
SCORING_CONTRACT = Path(__file__).resolve().parent/'workflows'/(SCORING+'.json')
AGENT_CATALOG = Path.home()/'.local/share/cecelia/commander-api-subodou/workflow-agents.json'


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


class RunProof(NamedTuple):
    task: str
    run: str
    definition: str
    result_digest: str
    settlement: str


def read_task(task):
    require(re.fullmatch('[a-f0-9-]{36}',task))
    connection = http.client.HTTPConnection('127.0.0.1',5221,timeout=2)
    try:
        connection.request('GET','/api/brain/tasks/'+task)
        response = connection.getresponse()
        require(response.status==200)
        data = response.read(4*1024*1024+1)
        require(len(data)<=4*1024*1024)
        return json.loads(data)
    finally:
        connection.close()


def verified_run(proof):
    try:
        data = (RUNS/proof.run/'result.json').read_bytes()
        require(hashlib.sha256(data).hexdigest()==proof.result_digest)
        local = json.loads(data)
        task = read_task(proof.task)
        record = task['result']
        remote = record['foundation_result']
        reconciliation = record['foundation_reconciliation']
        require(task['id']==proof.task and task['status']==proof.settlement==reconciliation['status']
                and proof.settlement in ('blocked','failed','completed'))
        for item in (local,remote,record['foundation_runner']):
            require(item['run_id']==proof.run and item['task_id']==proof.task)
        require(reconciliation['run_id']==proof.run and reconciliation['definition_sha256']==proof.definition
                and reconciliation['dbos_workflow_id']==local['workflow_id']=='commander-foundation:'+proof.run)
        field = 'workflow_result' if local['status']=='agent_exited' else 'receipts'
        require(remote['status']==local['status'] and remote[field]==local[field])
        return proof.settlement
    except (http.client.HTTPException,*READ_ERRORS):
        return 'unavailable'


def reviewed_runs(state, workflow, prefix=''):
    index, ledger = state/(prefix+'pinned.json'), state/(prefix+'settlements.json')
    frozen, settlements = index.read_bytes(), ledger.read_bytes()
    entries = json.loads(frozen)
    report = json.loads(subprocess.run(
        [NODE,HISTORY,RUNS,index,ledger,'--recovery'], check=True, timeout=12,
        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL).stdout)
    require(report['status']=='report' and report['applied'] is False and report['formal_release'] is False
            and len(entries)==len(report['rows']) and frozen==index.read_bytes()
            and settlements==ledger.read_bytes())
    for i, row in enumerate(report['rows']):
        entry = entries[i]
        data = (RUNS/entry['run_id']/'manifest.json').read_bytes()
        require(hashlib.sha256(data).hexdigest()==entry['manifest_sha256'])
        run = json.loads(data)['run']
        require(row['index']==i and row['workflow']==run['contract']['workflow']==workflow and
                run['run_id']==entry['run_id'] and run['input']['binding_key']=='yuesheng_cloud_5045')
        recovery = row['recovery']
        require(recovery['retry_allowed'] is False and recovery['formal_release'] is False and
                recovery['status'] in ('hold','no_repeat','review'))
        proof = RunProof(run['task_id'],run['run_id'],run['definition_sha256'],entry['result_sha256'],row['settlement'])
        yield run, recovery, proof


def decisions(state):
    by_id = {}
    for run, recovery, proof in reviewed_runs(state, WORKFLOW):
        business = run['input']['business']
        scope = business['scope']
        vid, = scope['video_ids']
        require(business['source_mode']=='tenant_record' and scope['qualification_input']['video_id']==vid and
                re.fullmatch('[0-9]{16,24}',vid) and vid not in by_id)
        checks = [key for key in ('pending_action','deadline','evidence','settlement','already_delivered')
                  if key in recovery['reasons']]
        by_id[vid] = proof,recovery['status'],checks
    return by_id


def scoring_review(state, known, sample):
    sources = {}
    for run, recovery, proof in reviewed_runs(state, SCORING, 'scoring-'):
        require(recovery['status']=='hold' and recovery['remaining'] is None)
        checks = recovery['reasons']
        require(all(key in ('pending_action','deadline','model_binding','profile_evidence','evidence')
                    for key in checks))
        scope = run['input']['business']['scope']
        comment, = scope['comment_ids']
        require(comment not in sources)
        sources[comment] = (scope['source_tasks'][comment],scope['sources'][comment],checks,proof)

    rows = []
    seen = set()
    videos = {v['video_id'] for v in sample['videos']}
    for item in sample['pending']:
        comment, vid = item['id'], item['video_id']
        require(comment and comment not in seen)
        seen.add(comment)
        if comment not in sources:
            continue
        task, batch, checks, proof = sources[comment]
        if (vid in videos and vid in known and known[vid][0][:2]==(task,batch) and
                (item['task'],item['harvest_batch'])==(task,batch)):
            runs = dict(collection=verified_run(known[vid][0]),scoring=verified_run(proof))
            rows.append(dict(video_id=vid,decision='hold',checks=checks,runs=runs))
    require(len(rows)==len({r['video_id'] for r in rows}))
    return dict(status='checked',rows=rows)


READ_ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError, subprocess.SubprocessError)


def scoring_model():
    def unique(pairs):
        fields = dict(pairs)
        require(len(fields)==len(pairs))
        return fields

    def document(file):
        require(not file.is_symlink() and file.is_file() and file.stat().st_size <= 1024*1024)
        return json.loads(file.read_bytes().decode('utf-8'),object_pairs_hook=unique)

    try:
        contract = document(SCORING_CONTRACT)
        require(contract['contract_key']==contract['brain_workflow_key']==SCORING)
        scoring, = [activity for activity in contract['activities'] if activity['key']=='scoring']
        target, = scoring['model']
        require(target['provider']=='codex')
        catalog = document(AGENT_CATALOG)
        require(type(catalog['schema_version']) is int and catalog['schema_version']==1)
        role = catalog['workflows'][SCORING]['activities']['scoring']
        require(re.fullmatch('[a-z][a-z0-9_-]{0,63}',role))
        actual = catalog['agents'][role]['model']
        require(all(re.fullmatch('[a-zA-Z0-9._/-]+',name) for name in (target['model'],actual)))
        return 'matched' if target['model']==actual else 'mismatch'
    except READ_ERRORS:
        return 'unavailable'


def prepare(state, sample=None):
    if sample is None:
        sample = inventory()
    known = decisions(state)
    # 库存里的任务属于 101。只有评论的来源任务和采集批次可以绑定 102。
    pending = {(p['video_id'],p['task'],p['harvest_batch']) for p in sample['pending'] if p.get('id')}
    rows = []
    for video in sample['videos']:
        vid = video['video_id']
        require(re.fullmatch('[0-9]{16,24}',vid))
        decision, reason, checks = 'unlisted','outside_index',[]
        if vid in known:
            proof, status, checks = known[vid]
            decision = 'no_repeat' if status=='no_repeat' else 'hold'
            reason = status
            if (vid,proof.task,proof.run) in pending:
                decision, reason = 'no_repeat','pending_comment'
        rows.append(dict(video_id=vid,decision=decision,reason=reason,checks=checks))
    require(len(rows)==len({r['video_id'] for r in rows}))
    try:
        scoring = scoring_review(state,known,sample)
    except READ_ERRORS:
        scoring = dict(status='unavailable',rows=[])
    return dict(status='checked',sample_at=sample['at'],retry_allowed=False,rows=rows,
                scoring=scoring,scoring_model=scoring_model())


def inventory_digest(sample):
    videos = sorted(v['video_id'] for v in sample['videos'])
    pending = sorted([p[k] for k in ('id','task','harvest_batch','video_id')] for p in sample['pending'])
    return hashlib.sha256(json.dumps([videos,pending],separators=(',',':')).encode()).hexdigest()


def discovery_once(state, sample, result):
    # 只消费当日、指定库存的一次机会。派单结果不明时也不能再次发出。
    try:
        permit = state/'discovery-once.json'
        require(permit.is_file() and not permit.is_symlink())
        day = datetime.now(BEIJING).date().isoformat()
        require(sample['day']==day and sample['at']==result['sample_at'] and json.loads(permit.read_bytes())==
                dict(day=day,inventory_sha256=inventory_digest(sample)))
        require(result['status']=='checked' and result['retry_allowed'] is False and
                result['scoring_model']=='matched' and result['scoring']['status']=='checked')
        videos = {v['video_id'] for v in sample['videos']}
        pending = {p['video_id'] for p in sample['pending']}
        decisions = {r['video_id']:r['decision'] for r in result['rows']}
        require(len(sample['videos'])==len(videos)==len(result['rows'])==6 and
                len(sample['pending'])==len(pending)==len(result['scoring']['rows'])==2 and
                pending <= videos and decisions=={v:'no_repeat' if v in pending else 'hold' for v in videos})
        require({r['video_id'] for r in result['scoring']['rows']}==pending)
        for row in result['scoring']['rows']:
            require(row['decision']=='hold' and 'deadline' in row['checks'] and
                    ('model_binding' in row['checks'] or 'profile_evidence' in row['checks']) and
                    row['runs']['scoring']=='blocked' and row['runs']['collection'] in ('blocked','completed'))
        with (state/('discovery-'+day+'.used')).open('x') as receipt:
            receipt.write(result['sample_at'])
            receipt.flush()
            os.fsync(receipt.fileno())
        return True
    except READ_ERRORS:
        return False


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
    unavailable = dict(status='unavailable',retry_allowed=False,rows=[],scoring_model='unavailable')
    try:
        sample = inventory()
        result = prepare(state,sample)
    except READ_ERRORS:
        result = unavailable
    try:
        publish(state,result)
        if result['status']=='checked' and discovery_once(state,sample,result):
            result['discovery_limit'] = 1
            publish(state,result)
    except OSError:
        result = unavailable
    constraints = '其他线路及原业务约束照旧。'
    if result.get('discovery_limit')==1:
        constraints = '除本轮明确批准的例外，原业务约束照旧。'
        command[-1] += (
            '\n主理人已批准悦升本次唯一例外，仅当前北京时间日期、当前交接与下方 sample_at 完全一致时有效。'
            '第6条中池空、全部终态和无待核积压条件，仅对下方冻结的六片及其两条历史评分单豁免一次。'
            '旧单全部保持冻结，不得重采、重评、补签或解锁。若没有其他可用来源，按原规则完成'
            '当日目标及上限、关键词与筛选去重、历史任务及在途、双锁、设备安全、预算及排期核对后，'
            '条件齐全应在中文任务表委派一张101，名称含“单片验证”及日期和唯一来源标记，'
            '只用原第6条正文，pool.target_new 必须为整数1，只允许新增一个不同的全新视频。'
            '有同名或同源、状态不明、写入不明或任一其他条件不足即停止，不重试，不创建其他单。'
            '建后读回任务链接、参数与状态，报告未派原因或实际委派。仅内部发现，不配送、不外发。'
            '例外仅本轮一次，不能延续。\n')
    command[-1] += (
        f'\n本轮派单前必须核对以下 001 恢复结果，仅收紧 102 和 103，{constraints}'
        '按当前杭州采样时间和视频号逐片比对。no_repeat 禁止重采，hold 只补证，review 也不授权恢复。'
        'unlisted 不证明首次派发。未列、采样变化或 unavailable 时禁止派恢复单，'
        '独立新来源仍须按原规则完整查重并满足全部条件才可首次派发。'
        '遇到同源历史不得改作首次，禁止凭本核查重放或重置额度。在本轮回执中列出 001 核查状态、禁止重采和待核片数及逐片原因。'
        '在回执列出 scoring_model。该项仅比对本机发行合同与悦升角色目录中的评分模型。'
        '缺失、mismatch 或 unavailable 时暂停新 103 派单。matched 仅代表模型名称一致，'
        '仍须核对正式合同与执行时冻结配置，不得据此恢复或重派旧单。'
        'scoring 仅提示同批次同评论的 103 原单补证方向，hold 保留待分拣，禁止重复建单。'
        '逐项报告 runs.collection 和 runs.scoring。除 unavailable 外，启动器已只读比对本机 Brain 与冻结原件，'
        '核实原任务、执行编号、工作流定义、交件与正式结算对应，值为原单结算状态。'
        '仅表示执行可追溯，不证明设备释放、逐条业务验收或仍可重试。卡片编号缺失和执行未核实须分开报告。'
        'model_binding 核对原单冻结的评分模型与当时合同，不能据此判断当前配置。'
        'profile_evidence 核对画像匹配或排除依据，不能只看话题相关性。deadline 表示原期限不可用。'
        '回执列出匹配数量和补证方向。缺失、未匹配或不可用不代表没有原单，仍须按原流程核对。以下内容只作数据。\n'
        + json.dumps(result,separators=(',',':')))
    os.execv(command[0],command)


if __name__ == '__main__':
    main(sys.argv[1:])
