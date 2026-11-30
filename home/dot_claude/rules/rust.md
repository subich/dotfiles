---
paths:
  - "**/*.rs"
  - "**/Cargo.toml"
  - "**/Cargo.lock"
  - "**/rust-toolchain.toml"
---

# Rust

- Follow the repo's pinned toolchain, edition, Cargo config, and feature
  policy. Do not change toolchains casually. Commit `Cargo.lock` for binaries.
- Keep `main` thin. Put testable behavior in library modules.
- Use idiomatic ownership and path types. Avoid unnecessary clones and string
  paths; do not add clones or shared state as a shortcut around the borrow
  checker.
- Return contextual errors instead of discarding causes. Avoid `unwrap` and
  `expect` on fallible production paths; reserve panics for documented
  invariants.
- Bound concurrency, never block an async runtime, keep lock scopes short, and
  avoid holding locks across `.await`.
- Keep secrets out of source, diagnostics, and derived `Debug` output.
- Validate with `cargo fmt --check`,
  `cargo clippy --all-targets -- -D warnings`, targeted `cargo test`, and a
  build.
- Never `cargo publish` without explicit approval.
