# JARVIS Capability Language (JCL) — Proposal

Status: design proposal; not yet a production language or security boundary.
Version: 0.1

## Purpose

JCL is a small, declarative policy language proposed for describing what a JARVIS/Eleptical task is allowed to do. It is intentionally **not** a general-purpose programming language and must not be used to execute arbitrary code. Its first purpose is to make permissions reviewable and machine-checkable before an agent runs a task.

This is a new project-specific design, not a claim of discovering a language unknown to the world. A private syntax is not encryption and does not stop reverse engineering by itself.

## Design goals

- Default deny: capabilities are unavailable unless explicitly granted.
- Human-reviewable: a reviewer can understand each capability grant.
- Deterministic parsing: reject unknown keywords, duplicate keys, malformed values, and unsupported versions.
- No shell, eval, dynamic imports, arbitrary filesystem paths, or network access in the language itself.
- Least privilege, bounded resource use, explicit approval for side effects.
- The policy evaluator must run in trusted application code and enforce the result server-side; a client-side policy check is never authoritative.

## Example policy

~~~jcl
jcl 0.1

agent "eleptical-analysis" {
  purpose "static analysis of an explicitly authorized sample"

  target {
    authorization required
    mode static_only
    sample_access read_only
  }

  capabilities {
    file_read workspace_only
    network deny
    shell deny
    host_filesystem deny
    production_secrets deny
  }

  limits {
    wall_time_seconds 60
    memory_mb 512
    max_sample_mb 50
    max_output_kb 256
  }

  approval {
    external_side_effects required
    dynamic_execution deny
  }

  audit {
    record_decision true
    redact_secrets true
  }
}
~~~

This is illustrative syntax only. It has no effect until a parser, schema validator, and enforcement layer are implemented and tested.

## Initial grammar sketch

~~~ebnf
document      = "jcl", version, agent_block ;
agent_block   = "agent", string, "{", { declaration }, "}" ;
declaration   = purpose | target | capabilities | limits | approval | audit ;
target        = "target", "{", authorization, mode, sample_access, "}" ;
capabilities  = "capabilities", "{", capability_rule, { capability_rule }, "}" ;
limits        = "limits", "{", limit_rule, { limit_rule }, "}" ;
approval      = "approval", "{", approval_rule, { approval_rule }, "}" ;
audit         = "audit", "{", audit_rule, { audit_rule }, "}" ;
~~~

The grammar is incomplete by design. Implementations must define a strict schema and reject anything not explicitly specified; they must not guess the meaning of unknown syntax.

## Required implementation stages

1. Define a machine-readable schema and a strict parser (no dynamic evaluation or code generation from policy text).
2. Add a canonical normalized representation so equivalent policies hash consistently.
3. Add schema and parser tests: malformed syntax, duplicate directives, unknown capabilities, excessive limits, and policy downgrade attempts.
4. Implement a deny-by-default policy evaluator in trusted code.
5. Enforce workspace-only file access, network denial, time/memory/output limits, and approval gates outside the parser.
6. Add tests proving policy cannot grant production-secret access, escape the workspace, or enable arbitrary shell execution.
7. Add signed policy bundles only if key management and rotation are implemented correctly.
8. Integrate with Eleptical's existing static-analysis workflow only after inspecting its actual execution model and adding isolation tests.

## Security rules

- Parsing JCL is not a sandbox.
- Do not embed credentials, private keys, proprietary prompts, or secrets in JCL files.
- Never allow a JCL file to override server-side authorization or grant itself new privileges.
- Do not execute untrusted samples just because a policy says so.
- Dynamic analysis requires a separate, disposable sandbox with no production credentials, default-deny networking, and explicit authorization.
- Treat policy files and analysis samples as untrusted input.
- Keep audit logs useful but redact secrets and sensitive sample contents.
- Use established cryptography; do not invent a cipher or custom encryption scheme.
- Do not claim code is impossible to reverse engineer. Obfuscation and compilation only raise the cost.

## Acceptance criteria

JCL is not ready for production until:
- The parser and schema are implemented.
- Positive and negative tests pass.
- Enforcement is connected to every relevant tool path, not just the UI.
- Sandbox isolation is independently tested.
- CI checks run on pull requests.
- Documentation clearly identifies supported directives and known limitations.

## Current status

This commit proposes the language design only. It does **not** implement a compiler, parser, runtime, sandbox, obfuscation, signing, or production enforcement.
