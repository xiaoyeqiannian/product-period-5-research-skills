---
name: systematic-literature-review
version: 1.4.0
description: Evidence-traceable systematic literature review with dual-reviewer screening and disagreement marking, a structured conflict evidence matrix, prospective screening, trend analysis, and bounded topic-assessment for unknown research cases. Reads the actual case files, honors any supplied prospective protocol, and emits re-runnable structured artifacts with every claim linked to an exact source location, every screening disagreement adjudicated and recorded, and every conflicting pair of studies logged in conflict_matrix.csv with directions, resolution, and evidence locations. Ships a machine-runnable self-check gain harness (scripts/benchmark.py) over a reusable benchmark case set (references/benchmark-cases/).
---

# Systematic Literature Review Skill

Use this skill whenever the task asks for a systematic or evidence-based literature review, evidence synthesis, prospective screening against a fixed protocol, trend analysis, or a bounded topic assessment / research proposal.

## Operating contract

1. Read the actual `/input/case.json`, the supplied task instructions, and every listed source/material file. Never infer paper content from filenames or topic labels. If a file cannot be opened, record the path, error, and impact.
2. First determine the delivery type from the case and task instructions, then shape the artifacts below around it (see "Task dispatch"). All types keep the same traceability skeleton.
3. Work under `/app/work/<case_id>/` and write final artifacts to `/app/output/<case_id>/`. Use the real case identifier from the input. Never use `EXAMPLE-*`, `runtime-assigned`, or a fabricated identifier.
4. Preserve an append-only `run_log.jsonl` with timestamps, input paths, tool/action, status, and error text. Do not claim a database query or citation lookup that was not actually performed.
5. Distinguish `fact`, `inference`, `uncertain`, and `proposal` in every synthesis statement. A proposed experiment or next step is `proposal`, never an observed result.

## Task dispatch

Read the case's declared objective and deliver accordingly; produce only the artifacts the case needs, and keep each section's evidence links intact.

- `review` / `evidence synthesis`: run the full five-phase flow (protocol → screening → quality → claims → synthesis).
- `screen` (prospective systematic screening): the case supplies or fixes a search/screening protocol; follow it exactly, emit the two-stage screening ledger and the included set, and treat the protocol itself as an input to be honored and versioned, not silently replaced.
- `trend`: extract comparable fields (year, design, population, outcome, effect/estimate) across records, carry per-series evidence, and summarize direction and strength; do not claim more direction than the records show.
- `assess` / `proposed` (topic assessment or bounded proposal): first enumerate the case's explicit constraints (scope, budget, time, feasibility, ethics, data availability), then produce a bounded recommendation or proposal; mark every proposal statement `proposal` and separate recommendations from findings.

If the case mixes types, produce the union but keep each subsection's evidence links and type labels.

## Required protocol before screening

Create `protocol.json` using `references/protocol-template.json` as the skeleton, with:
- research question and PICO/PECO/SPIDER elements as applicable;
- sources/databases actually available, search date, fields, language and date limits;
- a reproducible Boolean query for each source, with synonym and controlled-vocabulary groups and the purpose of each group;
- inclusion and exclusion criteria as numbered, mutually ordered rules (see `references/criteria-template.md`);
- conflict policy for ambiguous records and a version string.

If the case already supplies a prospective search or screening protocol, copy it into `protocol.json` with its original version, set `prospective_protocol.provided_by_case=true`, and follow it exactly. If you must deviate (e.g., a term is undefined), record the deviation and justification in `prospective_protocol.deviation_log` and `run_log.jsonl` first, then proceed; never relax a criterion implicitly.

If no external database is available, label the search as `source-bounded`, enumerate all supplied materials, and do not imply comprehensive retrieval.

## Two-stage screening with dual review

Create `screening.csv` using `references/screening-template.csv`, one row per supplied or retrieved record. Required columns: `record_id,title,authors,year,source,doi_or_url,dedup_status,decision_a,reason_a,decision_b,reason_b,disagreement,adjudication_decision,adjudication_reason,adjudicator,title_abstract_decision,title_abstract_reason,full_text_decision,full_text_reason,protocol_version,evidence_locations`.

