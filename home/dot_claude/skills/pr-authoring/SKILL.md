---
name: pr-authoring
description: Write a GitHub pull request title and description that a reviewer (or future me) can understand in under two minutes. Use when asked to open a PR, draft or improve a PR description, or prepare finished work for review. Not for reviewing someone else's PR or for making a commit.
---

# Pull Request Authoring

Optimize for reviewer understanding per minute. The issue owns the problem,
the diff shows the code, and CI shows validation. The description covers only
what those cannot: direction, decisions, and risk.

## Before writing

- Read the diff against the target branch (`git diff main...HEAD`), not commit
  messages. Read the linked issue and its comments.
- State only facts from the issue, diff, or me. Never invent rationale,
  alternatives, test results, or measurements. Ask, or mark an open question.
- If the result diverged from the issue, say so in the first lines.
- If the diff touches high-risk areas (see `CLAUDE.md`), run a
  `deep-reviewer` pass first and fix what it finds. For medium-risk diffs,
  offer one. Never mention the review in PR text.

## Title

`type(scope): summary` — it becomes the squash-merge subject. State the
outcome, not files or mechanisms. Avoid "updates" and "cleanup".

## Length

- Low risk: 3 to 6 lines, no headings.
- Medium or high risk: about 250 words at most, using the template.
- Never paste commit lists, file lists, or CI output.

## Template

```
<One sentence: what changes and why it matters.>

**Approach**
- <shape of the solution: boundaries, data flow>

**Decisions**
- <constraint | my choice (challenge welcome) | open question>

**Contracts affected:** <API, schema, config, file format — omit if none>

**Review guide**
- Start: <file or permalink> — <why>
- Focus: <one specific question>

**Risk: low | medium | high.** <likely failure, how it is detected, rollback>

Refs: #<issue>
```

Omit any section that adds nothing. Write in my voice (see `CLAUDE.md`).
Create with `gh pr create --title ... --body-file ...` only after I approve the
text. Keep the description current with the final branch state.
