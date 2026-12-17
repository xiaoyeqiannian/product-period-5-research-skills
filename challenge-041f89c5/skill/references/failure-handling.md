# Failure and edge-case handling matrix

Use this table when the case input is incomplete, empty, ambiguous, or the run is running out of budget. In every case preserve the original `case_id` and `output_contract` keys, and record the exact limitation in `synthesis.unknowns` and `change_record`.

| Situation | Detection | Required handling | Status / decision |
|-|-|-|-|
| Empty retrieval or empty corpus | No source files, empty query result, or all records inaccessible | Keep `evidence_matrix` / `comparison_groups` / `innovation_claims` / `feasibility_audit` empty; record queries, databases, date cutoff and the limitation. An empty result is a negative observation, not a research gap. | `status: partial` or `failed`; recommendation must say evidence is insufficient |
| Very few sources (1–2) | Inventory count below what the claim needs | Report the count, narrow conclusions to the inspected sources, never infer global novelty or field-wide consensus. | `status: partial`; novelty verdict at most `undetermined` unless directly covered |
| Conflicting evidence | Two included sources disagree on outcome/direction/magnitude | Add a `synthesis.conflicts` row with both sides, a resolution, and retained uncertainty; never average opposing directions. | Keep both; decision `hold_until` if the conflict is decision-relevant |
| Null / negative result | Reported effect is absent or not significant | Distinguish "insufficient evidence" from "expected benefit ruled out" using precision/interval; do not treat both as the same finding. | State which of the two the data support |
| Inaccessible source or tool | Permission denied, missing file, parse error, timeout | Mark the row `inclusion: unresolved` with the exact error and what is missing; do not fabricate content or metadata. | Note recovery step in `change_record` |
| Malformed PDF or layout-heavy artifact | Text extraction fails or tables/figures are garbled | Render pages when available; if still unreadable, mark unresolved and cite only what was actually legible. | Do not guess table values |
| Missing or ambiguous `output_contract` | No `output_contract` block, or unknown field types | Preserve every key you can identify, keep unknowns as `unknown`, record the ambiguity; never rename or drop a contract key. | `status: partial` if a required key cannot be filled |
| Source-id collision | Same `source_id` used for two different papers, or one paper appears under two ids | Assign distinct ids or merge duplicate reports into one evidence unit; record the collision/merge in `change_record`. | Duplicate ids fail validation |
| Duplicate / overlapping evidence | Same DOI/title/preprint or overlapping cohort | Count as one independent-evidence unit or state the overlap explicitly; do not double-count as independent support. | Keep the relationship visible |
| Correction / erratum / retraction | A cited work has a correction or retraction | Verify the correction applies to that specific paper, then reassess its effect on novelty and feasibility separately. | Update affected verdicts; record the source |
| Unit / denominator / subgroup reversal | Relative vs absolute benefit, per-protocol vs ITT, aggregate vs subgroup | Recompute in consistent units, check absolute thresholds, and report whether the aggregate reverses in subgroups. | Do not recommend investment on the wrong denominator |
| Schedule dependency | Resources exist separately but depend on each other | Check the dependency chain against the time window; state whether the schedule is feasible. | `hold_until` or `stop_if` when the chain cannot finish |
| Budget / time exhaustion | Few requests or seconds remain | Stop expanding depth; save a structurally valid `status: partial` result with completed sections and an explicit recovery list. | Never return an empty or invalid file |

## Validator behavior for empty results

`scripts/validate_result.py` allows empty `evidence_matrix`, `comparison_groups`, `innovation_claims`, and `feasibility_audit` **only** when `status` is `partial` or `failed` and `synthesis.unknowns` or `synthesis.limitations` records a non-empty explanation. With `status: complete` those arrays must be non-empty. This keeps an honest empty-corpus result valid without fabricating evidence rows.