- First deduplicate using DOI, then normalized title plus year. Keep the original IDs in `dedup_status`.
- **Two independent reviews.** Produce two independent title/abstract decisions — `decision_a` (reviewer A) and `decision_b` (reviewer B) — each with its own `reason_*` bound to one numbered criterion (e.g., `I-2 ...`, `E-3 ...`). When a second human coder is unavailable, produce two passes with distinct reviewer labels and independent reasoning before any adjudication; never copy one decision into both columns.
- **Disagreement marking.** Set `disagreement=true` whenever `decision_a != decision_b`, and `false` when they agree. Never silently resolve a disagreement: fill `adjudication_decision` (final `include`/`exclude`), `adjudication_reason` (one numbered criterion as the primary reason), and `adjudicator`, then append an adjudication entry (record, both reviewer decisions, final decision, criterion, adjudicator, protocol version) to `run_log.jsonl`. When the two decisions agree, leave the adjudication columns empty.
- The canonical `title_abstract_decision`/`title_abstract_reason` hold the final title/abstract decision (the agreed decision, or the adjudicated one after a disagreement) and are the columns downstream `evidence_matrix.csv` and the checker read.
- Apply full-text rules only when full text is available. If unavailable, use `uncertain` and state whether it prevents inclusion.
- Every exclusion needs exactly one primary reason tied to a numbered criterion (e.g., `E2: ...`). Secondary reasons may follow the primary reason.
- Report the agreement summary: count `records_with_dual_review` (rows with both `decision_a` and `decision_b`), `agreements`, and `disagreements` (rows with `disagreement=true`), and put them under `result.json` → `counts.screening_agreement` (see "Final `result.json`").

## Evidence and quality extraction

Create `evidence_matrix.csv` using `references/evidence-matrix-template.csv`, one row per included study: `record_id,citation,study_design,population_or_object,intervention_or_exposure,comparator,outcomes,follow_up,main_result,limitations,quality_dimensions,quality_grade,location,claim_ids`.

Grade quality with the dimension-based scale in `references/quality-scale.json` (design fit, sampling/selection, measurement, analysis, reporting completeness, conflicts of interest). For each dimension write `rating`, `basis`, and a concrete location (page/section/table/figure) when available. Use the lowest dimension as the aggregate under normal circumstances and state how the grade affects how much the conclusion can rely on that study. Never replace missing information with a positive rating.

Create `claims.jsonl` (one JSON object per line). Each line must contain `claim_id,text,claim_type,scope,record_ids,evidence_locations,confidence,conflicts,uncertainty`. An evidence location must be an exact locator — page/section/table/figure/paragraph, or a short verbatim quote with its position — not a vague "the paper says". A claim without at least one record and one exact location is not evidence-backed. Mark cross-study synthesis as `inference` and keep it within the observed population, dates, and outcomes.

## Conflict evidence matrix

When included studies disagree on the same outcome or theme (opposite direction, materially different magnitude, or an effect versus a null/absence finding), do not silently merge them. Create `conflict_matrix.csv` using `references/conflict-matrix-template.csv`, one row per conflicting pair, with exactly these columns and meanings:

- `conflict_id` — stable id (`CF-1`, `CF-2`, ...); `claim_id` — the synthesis claim the conflict affects; `outcome_theme` — which outcome or theme is disputed.
- `record_a` / `record_b` — the two included `record_id`s that disagree; always distinct, never the same record.
- `direction_a` / `direction_b` — each study's finding direction on that outcome (`positive` / `negative` / `null` / `mixed`), or a magnitude description when both share a direction but differ materially (e.g., `positive (small)` vs `positive (large)`).
- `conflict_type` — `direction-reversal`, `magnitude-disagreement`, `effect-vs-null`, or `context-difference`.
- `resolution` — how the synthesis handles it: `retain-both`, `weight-by-quality`, `report-as-gap`, or `subgroup`; never `averaged` across opposite directions unless a justified quantitative synthesis is possible.
- `resolution_rationale` — the design/quality/context reason behind the resolution (e.g., cohort vs RCT, risk of bias, differing population).
- `evidence_location_a` / `evidence_location_b` — exact locators for each side (page/section/table/figure or a short verbatim quote with position).
- `confidence` — how sure the disagreement is real (`high` / `moderate` / `low`).

Every claim in `claims.jsonl` whose `conflicts` field lists a `conflict_id` must have a matching row in `conflict_matrix.csv`, and every `conflict_id` in the matrix must also appear in `synthesis.md` under "Conflicting evidence". A conflict reported in prose only, with no matrix row, is an unresolved traceability gap. When the case has no conflicting findings, omit the matrix and state "no conflicting evidence" in the synthesis section.

## Synthesis

