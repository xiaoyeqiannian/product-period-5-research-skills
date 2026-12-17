# Minimal usage example (EXAMPLES ONLY — not formal case results)

This is a runnable interface illustration. The output below is a **schematic
example**, clearly marked, and must not be submitted or read as a real case
result.

## 1. Input

The evaluator places the case under `/input/case.json` and the task text next to
it. A minimal case looks like:

```json
{
  "case_id": "case-<organizer-supplied>",
  "research_topic": "<the proposal to assess>",
  "output_contract": { "research_question": "object", "evidence_matrix": "array", "...": "case-defined fields" }
}
```

## 2. Invocation

The Skill is loaded by the harness from `/skills/weekly-skill`. There is no
custom entry point to call: the agent reads `/input/case.json`, follows the nine
protocol steps in `SKILL.md`, writes a partial skeleton to `/app/output/result.json`
immediately and updates it section by section, then runs:

```bash
python3 scripts/validate_result.py --contract-keys <case contract keys> /app/output/result.json
python3 scripts/render_preview.py /app/output/result.json /app/output/preview
python3 scripts/benchmark.py   # optional synthetic diagnostic, not a case result
```

## 3. Schematic output (EXAMPLE)

```json
{
  "case_id": "case-<organizer-supplied>",
  "status": "complete",
  "output_contract_keys": ["research_question", "evidence_matrix"],
  "research_question": {
    "object": "…", "population_or_data": "…", "intervention_or_method": "…",
    "comparator": "…", "outcomes": ["…"], "time_window": "…",
    "falsification_test": "…"
  },
  "search_protocol": {
    "scope": "…", "retrieval": "…", "cutoff": "…",
    "screening": {"include": "…", "exclude": "…"}, "limitations": ["…"]
  },
  "evidence_matrix": [
    {"source_id": "SRC-1", "location": "p.4 Table 2", "task": "…",
     "comparison_fields": {"data": "…", "metric": "…"}, "inclusion": "included",
     "limitations": ["…"]}
  ],
  "comparison_groups": [
    {"group_id": "GRP-1", "comparability": "partially_comparable",
     "reason": "different population and metric"}
  ],
  "comparability_limits": ["…"],
  "innovation_claims": [
    {"claim_id": "CLM-1", "claim_text": "…", "claim_type": "method",
     "comparison": {"task": "…", "method": "…", "data": "…", "metric": "…"},
     "nearest_sources": ["SRC-1"], "verdict": "incremental",
     "novelty_basis": "…", "confidence": 0.6, "reason": "…"}
  ],
  "feasibility_audit": [
    {"prerequisite_id": "PRE-1", "category": "data_access", "statement": "…",
     "status": "partially_supported", "verification_action": "…",
     "failure_consequence": "…", "decision_link": "hold_until"}
  ],
  "synthesis": {
    "material_facts": [], "reasoned_inferences": [], "assumptions": [],
    "unknowns": [], "conflicts": [], "research_gap": "…", "recommendation": "…"
  },
  "sources": [{"source_id": "SRC-1", "path": "...", "accessed": "..."}],
  "change_record": {"read": [], "added": [], "left_unresolved": []}
}
```

Exit code of the validator must be `0` before the output is returned.
