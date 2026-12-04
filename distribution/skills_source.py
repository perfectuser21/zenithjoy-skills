#!/usr/bin/env python3
"""Restore or plan pinned skill documents and resources."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile


DEFAULT_LOCK = ".skills-source.json"
PRODUCT_LOCK = "skillsSource.json"
STATE_FILES = {DEFAULT_LOCK: ".skills-source-state.json", PRODUCT_LOCK: "skillsSourceState.json"}
SHA256 = re.compile(r"[a-f0-9]{64}")
REVISION = re.compile(r"[a-f0-9]{40}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def relative_path(relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError("missing relative path")
    parts = PurePosixPath(relative)
    if (parts.is_absolute() or ".." in parts.parts or "\\" in relative or ":" in relative
            or "\0" in relative or not parts.parts or parts.as_posix() != relative):
        raise ValueError("unsafe path: " + relative)
    return parts


def within(root, relative):
    path = root.joinpath(*relative_path(relative).parts)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("escaping path: " + relative)
    if path.is_symlink():
        raise ValueError("symlink path: " + relative)
    return path


def read_profile(lock, source):
    if not isinstance(lock, dict) or lock.get("version") != 1 or lock.get("repository") != "perfectuser21/zenithjoy-skills":
        raise ValueError("unsupported skills lock")
    revision = lock.get("revision")
    if not isinstance(revision, str) or not REVISION.fullmatch(revision):
        raise ValueError("source revision must be a complete commit")
    actual = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if actual != revision:
        raise ValueError("source revision does not match lock")
    # A matching HEAD is insufficient if a local checkout has edited distribution files.
    raw = subprocess.check_output(["git", "-C", str(source), "show", "HEAD:distribution/catalog.json"])
    if (source / "distribution/catalog.json").read_bytes() != raw:
        raise ValueError("modified source catalog")
    catalog = json.loads(raw)
    if catalog.get("version") != 1:
        raise ValueError("unsupported catalog version")
    return catalog["profiles"][lock["profile"]]["files"]


def prepare(lock, source):
    seen = set()
    prepared = []
    for entry in read_profile(lock, source):
        relative = entry["path"]
        relative_path(relative)
        if relative in seen:
            raise ValueError("duplicate output path: " + relative)
        seen.add(relative)
        payload = within(source, entry["source"]).read_bytes()
        if digest(payload) != entry["sha256"]:
            raise ValueError("source checksum mismatch: " + entry["source"])
        if entry["mode"] not in ("100644", "100755"):
            raise ValueError("unsupported file mode: " + relative)
        prepared.append((entry, payload))
    return prepared


def read_previous(raw):
    if raw is None:
        return {}
    state = json.loads(raw)
    files = state.get("files") if isinstance(state, dict) else None
    revision = state.get("revision") if isinstance(state, dict) else None
    if not isinstance(files, dict) or not isinstance(revision, str) or not REVISION.fullmatch(revision):
        raise ValueError("invalid generated state")
    for path, value in files.items():
        relative_path(path)
        if not isinstance(value, str) or not SHA256.fullmatch(value):
            raise ValueError("invalid generated state hash: " + path)
    return files


def target_paths(prepared, previous, lock_name):
    desired = {entry["path"] for entry, _ in prepared}
    paths = [entry["path"] for entry, _ in prepared] + [path for path in previous if path not in desired]
    reserved = set(STATE_FILES) | set(STATE_FILES.values())
    occupied = set(paths) | reserved
    for path in paths:
        if path in reserved or any(parent.as_posix() in occupied for parent in relative_path(path).parents):
            raise ValueError("overlapping generated path: " + path)
    return paths, STATE_FILES[lock_name]


def build_plan(lock, prepared, previous, paths, current, state_path, state_raw):
    if not isinstance(current, dict) or current.keys() != set(paths):
        raise ValueError("current hashes must cover exactly the manifest paths")
    for path, value in current.items():
        if value is not None and (not isinstance(value, str) or not SHA256.fullmatch(value)):
            raise ValueError("invalid current hash: " + path)
    operations = []
    hashes = {}
    for entry, payload in prepared:
        path, new = entry["path"], entry["sha256"]
        old = current[path]
        if old is not None and old not in {new, previous.get(path)}:
            raise ValueError("locally modified generated file: " + path)
        operations.append({"action": "write", "path": path, "old_sha256": old,
                           "sha256": new, "mode": entry["mode"], "content": payload})
        hashes[path] = new
    for path in paths:
        if path in hashes or current[path] is None:
            continue
        if current[path] != previous[path]:
            raise ValueError("locally modified obsolete generated file: " + path)
        operations.append({"action": "remove", "path": path, "old_sha256": current[path],
                           "sha256": None, "mode": None, "content": None})
    content = (json.dumps({"revision": lock["revision"], "files": hashes}, indent=2) + "\n").encode()
    state = {"action": "write", "path": state_path, "old_sha256": digest(state_raw) if state_raw is not None else None,
             "sha256": digest(content), "mode": "100644", "content": content}
    return operations, state


def install(workspace, source):
    workspace, source = Path(workspace).resolve(), Path(source).resolve()
    lock = json.loads((workspace / DEFAULT_LOCK).read_bytes())
    prepared = prepare(lock, source)
    state_path = within(workspace, STATE_FILES[DEFAULT_LOCK])
    state_raw = state_path.read_bytes() if state_path.exists() else None
    previous = read_previous(state_raw)
    paths, _ = target_paths(prepared, previous, DEFAULT_LOCK)
    targets = {path: within(workspace, path) for path in paths}
    current = {path: digest(target.read_bytes()) if target.exists() else None for path, target in targets.items()}
    operations, state = build_plan(lock, prepared, previous, paths, current, state_path.name, state_raw)
    # Complete preflight before modifying any generated target.
    for op in operations:
        target = targets[op["path"]]
        if op["action"] == "remove":
            target.unlink()
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        handle, tmp = tempfile.mkstemp(prefix=".skill-", dir=target.parent)
        try:
            with os.fdopen(handle, "wb") as stream:
                stream.write(op["content"])
            os.chmod(tmp, 0o755 if op["mode"] == "100755" else 0o644)
            os.replace(tmp, target)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    state_path.write_bytes(state["content"])
    return len(prepared)


def verify(workspace, source):
    workspace, source = Path(workspace).resolve(), Path(source).resolve()
    lock = json.loads((workspace / DEFAULT_LOCK).read_bytes())
    prepared = prepare(lock, source)
    target_paths(prepared, {}, DEFAULT_LOCK)
    for entry, payload in prepared:
        target = within(workspace, entry["path"])
        if not target.is_file() or target.read_bytes() != payload:
            raise ValueError("missing or modified generated file: " + entry["path"])
    return len(prepared)


def encode_operation(operation):
    view = operation.copy()
    content = view.pop("content")
    view["content_base64"] = base64.b64encode(content).decode("ascii") if content is not None else None
    return view


def read_only(command, source, lock_name, snapshot):
    required = {"lock", "state_base64"} if command == "manifest" else {"lock", "state_base64", "current"}
    if not isinstance(snapshot, dict) or snapshot.keys() != required or not isinstance(snapshot["lock"], dict):
        raise ValueError("invalid distribution snapshot")
    lock = snapshot["lock"]
    prepared = prepare(lock, source)
    loader = subprocess.check_output(["git", "-C", str(source), "show", "HEAD:distribution/skills_source.py"])
    if (digest(loader) != lock.get("loader_sha256") or loader != Path(__file__).read_bytes()
            or loader != within(source, "distribution/skills_source.py").read_bytes()):
        raise ValueError("skill loader checksum mismatch")
    raw = snapshot["state_base64"]
    if raw is not None and not isinstance(raw, str):
        raise ValueError("invalid state encoding")
    state_raw = base64.b64decode(raw, validate=True) if raw is not None else None
    previous = read_previous(state_raw)
    paths, state_path = target_paths(prepared, previous, lock_name)
    identity = {"version": 1, "revision": lock["revision"], "profile": lock["profile"]}
    if command == "manifest":
        return {**identity, "paths": paths, "state_path": state_path}
    operations, state = build_plan(lock, prepared, previous, paths, snapshot["current"], state_path, state_raw)
    return {**identity, "operations": [encode_operation(op) for op in operations], "state": encode_operation(state)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["install", "verify", "manifest", "plan"])
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--lock-name", choices=STATE_FILES, default=DEFAULT_LOCK)
    args = parser.parse_args()
    try:
        if args.command in ("manifest", "plan"):
            if args.workspace is not None:
                raise ValueError("read-only commands take product state on stdin, not --workspace")
            print(json.dumps(read_only(args.command, args.source.resolve(), args.lock_name, json.load(sys.stdin))))
        else:
            if args.lock_name != DEFAULT_LOCK:
                raise ValueError("product locks use the read-only manifest and plan commands")
            count = {"install": install, "verify": verify}[args.command](args.workspace or Path.cwd(), args.source)
            print(f"{args.command}: {count} skill source files verified")
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
