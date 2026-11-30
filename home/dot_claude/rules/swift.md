---
paths:
  - "**/*.swift"
  - "**/Package.swift"
  - "**/*.xcodeproj/**"
  - "**/*.xcworkspace/**"
---

# Swift and SwiftUI

## General

- Check the Swift version, deployment targets, concurrency settings, and
  established patterns before editing. Stay compatible with them.
- Follow the Swift API Design Guidelines: clear at the point of use. Use access
  control intentionally and document public APIs.
- Model absence with optionals. Avoid force unwraps unless an invariant makes
  them demonstrably safe.
- Prefer value types for plain data. Use protocols and generics for real
  variation or testability, not speculation. Avoid needless type erasure.
- Preserve the existing architecture, navigation, dependency injection,
  localization, and preview conventions.

## Concurrency

- Use actors and `@MainActor` to protect shared mutable state, not as a
  substitute for designing ownership.
- Make values that cross concurrency boundaries safely `Sendable`. Do not use
  `@unchecked Sendable`, `nonisolated(unsafe)`, or `Task.detached` to silence
  diagnostics without a concrete invariant and tests.
- Treat cancellation as normal control flow. Do not start work from computed
  properties or other frequently evaluated code.
- Do not enable Swift 6 language mode or stricter checking as unrelated
  cleanup.

## SwiftUI

- Keep `body` declarative and free of side effects. Put async and lifecycle
  work in `.task` or event handlers, cancellation-aware.
- Pick state wrappers by ownership and deployment target: `@State` for
  view-owned state, `@Observable` where supported, `ObservableObject` where
  existing targets require it. Do not modernize wrappers without checking.
- Give dynamic collections stable identity. Keep expensive work out of `body`;
  profile before applying performance workarounds.
- Build accessible UI: meaningful labels, Dynamic Type, no meaning conveyed by
  color alone.

## Validation

- Use Xcode schemes (`xcodebuild test` with a real scheme and destination) for
  apps and `swift test` for packages.
- Use `swift-format` or SwiftLint only when the repo already configures them.
- Never claim a build or test passed unless it ran. If Xcode, an SDK, or a
  simulator is unavailable, say which validation could not run.
