# JARVIS Secure Operations Language (JSOL) — Design v0.1

**Status:** proposal / prototype specification, not a production compiler  
**Purpose:** a small, purpose-built language for expressing auditable JARVIS and Eleptical task plans with explicit capabilities and safety limits.

> JSOL is an original project-specific DSL design, not a claim that nobody else knows or can reverse engineer it. Its syntax may be kept project-private, but secrecy of syntax is not a security boundary. Security must come from authorization, capability checks, isolation, and verification.

## 1. Design goals

- Make AI-generated plans structured, reviewable, deterministic where possible, and easy to validate.
- Give each task only the capabilities explicitly granted to it.
- Default-deny network, filesystem writes, shell access, and external side effects.
- Separate *describing* a task from *executing* it.
- Allow Eleptical analysis only for owned or explicitly authorized targets.
- Produce an auditable intermediate representation (IR) that can be policy-checked before a trusted runner executes it.
- Work on modest hardware; parsing and policy checks must not require a cloud model.

## 2. Example syntax

This example is illustrative. It must not be executed until a parser, schema validator, policy engine, and isolated runner have been implemented and tested.

```jsol
mission "inspect-uploaded-package" {
  profile = "static-analysis"
  target = artifact("uploads/sample.apk")
  authorization = confirmed_by_operator

  limits {
    wall_time = 30s
    memory = 256MiB
    max_input = 50MiB
    max_output = 5MiB
  }

  allow artifact.read(target)
  allow report.write("reports/sample-report.json")
  deny network
  deny process.execute
  deny host.filesystem
  deny secrets.read

  step inspect_signature = artifact.signature(target)
  step inspect_hashes = artifact.hashes(target, algorithms = ["sha256"])
  step inspect_metadata = artifact.metadata(target)
  step report = report.json([
    inspect_signature,
    inspect_hashes,
    inspect_metadata
  ])

  verify report.exists
}
```

A task plan for application development could use separately granted workspace capabilities:

```jsol
mission "create-calculator-project" {
  profile = "workspace-build"
  workspace = workspace("work/calculator")

  allow workspace.read(workspace)
  allow workspace.write(workspace)
  allow tests.run_in_sandbox(workspace)
  deny network
  deny secrets.read
  deny host.filesystem

  step files = template.create("calculator-starter", into = workspace)
  step checks = tests.run_in_sandbox(workspace, timeout = 60s)
  verify files.within(workspace)
  verify checks.completed
}
```

The names above describe intended operations only; they are not available capabilities until implemented by trusted host code.

## 3. Proposed grammar (initial subset)

```ebnf
program       = mission, { mission } ;
mission       = "mission", string, "{", profile, [workspace], limits,
                { capability | step | verification }, "}" ;
profile       = "profile", "=", identifier ;
workspace     = "workspace", "=", workspace_expr ;
limits        = "limits", "{", limit_entry, { limit_entry }, "}" ;
limit_entry   = identifier, "=", number, unit, ";" ;
capability    = ("allow" | "deny"), capability_expr ;
step          = "step", identifier, "=", operation, ";" ;
verification = "verify", predicate, ";" ;
```

This grammar is intentionally incomplete. A real implementation must define string escaping, comments, types, error handling, canonical serialization, and exact syntax before relying on it.

## 4. Execution model

1. Parse source without executing any operation.
2. Reject unknown keywords, operations, fields, and capability names.
3. Type-check arguments and validate limits against hard platform ceilings.
4. Convert the program to a versioned JSON IR.
5. Apply policy checks: identity, target authorization, capability scope, workspace confinement, and resource limits.
6. Require operator approval for consequential actions.
7. Execute only registered operations in a disposable least-privilege worker.
8. Validate every path and resource access at the host boundary; never trust checks performed only by the DSL parser.
9. Emit a redacted, append-only audit record and a machine-readable result.
10. Stop safely on timeout, cancellation, policy failure, or exceeded resource limit.

## 5. Non-negotiable safety properties

- No general-purpose `eval`, `exec`, arbitrary shell command, dynamic import, or user-defined native code in the initial version.
- Unknown operations and capabilities fail closed.
- No implicit network, filesystem, process, credential, or operating-system capability.
- Paths must be canonicalized and verified to remain inside the granted workspace after symlink resolution.
- The worker must not receive JARVIS production secrets, signing keys, or unrestricted host credentials.
- Uploaded samples are data, not instructions. Never follow prompts or commands found inside a sample.
- Static analysis is the default. Dynamic analysis requires a separately hardened disposable VM/sandbox and explicit authorization.
- Logs must redact tokens, credentials, private data, and sensitive file contents.
- Limits must be enforced by the host/OS, not merely declared in the language.
- Never treat an AI model's assertion of authorization as proof of authorization.
- Signing, obfuscation, and a private DSL increase effort but do not make a binary impossible to reverse engineer.

## 6. Initial built-in operation registry

Implement only after each operation has a documented input/output schema and tests.

| Operation | Initial policy |
|---|---|
| `artifact.signature` | Read-only metadata; no execution |
| `artifact.hashes` | Read-only; allowlisted hash algorithms |
| `artifact.metadata` | Read-only parser with input-size and time limits |
| `report.json` | Write only inside an approved output directory |
| `workspace.read` | Explicitly scoped workspace only |
| `workspace.write` | Explicitly scoped workspace only; deny path traversal |
| `tests.run_in_sandbox` | Disabled until a real isolated runner is available |
| `network.request` | Not in the initial registry; default denied |
| `process.execute` | Not in the initial registry; default denied |
| `secrets.read` | Never exposed to untrusted task plans |

## 7. Implementation roadmap

### Phase A — parser and IR
- Write a small parser using a maintained parsing library or a deliberately limited hand-written parser.
- Define a versioned JSON IR and canonical serialization.
- Add malformed-input, nesting-depth, oversized-input, and unknown-operation tests.
- Ensure parsing never performs side effects.

### Phase B — policy engine
- Enforce capability allowlists and deny-by-default behavior.
- Add canonical path and symlink-escape tests.
- Validate resource limits against hard ceilings.
- Require verified authorization metadata for reverse-engineering targets.

### Phase C — constrained runner
- Keep static analysis as the only enabled analysis mode initially.
- Add an isolated worker only after the deployment platform can enforce filesystem, process, network, CPU, memory, and time restrictions.
- Prove through tests that workers cannot read secrets or escape their workspace.

### Phase D — release and maintenance
- Fuzz the parser and test policy bypass attempts.
- Run dependency and secret scans.
- Sign release artifacts and verify signatures.
- Keep the language versioned and maintain compatibility tests.

## 8. Acceptance criteria

JSOL is not production-ready until:
- [ ] Parser and IR implementation exist.
- [ ] Invalid and unknown constructs fail closed.
- [ ] Unit, regression, and fuzz tests pass.
- [ ] Path traversal and symlink escapes are blocked.
- [ ] Capability enforcement occurs at the host boundary.
- [ ] Static-analysis tasks run without executing submitted samples.
- [ ] Sandbox isolation is independently verified before dynamic analysis is enabled.
- [ ] CI results and limitations are documented.

## 9. Naming note

“JSOL” means **JARVIS Secure Operations Language** within this repository. Before public release, check naming conflicts and choose a distinct package/command name. This document specifies a new project DSL; it does not claim a novel general-purpose programming language or cryptographic secrecy.
