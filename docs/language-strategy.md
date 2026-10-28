# JARVIS / Eleptical Language Strategy

Status: proposal only. Listing a language here does not mean the repository currently implements it.

## Principle

Use the smallest set of languages that solves real requirements. Do not rewrite working components or add a language only for its rating. Every additional runtime increases build, dependency, testing, and security maintenance. Python is suitable for orchestration and AI integrations; Rust is appropriate for security-sensitive or performance-critical components where its ecosystem fits; TypeScript is suitable for the web interface. This division is consistent with common language guidance from the Python and Rust documentation and GitHub's supported-language overview.

## Recommended languages by component

| Language / technology | Priority | Intended role | Add only when |
| --- | --- | --- | --- |
| Python | P0 | Existing AI orchestration, task planning, provider adapters, automation, static-analysis prototypes, tests | Use as the primary backend language where the repository already uses Python |
| TypeScript | P1 | Web UI, dashboard, typed browser/client code | A web client is part of the release |
| HTML and CSS | P1 | Web document structure and presentation | A web interface needs them; normally used with TypeScript |
| SQL | P1 | Persistent task, audit, and configuration data | A relational database is selected; use parameterized queries and migrations |
| Rust | P1 / selective | Memory-safe native components, parsers, bounded file processing, performance-critical code | A measured need justifies a separate native component and the team can test/package it |
| Bash | P1 / platform-specific | Linux/macOS development and CI scripts | A POSIX shell task is needed; keep scripts small and fail safely |
| PowerShell | P1 / platform-specific | Windows administration and build automation | Windows-specific automation is required |
| Kotlin | P2 | Android client | A native Android client is actively being developed |
| Swift | P2 | Native iOS/macOS client | A native Apple client is actively being developed |
| C / C++ | P2 / exceptional | Interoperability with native libraries or measured high-performance needs | No safer, simpler existing library meets the requirement; isolate unsafe/native boundaries |
| Go | Optional alternative | Small network services or portable command-line binaries | There is a clear operational advantage over the existing Python service; do not add alongside Rust without a reason |
| Java / C# | Optional integration | Existing JVM or .NET ecosystem integration | A specific integration requires it |
| JavaScript | Via TypeScript where possible | Browser and Node.js ecosystem compatibility | A dependency or browser environment requires JavaScript directly |
| Lua | Optional plugin scripting | Restricted embedded scripting | A real plugin use case exists and a sandbox is designed and tested |
| SQL / JSON / YAML / TOML | Data formats, not all general-purpose languages | Queries, API data, configuration | Use standard parsers; never evaluate untrusted configuration as code |
| JCL | Experimental DSL | Declarative capability policy for AI tasks | Only after parser, schema validation, deny-by-default evaluator, enforcement hooks, and adversarial tests exist |

## Security and implementation gates

1. Do not add all languages as dependencies just to claim broad language support.
2. Keep the main task engine in the repository's established language until measurements justify a split.
3. Treat JCL as untrusted input. Parsing a policy is not enforcement or a sandbox.
4. No policy file may grant permissions beyond server-side authorization. Default to deny for unknown keys, capabilities, and values.
5. Never execute uploaded samples or generated code on the host. Dynamic analysis, if ever added, needs a separately designed disposable sandbox with no production credentials and default-deny networking.
6. Keep secrets out of source, policy files, logs, test fixtures, and client bundles.
7. Pin and audit dependencies; run tests and static checks for each component; document any skipped checks honestly.
8. Add language-specific CI jobs only when code in that language is present. Do not install unused toolchains in production images.
9. Prefer free and open-source tooling where practical, while checking licenses, platform support, and maintenance status.
10. Do not claim a language or feature is implemented until source code, tests, and build results prove it.

## Suggested rollout

- Phase 1: inventory current repository languages and CI; keep Python as the orchestration baseline.
- Phase 2: add tests and validation around the current task engine and static-analysis boundaries.
- Phase 3: implement JCL parser/schema tests as an isolated module; do not connect it to execution yet.
- Phase 4: add a deny-by-default policy evaluator and prove its decisions with tests.
- Phase 5: integrate policy decisions into existing authorization and execution boundaries; policy must never be the only security control.
- Phase 6: introduce Rust only for a specific isolated component with benchmarks and a maintenance plan.
- Phase 7: add TypeScript and platform-specific clients when those deliverables are scheduled.
- Phase 8: add other languages only for concrete integrations or measured needs.

## Reference material

- Python's general-purpose and automation use cases: https://www.python.org/doc/essays/blurb/
- Rust's safety and systems-programming goals: https://doc.rust-lang.org/book/
- GitHub's supported-language overview: https://docs.github.com/en/get-started/learning-about-github/github-language-support

This document is a planning artifact, not evidence that any listed component is implemented or secure.
