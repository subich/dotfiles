"""Tests for the Claude Code guard and verification hooks.

Run: uvx pytest ~/.claude/hooks/tests -q -p no:cacheprovider

Secret fixtures are assembled by concatenation so this file itself does not
trip secret_guard.py.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parent.parent


def _hook(script: str, payload: object, *args: str, env: dict[str, str] | None = None) -> dict:
    result = subprocess.run(
        [sys.executable, "-I", str(HOOKS / script), *args],
        input=payload if isinstance(payload, str) else json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, **(env or {})},
    )
    return json.loads(result.stdout) if result.stdout.strip() else {}


def _bash_decision(command: str) -> str:
    output = _hook("bash_guard.py", {"tool_name": "Bash", "tool_input": {"command": command}})
    return output.get("hookSpecificOutput", {}).get("permissionDecision", "allow")


HEREDOC_OK = "git commit -m \"$(cat <<'EOF'\nfeat: heredoc message\n\nCo-Authored-By: x\nEOF\n)\""
HEREDOC_BAD = "git commit -m \"$(cat <<'EOF'\nupdated stuff\nEOF\n)\""


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("pip install requests", "deny"),
        ("sudo pip3 install x", "deny"),
        ("python3 -m pip install x", "deny"),
        ("cd x && pip install y", "deny"),
        ("uv pip install --system x", "deny"),
        ("uv pip install -e .", "allow"),
        (".venv/bin/pip install x", "allow"),
        ("echo pip install is blocked", "allow"),
        ("uv add httpx", "allow"),
        ("git push --force origin main", "deny"),
        ("git push -f", "deny"),
        ("git push --force-with-lease", "deny"),
        ("git push origin +main", "deny"),
        ("git push -u origin feat-x", "allow"),
        ("terraform destroy", "deny"),
        ("terraform -chdir=infra apply -auto-approve -destroy", "deny"),
        ("DESTROY_APPROVED=true terraform destroy", "allow"),
        ("terraform plan", "allow"),
        ('git commit -m "wip"', "deny"),
        ('git commit -m "Feat: capitalised type"', "deny"),
        ('git commit -m "feat(cli): add flag"', "allow"),
        ('git commit -m "feat!: drop python 3.9"', "allow"),
        ("git add a && git commit -m 'fix: thing'", "allow"),
        ("git commit", "allow"),
        ("git commit --amend --no-edit", "allow"),
        ('git commit -m "fixup! feat: x"', "allow"),
        (HEREDOC_OK, "allow"),
        (HEREDOC_BAD, "deny"),
    ],
)
def test_bash_guard(command: str, expected: str) -> None:
    assert _bash_decision(command) == expected


def test_bash_guard_fails_open_on_garbage() -> None:
    assert _hook("bash_guard.py", "not json") == {}


def _secret_decision(tool_input: dict) -> str:
    output = _hook("secret_guard.py", {"tool_name": "Write", "tool_input": tool_input})
    return output.get("hookSpecificOutput", {}).get("permissionDecision", "allow")


_PEM = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"
_GH = "gh" + "p_" + "a" * 30
_AWS = "AK" + "IA" + "ABCDEFGHIJKLMNOP"
_SLACK = "xo" + "xb-1234567890-abcdef"


@pytest.mark.parametrize(
    ("tool_input", "expected"),
    [
        ({"content": f"token = {_GH}"}, "deny"),
        ({"content": f"key = {_AWS}"}, "deny"),
        ({"new_string": _PEM}, "deny"),
        ({"edits": [{"new_string": _SLACK}]}, "deny"),
        ({"content": "token = os.environ['GITHUB_TOKEN']"}, "allow"),
        ({"content": "plain code"}, "allow"),
    ],
)
def test_secret_guard(tool_input: dict, expected: str) -> None:
    assert _secret_decision(tool_input) == expected


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    (root / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "0"\n[tool.ruff]\n')
    (root / "old.py").write_text("import os\n")  # pre-existing lint error
    return root


def _session(root: Path, mode: str, active: bool = False) -> dict:
    payload = {"session_id": "test-1", "cwd": str(root), "stop_hook_active": active}
    return _hook("stop_verify.py", payload, mode, env={"HOME": os.environ["HOME"]})


needs_uvx = pytest.mark.skipif(shutil.which("uvx") is None, reason="uvx not installed")


@needs_uvx
def test_stop_blocks_on_lint_error_in_session_file(repo: Path) -> None:
    _session(repo, "start")
    time.sleep(0.05)
    (repo / "new.py").write_text("import os\n")
    output = _session(repo, "stop")
    assert output.get("decision") == "block"
    assert "new.py" in output["reason"]
    assert "old.py" not in output["reason"]


@needs_uvx
def test_stop_passes_when_session_files_are_clean(repo: Path) -> None:
    _session(repo, "start")
    time.sleep(0.05)
    (repo / "new.py").write_text('"""Clean module."""\n')
    assert _session(repo, "stop") == {}


def test_stop_never_blocks_twice(repo: Path) -> None:
    _session(repo, "start")
    (repo / "new.py").write_text("import os\n")
    assert _session(repo, "stop", active=True) == {}


def test_stop_ignores_repo_without_ruff_config(repo: Path) -> None:
    (repo / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "0"\n')
    _session(repo, "start")
    (repo / "new.py").write_text("import os\n")
    assert _session(repo, "stop") == {}


def test_stop_without_start_state_is_noop(repo: Path) -> None:
    (repo / "new.py").write_text("import os\n")
    assert _session(repo, "stop") == {}
