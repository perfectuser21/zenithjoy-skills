"""按已授权的稳定记录键判重，保留首见顺序和原始索引。"""
import json
import sys


def classify(data):
    if not isinstance(data, dict) or set(data) != {"known", "keys"}:
        raise ValueError
    for batch in data.values():
        if not isinstance(batch, list) or any(
            not isinstance(key, str) or not key.strip() for key in batch
        ):
            raise ValueError
    seen = set(data["known"])
    result = {"fresh": [], "duplicates": []}
    for index, key in enumerate(data["keys"]):
        result["duplicates" if key in seen else "fresh"].append(index)
        seen.add(key)
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(classify(json.load(sys.stdin))))
    except (ValueError, RecursionError):
        sys.exit("INVALID_INPUT")
