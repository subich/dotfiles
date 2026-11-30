"""PreToolUse guard for Bash commands.

Denies:

- global pip installs (`pip install`, `python -m pip install`, `sudo pip`,
  `uv pip install --system`) — use `uv add` / `uv sync` / `uvx` instead
- force pushes (`--force`, `--force-with-lease`, `-f`)
- `terraform destroy` / `apply -destroy` unless DESTROY_APPROVED=true
- `git commit -m` messages that are not Conventional Commits

Stdlib only. Fails open on malformed input so a hook bug never wedges Bash.
"""

from __future__ import annotations

import json
import os
import re
import sys

# Anchored to command position so `uv pip install` (venv-scoped) and text
# such as `echo "pip install"` are not matched.
_PIP_INSTALL = re.compile(
    r"(?:^|[;&|(\n]|\$\()\s*(?:\w+=\S*\s+)*(?:sudo\s+)?(?:pip(?:3(?:\.\d+)?)?|"
    r"python(?:3(?:\.\d+)?)?\s+-m\s+pip)\s+install\b",
    re.IGNORECASE,
)
_UV_SYSTEM_INSTALL = re.compile(
    r"(?<![\w.-])uv\s+pip\s+install\b[^\n;&|]*\s--system(?=[=\s]|$)"
)
_FORCE_PUSH = re.compile(
    r"\bgit\s+(?:-C\s+\S+\s+)?push\b[^;&|\n]*?\s"
    r"(?:--force(?:-with-lease)?(?:=\S*)?|-f|\+\S+)(?=\s|$)"
)
_TF_DESTROY = re.compile(
    r"\bterraform\s+(?:-chdir=\S+\s+)?(?:destroy\b|apply\b[^;&|\n]*\s-destroy\b)"
)
_DESTROY_APPROVED = re.compile(r"(?:^|[\s;&|])DESTROY_APPROVED=true\s")
_GIT_COMMIT = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?commit\b")
_CONVENTIONAL = re.compile(
    r"^(?:feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)"
    r"(?:\([\w ,./-]+\))?!?: \S"
)
_MESSAGE_FLAG = re.compile(
    r"""(?:^|\s)(?:-m|--message)(?:=|\s+)(?:"((?:[^"\\]|\\.)*)"|'([^']*)'|(\S+))""",
    re.DOTALL,
)
_HEREDOC_BODY = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\s*\1\b", re.DOTALL)


def _deny(reason: str) -> None:
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    sys.exit(0)


def _commit_subject(command: str) -> str | None:
    """Return the first line of an inline `git commit -m` message, if any."""
    commit = _GIT_COMMIT.search(command)
    if commit is None:
        return None
    tail = command[commit.end() :]
    match = _MESSAGE_FLAG.search(tail)
    if match is None:
        return None  # editor, -F, --amend --no-edit, etc.
    message = next(group for group in match.groups() if group is not None)
    if message.startswith("$("):
        body = _HEREDOC_BODY.search(message) or _HEREDOC_BODY.search(tail)
        if body is None:
            return None  # cannot see the message; do not guess
        message = body.group(2)
    for line in message.splitlines():
        if line.strip():
            return line.strip()
    return ""


def main() -> None:
    try:
        payload = json.load(sys.stdin)
        command = payload["tool_input"]["command"]
    except (ValueError, KeyError, TypeError):
        return
    if not isinstance(command, str):
        return

    if _PIP_INSTALL.search(command) or _UV_SYSTEM_INSTALL.search(command):
        _deny(
            "Global pip installs are blocked. Use `uv add <pkg>` / `uv sync` "
            "for project deps or `uvx <tool>` for one-off tools."
        )

    if _FORCE_PUSH.search(command):
        _deny("Force-pushing rewrites published history and is blocked.")

    if _TF_DESTROY.search(command) and not (
        _DESTROY_APPROVED.search(command)
        or os.environ.get("DESTROY_APPROVED") == "true"
    ):
        _deny(
            "Terraform destroy requires explicit approval. Re-run with "
            "`DESTROY_APPROVED=true terraform ...` once the user approves."
        )

    subject = _commit_subject(command)
    if subject is not None and not (
        _CONVENTIONAL.match(subject)
        or subject.startswith(("Merge ", 'Revert "', "fixup! ", "squash! "))
    ):
        _deny(
            "Commit messages must use Conventional Commits, e.g. "
            f"`fix(cli): handle missing config`. Got: {subject!r}"
        )


if __name__ == "__main__":
    main()
