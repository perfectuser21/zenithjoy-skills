"""One Brain job. Targets and operations are fixed, never constructed by the model."""
import argparse
import concurrent.futures
import datetime
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import shlex
import socket
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import brain
HOME = Path.home()
STUDIO = 'US-Mac Studio'
NAS = 'XA-Nas'
MACS = ('XA-M1', 'XA-M4', STUDIO)
TARGETS = {'XA-M1': 'xian-m1', 'XA-M4': 'xian-m4', NAS: 'nas', STUDIO: None,
           'US-Brain': 'us-vps', 'US-Speed': 'root@100.121.207.50',
           'HK-VPS': 'hk-vps', 'HZ-VPS': 'aliyun-cn-public'}
HOSTS = dict(zip(TARGETS, ('mac-mini-m1-us', 'mac-mini-m4-xian', 'ZenithJoy_NAS',
                           'r10-7.macminivault.com', 'ubuntu-s-1vcpu-1gb-sfo3-01',
                           'QQGS7Pz16Sp6qFk', 'VM-0-8-ubuntu', 'iZbp1184ro2fph4klknrvdZ')))
HEALTH = {'HK-VPS': ['staging-autopilot.zenjoymedia.media/api/health',
                     'aivideo-staging.zenjoymedia.media/api/delivery/identity',
                     'autopilot.zenjoymedia.media/api/health'],
          'HZ-VPS': ['zenithjoy.tech/api/health', 'aivideo.zenithjoy.tech/api/delivery/identity']}
RELEASE = HOME / '.local/share/cecelia-janitor/1f1c2081ebf7bbe3dd1cb16beb2ae21a9707739b'
CLEANER = HOME / '.agents/skills/zenithjoy-hk-disk-cleanup/scripts/disk-cleanup.sh'


def checked(path, expected):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError('版本不符')
    return content


def run(argv, data=b'', timeout=60, **kw):
    return subprocess.run(argv, input=data, capture_output=True, check=True,
                          timeout=timeout, **kw).stdout.decode(errors='replace')


def remote(name, command, data=b'', timeout=60):
    guard = 'test "$(hostname)" = ' + shlex.quote(HOSTS[name]) + ' || exit 41; '
    if name == STUDIO:
        return run(['/bin/sh', '-c', guard + command], data, timeout)
    ssh = ['/usr/bin/ssh', '-T', '-oBatchMode=yes', '-oStrictHostKeyChecking=yes',
           '-oConnectTimeout=9', '-oClearAllForwardings=yes', '-oForwardAgent=no',
           '-oServerAliveInterval=10', '-oServerAliveCountMax=2']
    if name == 'US-Speed':
        ssh += ['-oIdentitiesOnly=yes', '-i', str(HOME / '.ssh/id_ed25519')]
    return run(ssh + [TARGETS[name], guard + command], data, timeout)


def sample(name):
    volume = '/System/Volumes/Data' if name in MACS else '/volume1' if name == NAS else '/'
    mem = ('sysctl -n kern.memorystatus_vm_pressure_level; sysctl -n vm.swapusage' if name in MACS
           else 'grep -E "^(MemTotal|MemAvailable|SwapFree|SwapTotal):" /proc/meminfo; '
                'if test -r /proc/pressure/memory; then head -2 /proc/pressure/memory; fi')
    lines = remote(name, 'set -e; df -Pk ' + volume + '; ' + mem).splitlines()
    fields = lines[1].split()
    if fields[-1] != volume or len(lines) < 4:
        raise ValueError('挂载或指标异常')
    result = dict(free_KiB=int(fields[3]), used_pct=int(fields[4].rstrip('%')),
                  memory=' '.join(lines[2:])[:330])
    if name == 'US-Brain':
        result['data_disk'] = brain.parse(remote(name, brain.PROBE))
    return result


def healthy(name):
    for url in HEALTH[name]:
        code = run(['/usr/bin/curl', '-sS', '--max-time', '15', '-o', '/dev/null',
                    '-w', '%{http_code}', 'https://' + url], timeout=20)
        if code != '200':
            raise ValueError('health')


