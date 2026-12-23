"""Regenerate the installed upstream index from a fetched cursor/plugins main."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

LOCK = Path(__file__).resolve().parents[1] / "pstack.lock.json"
REPO = "cursor/plugins"
MODE = "pstack/skills/poteto-mode"


def manifest(directory, revision):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", directory, *args],
                                       text=True).strip()

    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise SystemExit("Expected full upstream commit")
    if git("remote", "get-url", "origin") not in {
        f"https://github.com/{REPO}.git", f"https://github.com/{REPO}", f"git@github.com:{REPO}.git"
    }:
        raise SystemExit("Unexpected upstream")
    if git("cat-file", "-t", revision) != "commit":
        raise SystemExit("Expected commit")
    git("merge-base", "--is-ancestor", revision, "refs/remotes/origin/main")
    for path in ["SKILL.md", "worker.md"]:
        if git("cat-file", "-t", f"{revision}:{MODE}/{path}") != "blob":
            raise SystemExit(f"Missing {path}")
    plays = {}
    for row in git("ls-tree", f"{revision}:{MODE}/playbooks").splitlines():
        match = re.fullmatch(r"100644 blob ([a-f0-9]{40})\t([a-z][a-z0-9-]{0,63})\.md", row)
        if not match:
            raise SystemExit(f"Review unsupported playbook entry: {row}")
        blob, name = match.groups()
        plays[name] = blob
    removed = set(json.loads(LOCK.read_text())["playbooks"]) - plays.keys()
    if removed:
        raise SystemExit(f"Review removed playbooks before updating: {sorted(removed)}")
    resources = {}
    for path in (f"{MODE}/SKILL.md", f"{MODE}/playbooks/investigation.md",
                 "pstack/skills/sharpen/SKILL.md", "pstack/skills/unslop/SKILL.md"):
        entry = git("ls-tree", revision, "--", path)
        if not entry.startswith("100644 blob "):
            raise SystemExit(f"Missing regular file: {path}")
        sha = entry.split()[2]
        resources[path] = {"sha": sha, "size": int(git("cat-file", "-s", sha))}
    watch = {}
    for name in ("bootstrap.ts", "bun.lock", "package.json", "watch-pr/watch-pr",
                 "watch-pr/cli.ts", "watch-pr/github.ts", "watch-pr/policy.ts",
                 "watch-pr/render.ts", "watch-pr/types.ts"):
        path = f"{MODE}/scripts/{name}"
        mode = "100755" if name == "watch-pr/watch-pr" else "100644"
        entry = git("ls-tree", revision, "--", path)
        if not entry.startswith(mode + " blob "):
            raise SystemExit(f"Missing or invalid mode: {path}")
        data = subprocess.check_output(["git", "--no-replace-objects", "-C", directory,
                                        "cat-file", "blob", entry.split()[2]])
        watch[name] = hashlib.sha256(data).hexdigest()
    return {"watch_pr": watch, "repository": REPO, "revision": revision, "playbooks": plays,
            "playbooks_tree": git("rev-parse", f"{revision}:{MODE}/playbooks"), "resources": resources}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout")
    parser.add_argument("commit")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = manifest(args.checkout, args.commit)
    catalog = LOCK.parents[1] / "distribution/catalog.json"
    body = json.dumps(data, indent=2) + "\n"
    if catalog.is_file():
        profiles = json.loads(catalog.read_text())
        digest = hashlib.sha256(body.encode()).hexdigest()
        for profile in ("coding", "cecelia"):
            entry, = [e for e in profiles["profiles"][profile]["files"] if e["source"] == "dev/pstack.lock.json"]
            if args.check and entry["sha256"] != digest:
                raise SystemExit(f"Stale lock digest in {profile}")
            entry["sha256"] = digest
    if args.check:
        if body != LOCK.read_text():
            raise SystemExit("P-Stack lock differs from upstream")
    else:
        with tempfile.TemporaryDirectory(dir=LOCK.parent) as tmp:
            candidate = Path(tmp) / LOCK.name
            candidate.write_text(body)
            if catalog.is_file():
                updated = Path(tmp) / catalog.name
                updated.write_text(json.dumps(profiles, ensure_ascii=False, indent=2) + "\n")
                os.replace(updated, catalog)
            os.replace(candidate, LOCK)
