#!/usr/bin/env python3
"""Contract self-check for evidence-trace-deep-research outputs.

Usage:
    python3 scripts/validate_result.py --result /app/output/result.json --case /input/case.json

Exits 0 when all hard checks pass, 1 otherwise. Checks are schema/contract checks only;
they never score scientific correctness and never fabricate content.
"""
import argparse
import json
import re
import sys
from pathlib import Path

BASE_FIELDS = [
    "case_id", "status", "research_question", "scope", "question_decomposition",
    "retrieval_plan", "tool_ledger", "evidence_matrix", "claims", "conflicts",
    "uncertainty", "gaps_and_limits", "conclusion", "change_log",
]
PLACEHOLDER_CASE_ID = re.compile(
    r"^(?:runtime[-_ ]?assigned|case[-_ ]?id|unknown|placeholder|tbd|to[-_ ]?be[-_ ]?assigned|"
    r"n/?a|none|null|example|sample|synthetic|syn[-_].*|dummy|xxx*)$", re.I)
TYPE_MAP = {
    "string": str, "array": list, "object": dict,
    "number": (int, float), "integer": int, "boolean": bool,
}


def _unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key: %s" % key)
        out[key] = value
    return out


def _invalid_number(token):
    raise ValueError("non-JSON number: %s" % token)


def load_json(path):
    return json.loads(Path(path).read_bytes(), object_pairs_hook=_unique_pairs,
                      parse_constant=_invalid_number)


def check(result, case):
    problems = []
    warnings = []

    if not isinstance(result, dict):
        return {"ok": False, "problems": ["result must be a JSON object"], "warnings": []}

    contract = (case or {}).get("output_contract") or {}
    expected_case_id = (case or {}).get("case_id")

    for key in BASE_FIELDS:
        if key not in result:
            problems.append("missing base field: %s" % key)

    if isinstance(expected_case_id, str) and result.get("case_id") != expected_case_id:
        problems.append("case_id mismatch: result=%r expected=%r" % (result.get("case_id"), expected_case_id))
    cid = result.get("case_id")
    if not isinstance(cid, str) or not cid.strip():
        problems.append("case_id must be a non-empty string")
    elif PLACEHOLDER_CASE_ID.match(cid.strip()):
        problems.append("case_id is a placeholder: %r" % cid)

    for key, expected in contract.items():
        if key not in result:
            problems.append("missing output_contract field: %s" % key)
            continue
        value = result[key]
        target = TYPE_MAP.get(str(expected).lower())
        if target is not None and not isinstance(value, target):
            problems.append("output_contract field %s has wrong type (expected %s)" % (key, expected))
        if isinstance(value, str) and not value.strip():
            problems.append("output_contract string field is blank: %s" % key)

    status = result.get("status")
    if isinstance(status, str) and status.strip():
        if status.strip().lower() not in {"complete", "completed", "partial", "blocked", "failed", "insufficient", "ok", "unknown"}:
            warnings.append("unusual status value: %r" % status)
    else:
        problems.append("status must be a non-empty string")

    for key in ("question_decomposition", "retrieval_plan", "tool_ledger", "evidence_matrix",
                "claims", "conflicts", "uncertainty", "gaps_and_limits", "change_log"):
        if key in result and not isinstance(result[key], list):
            problems.append("%s must be an array" % key)

    rows = result.get("evidence_matrix") if isinstance(result.get("evidence_matrix"), list) else []
    row_ids = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            problems.append("evidence_matrix[%d] must be an object" % index)
            continue
        row_id = row.get("source_id") or row.get("evidence_id")
        if not isinstance(row_id, str) or not row_id.strip():
            problems.append("evidence_matrix[%d] has no source_id/evidence_id" % index)
            continue
        row_ids.setdefault(row_id.strip(), []).append(index)
        locator = row.get("locator")
        if locator is None or (isinstance(locator, str) and not locator.strip()):
            problems.append("evidence_matrix[%d] (%s) has no locator" % (index, row_id))
        decision = row.get("include")
        if decision is not None and str(decision).strip().lower() not in {"include", "included", "exclude", "excluded", "uncertain", "pending"}:
            warnings.append("evidence_matrix[%d] has unusual include value: %r" % (index, decision))

    claims = result.get("claims") if isinstance(result.get("claims"), list) else []
    if not claims:
        warnings.append("claims is empty")
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            problems.append("claims[%d] must be an object" % index)
            continue
        claim_id = claim.get("id") or claim.get("claim_id") or ("claims[%d]" % index)
        refs = claim.get("evidence")
        if refs is None and isinstance(claim.get("evidence_ids"), list):
            refs = claim.get("evidence_ids")
        if not isinstance(refs, list):
            problems.append("%s has no evidence array" % claim_id)
            continue
        ctype = str(claim.get("type", "")).strip().lower()
        if ctype in {"fact", "inference"} or ctype == "":
            if not refs:
                problems.append("%s (%s) has no evidence reference" % (claim_id, ctype or "untyped"))
            for ref in refs:
                if not isinstance(ref, str) or ref.strip() not in row_ids:
                    problems.append("%s references unknown evidence row: %r" % (claim_id, ref))
        if ctype == "unknown" and claim.get("locator_checked") is True and not refs:
            warnings.append("%s is unknown but marks locator_checked=true without evidence" % claim_id)

    if not rows:
        warnings.append("evidence_matrix is empty")
    if not result.get("tool_ledger"):
        problems.append("tool_ledger must record at least one real action")
    if not isinstance(result.get("conclusion"), str) or not result.get("conclusion", "").strip():
        problems.append("conclusion must be a non-empty string")
    if not isinstance(result.get("change_log"), list) or not result.get("change_log"):
        warnings.append("change_log is empty")

    return {"ok": not problems, "problems": problems, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--case", type=Path)
    parser.add_argument("--json", action="store_true", help="print the full JSON report")
    args = parser.parse_args()

    try:
        result = load_json(args.result)
    except Exception as error:
        print(json.dumps({"ok": False, "problems": ["cannot parse result.json: %s: %s" % (type(error).__name__, error)], "warnings": []}, ensure_ascii=False))
        return 1
    case = None
    if args.case is not None:
        try:
            case = load_json(args.case)
        except Exception as error:
            print(json.dumps({"ok": False, "problems": ["cannot parse case.json: %s: %s" % (type(error).__name__, error)], "warnings": []}, ensure_ascii=False))
            return 1
    report = check(result, case)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("OK" if report["ok"] else "FAIL")
        for item in report["problems"]:
            print("  problem:", item)
        for item in report.get("warnings", []):
            print("  warning:", item)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
