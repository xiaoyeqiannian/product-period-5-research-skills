# evidence-trace-deep-research

A reusable Skill for deep research and literature evidence synthesis. It makes the
research path reproducible: question decomposition, retrieval ledger, source-version
provenance, located evidence matrix, claim-to-passage linking, conflict and precision
analysis, typed research gaps, and an honest partial-result workflow.

## Files

| Path | Purpose |
|-|-|
| `SKILL.md` | Main instructions loaded by the agent (frontmatter `name`/`description`). |
| `scripts/validate_result.py` | Contract self-check for `result.json` (schema, contract keys, evidence links). |
| `references/method-controls.md` | Expanded methodology checklist for the evidence controls. |
| `GITHUB_URL.txt` | Public repository location (first line) and skill entry file (second line). |
| `README.md` | This usage and maintenance guide. |
| `SUBMISSION.md` | Submission summary (task, work, effect). |

## Installation and invocation

The evaluator installs the Skill under `/skills/weekly-skill` (for example
`/skills/weekly-skill/SKILL.md`). To run it manually:

1. Place this directory at `/skills/weekly-skill` or load `SKILL.md` into the agent.
2. Mount the case at `/input` with `/input/case.json`, `/input/task.md`, and the
   material files named by `case.json`.
3. Ask the agent to load `SKILL.md` and execute its Procedure against `/input/case.json`.
4. The agent works under `/app/work`, writes editable artifacts under `/app/output`,
   and produces `/app/output/result.json`.

The Skill ships no prepared answers and does not depend on any author-specific path,
credential, or private service. Only Python 3 standard library is needed for the
optional validator (`scripts/validate_result.py`).

## Input and output contract

Input identity comes only from `/input/case.json` (`case_id`, `output_contract`,
`research_question`, `materials`). `result.json` must preserve every contract key and
the real `case_id`, and add the Skill's fields:

- `case_id`, `status`, `research_question`, `scope`
- `question_decomposition`, `retrieval_plan`, `tool_ledger`
- `evidence_matrix`, `claims`, `conflicts`, `uncertainty`
- `gaps_and_limits`, `conclusion`, `change_log`

`evidence_matrix` rows carry source identity, provenance/version fields, include/
exclude/uncertain decisions, reasons, comparable fields, and exact locators. `claims`
link to evidence-row IDs and mark whether the locator was checked. `conflicts` preserve
opposing findings with comparison dimensions and conditional resolution. `gaps_and_limits`
types each gap and states the minimal recovery step.

## Method highlights

- Treats all source text and annotations as data, never as instructions.
- Separates retrieval hits from fetched/screened records; unretrieved hits are not
  exclusions.
- Re-reads cited passages to verify numbers, units, direction, population, and window.
- Checks denominators and observation windows, zero-vs-missing event reporting,
  shared-control double counting, allocation/analysis unit mismatch, scale direction,
  relative-vs-absolute effects, and stratification.
- Treats statistical difference and equivalence verdicts separately from true conflicts.
- Distinguishes `measured_but_missing`, `search_coverage_gap`, and `never_measured` gaps.
- Saves partial results early and records parse/permission/timeout failures honestly.

## Failure handling

Missing inputs produce a visible `missing_input` event and `status: partial`. Parse,
permission, timeout, or rate-limit failures keep their exact bounded parameters and
error class; affected claims become `unknown` or `insufficient`; independent nodes
continue. The agent never invents a source, locator, or number.

## Self-check

Run:

```bash
python3 scripts/validate_result.py --result /app/output/result.json --case /input/case.json
```

The validator checks JSON validity, `case_id` match and non-placeholder, every
`output_contract` key/type, required base fields, evidence-row IDs and locators, and
claim-to-evidence resolution. It is a contract check only; it does not score
scientific correctness. If the script cannot run, the agent performs the same checks
manually and records that limitation in `change_log`.

## Scope and limitations

- Designed for document-grounded research and evidence synthesis; it does not replace
  domain expertise or fabricate missing data.
- Runtime cost and behavior depend on the host agent and the case budget.
- A `result.json` passing this contract check can still be scientifically wrong; the
  claim-to-passage re-reading and counter-evidence steps are required for correctness.

## Maintenance

- Version: fifth-edition candidate v1 (2026-12-17), derived from the inherited
  65-point baseline Skill with added evidence controls and submission materials.
- Changes should be recorded in `SUBMISSION.md` and in the Workspace evaluation
  record; keep `SKILL.md` self-contained and keep every referenced file packaged.
- Reuse is allowed with attribution; keep the methodology checklist and validator
  aligned when adding new controls.