def janitor(execute):
    checked(RELEASE / 'SHA256SUMS', 'dd16e934bfb82ed807aae10b4864ed60d61b3871d910efcec93c1b3606dfc85f')
    run(['/usr/bin/shasum', '-a', '256', '-c', 'SHA256SUMS'], cwd=RELEASE)
    if not execute:
        return '已核验发行文件，未执行'
    # A retry must not repeat the original daily sweep (local time as in cron).
    today = time.strftime('%Y%m%d')
    log = Path('/tmp') / ('janitor-' + today + '.log')
    if log.is_symlink():
        raise ValueError('日志链接异常')
    if log.exists():
        entries = [line for line in log.read_text(errors='replace').splitlines()
                   if '[DRY-RUN]' not in line]
        starts = [i for i, line in enumerate(entries) if '开始清扫' in line]
        if starts:
            if any('=== 清扫完成 ===' in line for line in entries[starts[-1]:]):
                return '今日已完成，未重复调用'
            raise ValueError('已有未确认运行')
    cron = run(['/usr/bin/crontab', '-l'])
    if any('janitor.sh' in line and 'daily' in line for line in cron.splitlines()
           if not line.lstrip().startswith('#')):
        raise ValueError('重复日程')
    roots = (RELEASE / 'roots').read_text().strip()
    if not roots:
        raise ValueError('引用根缺失')
    extra = HOME / 'openclaw-root/workspaces-root'
    allow = False
    if extra.is_dir() and not extra.is_symlink():
        try:
            allow = not run(['/usr/bin/sudo', '-n', '/usr/bin/find', str(extra),
                             '-type', 'l', '-print', '-quit'], timeout=120).strip()
        except subprocess.SubprocessError:
            pass
    env = dict(HOME=str(HOME), USER=HOME.name, LOGNAME=HOME.name, SHELL='/bin/sh',
               PATH='/usr/bin:/bin:/usr/sbin:/sbin', JANITOR_ISOLATED_RELEASE='1',
               CECELIA_REFERENCE_ROOTS=roots, CECELIA_WORKTREE_APPLY=str(int(allow)))
    output = run(['/usr/bin/nice', '-n', '18', '/bin/bash', str(RELEASE / 'scripts/ops/janitor.sh'),
                  '--mode', 'daily'], timeout=1500, cwd=HOME, env=env)
    if '=== 清扫完成 ===' not in output:
        raise ValueError('未读到完成标记')
    return '完成，工作树执行开关=' + str(int(allow))


def mac_receipt(data, apply):
    fields = ('eligible', 'removed', 'busy', 'errors')
    if not isinstance(data, dict) or set(data) != set(fields) or any(
            type(data[k]) is not int or data[k] < 0 for k in fields):
        raise ValueError('Mac 回执缺失')
    if data['errors'] or (data['removed'] + data['busy'] != (data['eligible'] if apply else 0)):
        raise ValueError('Mac 回执不完整')


