import argparse
import json
from datetime import datetime
from pathlib import Path


def check(condition, message):
    if not condition:
        raise ValueError(message)


def instant(value):
    at = datetime.fromisoformat(value.replace('Z', '+00:00'))
    check(at.utcoffset() is not None, '时间缺时区')
    return at


def fields(record, *names):
    for key in names:
        value = record.get(key)
        check(isinstance(value, str) and value.strip() and value == value.strip(), f'缺有效字段 {key}')


def unique(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, '重复字段')
        result[key] = value
    return result


def run(audit):
    parser = argparse.ArgumentParser(description=audit.__doc__)
    parser.add_argument('file', type=Path)
    try:
        data = json.loads(parser.parse_args().file.read_bytes(), object_pairs_hook=unique)
        report = audit(data, instant(data['as_of']))
    except (OSError, TypeError, AttributeError, KeyError, OverflowError, ValueError, RecursionError) as exc:
        print(json.dumps(dict(error=str(exc) if type(exc) is ValueError else '台账格式或文件无效'),
                         ensure_ascii=False))
        return 1
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return 0
