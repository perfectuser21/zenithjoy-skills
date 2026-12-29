"""原主核实授权、CI 和独验后，在已更新 origin/main 的中心仓内切换本机管理入口。"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import uuid

RELEASES = Path.home() / ".local/share/zenithjoy-skills/management-releases"
CURRENT = RELEASES / "current"
SKILLS = Path.home() / ".agents/skills"
CREATOR = SKILLS / "zj-skill-creator/SKILL.md"
LINKS = "activity-authoring workflow-verification workflow-improvement run-verify workflow-authoring".split()


def git(*args):
    return subprocess.check_output(["git", *args])


def check_versions(old, new, candidate):
    remote = git("remote", "get-url", "origin").decode().strip()
    if not re.fullmatch(r"(https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                        r"perfectuser21/zenithjoy-skills(\.git)?", remote):
        raise ValueError("请从中心仓运行")
    for sha in (old, new, candidate):
        if not re.fullmatch("[a-f0-9]{40}", sha) or git("cat-file", "-t", sha) != b"commit\n":
            raise ValueError("需要完整提交 SHA")
    git("merge-base", "--is-ancestor", new, "refs/remotes/origin/main")
    trees = [git("rev-parse", sha + "^{tree}").decode().strip() for sha in (new, candidate)]
    if trees[0] != trees[1]:
        raise ValueError("合并结果与独验候选不一致")
    return trees


def verify_release(root, sha):
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"发行目录异常 {root}")
    for record in git("ls-tree", "-rz", sha).split(b"\0")[:-1]:
        metadata, name = record.split(b"\t", 1)
        mode, _, oid = metadata.split()
        path = root / os.fsdecode(name)
        if path.is_symlink():
            content = os.readlink(os.fsencode(path))
            actual = b"120000"
        else:
            content = path.read_bytes()
            actual = b"100755" if path.stat().st_mode & 0o111 else b"100644"
        digest = hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()
        if actual != mode or digest != oid.decode():
            raise ValueError(f"发行文件与提交不一致 {path}")
    for name in LINKS + ["skill-creator"]:
        if not (root / name / "SKILL.md").is_file():
            raise ValueError(f"缺少入口 {name}")


def prepare(target):
    if target.exists() or target.is_symlink():
        verify_release(target, target.name)
        return
    with tempfile.TemporaryDirectory(dir=RELEASES) as tmp:
        stage = Path(tmp) / "release"
        stage.mkdir()
        subprocess.run(["tar", "-xf", "-", "-C", stage], input=git("archive", target.name), check=True)
        verify_release(stage, target.name)
        stage.rename(target)


def point(link, target):
    with tempfile.TemporaryDirectory(dir=link.parent) as tmp:
        staged = Path(tmp) / "link"
        staged.symlink_to(target)
        staged.replace(link)


def attach(base):
    # 首次迁移只改变寻址方式。中断后，直连与间接入口都必须仍指向同一旧版。
    links = [SKILLS / name for name in LINKS]
    for link in links:
        if link.readlink() not in (base / link.name, CURRENT / link.name) or link.resolve(strict=True) != base / link.name:
            raise ValueError(f"入口版本不一致 {link}")
    if CREATOR.is_symlink() or CREATOR.parent.is_symlink():
        raise ValueError("创建入口异常")
    text = CREATOR.read_text()
    source = base / "skill-creator/SKILL.md"
    alias = CURRENT / "skill-creator/SKILL.md"
    if text.count(str(RELEASES)) != 1 or not (
        f"]({source})" in text or (f"]({alias})" in text and alias.resolve(strict=True) == source)
    ):
        raise ValueError("创建入口版本不一致")
    if not CURRENT.is_symlink():
        point(CURRENT, base)
    for link in links:
        if link.readlink() != CURRENT / link.name:
            point(link, CURRENT / link.name)
    if str(source) in text:
        with tempfile.TemporaryDirectory(dir=CREATOR.parent) as tmp:
            staged = Path(tmp) / "creator"
            staged.write_text(text.replace(str(source), str(alias)))
            staged.replace(CREATOR)


def readback(target):
    if CURRENT.readlink() != target:
        raise ValueError("当前发行目录不符")
    entries = {}
    for name in LINKS:
        link = SKILLS / name
        source = (link / "SKILL.md").resolve(strict=True)
        if link.readlink() != CURRENT / name or source != target / name / "SKILL.md":
            raise ValueError(f"入口读回失败 {name}")
        entries[name] = str(source)
    alias = CURRENT / "skill-creator/SKILL.md"
    text = CREATOR.read_text()
    if (CREATOR.is_symlink() or CREATOR.parent.is_symlink() or text.count(str(RELEASES)) != 1
            or f"]({alias})" not in text or alias.resolve(strict=True) != target / "skill-creator/SKILL.md"):
        raise ValueError("创建入口读回失败")
    entries["zj-skill-creator"] = str(alias.resolve(strict=True))
    script = SKILLS / "workflow-authoring/scripts/factory.mjs"
    if script.resolve(strict=True) != target / "workflow-authoring/scripts/factory.mjs":
        raise ValueError("场景入口异常")
    routes = json.loads(subprocess.check_output(["node", script, "list"], timeout=30))
    if not isinstance(routes, list) or not routes or not all(isinstance(r, dict) and isinstance(r.get("scene"), str) for r in routes):
        raise ValueError("场景读回失败")
    ids = {r["scene"] for r in routes}
    if len(ids) != len(routes) or not {f"{i:02d}" for i in range(1, 35)} <= ids:
        raise ValueError("既有场景缺失或重号")
    return dict(current_path=str(CURRENT.resolve(strict=True)), entries=entries, scenes=sorted(ids))


def evidence(task_id, old, new, candidate, trees, state):
    # 一次授权的同版重试沿用同一批次。签发身份与副作用由宿主按原单另核。
    pin = dict(old=old, merge=new, candidate=candidate)
    batch = hashlib.sha256(f"{task_id}:{old}:{new}:{candidate}".encode()).hexdigest()
    output = dict(pin=pin, merge_tree=trees[0], candidate_tree=trees[1], **state)
    record = dict(id=task_id, run_id=batch, object_id=str(CURRENT), phase="management-sync/end",
                  at=time.time_ns() // 1_000_000, output=output)
    thread = os.environ.get("CODEX_THREAD_ID")
    if thread:
        record["actor"] = "codex:" + hashlib.sha256(thread.encode()).hexdigest()
    return record


def sync(old, new, candidate, task_id=None, observe=False):
    if observe and not task_id:
        raise ValueError("只读核对需要 --task-id")
    if task_id is not None and str(uuid.UUID(task_id)) != task_id.lower():
        raise ValueError("需要完整任务 UUID")
    trees = check_versions(old, new, candidate)
    target = RELEASES / new
    if observe:
        verify_release(target, new)
        return evidence(task_id.lower(), old, new, candidate, trees, readback(target))
    base = CURRENT.readlink() if CURRENT.is_symlink() else (SKILLS / LINKS[0]).readlink().parent
    if base not in (RELEASES / old, target):
        raise ValueError("当前版本与冻结旧版不符")
    verify_release(base, base.name)
    if base != target:
        prepare(target)
    attach(base)
    try:
        if base != target:
            point(CURRENT, target)
        state = readback(target)
        result = dict(previous=base.name, current=new, scenes=len(state["scenes"]))
        if task_id:
            result.update(evidence(task_id.lower(), old, new, candidate, trees, state))
    except BaseException:
        if base != target:
            point(CURRENT, base)
            readback(base)
        raise
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="old", required=True)
    parser.add_argument("--to", dest="new", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--task-id", help="附带同批次交件证据")
    parser.add_argument("--observe", action="store_true", help="只读核对已生效版本，须提供任务 UUID")
    args = parser.parse_args()
    try:
        fd = os.open(RELEASES, os.O_RDONLY)
        fcntl.flock(fd, (fcntl.LOCK_SH if args.observe else fcntl.LOCK_EX) | fcntl.LOCK_NB)
        print(json.dumps(sync(**vars(args))))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
