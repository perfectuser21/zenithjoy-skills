"""定时任务的封闭入口。只回传业务状态，不转发子进程日志。"""
from collections import Counter
import contextlib
from hashlib import sha256
from datetime import datetime
import hmac
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from uuid import UUID

HERE = Path(__file__).resolve().parent
OPS = Path.home() / '运营监察/部门经营'
ASSETS = Path.home() / '.local/share/zenithjoy/ecommerce-assets'
REPORTS = OPS / '电商只读核验'
SCOPED = {'review', 'market', 'check', 'live'}
sys.path.insert(0, str(HERE))
import window_proof as window

PENDING = window.PENDING
REASONS = {
    PENDING, '采集跨天', '等待计划页加载', '账户、日期或页面不符', '等待页面加载',
    '计划页已有抽屉', '计划标识不唯一', '计划清单不全、重复或缺指定计划', '缺素材入口',
    '缺视频抽屉', '多个视频抽屉', '投放状态缺失或非投放中', '抽屉信息缺失',
    '计划、投放状态或日期不符', '分页信息不全', '总数或页码待核', '视频列数不符',
    '视频字段待核', '视频页行数不符', '下一页缺失或重复', '视频总数变化', '页内素材重复',
    '商品不符', '统计超限', '本地浏览器入口无效', '临时页创建失败', '临时页连接失败',
    '导航失败', '临时页关闭待核', '跨页素材重复', '页面未稳定', '本地浏览器读取或关闭失败',
}


def require(ok):
    if not ok:
        raise ValueError()


def manager(task):
    cfg = OPS / '电商内部接力/configs' / (task + '.json')
    require(cfg.resolve() == cfg and cfg.is_file() and cfg.stat().st_uid == os.getuid()
            and not cfg.stat().st_mode & 0o077)
    config = json.loads(cfg.read_bytes())
    require(config['parent_task_id'] == task and isinstance(config['scope'], list)
            and 'scan' in config['scope'])
    brief = sys.stdin.buffer.read()
    require(brief.decode().strip())
    return ['relay.py', 'start', '--config', str(cfg), '--batch', 'scan-' + task], brief


