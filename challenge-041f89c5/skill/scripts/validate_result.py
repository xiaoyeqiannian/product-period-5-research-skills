#!/usr/bin/env python3
"""Validate an assessment result.json before it is returned to the caller.

Usage:
    python3 scripts/validate_result.py /app/output/result.json
    python3 scripts/validate_result.py --contract-keys k1,k2 result.json

Exit code 0 = valid. Exit code 1 = invalid; a JSON error report is printed to
stdout with every violation. Exit code 2 = the file itself is missing/unparseable.

The validator enforces the two mandatory sub-protocols adopted at the round-1
gate:
  * novelty sub-protocol  (REVISE att-44de8178cc)
  * feasibility sub-protocol (REVISE att-a5d9acd338)
plus the generic delivery contract (case_id present and not a placeholder,
status/sources/uncertainty/change_record present, conflicts registered as rows).
It also checks cross-references: nearest_sources, conflict sources and evidence
ids must resolve; duplicate source ids are rejected; empty evidence/claim/
feasibility arrays are accepted only for status partial/failed with a documented
limitation so an honest empty result never needs fabricated rows.
It is intentionally dependency-free (standard library only) so the evaluator can
run it inside the harness without extra installs.

Case-specific output_contract keys are injected at run time and are not known in
advance; pass them explicitly with --contract-keys, or record their names in the
top-level `output_contract_keys` list (checked automatically).
"""
from __future__ import annotations

import json
import re
import sys

PLACEHOLDER_CASE_IDS = {
    "EXAMPLE", "EXAMPLE-1", "EXAMPLE-*", "runtime-assigned", "case-000",
    "TODO", "PLACEHOLDER", "unknown",
}

INNOVATION_TYPES = {
    "method", "data", "theory_or_measurement", "context_transfer",
    "workflow", "conclusion_revision",
}
INNOVATION_VERDICTS = {"novel_within_corpus", "incremental", "covered", "undetermined"}
FEASIBILITY_STATES = {"supported", "partially_supported", "unsupported", "unknown"}
FEASIBILITY_CATEGORIES = {
    "data_access", "data_quality", "instrumentation", "compute", "expertise",
    "time", "approvals", "evaluation",
}
DECISION_LINKS = {"go_if", "hold_until", "stop_if"}
COMPARABILITY = {"directly_comparable", "partially_comparable", "not_comparable"}

REQUIRED_TOP = [
    "case_id", "status", "research_question", "search_protocol",
    "evidence_matrix", "comparison_groups", "comparability_limits",
    "innovation_claims", "feasibility_audit", "synthesis", "sources",
    "change_record",
]


def _is_placeholder_case_id(cid: str) -> bool:
    cid = (cid or "").strip()
    if not cid:
        return True
    if cid in PLACEHOLDER_CASE_IDS:
        return True
    if cid.upper().startswith("EXAMPLE"):
        return True
    return bool(re.fullmatch(r"runtime[-_]assigned|case[-_]?0+", cid, re.I))


def _strip_locator(ref: str) -> str:
    """Accept 'SRC-1' or 'SRC-1@Table 2' or 'SRC-1#p.4' and return the id."""
    if not isinstance(ref, str):
        return ""
    return re.split(r"[@#]", ref.strip(), maxsplit=1)[0].strip()


def _collect_source_ids(data):
    """Return (evidence_ids, declared_ids) with duplicates tracked."""
    evidence_ids = []
    for row in data.get("evidence_matrix") or []:
        if isinstance(row, dict):
            sid = row.get("source_id")
            if isinstance(sid, str) and sid.strip():
                evidence_ids.append(sid.strip())
    declared_ids = []
    for item in data.get("sources") or []:
        if isinstance(item, dict):
            sid = item.get("source_id") or item.get("id") or item.get("name")
            if isinstance(sid, str) and sid.strip():
                declared_ids.append(sid.strip())
        elif isinstance(item, str) and item.strip():
            declared_ids.append(item.strip())
    return evidence_ids, declared_ids


