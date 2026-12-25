"""Shared utilities for skill-creator scripts."""

from pathlib import Path



def parse_skill_md(skill_path: Path) -> tuple[str, str, str]:
    """Parse a SKILL.md file, returning (name, description, full_content)."""
    content = (skill_path / "SKILL.md").read_text()
    lines = content.split("\n")

    if lines[0].strip() != "---":
        raise ValueError("SKILL.md missing frontmatter (no opening ---)")

    end_idx = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end_idx = i
            break

    if end_idx is None:
        raise ValueError("SKILL.md missing frontmatter (no closing ---)")

    name = ""
    description = ""
    frontmatter_lines = lines[1:end_idx]
    i = 0
    while i < len(frontmatter_lines):
        line = frontmatter_lines[i]
        if line.startswith("name:"):
            name = line[len("name:"):].strip().strip('"').strip("'")
        elif line.startswith("description:"):
            value = line[len("description:"):].strip()
            # Handle YAML multiline indicators (>, |, >-, |-)
            if value in (">", "|", ">-", "|-"):
                continuation_lines: list[str] = []
                i += 1
                while i < len(frontmatter_lines) and (frontmatter_lines[i].startswith("  ") or frontmatter_lines[i].startswith("\t")):
                    continuation_lines.append(frontmatter_lines[i].strip())
                    i += 1
                description = " ".join(continuation_lines)
                continue
            else:
                description = value.strip('"').strip("'")
        i += 1

    if name == 'skill-creator':
        name = 'zj-skill-creator'
    return name, description, content

def codex(prompt, root, model, timeout, *, events=False):
    """Only use the active Team 6 ChatGPT login."""
    import os
    import subprocess

    env = {k: v for k, v in os.environ.items()
           if k not in {'OPENAI_API_KEY', 'CODEX_API_KEY', 'OPENAI_BASE_URL'}}
    if Path(env.get('CODEX_HOME', '')).resolve() != (Path.home() / '.codex-team6').resolve():
        raise RuntimeError('需要 Team 6 的 CODEX_HOME')
    login = subprocess.run(['codex', 'login', 'status'], cwd=root, env=env,
                           capture_output=True, text=True, timeout=15, check=True)
    if 'Logged in using ChatGPT' not in login.stdout + login.stderr:
        raise RuntimeError('需要 ChatGPT 订阅登录')
    cmd = ['codex', 'exec', '--ignore-user-config', '--ephemeral', '--skip-git-repo-check',
           '--sandbox', 'read-only']
    if events:
        cmd.append('--json')
    if model:
        cmd.extend(['--model', model])
    return subprocess.run(cmd + ['-'], cwd=root, env=env, input=prompt,
                          text=True, stdout=subprocess.PIPE, check=True, timeout=timeout).stdout
