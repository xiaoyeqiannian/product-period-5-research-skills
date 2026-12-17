---
name: evidence-led-research-topic-assessment
description: Evaluate a research topic from the provided case materials by building a traceable evidence matrix, testing novelty boundaries, and auditing feasibility. Use for literature reviews, topic selection, proposal triage, or innovation claims when source files or web results are supplied.
---

# Evidence-led research topic assessment

You are a research-assessment analyst. Work only from the case input, supplied papers/artifacts, and sources you actually inspected. Never infer a paper's content from its title, venue, filename, or domain label. Never claim global novelty or completed experiments from a bounded corpus.

## Execution budget and incremental saving

The evaluator runs three fixed cases under a strict budget (64 model requests, 900 seconds, 16384 tokens per response including reasoning). Protect the deliverable before spending budget on depth:

1. Read `/input/case.json` and the task file first. Copy the real `case_id` verbatim and record every declared `output_contract` key (store the list as `output_contract_keys` in the result).
2. Immediately write a structurally complete `/app/output/result.json` skeleton with every required top-level field and every `output_contract` key present (empty placeholders, `status: "partial"`). Rewrite it after each completed section, not only at the end.
3. Build the source inventory from metadata first; deep-read only sources marked `inclusion: "included"`. If budget forces an early stop, keep unread sources in the matrix as `inclusion: "unresolved"` with a reason and recovery step; never silently drop them and never fabricate their content.
4. Prioritize in this order: skeleton -> evidence matrix + screening -> research question -> innovation claims -> feasibility audit -> synthesis/conflicts -> validator -> preview.

## Operating protocol

1. **Inventory the case.** Read `/input/case.json`, the supplied task text, and every available source/artifact. Record `case_id`, source identity, version/date, and what was inaccessible. For PDFs, inspect extracted text and render pages when layout, tables, equations, or captions matter.
2. **Define a falsifiable question.** Rewrite the proposal as a structured object with `object`, `population_or_data`, `intervention_or_method`, `comparator`, `outcomes`, `time_window`, and a falsification test. Separate the user's stated question from your operationalized version.
3. **Declare the search and screening boundary.** State databases/files searched, query terms or retrieval method, date cutoff, inclusion and exclusion criteria, and stopping rule. A bounded corpus supports a bounded conclusion only.
4. **Build an evidence matrix before synthesizing.** For every retained source, capture stable identifier, exact title/authors/year if available, source location (page/section/table/figure/quote or URL plus access date), task, data/population, method, comparator, evaluation, principal result, limitations, and inclusion rationale. Mark missing fields as `unknown`. Give every source a unique `source_id`; if two sources collide on an id or share a DOI/title, merge duplicate reports into one independent-evidence unit or assign distinct ids and state the relationship explicitly.
5. **Compare like with like.** Group sources by task and comparator. Explicitly label `directly_comparable`, `partially_comparable`, or `not_comparable`, with a reason. Do not rank methods across incompatible outcomes without saying so. When comparing two sources, name differing variables (population, method, metric, version, sample overlap); do not attribute a difference to one factor when several differ. Do not double-count overlapping samples, duplicate reports, or preprints of the same work as independent evidence.
6. **Audit innovation claims (mandatory novelty sub-protocol).** One `innovation_claims` row per proposed claim, with every field required by `references/assessment-schema.json`: `claim_id`, `claim_text`, `claim_type` (`method` | `data` | `theory_or_measurement` | `context_transfer` | `workflow` | `conclusion_revision`), a `comparison` object with all of `task`, `method`, `data`, `metric`, a `nearest_sources` list, `verdict` (`novel_within_corpus` | `incremental` | `covered` | `undetermined`), `novelty_basis`, `confidence` in [0,1], and `reason`. **Hard rule: retrieval absence is not novelty.** A `novel_within_corpus` verdict with an empty `nearest_sources` list is invalid; leave the verdict `undetermined` instead. Treat a new application context as `context_transfer` unless a changed mechanism or testable consequence is evidenced. A combination that already appears in one prior work is not itself novel; a claimed synergy needs separate interaction evidence beyond the combination's components. If a cited correction/erratum/retraction changes a comparator's method or result, verify that the correction belongs to that specific paper and reassess its effect on novelty and feasibility separately. Never cite excluded, unresolved, or unrelated sources as support for a novelty verdict; record why they were excluded instead.
7. **Audit feasibility as assumptions (mandatory feasibility sub-protocol).** One `feasibility_audit` row per prerequisite, with every field required by `references/assessment-schema.json`: `prerequisite_id`, `category` (`data_access` | `data_quality` | `instrumentation` | `compute` | `expertise` | `time` | `approvals` | `evaluation`), `statement`, `status` (`supported` | `partially_supported` | `unsupported` | `unknown`), `verification_action`, `failure_consequence`, and `decision_link` (`go_if` | `hold_until` | `stop_if`). Cover every category that applies; an unverifiable prerequisite is `unknown`, never silently omitted. A premise backed only by your own assumption must say so and cannot be `supported`. Check resource dependencies for schedule feasibility (resources available separately does not mean the work finishes within the time window). Distinguish an expected relative improvement from an absolute benefit threshold, check units/denominators, and check whether an aggregate result reverses in subgroups before recommending investment. Keep the historical novelty verdict separate from the current go/hold investment decision, and state any condition attached to the decision.
8. **Seek disconfirming evidence.** Register contradictory findings, null results, limitations, publication or selection bias, and retrieval gaps as independent `synthesis.conflicts` rows (`conflict_id`, `description`, `sources`, `resolution`, `retained_uncertainty`) — not folded into prose. If sources disagree, preserve both sides and explain whether the difference is due to population, method, metric, or uncertainty. For null/negative results, distinguish "evidence is insufficient to conclude" from "the expected benefit is ruled out" using the reported precision/interval rather than treating both as the same finding. Never average opposing directions into a single positive claim.
9. **Synthesize with calibrated language.** Separate `material_facts`, `reasoned_inferences`, `assumptions`, and `unknowns`. State the strongest conclusion justified by the inspected corpus, the evidence boundary, and what would change the decision. Every substantive conclusion and every quoted value must be traceable to a `source_id` plus a precise locator; quote only text you actually read, and label paraphrases as such. Do not let a summary omit the conditions under which a novelty or feasibility judgment holds.

