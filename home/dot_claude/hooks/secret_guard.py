"""PreToolUse guard that blocks writing secrets into files.

Applies to Write, Edit, and MultiEdit. Stdlib only; fails open on malformed
input.
"""

from __future__ import annotations

import json
import re
import sys

_SECRET_PATTERNS = (
    ("private key", re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("GitHub PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("OpenAI/Anthropic-style key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    (
        "client secret",
        re.compile(
            r"\b(?:[A-Z]+_)?CLIENT_SECRET\s*[:=]\s*[\"']?[A-Za-z0-9_-]{24,}",
        ),
    ),
)


def _texts(tool_input: dict[str, object]) -> list[str]:
    texts = [tool_input.get("content"), tool_input.get("new_string")]
    edits = tool_input.get("edits")
    if isinstance(edits, list):
        texts.extend(edit.get("new_string") for edit in edits if isinstance(edit, dict))
    return [text for text in texts if isinstance(text, str)]


def main() -> None:
    try:
        payload = json.load(sys.stdin)
        tool_input = payload["tool_input"]
    except (ValueError, KeyError, TypeError):
        return
    if not isinstance(tool_input, dict):
        return

    for text in _texts(tool_input):
        for label, pattern in _SECRET_PATTERNS:
            if pattern.search(text):
                print(
                    json.dumps(
                        {
                            "hookSpecificOutput": {
                                "hookEventName": "PreToolUse",
                                "permissionDecision": "deny",
                                "permissionDecisionReason": (
                                    f"Content looks like a {label}. Read secrets "
                                    "from the environment or a secret store "
                                    "instead of writing them to files."
                                ),
                            }
                        }
                    )
                )
                return


if __name__ == "__main__":
    main()
