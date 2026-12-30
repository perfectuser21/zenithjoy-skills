"""从中央仓的固定 Git 对象离线构建一份原生工作流包。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = "perfectuser21/zenithjoy-skills"
SKILLS = "services/phone-adb-controller/skills/"
PROFILES = "services/phone-adb-controller/registered-activity/profiles/"
KEY = r"[a-z][a-z0-9_]{0,99}"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"
VERIFIERS = (
    "workflow-verification/scripts/local.mjs", "workflow-verification/scripts/originals.mjs",
    "activity-authoring/scripts/definition.mjs", "activity-authoring/scripts/activity.mjs",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"键或路径重复 {key}")
        result[key] = value
    return result


def parse(data):
    return json.loads(data, object_pairs_hook=unique)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    env = dict(PATH=os.environ["PATH"], GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT, env=env)


def commit(revision):
    require(re.fullmatch("[0-9a-f]{40}", revision) and git("cat-file", "-t", revision) == b"commit\n",
            "必须提供本地已有的完整提交号")


def blob(revision, path):
    require(all(re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", part) for part in path.split("/")),
            f"非法路径 {path}")
    entry = git("ls-tree", "-lz", revision, "--", path).decode()
    item = re.fullmatch(r"(100644|100755) blob ([0-9a-f]{40}) +([0-9]+)\t([^\0]+)\0", entry)
    require(item and item[4] == path and 0 < int(item[3]) <= 1024 * 1024, f"固定源文件无效 {path}")
    return git("cat-file", "blob", item[2]), item[1]


def skill_header(data, name):
    header, body = data.decode().split("\n---\n", 1)
    require(header.startswith("---\n") and body.strip(), f"方法格式错误 {name}")
    fields, metadata, support = {}, {}, []
    parent = last = None
    for line in header.splitlines()[1:]:
        if not line.strip():
            continue
        if line.startswith("    - "):
            require(last == "support_files", f"未知列表 {name}")
            support.append(line[6:])
            continue
        field = re.fullmatch(r"(  )?([a-z_]+): *(.*)", line)
        require(field and (not field[1] or parent == "metadata"), f"方法字段格式错误 {name}")
        last = field[2]
        target = metadata if field[1] else fields
        if not field[1]:
            parent = last
        require(last not in target, f"方法字段重复 {name} {last}")
        target[last] = field[3]
    require(fields["name"] == name and fields["metadata"] == ""
            and re.fullmatch(VERSION, metadata["version"]), f"方法身份或版本错误 {name}")
    require(metadata.get("support_files", "[]") == ("" if support else "[]")
            and len(set(support)) == len(support), f"支持文件声明错误 {name}")
    metadata["support_files"] = support
    return metadata, body


class Bundle:

    def __init__(self, revision):
        commit(revision)
        if b"origin" in git("remote").splitlines():
            remote = git("remote", "get-url", "origin").decode().strip().removesuffix(".git")
            require(remote in (f"https://github.com/{REPO}", f"git@github.com:{REPO}"), "中央仓来源不符")
        self.revision = revision
        self.files = {}
        self.origins = {}
        catalog = parse(self.read("distribution/catalog.json"))
        profile = catalog["profiles"]["zenithjoy"]
        require(catalog["version"] == 1 and profile["origin"] == "perfectuser21/zenithjoy-workspace",
                "发行目录身份不符")
        self.catalog = unique((row["path"], row) for row in profile["files"])
        self.entries = unique((row["path"], row) for row in profile["entrypoints"])

    def read(self, path, revision=None):
        revision = revision or self.revision
        if path in self.files:
            require(self.origins[path]["revision"] == revision, f"文件来源冲突 {path}")
            return self.files[path]
        row = self.catalog[path] if path.startswith(SKILLS) else None
        source = row["source"] if row is not None else path
        if row is not None:
            require(source == "business-skills/zenithjoy/" + path, f"目录映射不符 {path}")
        data, mode = blob(revision, source)
        checksum = sha(data)
        if row is not None:
            require(row["mode"] == mode and row["sha256"] == checksum, f"发行文件漂移 {path}")
        self.files[path] = data
        self.origins[path] = dict(repo=REPO, revision=revision, path=source, digest="sha256:" + checksum)
        self.check_size()
        return data

    def check_size(self):
        require(len(self.files) <= 200 and sum(map(len, self.files.values())) <= 8 * 1024 * 1024,
                "工作流包超限")

    def binding(self, path):
        return dict(kind="skill" if path.startswith(SKILLS) else "code", repo=REPO,
                    revision=self.revision, path=path, digest=self.origins[path]["digest"])

    def skill(self, path):
        entry = self.entries[path]
        directory = path.removesuffix("/SKILL.md")
        name = directory.split("/")[-1]
        require(re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) and path == f"{SKILLS}{name}/SKILL.md"
                and entry["source"] == self.catalog[path]["source"] and entry["name"] == name
                and entry["execution_directory"] == directory, f"方法目录身份不符 {path}")
        metadata, body = skill_header(self.read(path), name)
        for file in metadata["support_files"]:
            require(file.startswith(directory + "/references/") and re.fullmatch(r"[a-zA-Z0-9_/-]+\.(md|json)", file),
                    f"支持文件越界 {file}")
            self.read(file)
        return metadata, body


def contract_path(key):
    require(re.fullmatch(KEY, key), "非法工作流标识")
    return f"distribution/workflows/{key}.json"


def contract(bundle, key):
    doc = parse(bundle.read(contract_path(key)))
    require(doc["version"] == 1 and doc["contract_key"] == doc["brain_workflow_key"] == key
            and doc["workflow"] == key.replace("_", "-")
            and not {"source_repo", "commander_skill", "input_schema"} & doc.keys(),
            f"工作流身份不符 {key}")
    registration = doc["implementation"]["foundation_registration"]
    runtime = doc["runtime"]
    require(registration["protocol"] == runtime["kind"] == "commander-foundation-v1"
            and registration["profile"] == PROFILES + key + ".json" and "profile_ref" not in runtime
            and "input_schema" not in registration
            and set(registration["workflow_agent"]) == {"workflow_skill", "support_files"}
            and all(isinstance(registration[k], str) and registration[k].strip() for k in ("goal", "model"))
            and isinstance(registration["on_status"], dict) and registration["on_status"],
            f"原生宿主协议错误 {key}")
    schema = runtime["input_schema"]
    require(schema["type"] == "object" and {"binding_key", "business"} <= set(schema["required"])
            and schema["properties"]["business"]["type"] == "object", f"输入合同错误 {key}")
    require(isinstance(doc["activities"], list) and doc["activities"], f"无活动 {key}")
    business = schema["properties"]["business"]
    scope = business["properties"].get("scope", {})
    for flag in {"read_only", "draft_only"} & scope.get("properties", {}).keys():
        require(scope["type"] == "object" and "scope" in business["required"] and flag in scope["required"]
                and scope["properties"][flag]["const"] is True, f"只读限制不符 {flag}")
    return doc


def resolve(bundle, owner, slot, order):
    if "ref" not in slot:
        require(re.fullmatch(KEY, slot["key"]) and slot["order"] == order, "活动身份或顺序错误")
        return owner + "." + slot["key"], slot
    require(set(slot) == {"ref"} and re.fullmatch(KEY + r"\." + KEY, slot["ref"]), "共享活动引用错误")
    key, activity = slot["ref"].split(".")
    require(key != owner, "不能自引用")
    slots = contract(bundle, key)["activities"]
    matches = [item for item in slots if item.get("key", item.get("ref", "").split(".")[-1]) == activity]
    require(len(matches) == 1 and "ref" not in matches[0], f"共享活动必须唯一且为直接定义 {slot['ref']}")
    return slot["ref"], matches[0]


def declaration(body, tag):
    marker = f"<!-- {tag} -->"
    if marker not in body:
        return None
    block = re.findall(r"^" + marker + r"\n```json\n(.+?)\n```$", body, re.M)
    require(body.count(marker) == len(block) == 1, f"机器声明无效 {tag}")
    return parse(block[0])


def capabilities(body):
    spec = declaration(body, "shared-capabilities")
    if spec is None:
        require('"shared_capabilities"' not in body, "共享能力声明缺少标识")
        return []
    names = spec["shared_capabilities"]
    require(set(spec) == {"shared_capabilities"} and isinstance(names, list) and len(set(names)) == len(names)
            and all(re.fullmatch(r"[a-z][a-z0-9.-]*", n) for n in names), "共享能力标识错误")
    return names


def method(bundle, row, ref, source):
    path = row["skill_path"]
    require(row["activity_ref"] == ref and path == SKILLS + row["skill_name"] + "/SKILL.md"
            and "implementation_bindings" not in source and source["execution"]["primary_kind"] == "agent"
            and source["steps"] and all(step["implementation"] == {"status": "implemented", "ref": path}
                                        for step in source["steps"]), f"活动绑定不符 {ref}")
    runtime = source["runtime"]
    require(runtime["entry"] == "host.mjs" and runtime["executor_kind"] == "agent"
            and runtime["protocol"] == "json-stdio-v1", f"非原生执行入口 {ref}")
    metadata, body = bundle.skill(path)
    require(metadata["version"] == row["skill_version"] and metadata["activity_ref"] == ref
            and metadata["activity_version"] == source["version"] and re.fullmatch(VERSION, source["version"])
            and metadata["method_role"] == "single-activity" and metadata["primary_execution"] == "agent-v1"
            and metadata["instruction_dependencies"] == "self-contained", f"活动身份或版本不符 {ref}")
    versions = re.findall(r"业务合同版本\s*`([^`]+)`", body)
    require(all(v == source["version"] for v in versions), f"活动合同版本不符 {ref}")
    recovery = declaration(body, "agent-recovery-policy")
    require(recovery is None or recovery == {"agent_recovery": source["agent_recovery"]}, f"恢复策略不符 {ref}")
    for rel in re.findall(r"\]\((references/[^)]+)\)", body):
        require(path.removesuffix("SKILL.md") + rel in metadata["support_files"], f"未冻结的支持文件 {rel}")
    return capabilities(body)


def freeze_capabilities(bundle, workflow, by_activity):
    names = set().union(*by_activity.values())
    require(not workflow or set(workflow) == names, "工作流和活动的共享能力范围不符")
    if names:
        catalog = parse(bundle.read("shared-capabilities/catalog.json"))
        require(catalog["schema"] == 1, "共享能力目录版本不符")
        for name in sorted(names):
            expected = catalog["capabilities"][name]["sha256"]
            data = bundle.read(f"shared-capabilities/{name}/main.py")
            require(sha(data) == expected, f"共享能力脚本漂移 {name}")


def verification(bundle, plan, keys):
    instances = plan["instances"]
    require(isinstance(instances, list) and 1 <= len(instances) <= 2 and plan == dict(
        key="verification", skill="workflow-verification", entry=VERIFIERS[0] + "#runActivity",
        instances=instances), "004 核验入口错误")
    for index, item in enumerate(instances):
        final = index == len(instances) - 1
        key = "verify_final" if final else "verify_stage"
        end = keys.index(item["after"]) + 1
        mapping = {role: f"$input.{key}_{role}" for role in ("order", "delivery", "readback", "review")}
        require((end == len(keys)) == final
                and all(isinstance(item[k], str) and item[k].strip() for k in ("criteria", "evidence"))
                and item == dict(key=key, activity_key="verification", after=keys[end-1], scope=keys[:end],
                                 criteria=item["criteria"], evidence=item["evidence"], input_mapping=mapping),
                f"004 核验范围错误 {key}")
    lock = parse(bundle.read("distribution/verification-source.json"))
    require(set(lock) == {"revision", "files"} and set(lock["files"]) == set(VERIFIERS), "004 来源清单错误")
    commit(lock["revision"])
    for name in VERIFIERS:
        data = bundle.read(name, lock["revision"])
        require(sha(data) == lock["files"][name], f"004 脚本漂移 {name}")
    version, = re.findall(r"^export const verificationVersion = '(" + VERSION + r")';$",
                          bundle.files[VERIFIERS[0]].decode(), re.M)
    return dict(repo=REPO, **lock, version=version, entry=plan["entry"])


def build(bundle, key):
    doc = contract(bundle, key)
    registration = doc["implementation"]["foundation_registration"]
    agent = registration["workflow_agent"]
    skill = agent["workflow_skill"]
    name = skill.split("/")[-2]
    index = skill.removesuffix("SKILL.md") + "references/activity-methods.json"
    metadata, body = bundle.skill(skill)
    require(metadata["document_role"] == "workflow-index" and index in agent["support_files"]
            and metadata["support_files"] == agent["support_files"], "工作流支持文件不符")
    manifest = parse(bundle.read(index))
    rows = manifest["activities"]
    require(manifest["workflow_key"] == key and isinstance(rows, list) and len(rows) == len(doc["activities"]),
            "工作流活动清单不符")
    methods, declarations, activities, steps, pins = {}, {}, [], [], []
    finalizers = doc.get("always_run", [])
    for order, (slot, row) in enumerate(zip(doc["activities"], rows), 1):
        ref, source = resolve(bundle, key, slot, order)
        activity = source["key"]
        require(activity not in methods, f"活动重复 {activity}")
        declarations[activity] = method(bundle, row, ref, source)
        methods[activity] = dict(skill=row["skill_path"])
        activities.append(dict(**row, activity_version=source["version"]))
        pins.append((activity, row["skill_name"], row["skill_version"]))
        phase = "finalize" if activity in finalizers else "source"
        require((source["runtime"]["phase"] == "finalize") == (phase == "finalize"), f"收尾阶段不符 {ref}")
        runtime = dict(phase=phase, protocol="json-stdio-v1", entry="host.mjs", executor_kind="agent",
                       on_status=registration["on_status"])
        steps.append(dict(key=activity, order=order, budget=source["budget"], failure=source["failure"], runtime=runtime))
    require(finalizers in ([], [steps[-1]["key"]]), "收尾活动必须唯一且排在末尾")
    if "](../" in body:
        table = re.findall(r"^\| `([a-z0-9_]+)` \| \[([a-z0-9-]+)\]\(\.\./\2/SKILL\.md\) \| `([0-9.]+)` \|$", body, re.M)
        require(table == pins, "工作流方法表与活动版本不符")

    freeze_capabilities(bundle, capabilities(body), declarations)
    verifier = verification(bundle, manifest["verification"], list(methods))
    files = {p: sha(bundle.files[p]) for p in sorted(bundle.files) if p.startswith(SKILLS)}
    profile = dict(commander=dict(provider="codex", model=registration["model"]), workflow_agent=agent,
                   skill_source=dict(repository=REPO, revision=bundle.revision),
                   skill_runtime=dict(activities=methods), files=files)
    frozen = dict(workflow=key, goal=registration["goal"], activities=steps)
    profile_path = registration["profile"]
    profile_data = encode(dict(schema_version=1, contract=frozen, profile=profile))
    require(len(profile_data) <= 1024 * 1024, "派生档案超限")
    bundle.files[profile_path] = profile_data
    bundle.check_size()
    source = bundle.origins[contract_path(key)]
    profile_ref = dict(repo=REPO, revision=bundle.revision, path=profile_path, digest="sha256:" + sha(profile_data))
    bundle.origins[profile_path] = {"kind": "derived", "from": source, "digest": profile_ref["digest"]}
    bindings = [bundle.binding(p) for p in [profile_path, *files]]
    workflow = dict(key=key, workflow=key, version=metadata["version"],
                    workflow_skill=dict(name=name, path=skill, version=metadata["version"]), activities=activities,
                    runtime=dict(**doc["runtime"], profile_ref=profile_ref), contract_source=source,
                    implementation_bindings=bindings, definition_bindings=bindings,
                    verification=manifest["verification"], verification_source=verifier,
                    verification_files=[bundle.binding(p) for p in VERIFIERS], shared_capabilities=declarations)
    paths = sorted(bundle.files)
    components = [dict(kind="repo", repo=REPO, revision=bundle.revision), *map(bundle.binding, paths)]
    origins = {bundle.revision + ":" + p: bundle.origins[p] for p in paths}
    result = dict(schema="workflow-foundation-bundle/v1", status="built_not_registered",
                  repo=REPO, revision=bundle.revision, workflows=[workflow], components=components, source_origins=origins)
    canonical = json.dumps(result, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False)
    result["digest"] = "sha256:" + sha(canonical.encode())
    return result


def write(output, files, receipt):
    require(output.is_absolute() and ".." not in output.parts, "必须使用新的绝对目录")
    output = output.parent.resolve(strict=True) / output.name
    output.mkdir(mode=0o700)
    base = output / REPO / receipt["revision"]
    for path, data in files.items():
        target = base / path
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with target.open("xb") as f:
            f.write(data)
    with (output / "bundle.json").open("xb") as f:
        f.write(encode(receipt))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workflow_key")
    parser.add_argument("revision")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        bundle = Bundle(args.revision)
        receipt = build(bundle, args.workflow_key)
        os.umask(0o077)
        write(args.output, bundle.files, receipt)
        print(json.dumps({k: receipt[k] for k in ("status", "revision", "digest")}))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(f"构建失败 {exc}")


if __name__ == "__main__":
    main()
