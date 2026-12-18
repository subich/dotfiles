---
paths:
  - "**/*.py"
  - "**/*.pyi"
  - "**/pyproject.toml"
  - "**/uv.lock"
  - "**/requirements*.txt"
---

# Python

## Tooling

- Use `uv` for environments, dependencies, lockfiles, and commands:
  `uv add`, `uv sync`, `uv run pytest`, `uv run python -m <module>`.
- Use `uvx` for one-off tools: `uvx ruff check`, `uvx ruff format`,
  `uvx pyrefly check`.
- Never `pip install` globally or with `--system`. Prefer project-local
  virtual environments.
- Commit `uv.lock`. Keep tool config in `pyproject.toml`, not scattered files.
- Prefer the standard library when it solves the problem cleanly.

## Quality gate

Run what the project has configured, typically:

- `ruff format --check` and `ruff check`
- `pyrefly check` (preferred type checker) when the project uses it
- `pytest`

Do not blanket-disable rules or add broad `# type: ignore`. Scope and justify
each waiver.

## Version and syntax

- Target Python 3.11+ for new code unless `requires-python` says otherwise.
- Use modern syntax only when the declared version supports it.

## Style

- Follow Ruff conventions (88-char lines, trailing commas).
- Type-hint every function signature and non-obvious variables. Use built-in
  generics (`list[str]`), `X | None`, `collections.abc` types in parameters,
  `typing.Self`, `Protocol` over ABCs for shapes, `Literal`/`TypedDict`/`Final`
  where they add safety.
- Avoid `Any`, unsafe casts, and broad `except`. Isolate unavoidable `Any` at a
  boundary with a comment.
- Prefer a functional style: pure functions, immutable data, minimal side
  effects.
- Prefix module-private functions, classes, and constants with `_`.
- Use dataclasses or Pydantic v2 models for structured data, `StrEnum` for
  fixed value sets, `pathlib.Path` over `os.path`, timezone-aware datetimes
  (`datetime.now(tz=UTC)`).
- Never use mutable default arguments.
- f-strings everywhere except `logging`, which uses lazy `%` formatting with a
  module logger (`logging.getLogger(__name__)`). Use `logging`, not `print`,
  for operational output.
- Google-style docstrings on public modules, classes, and functions.

## Robustness

- Explicit timeouts on HTTP clients, DB drivers, and SDK clients.
- Do not discard return values that encode partial failure.
- Never hold a lock across a blocking acquire.
- Handle sentinel values (`0` meaning "unlimited") explicitly instead of
  folding them into `max`/`min`.

## Testing

- `pytest`, files named `test_<module>.py`, functions named `test_<behavior>`.
- Fixtures over inheritance; `@pytest.mark.parametrize` for tables;
  `tmp_path` and `monkeypatch` over ad-hoc setup.
- `pytest.raises(..., match=...)` for errors.
- Mocks are a last resort (see the global rule). Use a real database
  session (SQLite in memory, or a disposable PostgreSQL), `TestClient`, and
  `tmp_path` instead. Mock only external services, at the boundary, and never
  hit real third-party services. Avoid `MagicMock` sessions and
  `assert_called*` checks standing in for observable results.
- Cover the unhappy path. Make each assertion match the test's name.
- Keep tests deterministic: no wall-clock, random, or ordering dependence.
- A regression test must fail when the fix is reverted.
