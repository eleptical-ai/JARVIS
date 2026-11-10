# Eleptical AGI-oriented cognitive capabilities

## Honest status

This is an engineering scaffold for research toward more general capabilities. It is **not AGI, not superintelligence, and not proof of consciousness or human-level generality**. A general-purpose label does not establish general intelligence.

## Implemented primitives

- **Goal decomposition interface:** accepts a proposed structured plan with at most 12 bounded steps.
- **Planning integrity:** validates unique IDs, dependencies, unknown references, and dependency cycles.
- **Risk-aware agency boundary:** medium/high-risk steps require explicit approval before a caller may treat a plan as ready. The module itself never executes tools or actions.
- **Outcome evaluation record:** stores expected result, observed result, and evidence references, but deliberately marks the result for human review rather than claiming automatic verification.
- **Opt-in episodic outcome memory:** local SQLite storage is disabled unless the caller passes explicit `consent=True`; records are deduplicated by SHA-256.
- **Bounded operation:** task size and plan size are capped; no arbitrary shell, browser, network, self-modification, or credential access.

## Tests

```bash
python -m unittest -v test_eleptical_cognitive_core
python -m py_compile eleptical_cognitive_core.py test_eleptical_cognitive_core.py
```

## Next research milestones

1. Connect the planner to the existing Eleptical router using a strict JSON output contract and schema validation.
2. Add benchmark suites for multi-step reasoning, tool-use accuracy, calibration, multilingual performance, and recovery from failed steps.
3. Add sandboxed tool adapters with per-tool permissions, timeouts, budgets, and human approval.
4. Add memory retrieval with user controls, retention policy, deletion, provenance, and privacy tests.
5. Train and evaluate specialist adapters on reviewed, licensed datasets; publish checkpoint hashes and independently reproducible metrics.
6. Test transfer to unseen tasks and adversarial robustness. Do not claim AGI unless broad independent evaluations support the claim.

## Meaning of SGI

The abbreviation "SGI" is ambiguous. Confirm whether the project means **Super General Intelligence**, **Synthetic General Intelligence**, or another definition before encoding it into architecture or documentation.
