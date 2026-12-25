"""200 只读比对登记表，不访问浏览器。"""
import argparse
import csv
import fcntl
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def load_files(root):
    result = {}
    for prefix in ('01', '02', '04'):
        path, = root.glob(prefix + ' *.csv')
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 4000000:
            raise ValueError(prefix)
        result[prefix] = path.read_text(encoding='utf-8-sig')
    return result


def fetch(args):
    if args.source:
        return load_files(args.source)
    import inspect
    reader = ('import json\nfrom pathlib import Path\n' + inspect.getsource(load_files)
              + '\nprint(json.dumps(load_files(Path.home()/"Desktop"/"千川账号管理")))\n')
    run = subprocess.run(['/usr/bin/ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
                          'xian-m4', '/usr/bin/python3 -I -B -'], input=reader,
                         capture_output=True, text=True, timeout=45, check=True)
    return json.loads(run.stdout)


def rows(files, key, fields):
    table = csv.DictReader(io.StringIO(files[key]), strict=True)
    if not table.fieldnames or len(set(table.fieldnames)) != len(table.fieldnames) or not set(fields.split()) <= set(table.fieldnames):
        raise ValueError(key)
    data = list(table)
    if any(None in row or None in row.values() for row in data):
        raise ValueError(key)
    return data


def identifier(value):
    return bool(re.fullmatch('[0-9]+', value))


def unique(records, column):
    return Counter(row[column] for row in records)


def reconcile(files):
    accounts = rows(files, '01', '内部编号 M4入口 千川账户ID 状态')
    plans = rows(files, '02', '内部编号 账户ID 计划ID 商品链接ID')
    experiments = rows(files, '04', '实验编号 目标账户 商品链接 计划ID')
    if not accounts:
        raise ValueError('01')
    bindings, current, errors = {}, {}, []
    for row in accounts:
        row['千川账户ID'] = row['千川账户ID'].removeprefix('ID')
    counts = {k: unique(accounts, k) for k in ('内部编号', 'M4入口', '千川账户ID')}
    for i, row in enumerate(accounts, 2):
        key = row['内部编号']
        account = row['千川账户ID']
        if not identifier(account) or any(not row[k].strip() or c[row[k]] != 1 for k, c in counts.items()):
            errors.append(f'01/{i}')
            continue
        bindings[key] = account
        current['account:' + account] = dict(key=key, slot=row['M4入口'],
            status_hash=hashlib.sha256(row['状态'].encode()).hexdigest())

    def scope(row):
        return (row['账户ID'].removeprefix('ID'), row['计划ID'].removeprefix('ID'))

    duplicates = Counter(map(scope, plans))
    for i, row in enumerate(plans, 2):
        account, plan = scope(row)
        product = row['商品链接ID'].removeprefix('ID')
        if (bindings.get(row['内部编号']) != account or duplicates[account, plan] != 1
                or not identifier(plan) or not identifier(product)):
            errors.append(f'02/{i}')
            continue
        current[f'plan:{account}:{plan}'] = dict(product=product)
        current[f'link:{account}:{product}'] = dict(account=account)
    ids = unique(experiments, '实验编号')
    for i, row in enumerate(experiments, 2):
        key = row['实验编号']
        account = bindings.get(row['目标账户'])
        plan = row['计划ID'].removeprefix('ID')
        product = row['商品链接'].removeprefix('ID')
        if not key.strip() or ids[key] != 1:
            errors.append(f'04/{i}')
            continue
        if any([row['目标账户'], product, plan]) and (
                not account or current.get(f'plan:{account}:{plan}') != dict(product=product)):
            errors.append(f'04/{i}')
            continue
        current['experiment:' + key] = dict(account=account, plan=plan, product=product)
    return current, errors


def store(path, data):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as out:
        json.dump(data, out, ensure_ascii=False, sort_keys=True)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, path)


def discover(args):
    args.state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (args.state / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = args.state / 'latest.json'
        previous = json.loads(path.read_text()) if path.exists() else None
        old = previous['known'] if previous else {}
        records, errors = reconcile(fetch(args))
        last = previous['records'] if previous else {}
        changed = sorted(k for k, v in records.items() if last.get(k) != v)
        missing = sorted(old.keys() - records.keys())
        pending = sorted(set(previous['pending'] if previous else []) | set(changed + missing))
        at = datetime.now(timezone.utc).isoformat()
        result = dict(ok=not errors, at=at, coverage='registration_only', errors=errors,
                      accounts=sum(k.startswith('account:') for k in records),
                      plans=sum(k.startswith('plan:') for k in records),
                      changed=changed, missing=missing, pending=pending)
        detail = dict(result, records=records, known=old | records)
        if errors:
            store(args.state / 'partial.json', detail)
        else:
            if changed or not previous or missing != previous['missing']:
                store(args.state / (at.replace(':', '-') + '.json'), detail)
            store(path, detail)
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--m4', action='store_true')
    source.add_argument('--source', type=Path)
    parser.add_argument('--state', type=Path, required=True)
    try:
        result = discover(parser.parse_args())
    except (OSError, ValueError, KeyError, TypeError, csv.Error, subprocess.SubprocessError) as exc:
        result = dict(ok=False, error=type(exc).__name__, coverage='unknown')
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result['ok'] else 1)
