"""发布 Codex 通用档案。仅在目标 Worker 空闲时使用，默认只预览。"""
import argparse
import hashlib
import json
import os
import re
import tempfile
import tomllib
from pathlib import Path

FIELDS = {"default_subagent_model", "max_threads"}


def read(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("拒绝链接和非普通文件")
    return path.read_bytes() if path.exists() else None


def validate(spec):
    agents = spec.get("agents")
    if (spec.keys() != {"model", "agents"} or not isinstance(agents, dict)
            or agents.keys() != FIELDS or type(agents["max_threads"]) is not int
            or not 1 <= agents["max_threads"] < 2**53):
        raise ValueError("档案字段不符合要求")
    for model in (spec["model"], agents["default_subagent_model"]):
        if not isinstance(model, str) or not re.fullmatch(r"[a-zA-Z0-9._/-]+", model):
            raise ValueError("模型名称无效")


def signed_rules(spec, body):
    data = json.dumps(spec, sort_keys=True) + "\n" + body
    digest = hashlib.sha256(data.encode()).hexdigest()
    return f"<!-- managed-agent-profile {digest} -->\n{body}".encode()


def verify_rules(data, rules):
    agents = data.get("agents")
    if not isinstance(agents, dict):
        raise ValueError("本机缺少原 Agent 配置")
    previous = {"model": data.get("model"), "agents": {k: agents.get(k) for k in FIELDS}}
    validate(previous)
    body = rules.decode().partition("\n")[2]
    if not body or rules != signed_rules(previous, body):
        raise ValueError("本机已存在独立指令或受管内容已修改")


def render(old, rules, spec):
    text = old.decode()
    data = tomllib.loads(text)
    agents = data.get("agents", {})
    if not isinstance(agents, dict):
        raise ValueError("本机 agents 配置无效")
    if rules is not None:
        verify_rules(data, rules)
    elif ("model" in data or "default_subagent_model" in agents
          or agents.get("max_threads", spec["agents"]["max_threads"]) != spec["agents"]["max_threads"]):
        raise ValueError("本机已有冲突配置")

    table = re.compile(r"(?m)^[ \t]*\[agents\][ \t]*(?:#.*)?$")
    if "agents" not in data:
        text += "\n[agents]\n"
    if not table.search(text):
        raise ValueError("仅支持标准 agents 表")

    for key, value in {"model": spec["model"], **spec["agents"]}.items():
        line = f"{key} = {json.dumps(value)}"
        if key in (data if key == "model" else agents):
            pattern = rf'(?m)^[ \t]*{key}[ \t]*=[ \t]*(?:"[^"\n]*"|[0-9]+)(?=[ \t]*(?:#.*)?$)'
            text = re.sub(pattern, line, text, count=1)
        elif key == "model":
            text = line + "\n" + text
        else:
            text = table.sub(lambda m: m.group() + "\n" + line, text, count=1)
    data["model"] = spec["model"]
    data.setdefault("agents", {}).update(spec["agents"])
    if tomllib.loads(text) != data:
        raise ValueError("无法无损保留本机配置")
    return text.encode()


def replace(path, data):
    if data is None:
        path.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fh:
        tmp = Path(fh.name)
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def load_profile(profile):
    if profile.is_symlink() or not profile.is_dir():
        raise ValueError("请指定档案目录")
    spec = tomllib.loads((read(profile / "config.toml") or b"").decode())
    validate(spec)
    docs = [(read(profile / f"{name}.md") or b"").decode().strip()
            for name in ("IDENTITY", "SOUL", "AGENTS")]
    if not all(docs) or any("\x00" in doc for doc in docs):
        raise ValueError("档案内容不完整")
    return spec, "\n\n".join(docs) + "\n"


def install(profile, home, apply=False):
    if not home.is_absolute() or not home.is_dir() or home.is_symlink():
        raise ValueError("请指定现有的绝对目录")
    if read(home / "AGENTS.override.md") is not None:
        raise ValueError("目标存在优先级更高的指令")
    spec, instructions = load_profile(profile)
    cfg, rules = home / "config.toml", home / "AGENTS.md"
    old_cfg, old_rules = read(cfg), read(rules)
    new_cfg = render(old_cfg or b"", old_rules, spec)
    new_rules = signed_rules(spec, instructions)
    if (new_cfg, new_rules) == (old_cfg, old_rules):
        return False
    if apply:
        if (read(cfg), read(rules)) != (old_cfg, old_rules):
            raise ValueError("安装期间目标已变更")
        replace(cfg, new_cfg)
        try:
            replace(rules, new_rules)
        except BaseException:
            replace(cfg, old_cfg)
            raise
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--home", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        changed = install(args.profile, args.home, args.apply)
    except (ValueError, OSError):
        parser.error("未完成安装，请检查档案、本机配置冲突与文件权限")
    print(("已更新" if args.apply else "可更新") if changed else "已一致")
