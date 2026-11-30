---
paths:
  - "**/*.sh"
  - "**/*.bash"
  - "**/*.zsh"
  - "**/Makefile"
  - "**/.githooks/*"
---

# Shell

Shell is glue. When a script grows real control flow, data parsing, or API
work, move it to Python.

- Pick the dialect deliberately. POSIX `sh` (`#!/bin/sh`, `set -eu`) for
  scripts that run in minimal containers. Bash (`#!/usr/bin/env bash`,
  `set -Eeuo pipefail`) for tooling that needs arrays. Never add a bashism to
  a `sh` script.
- Resolve paths from the script's own directory, not the caller's cwd:
  `SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"`
- Add a short header comment: what the script does and how to run it.
- Quote every expansion. Use `"${VAR:-}"` for optional variables, `$(...)`
  never backticks, `--` before user-supplied arguments, `printf` over `echo`
  for arbitrary text.
- Never `eval` a value you did not construct.
- Declare functions before use, use `local` inside functions, end with
  `main "$@"`.
- Validate inputs up front with a usage message. Errors and progress go to
  stderr; stdout is for output another program consumes.
- Use `mktemp` with `trap '...' EXIT` cleanup. Make scripts re-runnable.
- Never echo secrets. Be careful with `set -x`.
- Must pass ShellCheck (`shellcheck` or `uvx shellcheck-py`). Suppress only
  with a scoped `# shellcheck disable=SCxxxx` plus a reason. Format with
  `shfmt` if the repo uses it.
- Makefiles: short delegating targets, `.PHONY` for non-file targets, a `help`
  target.
- Git hooks must be fast and print an actionable message when they block.