def vps_receipt(text):
    matches = re.findall(r'^System disk available bytes before=(\d+) after=(\d+) difference=(-?\d+)$',
                         text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError('缺少空间回执')
    before, after, delta = map(int, matches[0])
    if after - before != delta:
        raise ValueError('差值不符')
    return delta


def inspect(name, mode):
    apply = mode != 'audit'
    row = dict(name=name, status='未完成', started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    phase = '检查前'
    try:
        before = row['before'] = sample(name)
        phase = '策略'
        if name == NAS:
            row['action'] = '仅查看 /volume1'
        elif name in MACS:
            if name == STUDIO:
                phase = 'Janitor'
                row['janitor'] = janitor(mode == 'daily')
            phase = 'Mac 缓存'
            args = ('apply' if apply else 'audit') + (' studio' if name == STUDIO else ' mini')
            row['action'] = json.loads(remote(name, '/opt/homebrew/bin/python3 -I -B - ' + args,
                                              (HERE / 'mac.py').read_bytes(), timeout=600))
            mac_receipt(row['action'], apply)
        elif name in HEALTH:
            phase = '专项脚本及服务预检'
            body = checked(CLEANER, '8f62b904d4d93d4a6830c3f302f5b7b66f4969aa0acedc714ce64998c5fca8a8')
            healthy(name)
            phase = '专项清理' if apply else '专项盘点'
            try:
                flag = '--apply-safe' if apply else '--audit'
                output = remote(name, 'sudo -n bash -s -- ' + flag, body, timeout=300)
                if apply:
                    row['script_delta_bytes'] = vps_receipt(output)
                elif 'System directories by allocated size' not in output:
                    raise ValueError('回执缺失')
                row['action'] = flag
                if not apply:
                    row['allocated_bytes'] = [line for line in output.splitlines()
                                              if line.split()[-1:] in (['/var/lib/containerd'],
                                              ['/var/lib/aivideoCustomerVolumeBackups'],
                                              ['/var/lib/aivideoReleaseProduction700'])
                                              and line.split()[0].isdigit()]
            finally:
                if apply:
                    healthy(name)
                    row['health_after'] = 'OK'
        elif apply:
            phase = 'APT'
            row['action'] = 'APT 执行未确认'
            remote(name, 'sudo -n /usr/bin/apt-get -o DPkg::Lock::Timeout=0 autoclean -qq', timeout=120)
            row['action'] = 'APT autoclean'
        else:
            row['action'] = '只读'
        row['status'] = '只读' if name == NAS or not apply else '成功'
    except Exception as exc:
        row['error'] = phase + '/' + type(exc).__name__ + '/' + str(getattr(exc, 'returncode', ''))
    if 'before' in row:
        try:
            row['after'] = sample(name)
            row['delta_KiB'] = row['after']['free_KiB'] - before['free_KiB']
            if name == 'US-Brain':
                data = row['after']['data_disk']
                row['data_delta_KiB'] = data['free_KiB'] - before['data_disk']['free_KiB']
                row['warnings'] = brain.warnings(data)
                if apply and row.get('action') == 'APT autoclean':
                    row['apt_net_bytes'] = before['data_disk']['root_apt_bytes'] - data['root_apt_bytes']
                    row['action'] = '系统盘 APT autoclean，数据盘仅盘点'
        except Exception:
            row.update(status='未完成', verification='复测失败')
    row['ended_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return row


def main():
    parser = argparse.ArgumentParser(description='团队磁盘维护')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--apply', action='store_const', const='apply', dest='mode')
    group.add_argument('--daily', action='store_const', const='daily', dest='mode')
    parser.set_defaults(mode='audit')
    parser.add_argument('--host', choices=TARGETS)
    parser.add_argument('--report', action='store_true')
    options = parser.parse_args()
    if options.mode != 'audit' and re.search(r'-a(?!1\.sh$)\d+\.sh$', os.getenv('TASK_SCRIPT', '')):
        parser.error('Brain 重试只核对原回执，未重复清理')
    if socket.gethostname() != HOSTS[STUDIO]:
        parser.error('仅在 US-Mac Studio 执行')
    if options.mode == 'daily' and options.host:
        parser.error('每日任务覆盖全部设备')
    with open(__file__, 'rb') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error('已有维护在执行，未启动第二轮')
        targets = [options.host] if options.host else list(TARGETS)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(lambda n: inspect(n, options.mode), targets))
    raw = json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          mode=options.mode, devices=rows), ensure_ascii=False)
    print(raw, flush=True)
    if options.report:
        prompt = ('你是运维值班 Agent。禁止调用工具。US-Brain 分行列出系统盘与数据盘，列出备份份数与占用、最近三份最大值、预留5GiB后的可写份数（不计清退）、IO和内存压力。原样列出 warnings。oom_kill_since_boot 是累计值。apt_net_bytes 为零时明确未回收安装包，不得把执行成功写成已缓解。只据下面的 JSON 输出简体中文表格，保留原名，'
                  '逐机列可用 GiB、使用率、内存压力、实际操作、异常及可用空间净变化。'
                  '净变化不是删除量。NAS 只读，audit 全程无删除。Mac 压力 1 正常。'
                  '注明未完成步骤，磁盘使用≥85%、余量不足5GiB或内存受压时给出建议。')
        try:
            print(run(['/opt/homebrew/bin/codex', 'exec', '--ephemeral', '--skip-git-repo-check',
                       '--sandbox', 'read-only', '-c', 'approval_policy="never"',
                       '--disable', 'multi_agent', '-'], (prompt + '\n' + raw).encode(), timeout=300))
        except (OSError, subprocess.SubprocessError):
            print('Agent 汇总失败，保留上方原始回执，勿重放清理。')
            return 2
    return int(any(row['status'] == '未完成' for row in rows))


if __name__ == '__main__':
    sys.exit(main())