def check_materials(row):
    materials = row['materials']
    require(isinstance(materials, list) and 0 < len(materials) <= 500
            and len(materials) == row['unique'] == row['total']
            and row['pages'] == (len(materials) + 9) // 10)
    seen = set()
    audits = Counter()
    for item in materials:
        require(item.keys() == {'tag', 'audit', 'product'}
                and re.fullmatch('[a-f0-9]{64}', item['tag']) and item['tag'] not in seen
                and item['audit'] in window.AUDITS | {None} and type(item['product']) is bool)
        seen.add(item['tag'])
        if item['product'] and item['audit']:
            audits[item['audit']] += 1
    encoded = json.dumps([row['id_hash'], materials], ensure_ascii=False, separators=(',', ':')).encode()
    require(sha256(encoded).hexdigest() == row['material_hash']
            and dict(audits) == row['audits'] and sum(audits.values()) + row['pending'] == len(seen))


def receipt_mac(folder, row):
    body = {k: v for k, v in row.items() if k != 'receipt_mac'}
    return scope_tag(folder, 'receipt-v1:' + json.dumps(body, sort_keys=True))


def inventory(raw, rc, scope, start, finish):
    try:
        data = json.loads(raw)
        require(type(data['usable']) is bool)
        plans = data.get('plans') or []
        require(isinstance(plans, list) and all(re.fullmatch('[0-9]{10,}', p) for p in plans))
        row = dict(usable=data['usable'], plans=[p[-4:] for p in plans],
                   reason=data.get('reason'), day=data.get('day'))
        require(row['reason'] in REASONS | {None} and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', row['day']))
        for key in ('pages', 'unique', 'pending', 'total'):
            row[key] = data.get(key)
            require(row[key] is None or window.count(row[key]))
        for key, allowed in [('audits', window.AUDITS), ('totals', window.TOTALS)]:
            values = data.get(key)
            require(values is None or (isinstance(values, dict) and values.keys() <= allowed
                                       and all(map(window.count, values.values()))))
            row[key] = values
        if row['reason'] == PENDING:
            _, plan, product = scope.split('/')
            require(plan in plans and data['plan'] == plan and data['product'] == product)
        if row['usable']:
            row.update(window.received(data, rc, scope, start, finish))
        if 'materials' in data or 'material_hash' in data:
            check_materials(data)
            if not row['usable']:
                require(rc == 1 and data['status'] == '待核' and row['reason'] == PENDING
                        and row['pending'] > 0 and len(set(plans)) == len(plans)
                        and data['scope_hash'] == sha256(scope.encode()).hexdigest()
                        and re.fullmatch('[a-f0-9]{64}', data['id_hash'])
                        and row['totals'].keys() == window.TOTALS)
                at = datetime.fromisoformat(data['at'].replace('Z', '+00:00'))
                require(start <= at <= finish and start.date() == finish.date()
                        and row['day'] == start.date().isoformat())
                row.update(at=at.isoformat(), scope_hash=data['scope_hash'], id_hash=data['id_hash'])
            row.update(materials=data['materials'], material_hash=data['material_hash'])
        return row, int(not row['usable'])
    except window.Invalid as error:
        return dict(reason=str(error), usable=False), 1
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return dict(reason='无有效回执', usable=False), 1


def scope_tag(folder, scope, create=False):
    key = folder / '.scope-key'
    if create and not key.exists():
        try:
            with key.open('x') as out:
                out.write(os.urandom(32).hex())
        except FileExistsError:
            pass
    require(key.resolve() == key and key.is_file() and key.stat().st_uid == os.getuid()
            and not key.stat().st_mode & 0o077)
    secret = bytes.fromhex(key.read_text())
    require(len(secret) == 32)
    return hmac.digest(secret, scope.encode(), 'sha256').hex()


def live(scope, task):
    folder = REPORTS / 'live'
    require(folder.is_dir() and window.private(folder))
    tag = scope_tag(folder, scope, create=True)
    account, plan, product = scope.split('/')
    key = scope_tag(folder, 'material-v1:' + scope)
    source = f'const materialKey = "{key}"\n'.encode() + (HERE/'live.mjs').read_bytes()
    remote = ('cd "$HOME/Library/Application Support/ZenithJoy/Qianchuan" && '
              f'/opt/homebrew/bin/node --input-type=module - {account} {plan} {product} --window')
    start = datetime.now(window.TZ)
    try:
        result = subprocess.run(['/usr/bin/ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15',
                                 'xian-m4', remote], cwd=folder, input=source,
                                capture_output=True, timeout=570)
        raw, rc = result.stdout, result.returncode
    except (OSError, subprocess.TimeoutExpired):
        raw, rc = b'', 1
    finish = datetime.now(window.TZ)
    row, code = inventory(raw, rc, scope, start, finish)
    status = '已核' if row['usable'] and rc == 0 else '待核'
    row.update(slot='A', task_id=task, scope_tag=tag, plan_tail=plan[-4:], started=start.isoformat(), finished=finish.isoformat(), exit=rc,
               scope='仅当日只读核对，禁止推断余位或自动补片', status=status)
    if 'materials' in row:
        row['receipt_mac'] = receipt_mac(folder, row)
    with tempfile.NamedTemporaryFile(dir=folder, prefix='.A.', mode='w', delete=False) as tmp:
        json.dump(row, tmp, ensure_ascii=False)
    path = Path(tmp.name)
    path.replace(folder / f'A-{start.strftime("%FT%T%z")}-{start.microsecond:06d}-{tag}-{path.name[3:]}.json')
    return status, code


WORKER_STATUS = {
    'config': '自动补片配置已关闭或变化，待核',
    'closed': '自动补片已关闭，保持关闭，角色待核',
    'missing': '缺心跳原件', 'invalid': '心跳原件或时间无效', 'stale': '心跳过期',
    'read_error': '心跳读取失败', 'waiting': '等待新任务', 'running': '推进中',
    'unknown': '角色异常待核',
}
FLOW_CHECKS = {
    'market': '核对采样日期、榜单截止日和商品研究完成记录',
    'production': '核对成片登记与归档回读时间',
    'operations': '核对未决提交、计划快照和巡检心跳',
    'review': '核对复盘回执与独立采集窗口',
}
MARKET_ISSUES = {
    'market_window': '采样日期或榜单窗口待核',
    'market_record': '采样或商品研究记录待核',
}


def check_roles(data, blockers, diagnostics):
    import evidence

    roles = ['market', 'production', 'operations', 'review']
    require([i['role'] for i in data['items']] == roles)
    for item in data['items']:
        reasons = item['diff']
        require(isinstance(reasons, list))
        if reasons:
            blockers[item['role']] = [r if r in CHECK_REASONS else '角色读取失败' for r in reasons]
        else:
            require(item['healthy'] is True and item['state'] == 'ok')
    require(data['healthy'] is (not blockers))

    business, workers = {}, {}
    for item in data['items']:
        role = item['role']
        if role in blockers:
            issue = item.get('issue')
            reasons = [r for r in blockers[role] if r != '角色状态阻断或未知']
            if issue == 'read_error':
                reasons.append('回执读取失败')
            elif issue == 'stale':
                reasons.append('流程证据过期')
            elif role == 'market' and isinstance(issue, str) and issue in MARKET_ISSUES:
                reasons.append(MARKET_ISSUES[issue])
            reason = '、'.join(reasons) or '流程待核'
            business[role] = reason + '，' + FLOW_CHECKS[role]
        states = item.get('workers')
        if role in evidence.WORKERS and isinstance(states, dict):
            group = {}
            for key in evidence.WORKERS[role]:
                state = states.get(key)
                group[key] = WORKER_STATUS.get(state, '证据待核') if isinstance(state, str) else '证据待核'
            workers[role] = group
    diagnostics.update(business=business, workers=workers)
    if all(workers.get(role, {}).get(key) == WORKER_STATUS['closed']
           for role, keys in evidence.WORKERS.items() for key in keys):
        diagnostics['policy'] = '自动补片已关闭，保持关闭，无需重复核查已确认的配置'
    elif any(WORKER_STATUS['config'] in group.values() for group in workers.values()):
        diagnostics['policy'] = '只读核对对应角色的配置版本和变更记录，未确认是否关闭'


CHECK_REASONS = {
    '缺角色回执', '来源格式错误', '缺带时区的来源时间', '来源时间超出最近3小时', '来源时间超出最近24小时',
    '角色状态阻断或未知', '旧库绑定停用或失效', '缺回执摘要', '缺回执明细', '角色仍在等待',
    '范围格式错误', '本机范围不符', '独立窗口已过期', '独立窗口范围不符', '独立窗口待核',
    '独立窗口采集时间不符', '独立窗口文件不可信', '独立窗口目录不可信', '独立窗口证据不全', PENDING,
}


def run(name, task, args, blockers, diagnostics, brain=None):
    cwd = ASSETS if name in SCOPED else OPS
    require(Path.cwd() == cwd)
    brief = b''
    if name in SCOPED:
        require(len(args) == 2 and args[0] == '--scope')
        scope = args[1]
        require(re.fullmatch('[0-9]{10,}(/[0-9]{10,}){2}', scope))
        import evidence
        try:
            authorized = evidence.load_health().SCOPE
        except Exception as exc:
            if brain or (name != 'review' and (name == 'live' or not isinstance(exc, FileNotFoundError))):
                raise
        else:
            require(authorized == scope)
        if name == 'live':
            return live(scope, task)
        cmd = ['evidence.py' if name == 'check' else 'readback.py', name, *args]
        if name != 'check':
            require((REPORTS / name).resolve() == REPORTS / name)
            cmd.extend(['--out', str(REPORTS / name)])
    else:
        require(not args)
        if name == 'manager':
            cmd, brief = manager(task)
        else:
            state = OPS / '千川200登记对账'
            require(state.resolve() == state)
            cmd = ['discover.py', '--m4', '--state', '千川200登记对账']
    result = subprocess.run([sys.executable, '-I', '-B', str(HERE/cmd[0]), *cmd[1:]],
                            cwd=cwd, input=brief, capture_output=True)
    rc = result.returncode
    try:
        data = brain.parse(result, scope, CHECK_REASONS) if brain else json.loads(result.stdout)
        if name == 'check':
            check_roles(data, blockers, diagnostics)
            if blockers:
                return '业务阻断', rc or 1
        if rc:
            return '异常', rc
        if name == 'manager':
            require(str(UUID(data['id'])) == data['id'])
            return '已接力', 0
        if name == 'discover':
            require(data['ok'] is True and isinstance(data['pending'], list))
            return ('待核' if data['pending'] else '已核'), 0
        if name == 'check':
            return '已核', 0
        require(data['status'] in ('已核', '待核'))
        return data['status'], 0
    except (ValueError, KeyError, TypeError, AttributeError):
        return '异常', rc or 1


def main(argv):
    os.umask(0o077)
    os.environ['PGOPTIONS'] = '-c default_transaction_read_only=on'
    blockers, diagnostics = {}, {}
    task = name = None
    details = None
    try:
        action, flag, value, *args = argv
        require(flag == '--task-id' and str(UUID(value)) == value)
        task = value
        require(action in SCOPED | {'manager', 'discover'})
        name = action
        brain = None
        if name == 'check' and args[-1:] == ['--brain']:
            import brain_check as brain
            args.pop()
        with contextlib.redirect_stdout(None), contextlib.redirect_stderr(None):
            status, code = run(name, task, args, blockers, diagnostics, brain)
            if brain and status == '业务阻断':
                details = [blockers, dict(diagnostics)]
                brain.save(dict(task_id=task, activity=name, status=status, exit=code,
                                blockers=blockers, diagnostics=diagnostics))
                diagnostics.clear()
    except (ValueError, KeyError, TypeError):
        status, code = '拒绝', 2
    except Exception:
        status, code = '异常', 1
    receipt = dict(task_id=task, activity=name, status=status, exit=code)
    if blockers:
        receipt['blockers'] = blockers
    if diagnostics:
        receipt['diagnostics'] = diagnostics
    if name and (name != 'check' or brain) and status != '拒绝':
        try:
            folder = REPORTS / 'health'
            if folder.is_dir():
                import health_log
                health_log.record(folder, task, name, status, code, args[1] if name in SCOPED else name,
                                  details, datetime.now(window.TZ))
        except Exception:
            # A reporting fault must not replay a manager handoff or hide a failed check.
            receipt['health_log'] = '汇总待核'
    print(json.dumps(receipt, ensure_ascii=False))
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
