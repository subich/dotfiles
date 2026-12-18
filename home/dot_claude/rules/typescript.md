---
paths:
  - "**/*.ts"
  - "**/*.tsx"
  - "**/*.js"
  - "**/*.jsx"
  - "**/*.mjs"
  - "**/*.cjs"
  - "**/package.json"
---

# TypeScript and JavaScript

- Check the runtime first: Node version (`.nvmrc`, `engines`, `mise.toml`),
  browser, or an embedded runtime such as Scriptable. Use only APIs that
  runtime provides.
- Use the repo's package manager and lockfile (`npm ci` when a
  `package-lock.json` exists). Never install packages globally; use
  `npx --yes <tool>@<version>` for one-off tools.
- Use the repo's configured linter and formatter (Biome, ESLint, Prettier).
  Do not add or switch tools.
- Never hand-edit generated files (OpenAPI clients, route trees). Regenerate
  them with the repo's script.

## TypeScript

- Keep `strict` type safety. Do not add `any`, non-null assertions (`!`), or
  `as` casts to silence errors. Narrow with type guards, or use `unknown` at
  boundaries and validate.
- Type external data (API responses, JSON, storage) at the boundary.
- Prefer discriminated unions over optional-field soup for state.
- Validate with the type check (`tsc --noEmit` or the build script), not only
  the bundler.

## Code

- `const` by default, `let` when reassigned, never `var`.
- `async`/`await` with explicit error handling. Never leave a promise
  floating. Use `AbortController` or explicit timeouts on `fetch`.
- Prefer small pure functions and immutable updates.
- ES modules unless the repo uses CommonJS.

## React

- Follow the repo's data-fetching and routing libraries (for example TanStack
  Query and Router). Do not introduce a competing pattern.
- Keep components pure. Put side effects in effects or event handlers with
  cleanup. Derive state instead of duplicating it.
- Stable `key`s for lists. Accessible markup: labels, roles, keyboard support.

## Tests

- Use the repo's runner (Vitest, `node --test`, Playwright).
- Mocks are a last resort (see the global rule). Mock only the network at
  the boundary, and only when the real backend is impractical. Use
  synthetic data, never real accounts.
- Prefer user-visible queries (`getByRole`, `getByLabel`) in UI tests.
