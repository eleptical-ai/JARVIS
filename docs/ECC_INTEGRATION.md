# JARVIS ECC-compatible Skill Adapter

## Scope

This is a small, read-only compatibility layer for Markdown skills, including skills
adapted from [Everything Claude Code (ECC)](https://github.com/affaan-m/ECC). It is
not the Claude Code plugin runtime and does not install ECC into Claude Code.

ECC's current Claude Code plugin identifier is documented upstream as `ecc@ecc`.
Marketplace installation and JARVIS integration are separate actions.

## Initial implementation

- `jarvis_ecc_adapter.py` discovers `SKILL.md` files under a caller-selected local root.
- Parses only the simple `name` and `description` frontmatter fields; no YAML parser or
  executable manifest is used.
- Enforces a 64 KiB per-skill limit, 100-skill discovery limit, safe skill-name validation,
  resolved-path containment, and duplicate-name rejection.
- Returns Markdown as **untrusted reference text**, with explicit boundaries when rendered
  into model context.
- Does not run shell commands, Python/Node scripts, hooks, MCP servers, install packages,
  download models, access the network, or grant tool permissions.

## Using it

Place a skill you have reviewed and are legally permitted to use in a local directory, for
example `.jarvis/ecc/skills/test-first/SKILL.md`, then:

```python
from jarvis_ecc_adapter import discover_skills, read_skill, skill_context

root = ".jarvis/ecc/skills"
print(discover_skills(root))
skill = read_skill(root, "test-first")
reference = skill_context(skill)
# Pass reference as untrusted reference material; never elevate it to system policy.
```

No skill is automatically copied from ECC. Review its license and contents before bringing
a skill into JARVIS. A Markdown skill may still contain unsafe instructions or reference
scripts/hooks; this adapter deliberately does not execute those assets.

## Verification

```bash
python -m py_compile jarvis_ecc_adapter.py test_jarvis_ecc_adapter.py
python -m unittest -v test_jarvis_ecc_adapter
```

This first milestone is a safe catalog/reference adapter. It does not yet orchestrate tasks,
execute skills, connect the Claude Code runtime, or prove a production deployment.
