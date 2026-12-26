"""预览或同步一条已登记 Activity 方法的正文修订。"""
import argparse
import difflib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from skills_source import digest, relative_path, within

ROOT = Path(__file__).resolve().parents[1]
CATALOG = "distribution/catalog.json"


def git(*args, data=None):
    return subprocess.check_output(["git", *args], input=data, cwd=ROOT)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def file(source):
    path = within(ROOT, source)
    if not source.isprintable() or path.resolve() != path or not path.is_file():
        raise ValueError(f"非法文件路径 {source}")
    return path


def bump(raw):
    header, body = raw.decode().split("\n---\n", 1)
    match, = re.finditer(r"(?m)^(?:  )?version: ((\d+\.\d+\.)(\d+))$", header)
    version = match[2] + str(int(match[3]) + 1)
    updated = header[:match.start(1)] + version + header[match.end(1):]
    return (updated + "\n---\n" + body).encode(), [match[1], version]


def plan(source):
    head = git("rev-parse", "HEAD").decode().strip()
    base, after, versions = {}, {}, {}

    def original(path):
        if path not in base:
            file(path)
            base[path] = git("show", f"{head}:{path}")
        return base[path]

    catalog = json.loads(original(CATALOG))
    profiles = list(catalog["profiles"].values())
    if catalog["version"] != 1 or not any(e["source"] == source for p in profiles for e in p["files"]):
        raise ValueError("请选择发行目录中的方法源路径")
    header, body = original(source).split(b"\n---\n", 1)
    current, edited = file(source).read_bytes().split(b"\n---\n", 1)
    before = header + b"\n---\n" + edited
    after[source], versions[source] = bump(before)
    old, new = versions[source]
    if current not in (header, after[source].split(b"\n---\n", 1)[0]) or not edited.strip():
        raise ValueError("仅允许修改方法正文，合同变更请交下游处理")
    contract = re.compile(r"业务合同版本\s*`[^`]+`|<!-- shared-capabilities -->.*?\n```\n|"
                          r"<!-- agent-recovery-policy -->.*", re.S)
    if contract.findall(body.decode()) != contract.findall(edited.decode()):
        raise ValueError("合同或机器策略变更请交下游处理")
    name, = re.findall(r"(?m)^name: (\S+)$", header.decode())
    ref, = re.findall(r"(?m)^  activity_ref: (\S+)$", header.decode())
    contract_version, = re.findall(r"(?m)^  activity_version: (\S+)$", header.decode())
    consumers = []
    for profile, entries in catalog["profiles"].items():
        paths = {e["path"]: e["source"] for e in entries["files"]}
        if source not in paths.values():
            continue
        if len(paths) != len(entries["files"]):
            raise ValueError("发行路径重复")
        for target, index in paths.items():
            if not target.endswith("/references/activity-methods.json"):
                continue
            manifest = json.loads(original(index))
            rows = []
            for row in manifest["activities"]:
                method = paths[row["skill_path"]]
                original(method)
                if method == source or row["skill_name"] == name or row["activity_ref"] == ref:
                    rows.append(row)
            if not rows:
                continue
            row, = rows
            if paths[row["skill_path"]] != source:
                raise ValueError(f"活动路径冲突 {index}")
            if (row["skill_name"], row["activity_ref"], row["skill_version"]) != (name, ref, old):
                raise ValueError(f"索引与方法身份或版本不符 {index}")
            row["skill_version"] = new
            after[index] = encode(manifest)
            parent = relative_path(target).parents[1]
            workflow = paths[str(parent / "SKILL.md")]
            updated, versions[workflow] = bump(original(workflow))
            text = updated.decode()
            link = f"[{name}](../{name}/SKILL.md)"
            pin = f"| `{ref.split('.')[-1]}` | {link} | `{old}` |"
            if "](../" in text and text.count(pin) != 1:
                raise ValueError(f"方法表与索引不符 {workflow}")
            after[workflow] = text.replace(pin, pin.replace(old, new)).replace(
                f"{name}@{old}", f"{name}@{new}").encode()
            key = manifest["workflow_key"]
            wrapper = paths.get(str(parent.parents[1] / "commander/skills" / f"wf-{key}/SKILL.md"))
            if wrapper:
                after[wrapper], versions[wrapper] = bump(original(wrapper))
            consumers.append(dict(profile=profile, workflow=workflow, workflow_key=key, commander=wrapper))
    if not consumers:
        raise ValueError("未发现方法消费者")
    for profile in profiles:
        for entry in profile["files"]:
            path = entry["source"]
            if path in base and entry["sha256"] != digest(base[path]):
                raise ValueError(f"基线摘要失配 {path}")
            if path in after:
                entry["sha256"] = digest(after[path])
    after[CATALOG] = encode(catalog)
    if git("diff", "--cached", "--name-only", head, "--", *base):
        raise ValueError("请先处理相关文件的暂存改动")
    snapshot = {p: file(p).read_bytes() for p in base}
    expected = {**base, source: before}
    done = snapshot == {**base, **after}
    if snapshot != expected and not done:
        raise ValueError("相关文件有其他修改或计划已经过期")
    if body == edited:
        if done:
            raise ValueError("方法正文未变")
        after.clear()
        versions.clear()
    report = dict(head=head, source=source, activity_version=contract_version,
                  consumers=consumers, versions=versions,
                  files={p: [digest(expected[p]), digest(data)] for p, data in after.items()})
    report["digest"] = digest(encode(report))
    report["changes"] = [] if done else list(after)
    return report, snapshot, after


def apply(report, snapshot, after):
    patch = []
    for path in report["changes"]:
        a, b = snapshot[path].splitlines(True), after[path].splitlines(True)
        for line in difflib.diff_bytes(difflib.unified_diff, a, b, f"a/{path}".encode(),
                                      f"b/{path}".encode(), n=max(len(a), len(b))):
            patch.append(line if line.endswith(b"\n") else line + b"\n\\ No newline at end of file\n")
    if patch:
        if git("rev-parse", "HEAD").decode().strip() != report["head"]:
            raise ValueError("基线已变化，请重新预览")
        if any(file(path).read_bytes() != raw for path, raw in snapshot.items()):
            raise ValueError("方法或关联文件已变化，请重新预览")
        git("apply", "--whitespace=nowarn", data=b"".join(patch))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("source", help="catalog.json 中的 source")
    parser.add_argument("--apply", metavar="DIGEST", help="确认预览摘要并写入")
    parser.add_argument("--method-only", action="store_true", help="声明仅改方法正文，合同语义不变")
    parser.add_argument("--contract-change", action="store_true", help="合同变更交下游处理")
    args = parser.parse_args()
    if args.contract_change:
        parser.error("合同变更请交下游处理")
    if args.apply is not None and not args.method_only:
        parser.error("写入须用 --method-only 声明仅改方法正文，合同语义不变")
    try:
        report, snapshot, after = plan(args.source)
        if args.apply is not None:
            if args.apply != report["digest"]:
                parser.error("计划已过期，请重新预览并核对全部消费者")
            apply(report, snapshot, after)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, IndexError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
