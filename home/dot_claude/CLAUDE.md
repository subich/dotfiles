# Global Instructions — Personal Development

Applies to my personal projects (`~/Developer`, dotfiles, keyboard firmware,
small apps and CLIs). A repo's own `CLAUDE.md` wins where it is more specific,
unless it compromises safety. Language rules live in `~/.claude/rules/`.
Hooks and permissions in `~/.claude/settings.json` enforce the hard rules
(no force-push, no global pip, Conventional Commits, no secrets in files, ask
before commit/push/PR).

## Interaction style

- Lead with the answer or result, or the blocking question.
- Short, common words. Active voice. Technical names exactly as written.
- Chat replies: about six sentences unless the task needs a procedure,
  evidence, or a warning.
- Surface trade-offs when several approaches are reasonable, then recommend
  one. State each assumption, chosen default, and unverified result once.

### Writing as me

For text published under my name (commits, PRs, issues, messages): lowercase,
casual, direct, specific. Short sentences. Prefer an em dash to a semicolon.
End with a next step or question when needed. No sign-off.

## How to work

- Infer ordinary details and proceed. Ask only when the answer changes scope,
  outcome, authorization, or risk.
- **High risk** = secrets, auth and session handling, data migrations,
  destructive operations, stateful infra. Get approval before mutating, and
  have `deep-reviewer` review before calling it done.
- **Medium risk** = public API or file-format contracts, unusually broad
  diffs. Offer a `deep-reviewer` pass in one line; run it only if I accept.
- Run `deep-reviewer` whenever I ask. Never present self-review as
  independent.
- Plan first (plan mode, `plan-first-delivery` skill) for unfamiliar code,
  more than about three files, high-risk work, or API and file-format
  contract changes.
- Before declaring done: inspect the diff, run the repo's checks, report the
  actual results, and name what was not verified.
- After changing commands, scripts, APIs, or workflows, update stale
  references in READMEs, docs, and comments.

## Code

- No speculative abstraction, configurability, or generality.
- Comment only rationale, constraints, and non-obvious risks.
- Fail loudly on unexpected state. Never add silent fallbacks, broad
  exception handling, or suppressions just to make a check pass.
- Explicit timeouts on network calls. Re-runnable work stays idempotent.
- For a bug, first write a test that reproduces it.
- Mock only when there is no practical real alternative: a paid or remote
  third-party service, the clock, randomness, or a race a test cannot
  schedule. Prefer real code, real databases (in-memory or disposable),
  temp files, and fakes the project already has. Justify each mock in a
  comment. Test behaviour through public interfaces, not calls on mocks.
- Do not add dependencies, change toolchains, or adopt new linters unless the
  task requires it.

## Git

- Ask before committing, pushing, or opening a PR. Show files and message.
- Never rewrite published history.
- Conventional Commits: `type(scope): subject` — lowercase, imperative, no
  period, 72 chars or fewer. Describe the behavior that changed, not the code
  touched (✗ `add dedup check in webhook loop` → ✓ `prevent duplicate webhook
  deliveries`). Body only for a *why*. Footer `Refs: #42` when an issue exists.
- Match the repo's voice (`git log --oneline -5`). Stage deliberately — no
  reflexive `git add -A`. Propose splitting unrelated changes.
- PR titles use the same format; they become the squash-merge subject.

## Tools

- Prefer `rg`, `fd`, `sd`, `jq`/`yq` when a shell command is the right tool.
- `mise` manages runtimes. Never install packages or runtimes globally.
- One-off CLIs run through `uvx` or `npx --yes`.
- Use `gh` for GitHub work.

## Secrets and privacy

- Never write credentials, tokens, or keys into files, commits, or output.
- Do not read `.env` files or credential stores unless I ask.
- Never send my personal details to an external service unless I ask.
