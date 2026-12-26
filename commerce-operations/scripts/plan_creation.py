"""乘方计划素材创建后的候选复查提醒，不参与实验计龄。"""
import json
import os
import re
import stat
from collections import Counter
from datetime import datetime, timedelta

from activity import require
from supervisor import unique


def read(path):
    info = path.lstat()
    limit = 2 * 1024 * 1024
    require(path.resolve() == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and info.st_uid == os.getuid() and info.st_size <= limit)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        require(os.path.samestat(info, os.fstat(stream.fileno())))
        data = stream.read(limit + 1)
        require(len(data) == info.st_size)
    return json.loads(data, object_pairs_hook=unique)


def packet(root, design, batch, at):
    status = root / 'status'
    raw = read(root / 'b_today.json')
    require(type(raw['at']) is int and raw['at'] == at.timestamp()
            and raw['date'] == str(at.date()) and raw['scope'] == design['scope']
            and all(isinstance(v, str) and v.strip() for v in raw['scope']))
    require(raw == read(status / 'B6073.source.json') == read(status / 'B6073.accepted.json'))
    archive = status / 'B6073'
    name = at.strftime('%Y%m%d-%H%M%S.json')
    ok = read(status / 'B6073.ok.json')
    require(ok == read(archive / name) and ok['code'] == 'B6073' and ok['scope'] == raw['scope']
            and ok['at'] == batch['at'] and ok['dates'] == batch['dates']
            and ok['counts']['views'] == batch['views'])
    require(not any(p.name > name for p in archive.glob('????????-??????.json')))
    state = read(status / 'B6073.json')
    require(state['state'] == 'ok' and state['at'] == ok['at'])
    return raw


def observations(db, design, stamp, dates):
    assets = design['assets']
    numbers = set()
    paired = []
    require(isinstance(design['pairs'], list))
    for pair in design['pairs']:
        require(isinstance(pair, list) and all(isinstance(v, str) and v.strip() for v in pair))
        number, _, left, right = pair
        require(number not in numbers)
        numbers.add(number)
        paired.extend((left, right))
    require(len(paired) == len(assets) and set(paired) == assets.keys())
    require(db.execute("SELECT count(*) FROM scope WHERE scope='B6073'").fetchone() == (1,))
    require(db.execute("SELECT count(*) FROM media WHERE scope='B6073'").fetchone() == (len(assets),))
    require(db.execute("SELECT max(observed_bjt) FROM observation WHERE scope='B6073'").fetchone() == (stamp,))
    seen = {}
    for key, name, review, views, source, period, start, end in db.execute("""
        SELECT o.material_id, m.filename, o.review, o.views, o.source, o.period, o.window_start, o.window_end
        FROM observation o LEFT JOIN media m USING(scope,material_id)
        WHERE o.scope='B6073' AND o.observed_bjt=?
    """, (stamp,)):
        require(period == '乘方当日' and [start, end] == dates and source.strip()
                and key not in seen and assets[key]['name'] == name and review.strip())
        seen[key] = (name, review, views)
    require(seen.keys() == assets.keys())
    return seen


def impressions(text):
    require(re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.0+)?', text))
    return int(text.partition('.')[0].replace(',', ''))


def summary(db, root, design, batch):
    at = datetime.fromisoformat(batch['at'])
    require(not batch['gaps'].get('来源缺失或异常') and not batch['gaps'].get('存档超限'))
    require(batch['observed'] == batch['total'] and 'views' in batch and not at.microsecond)
    seen = observations(db, design, at.strftime('%F %T'), batch['dates'])
    raw = packet(root, design, batch, at)
    totals = raw['summary']
    require(isinstance(totals, list) and len(totals) == 14 and all(isinstance(v, str) for v in totals)
            and impressions(totals[1]) == batch['views'] and len(raw['rows']) == len(seen))
    times = Counter()
    names = set()
    for row in raw['rows']:
        require(isinstance(row, list) and len(row) == 19 and all(isinstance(v, str) for v in row))
        name, label, review, day, clock = row[:5]
        match = re.fullmatch(r'素材ID[:：] *([0-9]{16,22})', label)
        require(match and name.strip() and name not in names)
        require(seen.pop(match[1]) == (name, review, impressions(row[6])))
        names.add(name)
        stamp = day + ' ' + clock
        created = datetime.strptime(stamp, '%Y-%m-%d %H:%M:%S').replace(tzinfo=at.tzinfo)
        require(created.strftime('%F %T') == stamp and created <= at)
        times[created] += 1
    windows = [dict(created_at=t.isoformat(), review_at=(t + timedelta(hours=120)).isoformat(),
                    count=times[t]) for t in sorted(times)]
    return dict(count=len(names), missing=0, windows=windows)