def _documented_limit(data) -> bool:
    syn = data.get("synthesis")
    if isinstance(syn, dict):
        for key in ("unknowns", "limitations"):
            val = syn.get(key)
            if isinstance(val, list) and any(str(v).strip() for v in val):
                return True
            if isinstance(val, str) and val.strip():
                return True
    cr = data.get("change_record")
    if isinstance(cr, dict):
        left = cr.get("left_unresolved")
        if isinstance(left, list) and any(str(v).strip() for v in left):
            return True
        if isinstance(left, str) and left.strip():
            return True
    return False


def validate(data: dict, contract_keys=None):
    errors = []
    warnings = []

    if not isinstance(data, dict):
        return ["top-level JSON must be an object"], warnings

    for key in REQUIRED_TOP:
        if key not in data:
            errors.append(f"missing top-level field: {key}")

    # Contract keys: explicit CLI keys plus output_contract_keys recorded in data.
    keys = list(contract_keys or [])
    declared_contract = data.get("output_contract_keys")
    if isinstance(declared_contract, list):
        for k in declared_contract:
            if isinstance(k, str) and k.strip() and k.strip() not in keys:
                keys.append(k.strip())
    for key in keys:
        if key not in data:
            errors.append(f"missing case output_contract field: {key}")
        elif data.get(key) is None:
            errors.append(f"case output_contract field is null: {key}")

    cid = data.get("case_id")
    if not isinstance(cid, str) or _is_placeholder_case_id(cid):
        errors.append(f"case_id is missing or a placeholder: {cid!r}")

    status = data.get("status")
    if status not in {"complete", "partial", "failed"}:
        errors.append(f"status must be complete|partial|failed, got {status!r}")
    partial_ok = status in {"partial", "failed"} and _documented_limit(data)
    if status in {"partial", "failed"} and not _documented_limit(data):
        warnings.append("status is partial/failed but synthesis.unknowns/limitations and change_record.left_unresolved are empty")

    # research question
    rq = data.get("research_question")
    if not isinstance(rq, dict):
        errors.append("research_question must be an object")
    else:
        for f in ["object", "population_or_data", "intervention_or_method",
                  "comparator", "outcomes", "time_window", "falsification_test"]:
            if not rq.get(f):
                errors.append(f"research_question.{f} is empty")

    # search protocol
    sp = data.get("search_protocol")
    if not isinstance(sp, dict):
        errors.append("search_protocol must be an object")
    else:
        for f in ["scope", "retrieval", "cutoff", "screening", "limitations"]:
            if f not in sp:
                errors.append(f"search_protocol.{f} is missing")

    # evidence matrix
    em = data.get("evidence_matrix")
    if not isinstance(em, list):
        errors.append("evidence_matrix must be an array")
        em = []
    elif not em and not partial_ok:
        errors.append("evidence_matrix must be a non-empty array (empty allowed only for status partial/failed with documented limitation)")
    for i, row in enumerate(em):
        if not isinstance(row, dict):
            errors.append(f"evidence_matrix[{i}] must be an object")
            continue
        for f in ["source_id", "location", "task", "comparison_fields",
                  "inclusion", "limitations"]:
            if row.get(f) in (None, "", [], {}):
                errors.append(f"evidence_matrix[{i}].{f} is empty")
        if row.get("inclusion") not in {"included", "excluded", "unresolved"}:
            errors.append(f"evidence_matrix[{i}].inclusion invalid: {row.get('inclusion')!r}")

    # comparison groups
    cg = data.get("comparison_groups")
    if not isinstance(cg, list):
        errors.append("comparison_groups must be an array")
        cg = []
    elif not cg and not partial_ok:
        errors.append("comparison_groups must be a non-empty array (empty allowed only for status partial/failed with documented limitation)")
    for i, row in enumerate(cg):
        if not isinstance(row, dict):
            errors.append(f"comparison_groups[{i}] must be an object")
            continue
        if row.get("comparability") not in COMPARABILITY:
            errors.append(f"comparison_groups[{i}].comparability invalid: {row.get('comparability')!r}")
        if not row.get("reason"):
            errors.append(f"comparison_groups[{i}].reason is empty")

    # Source ids / cross references
    evidence_ids, declared_ids = _collect_source_ids(data)
    seen = set()
    for sid in evidence_ids:
        if sid in seen:
            errors.append(f"duplicate source_id in evidence_matrix: {sid!r}")
        seen.add(sid)
    seen_declared = set()
    for sid in declared_ids:
        if sid in seen_declared:
            errors.append(f"duplicate source_id in sources: {sid!r}")
        seen_declared.add(sid)
    known_ids = set(evidence_ids) | set(declared_ids)
    if declared_ids:
        missing_declared = [sid for sid in dict.fromkeys(evidence_ids) if sid not in seen_declared]
        if missing_declared:
            errors.append("evidence_matrix source_id(s) missing from sources: " + ", ".join(missing_declared))
    elif data.get("sources"):
        warnings.append("sources entries have no source_id/id; cannot cross-check sources against evidence_matrix")
    inclusion_by_id = {}
    for row in em:
        if isinstance(row, dict) and isinstance(row.get("source_id"), str):
            inclusion_by_id[row["source_id"].strip()] = row.get("inclusion")

    # innovation sub-protocol
    ic = data.get("innovation_claims")
    if not isinstance(ic, list):
        errors.append("innovation_claims must be an array")
        ic = []
    elif not ic and not partial_ok:
        errors.append("innovation_claims must be a non-empty array (novelty sub-protocol; empty allowed only for status partial/failed with documented limitation)")
    for i, row in enumerate(ic):
        if not isinstance(row, dict):
            errors.append(f"innovation_claims[{i}] must be an object")
            continue
        for f in ["claim_id", "claim_text", "claim_type", "comparison",
                  "verdict", "novelty_basis", "confidence", "reason"]:
            if row.get(f) in (None, "", [], {}):
                errors.append(f"innovation_claims[{i}].{f} is empty")
        if row.get("claim_type") not in INNOVATION_TYPES:
            errors.append(f"innovation_claims[{i}].claim_type invalid: {row.get('claim_type')!r}")
        if row.get("verdict") not in INNOVATION_VERDICTS:
            errors.append(f"innovation_claims[{i}].verdict invalid: {row.get('verdict')!r}")
        comp = row.get("comparison")
        if isinstance(comp, dict):
            for f in ["task", "method", "data", "metric"]:
                if not comp.get(f):
                    errors.append(f"innovation_claims[{i}].comparison.{f} is empty")
        else:
            errors.append(f"innovation_claims[{i}].comparison must be an object")
        ns = row.get("nearest_sources") or []
        if not isinstance(ns, list):
            errors.append(f"innovation_claims[{i}].nearest_sources must be an array")
            ns = []
        ns_ids = []
        for ref in ns:
            sid = _strip_locator(ref) if isinstance(ref, str) else ""
            if not sid:
                errors.append(f"innovation_claims[{i}].nearest_sources has an invalid entry: {ref!r}")
                continue
            ns_ids.append(sid)
            if known_ids and sid not in known_ids:
                errors.append(f"innovation_claims[{i}].nearest_sources references unknown source_id: {sid!r}")
            elif sid in inclusion_by_id and inclusion_by_id[sid] != "included":
                warnings.append(f"innovation_claims[{i}] cites non-included source {sid!r} ({inclusion_by_id[sid]})")
        if row.get("verdict") == "novel_within_corpus" and not ns:
            errors.append(
                f"innovation_claims[{i}]: verdict=novel_within_corpus with no nearest_sources "
                "violates 'retrieval absence is not novelty'"
            )
        conf = row.get("confidence")
        if not isinstance(conf, (int, float)) or isinstance(conf, bool) or not (0 <= conf <= 1):
            errors.append(f"innovation_claims[{i}].confidence must be a number in [0,1]")
        if len(ns) == 0 and row.get("verdict") != "undetermined":
            warnings.append(
                f"innovation_claims[{i}]: no nearest_sources but verdict={row.get('verdict')}; "
                "confirm the corpus was exhaustive"
            )

    # feasibility sub-protocol
    fa = data.get("feasibility_audit")
    if not isinstance(fa, list):
        errors.append("feasibility_audit must be an array")
        fa = []
    elif not fa and not partial_ok:
        errors.append("feasibility_audit must be a non-empty array (feasibility sub-protocol; empty allowed only for status partial/failed with documented limitation)")
    for i, row in enumerate(fa):
        if not isinstance(row, dict):
            errors.append(f"feasibility_audit[{i}] must be an object")
            continue
        for f in ["prerequisite_id", "category", "statement", "status",
                  "verification_action", "failure_consequence", "decision_link"]:
            if row.get(f) in (None, "", [], {}):
                errors.append(f"feasibility_audit[{i}].{f} is empty")
        if row.get("category") not in FEASIBILITY_CATEGORIES:
            errors.append(f"feasibility_audit[{i}].category invalid: {row.get('category')!r}")
        if row.get("status") not in FEASIBILITY_STATES:
            errors.append(f"feasibility_audit[{i}].status invalid: {row.get('status')!r}")
        if row.get("decision_link") not in DECISION_LINKS:
            errors.append(f"feasibility_audit[{i}].decision_link invalid: {row.get('decision_link')!r}")
        if row.get("status") == "supported" and not row.get("evidence_location"):
            warnings.append(f"feasibility_audit[{i}] is supported without evidence_location; confirm it is not an unsupported assumption")

    # synthesis + conflicts
    syn = data.get("synthesis")
    if not isinstance(syn, dict):
        errors.append("synthesis must be an object")
    else:
        for f in ["material_facts", "reasoned_inferences", "assumptions", "unknowns",
                  "conflicts", "research_gap", "recommendation"]:
            if f not in syn:
                errors.append(f"synthesis.{f} is missing")
        conflicts = syn.get("conflicts")
        if not isinstance(conflicts, list):
            errors.append("synthesis.conflicts must be an array")
        else:
            for i, row in enumerate(conflicts):
                if not isinstance(row, dict):
                    errors.append(f"synthesis.conflicts[{i}] must be an object")
                    continue
                for f in ["conflict_id", "description", "sources", "resolution",
                          "retained_uncertainty"]:
                    if row.get(f) in (None, "", [], {}):
                        errors.append(f"synthesis.conflicts[{i}].{f} is empty")
                for ref in row.get("sources") or []:
                    if isinstance(ref, dict):
                        sid = ref.get("source_id") or ref.get("id")
                    else:
                        sid = _strip_locator(ref) if isinstance(ref, str) else ""
                    if not sid:
                        errors.append(f"synthesis.conflicts[{i}].sources has an invalid entry: {ref!r}")
                    elif known_ids and sid not in known_ids:
                        errors.append(f"synthesis.conflicts[{i}] references unknown source_id: {sid!r}")

    if not data.get("sources"):
        if partial_ok:
            warnings.append("sources is empty (allowed for status partial/failed with documented limitation)")
        else:
            errors.append("sources must be a non-empty array (or a documented empty list with status=partial|failed)")
    if not isinstance(data.get("change_record"), (dict, list)) or not data.get("change_record"):
        errors.append("change_record must be a non-empty object or array")

    return errors, warnings


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    contract_keys = []
    path = None
    i = 1
    while i < len(argv):
        if argv[i] == "--contract-keys":
            i += 1
            if i >= len(argv):
                print("--contract-keys needs a value", file=sys.stderr)
                return 2
            contract_keys = [k.strip() for k in argv[i].split(",") if k.strip()]
        else:
            path = argv[i]
        i += 1
    if not path:
        print("no result.json path given", file=sys.stderr)
        return 2
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        print(json.dumps({"ok": False, "fatal": f"file not found: {path}"}, ensure_ascii=False))
        return 2
    except json.JSONDecodeError as exc:
        print(json.dumps({"ok": False, "fatal": f"invalid JSON: {exc}"}, ensure_ascii=False))
        return 2

    errors, warnings = validate(data, contract_keys)
    report = {"ok": not errors, "path": path, "errors": errors, "warnings": warnings}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
