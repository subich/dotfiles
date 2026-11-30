"""Session verification gate for Claude Code.

Modes:
  stop_verify.py start  — SessionStart: record the session start time.
  stop_verify.py stop   — Stop: lint files changed since the session started.

Only checks files that changed during this session (so pre-existing edits in
the working tree are ignored) and only with tools the repo already
configures. On failure it returns {"decision": "block"} so Claude fixes the
problems before finishing. It never blocks twice in a row
(`stop_hook_active`), and any internal error fails open.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from collections import defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path

_STATE_DIR = Path.home() / ".claude" / "state" / "stop-verify"
_TIMEOUT_SECONDS = 60
_MAX_REASON_CHARS = 4000

Check = Callable[[Path, list[Path]], list[str] | None]


def _run(cwd: Path, args: list[str]) -> str | None:
    """Run a check; return its output on failure, None on success or skip."""
    try:
        result = subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=_TIMEOUT_SECONDS,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None  # tool missing or too slow: skip rather than block
    if result.returncode == 0:
        return None
    output = (result.stdout + result.stderr).strip()
    return f"$ {' '.join(args[:4])} ...\n{output}"


def _nearest(start: Path, root: Path, markers: Iterable[str]) -> Path | None:
    markers = tuple(markers)
    for directory in (start, *start.parents):
        if any((directory / marker).exists() for marker in markers):
            return directory
        if directory == root:
            break
    return None


def _has_ruff_config(directory: Path) -> bool:
    if (directory / "ruff.toml").exists() or (directory / ".ruff.toml").exists():
        return True
    pyproject = directory / "pyproject.toml"
    return pyproject.exists() and "[tool.ruff" in pyproject.read_text(errors="ignore")


def _ruff(directory: Path, files: list[str]) -> list[str]:
    local = directory / ".venv" / "bin" / "ruff"
    ruff = [str(local)] if local.exists() else ["uvx", "ruff"]
    failures = [
        _run(directory, [*ruff, "check", "--quiet", *files]),
        _run(directory, [*ruff, "format", "--check", "--quiet", *files]),
    ]
    return [failure for failure in failures if failure]


def _check_python(root: Path, files: list[Path]) -> list[str]:
    groups: dict[Path, list[str]] = defaultdict(list)
    for file in files:
        directory = _nearest(file.parent, root, ("pyproject.toml", "ruff.toml", ".ruff.toml"))
        if directory is not None and _has_ruff_config(directory):
            groups[directory].append(str(file.relative_to(directory)))
    return [failure for directory, names in groups.items() for failure in _ruff(directory, names)]


def _check_rust(root: Path, files: list[Path]) -> list[str]:
    groups: dict[Path, list[str]] = defaultdict(list)
    for file in files:
        directory = _nearest(file.parent, root, ("Cargo.toml",))
        if directory is not None:
            groups[directory].append(str(file.relative_to(directory)))
    failures = [
        _run(directory, ["cargo", "fmt", "--check", "--", *names])
        for directory, names in groups.items()
    ]
    return [failure for failure in failures if failure]


def _check_shell(root: Path, files: list[Path]) -> list[str]:
    failure = _run(root, ["shellcheck", *map(str, files)])
    return [failure] if failure else []


def _check_swift(root: Path, files: list[Path]) -> list[str]:
    config = root / ".swift-format"
    if not config.exists():
        return []
    args = ["xcrun", "swift-format", "lint", "--strict", "--configuration", str(config)]
    failure = _run(root, [*args, *map(str, files)])
    return [failure] if failure else []


def _check_js(root: Path, files: list[Path]) -> list[str]:
    groups: dict[Path, list[str]] = defaultdict(list)
    for file in files:
        directory = _nearest(file.parent, root, ("biome.json", "biome.jsonc"))
        if directory is not None and (directory / "node_modules" / ".bin" / "biome").exists():
            groups[directory].append(str(file.relative_to(directory)))
    failures = [
        _run(directory, ["node_modules/.bin/biome", "check", "--no-errors-on-unmatched", *names])
        for directory, names in groups.items()
    ]
    return [failure for failure in failures if failure]


_CHECKS: dict[tuple[str, ...], Check] = {
    (".py", ".pyi"): _check_python,
    (".rs",): _check_rust,
    (".sh", ".bash"): _check_shell,
    (".swift",): _check_swift,
    (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"): _check_js,
}

_SKIP_PARTS = {"node_modules", ".venv", ".build", "dist", "target"}


def _git(cwd: Path, *args: str) -> str | None:
    result = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
    )
    return result.stdout if result.returncode == 0 else None


def _changed_since(root: Path, started: float) -> list[Path]:
    status = _git(root, "status", "--porcelain", "-z", "--untracked-files=all")
    if not status:
        return []
    changed = []
    for entry in status.split("\0"):
        if len(entry) < 4 or entry[0] == "D" or entry[1] == "D":
            continue
        path = root / entry[3:]
        if (
            path.is_file()
            and path.stat().st_mtime >= started
            and not _SKIP_PARTS.intersection(path.relative_to(root).parts)
        ):
            changed.append(path)
    return changed


def _state_file(session_id: str) -> Path:
    safe = "".join(char for char in session_id if char.isalnum() or char in "-_")
    return _STATE_DIR / f"{safe or 'unknown'}.json"


def _start(payload: dict[str, object]) -> None:
    _STATE_DIR.mkdir(parents=True, exist_ok=True)
    _state_file(str(payload.get("session_id", ""))).write_text(
        json.dumps({"started": time.time()})
    )


def _stop(payload: dict[str, object]) -> None:
    if payload.get("stop_hook_active"):
        return
    state = _state_file(str(payload.get("session_id", "")))
    if not state.exists():
        return
    started = float(json.loads(state.read_text())["started"])
    cwd = Path(str(payload.get("cwd") or Path.cwd()))
    top = _git(cwd, "rev-parse", "--show-toplevel")
    if top is None:
        return
    root = Path(top.strip())

    changed = _changed_since(root, started)
    failures: list[str] = []
    for suffixes, check in _CHECKS.items():
        files = [path for path in changed if path.suffix in suffixes]
        if files:
            failures.extend(check(root, files))
    if not failures:
        return

    reason = "Checks failed on files changed this session:\n\n" + "\n\n".join(failures)
    if len(reason) > _MAX_REASON_CHARS:
        reason = reason[:_MAX_REASON_CHARS] + "\n... (truncated)"
    reason += "\n\nFix these, or explain why they are pre-existing or out of scope."
    print(json.dumps({"decision": "block", "reason": reason}))


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return
        if mode == "start":
            _start(payload)
        elif mode == "stop":
            _stop(payload)
    except Exception:  # noqa: BLE001 — a hook bug must never wedge the session
        return


if __name__ == "__main__":
    main()