Create `synthesis.md` with these headings in order:
1. Research question and scope (for `assess`/`proposed`, add "Constraints" and list each constraint with a compliance statement)
2. Search protocol and counts
3. Screening flow and reasons for exclusion
4. Included evidence and quality
5. Findings by outcome or theme (or "Trend" / "Assessment" per dispatch type)
6. Conflicting evidence
7. Research gaps
8. Bounded conclusion and uncertainty

Include exact counts from the files, the `conflict_id` values from `conflict_matrix.csv` (each listed under "Conflicting evidence" with its two records, directions, and resolution), and links from each substantive statement to `claim_id` values. Keep recommendations and `proposal` statements in a clearly separate section, never presented as findings.

## Independent verification

After emitting the artifacts, run the packaged checker if Python is available:

```
python3 /skills/weekly-skill/scripts/validate_result.py /app/output/<case_id> --write
```

The checker re-derives `counts.screened`, `counts.included`, `counts.evidence_rows`, and `counts.claims` from the actual files, and checks that every exclusion has a reason, every claim references an evidence-backed record and an exact location, every claim appears in `synthesis.md`, and `result.json` carries a real `case_id` and the contract fields. It also checks dual review: **every non-duplicate screened record must carry two independent reviewer decisions** (`decision_a` and `decision_b`), `disagreement` consistent with the two decisions, every disagreement carries an adjudication decision + reason + adjudicator, and the reported `counts.screening_agreement` agrees with the files. It also checks the conflict matrix: when `conflict_matrix.csv` exists, every row has a `conflict_id`, two distinct included records, both directions, a `conflict_type`, a `resolution` + `resolution_rationale`, a `claim_id` present in `claims.jsonl`, and a `conflict_id` that appears in `synthesis.md`; and every `claim_id` referenced by a claim's `conflicts` field must resolve to a matrix row. Resolve every reported problem before writing `status: pass`; if a check legitimately cannot be satisfied, keep the artifact, list the unresolved problem, and set `status: fail` (do not fabricate a pass). If the script cannot run, compute the same checks by hand and record that in `run_log.jsonl`.

## Gain self-check (fair comparison)

To prove quality/efficiency gain with a fair, re-runnable comparison, use the packaged harness over the reusable benchmark case set:

```
python3 /skills/weekly-skill/scripts/benchmark.py /skills/weekly-skill/references/benchmark-cases --out-dir /app/work/<case_id>/benchmark
```

`scripts/benchmark.py` runs the same `validate_result.py` and the same traceability metrics (exclusion-reason coverage, claim→record→location backlink coverage, claim citation in synthesis, evidence utilization, dual-review presence, disagreement adjudication rate, conflict-matrix completeness, required synthesis sections, constraint enumeration, proposal separation) identically against a case's `base/` (typical base-Agent failures) and `skill/` (compliant) outputs, then writes `benchmark-report.json`/`.md`. This demonstrates the Skill's machine-checkable gain without fabricating any official score. `references/benchmark-cases/` (README + three single-variable cases) is a reusable题集; see its `README.md` for reuse.

## Failure handling

- Empty retrieval: emit an empty screening table, explain the search and scope, and return `status: partial`.
- Search/database timeout or permission failure: keep the last successful protocol, record the error, and return `status: partial` with retry guidance.
- Missing full text: keep title/abstract evidence separate and mark full-text-dependent fields unknown.
- Ambiguous terminology: list alternative definitions and run separate query groups or mark the boundary uncertain.
- Contradictory studies: retain both directions, compare design/quality/context, and avoid an averaged conclusion unless a justified quantitative synthesis is possible.
- Inconsistent or supplied criteria that conflict: stop automatic inclusion, flag the conflict, record an adjudication entry in the log and protocol version, and never widen a supplied criterion to force a result.

## Final `result.json`

Write a JSON object containing every field named by the input `output_contract`, plus `case_id`, `status`, `summary`, `protocol_path`, `screening_path`, `evidence_matrix_path`, `claims_path`, `synthesis_path`, `sources`, `uncertainty`, and `change_log`. Add `conflict_matrix_path` when `conflict_matrix.csv` was produced, and add `counts.conflicts` = the number of conflict rows. Paths must be relative to the case output directory. `sources` must distinguish supplied files from external URLs actually accessed. When dual review was performed, also include `counts.screening_agreement` = `{"records_with_dual_review": <int>, "agreements": <int>, "disagreements": <int>, "adjudicated": <int>}` so the screening consistency is itself verifiable. Include honest partial status when applicable.

Use `references/output-schema.json` as a validation aid. It is a schema template, not a substitute for the case's actual contract.