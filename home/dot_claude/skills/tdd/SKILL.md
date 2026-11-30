---
name: tdd
description: Red-green-refactor test-driven development. Use when implementing a new feature, adding business logic, fixing a bug that changes behavior, or when I say "TDD", "write a test first", "test-driven", "red green refactor", or "failing test". Not for config changes, docs, refactoring already-tested code, or exploratory spikes.
---

# Test-Driven Development

Follow the red-green-refactor cycle.

1. **Red.** Write one failing test that defines the expected behavior. Run it.
   Confirm it fails for the right reason.
2. **Green.** Write the minimum production code that makes it pass. Nothing
   more.
3. **Refactor.** Remove duplication and improve clarity. All tests still pass.

Repeat for each behavior increment.

## Rules

- One behavior and one test per cycle. Finish a cycle before starting the
  next. Do not write several test functions in one edit.
- Run the tests after every change: red, green, and refactor.
- Prefer unit tests at the function or method level.
- In green, write the simplest code that passes. Do not anticipate later
  tests; let the next failing test drive it.
- A test that passes immediately tests nothing new. Reconsider it.
- For a bug, first write a test that reproduces it, then fix.
- If existing tests break in green, the new code has side effects. Fix the
  design, not the old tests.
- Drive through cycles autonomously unless I ask for step-by-step.
- When the requested behavior is complete, stop and present the tests and
  implementation for review.

## When TDD does not apply

- Internal refactors where behavior is unchanged and already covered.
- Configuration, documentation, infrastructure.
- Generated code.
- Adding coverage to existing code.
- Spikes (throw the code away, then TDD the real implementation).
