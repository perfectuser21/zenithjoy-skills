"""发布 Workflow 及 Activity 的 Agent 引用和档案。默认仅预览。"""
import argparse
import json
import os
import re
import tomllib
from pathlib import Path

from install_agent_profile import load_profile, read, replace, verify_rules

AGENT = re.compile(r"[a-z][a-z0-9_-]{0,63}")
KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")


def unique_object(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("档案引用中存在重复字段")
    return value


def check_agent(name, agents):
    if not isinstance(name, str) or not AGENT.fullmatch(name):
        raise ValueError("Agent 名称无效")
    if name not in agents:
        raise ValueError(f"找不到 Agent 档案 {name}")


def check_keys(value):
    if not isinstance(value, dict) or not all(KEY.fullmatch(key) for key in value):
        raise ValueError("Workflow 或 Activity 标识无效")


def catalog(root):
    source = root / "agents"
    if source.is_symlink() or not source.is_dir():
        raise ValueError("缺少档案目录")
    refs = json.loads(read(source / "bindings.json") or b"", object_pairs_hook=unique_object)
    if not isinstance(refs, dict) or refs.keys() != {"default", "workflows"}:
        raise ValueError("引用清单字段无效")
    agents = {}
    for path in sorted(source.iterdir()):
        if path.name == "bindings.json":
            continue
        if not AGENT.fullmatch(path.name):
            raise ValueError("档案目录名称无效")
        spec, instructions = load_profile(path)
        agents[path.name] = {"model": spec["model"], **spec["agents"], "instructions": instructions}
    check_agent(refs["default"], agents)
    check_keys(refs["workflows"])
    for binding in refs["workflows"].values():
        if not isinstance(binding, dict) or binding.keys() - {"agent", "activities"}:
            raise ValueError("Workflow 只可引用主 Agent 与 Activity 的 Agent")
        if "agent" in binding:
            check_agent(binding["agent"], agents)
        overrides = binding.get("activities", {})
        check_keys(overrides)
        for name in overrides.values():
            check_agent(name, agents)
    return {"schema_version": 1, **refs, "agents": agents}


def install(root, home, apply=False, *, retire_managed_rules=False):
    if not home.is_absolute() or home.is_symlink() or not home.is_dir():
        raise ValueError("请指定现有的绝对目录")
    data = json.dumps(catalog(root), ensure_ascii=False, sort_keys=True, indent=2).encode() + b"\n"
    if len(data) > 1024 * 1024:
        raise ValueError("档案目录超过 Worker 的 1 MiB 读取上限")
    target = home / "workflow-agents.json"
    old = read(target)
    if read(home / "AGENTS.override.md") is not None:
        raise ValueError("目标存在优先级更高的指令")
    active = home / "AGENTS.md"
    retired = home / "AGENTS.md.retired"
    rules = read(active)
    if rules is not None:
        config = tomllib.loads((read(home / "config.toml") or b"").decode())
        verify_rules(config, rules)
        if not retire_managed_rules:
            raise ValueError("存在旧版受管指令，请在 Worker 空闲时加 --retire-managed-rules")
        if read(retired) is not None:
            raise ValueError("已存在 AGENTS.md.retired，不能覆盖")
    if old == data and rules is None:
        return False
    if not apply:
        return True

    # 先发布完整目录，再仅移出已核验的旧指令。保留旧文件以便恢复。
    if old != data:
        replace(target, data)
    if rules is not None:
        try:
            os.link(active, retired, follow_symlinks=False)
            try:
                if read(retired) != rules or not active.samefile(retired):
                    raise ValueError("本机指令在安装期间发生变化")
                active.unlink()
            except BaseException:
                retired.unlink()
                raise
        except BaseException:
            if old != data:
                replace(target, old)
            raise
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--home", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--retire-managed-rules", action="store_true",
                        help="仅当 Worker 空闲时将已核验的旧 AGENTS.md 移至 AGENTS.md.retired")
    args = parser.parse_args()
    try:
        changed = install(args.root, args.home, args.apply, retire_managed_rules=args.retire_managed_rules)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(("已更新" if args.apply else "可更新") if changed else "已一致")
