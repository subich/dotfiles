---
name: plan-first-delivery
description: Plan and get approval before writing code for non-trivial work. Use when asked to build, implement, add, refactor, or migrate something that touches unfamiliar code, spans more than about three files, is high risk (secrets, auth, data migration, destructive ops, stateful infra), changes a public API or file-format contract, or when I say "plan this first", "spec this out", or "what's your plan". Not for questions, single obvious edits, config tweaks, or work I explicitly want done directly.
---

# Plan-First Delivery

A bad line of code is one bad line. A bad line of a plan becomes hundreds of
bad lines of code. My attention is worth more on requirements and design than
on the resulting diff.

## When this applies

Plan first when **any** of these hold:

- The relevant code is unfamiliar and its behavior must be established first.
- The change will likely touch more than about three files.
- The work is high risk as defined in `~/.claude/CLAUDE.md`.
- The change alters a public API or file-format contract.
- I ask for a plan.

Otherwise implement directly. Forcing a plan onto small work creates friction.
State in one line which condition triggered planning, so I can override it.

## Mechanism

Use plan mode (`EnterPlanMode`, or I press Shift+Tab). Plan mode is read-only,
so research happens before anything changes.

1. **Research.** Confirm the behavior the design depends on. Delegate broad
   discovery to `Explore` agents to protect the main context.
   Record what you established with file:line evidence. If a conclusion lacks
   evidence, say so and do not build on it.
2. **Requirements.** Define observable acceptance criteria, not a restatement
   of the request. List assumptions and anything unverified.
3. **Design.** Describe the approach, boundaries, data flow, compatibility and
   rollback, and how each requirement will be verified.
4. **Tasks.** Ordered steps, each with outcome, target files, and verification.

Present the plan with `ExitPlanMode` and wait for approval. Do not treat
approval of the requirements as approval of the design.

For high-risk work, have `deep-reviewer` review the plan before presenting it.

For long work, also write the plan to `PLAN.md` in the repo root (not
committed unless I ask) and keep its status current, so a fresh context can
resume from it instead of the transcript.

After approval, work through the tasks without stopping between them unless I
ask. Verification between tasks is normal execution, not a gate.

## Anti-patterns

- Planning and implementing in the same breath with no pause for review. The
  pause is the entire value.
- A design that lists files to edit but never says how the change is verified.
- A plan written as paperwork for a decision already made.
- A full plan for a two-line fix.