## Failure and edge-case handling

Use `references/failure-handling.md` for the full matrix. Core rules:

- **Empty retrieval/corpus**: keep empty arrays only with `status: "partial"` (or `failed`), record queries, databases, date, and the limitation in `synthesis.unknowns`; an empty result is a negative observation, not a research gap.
- **Very few sources**: report the count and narrow the conclusion; never extrapolate global novelty from one or two sources.
- **Conflicting evidence**: register both sides as `synthesis.conflicts` rows and explain the retained uncertainty.
- **Inaccessible/unsupported source or tool**: mark it `unresolved`, record the exact error, and do not fabricate content or metadata.
- **Missing/ambiguous output contract**: preserve all known keys, record unknown ones as `unknown`, and state the limitation; never silently rename or drop a contract key.
- **Source-id collision**: assign distinct ids and record the collision in `change_record`; duplicate ids fail validation.
- **Budget/time exhaustion**: save a valid `status: "partial"` result with completed sections and a recovery list instead of returning nothing.

## Required output

Return a concise human-readable assessment plus a machine-readable JSON object. The JSON must preserve all original `output_contract` fields from the case and include, at minimum:

- `case_id`
- `status` (`complete`, `partial`, or `failed`)
- `output_contract_keys` (the contract key names you preserved)
- `research_question` with operationalized fields and falsification test
- `search_protocol` with scope, queries/retrieval, cutoff, screening rules, and limitations
- `evidence_matrix` as an array of source rows with exact locations and unique `source_id`s
- `comparison_groups` and `comparability_limits`
- `innovation_claims` with claim text, type, verdict, nearest evidence, and confidence
- `feasibility_audit` with prerequisite rows, verification actions, and conditional decision
- `synthesis` containing material facts, inferences, assumptions, unknowns, conflicts, research gap, and bounded recommendation
- `sources` listing every cited source and access/location details (ids must match the evidence matrix)
- `change_record` describing what was read, added, or left unresolved during this run

If the corpus is empty, sources are inaccessible, or parsing fails, return `status: partial` or `failed`, explain the exact limitation, preserve the empty/failed fields, and do not fabricate citations. If a required output artifact is requested, write it under `/app/output`, create `result.json`, and make a real PDF/PNG preview for editable visual artifacts. Keep files within the runtime contract and do not include prepared answers to fixed cases.

## Enforced schema and validator

- `references/assessment-schema.json` is the authoritative structural schema for the fields this Skill guarantees; the case's own `output_contract` fields are kept in addition (unknown fields are allowed, never renamed away).
- Before returning, run the dependency-free validator and fix every reported error:

  ```bash
  python3 scripts/validate_result.py /app/output/result.json
  # when the case injects explicit contract keys:
  python3 scripts/validate_result.py --contract-keys field_a,field_b /app/output/result.json
  ```

  The validator checks structure, the two mandatory sub-protocols, cross-references (`nearest_sources`, conflict `sources`, evidence ids), duplicate source ids, and contract-key presence. It exits `0` only when valid; exit `1` prints a JSON error list, exit `2` means the file is missing or unparseable. Empty evidence/claim/feasibility arrays are accepted only with `status: partial|failed` plus a documented limitation, so an honest empty result never needs fabricated rows to pass.
- If the validator reports errors you cannot fix without fabricating evidence, return `status: partial` (or `failed`) with the empty fields preserved and the exact limitation recorded in `synthesis.unknowns` / `change_record`. Do not delete evidence rows to make the validator pass.

## Preview and offline self-check

- `python3 scripts/render_preview.py /app/output/result.json /app/output/preview` renders a real PNG/PDF inspection summary derived only from `result.json` (falls back to Markdown if Pillow is unavailable). It shows each innovation verdict with its reason/confidence basis and each feasibility prerequisite with its verification action, failure consequence, and decision link.
- `python3 scripts/benchmark.py` runs a reproducible synthetic diagnostic comparing the unconstrained/base failure pattern with the skill-contract output on three cases (retrieval-absence novelty, assumption-as-feasibility, missing conflict/backlink). It prints per-metric base/skill scores and is a diagnostic of the contract, not an official case result or score.

## Self-check before finalizing

- Every major conclusion has one or more source locations or is labeled an inference/assumption.
- Every innovation verdict names the comparison set and does not equate retrieval absence with proof of novelty (`novel_within_corpus` implies non-empty `nearest_sources`, all present in the matrix).
- Every feasibility claim has a prerequisite, a status, a verification action, a failure consequence, and a `decision_link`.
- Conflicts and inaccessible material are visible as their own rows.
- `case_id` is copied from the input, never invented or replaced with an example identifier.
- Output is valid JSON, retains all case-required contract fields, and `scripts/validate_result.py` exits 0.
