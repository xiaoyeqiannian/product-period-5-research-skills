Use the case's original `output_contract` as the schema authority. Add the required fields listed in SKILL.md without deleting or renaming original fields. Keep evidence rows source-addressable and mark unavailable values as unknown. Record the contract key names you preserved in `output_contract_keys`; the validator checks those keys automatically when present.

Machine-enforced artifacts:

| Artifact | Purpose |
|-|-|
| `references/assessment-schema.json` | Structural schema: generic required fields, evidence/comparison rows, the novelty sub-protocol (`innovation_claims`) and the feasibility sub-protocol (`feasibility_audit`). Case-specific contract fields are additional and are preserved (`additionalProperties: true`). |
| `scripts/validate_result.py` | Dependency-free validator (stdlib only). Exit 0 = valid, 1 = JSON error list, 2 = missing/unparseable. Enforces the hard rule that `novel_within_corpus` requires non-empty `nearest_sources`, checks cross-references (nearest sources, conflict sources, evidence ids), rejects duplicate source ids, and accepts empty evidence/claim/feasibility arrays only for `status: partial|failed` with a documented limitation. |
| `scripts/render_preview.py` | Renders a real PDF/PNG inspection preview from `result.json` (Pillow when available, otherwise Markdown fallback), including each innovation reason/confidence basis and each feasibility verification action/decision link. |
| `scripts/benchmark.py` | Runs a reproducible synthetic diagnostic comparing the unconstrained/base failure pattern with the skill-contract output on three cases; prints per-metric base/skill scores. Diagnostic only, not an official case result. |
| `references/failure-handling.md` | Explicit handling matrix for empty corpus, few sources, conflicts, inaccessible sources, missing contract keys, id collisions, corrections, unit/subgroup traps, schedule dependencies, and budget exhaustion. |

Validate before returning:

```bash
python3 scripts/validate_result.py /app/output/result.json
# explicit case contract keys, when known:
python3 scripts/validate_result.py --contract-keys field_a,field_b /app/output/result.json
```

Never delete evidence rows or downgrade `status` merely to make the validator pass; if a violation cannot be fixed without fabricating evidence, return `status: partial` and record the limitation.
