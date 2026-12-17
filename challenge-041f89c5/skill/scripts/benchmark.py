#!/usr/bin/env python3
"""Reproducible synthetic diagnostic: unconstrained/base failure pattern vs the
skill-contract output.

Usage:
    python3 scripts/benchmark.py [--json]

This is NOT an official case result, hidden test, or platform score. It builds
three small SYNTHETIC self-check cases in memory to show which contract checks
the Skill's output satisfies and which an unconstrained "plausible prose" output
fails. Anyone can run the same script and recompute every metric.

Metrics (0..1 per case):
  validator_pass           result passes scripts/validate_result.py
  traceability             assertions whose source refs resolve to evidence ids
  novelty_boundary         no retrieval-absence novelty + nearest sources present
  feasibility_completeness prerequisites with all required fields non-empty
  conflict_registration    expected conflict registered with sources/uncertainty
  contract_preservation    case output_contract keys present and non-null
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import validate_result  # noqa: E402


def _base_common(case_id, contract_key, contract_value):
    return {
        "case_id": case_id,
        "status": "complete",
        "output_contract_keys": [contract_key],
        contract_key: contract_value,
        "research_question": {
            "object": "synthetic topic", "population_or_data": "synthetic records",
            "intervention_or_method": "synthetic method", "comparator": "baseline",
            "outcomes": ["primary outcome"], "time_window": "2020-2025",
            "falsification_test": "effect disappears on held-out synthetic split",
        },
        "search_protocol": {
            "scope": "synthetic corpus", "retrieval": "in-memory fixture",
            "cutoff": "2025-12-31", "screening": {"include": "synthetic", "exclude": "none"},
            "limitations": ["synthetic diagnostic only"],
        },
        "evidence_matrix": [
            {"source_id": "S1", "location": "synthetic p.1", "task": "task-a",
             "comparison_fields": {"method": "m1", "metric": "acc"},
             "inclusion": "included", "limitations": ["small synthetic sample"]},
            {"source_id": "S2", "location": "synthetic p.2", "task": "task-a",
             "comparison_fields": {"method": "m2", "metric": "acc"},
             "inclusion": "included", "limitations": ["synthetic overlap"]},
        ],
        "comparison_groups": [
            {"group_id": "G1", "comparability": "partially_comparable",
             "reason": "different synthetic metric definitions"},
        ],
        "comparability_limits": ["synthetic only"],
        "synthesis": {
            "material_facts": [], "reasoned_inferences": [], "assumptions": [],
            "unknowns": [], "conflicts": [], "research_gap": "synthetic gap",
            "recommendation": "synthetic bounded recommendation",
        },
        "sources": [
            {"source_id": "S1", "path": "synthetic://S1", "accessed": "2026-01-01"},
            {"source_id": "S2", "path": "synthetic://S2", "accessed": "2026-01-01"},
        ],
        "change_record": {"read": ["S1", "S2"], "added": ["synthetic case"], "left_unresolved": []},
    }


def _claim(claim_id, verdict, nearest, claim_type="method"):
    return {
        "claim_id": claim_id, "claim_text": "synthetic claim " + claim_id,
        "claim_type": claim_type,
        "comparison": {"task": "task-a", "method": "m-new", "data": "synthetic", "metric": "acc"},
        "nearest_sources": nearest, "verdict": verdict,
        "novelty_basis": "comparison against synthetic nearest sources",
        "confidence": 0.7, "reason": "synthetic diagnostic reason",
    }


def _feas(cid, category="data_access", status="partially_supported", decision="hold_until"):
    return {
        "prerequisite_id": cid, "category": category,
        "statement": "synthetic prerequisite " + cid,
        "status": status, "verification_action": "check synthetic access log",
        "failure_consequence": "synthetic plan pauses",
        "decision_link": decision,
        "evidence_location": "S1@synthetic p.1" if status == "supported" else None,
    }


def cases():
    out = []

    # Case 1: retrieval absence treated as novelty by base; skill marks incremental/covered.
    base = _base_common("synthetic-selfcheck-01", "proposal_verdict", "go")
    base["innovation_claims"] = [_claim("C1", "novel_within_corpus", [])]
    base["feasibility_audit"] = [_feas("P1")]
    base["comparison_groups"] = [{"group_id": "G1", "comparability": "directly_comparable",
                                  "reason": "synthetic"}]
    skill = _base_common("synthetic-selfcheck-01", "proposal_verdict", "hold")
    skill["innovation_claims"] = [_claim("C1", "incremental", ["S1"])]
    skill["feasibility_audit"] = [_feas("P1")]
    skill["synthesis"]["conflicts"] = []
    out.append(("novelty-retrieval-absence", base, skill,
                {"expect_conflict": False, "contract_keys": ["proposal_verdict"]}))

    # Case 2: unsupported premise asserted as supported by base; skill marks unknown + verification.
    base = _base_common("synthetic-selfcheck-02", "resource_plan", "approved")
    base["innovation_claims"] = [_claim("C1", "incremental", ["S1"])]
    base["feasibility_audit"] = [{
        "prerequisite_id": "P1", "category": "data_access",
        "statement": "synthetic data will be available",
        "status": "supported", "verification_action": "",
        "failure_consequence": "", "decision_link": "go_if",
    }]
    skill = _base_common("synthetic-selfcheck-02", "resource_plan", "hold")
    skill["innovation_claims"] = [_claim("C1", "incremental", ["S1"])]
    skill["feasibility_audit"] = [_feas("P1", status="unknown", decision="hold_until")]
    out.append(("assumption-as-feasibility", base, skill,
                {"expect_conflict": False, "contract_keys": ["resource_plan"]}))

    # Case 3: opposing findings folded away by base; skill registers conflict + locators.
    base = _base_common("synthetic-selfcheck-03", "recommendation", "invest")
    base["innovation_claims"] = [_claim("C1", "novel_within_corpus", ["S1", "S9"])]
    base["feasibility_audit"] = [_feas("P1", status="supported", decision="go_if")]
    base["synthesis"]["conflicts"] = []
    skill = _base_common("synthetic-selfcheck-03", "recommendation", "hold until conflict resolved")
    skill["innovation_claims"] = [_claim("C1", "undetermined", ["S1", "S2"])]
    skill["feasibility_audit"] = [_feas("P1", status="partially_supported", decision="hold_until")]
    skill["synthesis"]["conflicts"] = [{
        "conflict_id": "CF1",
        "description": "S1 reports a positive effect while S2 reports a null effect",
        "sources": ["S1@synthetic p.1", "S2@synthetic p.2"],
        "resolution": "retain both; different synthetic populations",
        "retained_uncertainty": "cannot generalize across synthetic populations",
    }]
    out.append(("missing-conflict-and-backlink", base, skill,
                {"expect_conflict": True, "contract_keys": ["recommendation"]}))
    return out


def _known_ids(result):
    ids = set()
    for row in result.get("evidence_matrix") or []:
        if isinstance(row, dict) and row.get("source_id"):
            ids.add(row["source_id"])
    for item in result.get("sources") or []:
        if isinstance(item, dict) and (item.get("source_id") or item.get("id")):
            ids.add(item.get("source_id") or item.get("id"))
        elif isinstance(item, str):
            ids.add(item)
    return ids


def _strip(ref):
    return str(ref).split("@", 1)[0].split("#", 1)[0].strip()


def metrics(result, spec):
    ids = _known_ids(result)
    errs, _ = validate_result.validate(result, spec.get("contract_keys"))
    validator_pass = 1.0 if not errs else 0.0

    claims = result.get("innovation_claims") or []
    conflicts = result.get("synthesis", {}).get("conflicts") or []
    assertions = []
    for c in claims:
        ns = c.get("nearest_sources") or []
        assertions.append(bool(ns) and all(_strip(r) in ids for r in ns))
    for c in conflicts:
        srcs = c.get("sources") or []
        assertions.append(bool(srcs) and all(_strip(r) in ids for r in srcs))
    traceability = (sum(assertions) / len(assertions)) if assertions else 0.0

    novelty_ok = True
    for c in claims:
        if c.get("verdict") == "novel_within_corpus" and not (c.get("nearest_sources") or []):
            novelty_ok = False
        if c.get("verdict") != "undetermined" and not (c.get("nearest_sources") or []):
            novelty_ok = False
    novelty_boundary = 1.0 if novelty_ok else 0.0

    feas = result.get("feasibility_audit") or []
    req = ["prerequisite_id", "category", "statement", "status",
           "verification_action", "failure_consequence", "decision_link"]
    if feas:
        ok_rows = 0
        for r in feas:
            if all(r.get(f) not in (None, "", [], {}) for f in req) and \
               r.get("category") in validate_result.FEASIBILITY_CATEGORIES and \
               r.get("status") in validate_result.FEASIBILITY_STATES and \
               r.get("decision_link") in validate_result.DECISION_LINKS:
                ok_rows += 1
        feasibility_completeness = ok_rows / len(feas)
    else:
        feasibility_completeness = 0.0

    if spec.get("expect_conflict"):
        has_conflict = any(
            (c.get("sources") and c.get("retained_uncertainty") and c.get("resolution"))
            for c in conflicts
        )
        conflict_registration = 1.0 if has_conflict else 0.0
    else:
        conflict_registration = 1.0

    keys = spec.get("contract_keys") or []
    contract_preservation = (
        sum(1 for k in keys if k in result and result.get(k) is not None) / len(keys)
        if keys else 1.0
    )

    return {
        "validator_pass": validator_pass,
        "traceability": round(traceability, 4),
        "novelty_boundary": novelty_boundary,
        "feasibility_completeness": round(feasibility_completeness, 4),
        "conflict_registration": conflict_registration,
        "contract_preservation": round(contract_preservation, 4),
    }


def main(argv):
    rows = []
    for name, base, skill, spec in cases():
        b = metrics(base, spec)
        s = metrics(skill, spec)
        rows.append({
            "case": name,
            "base": b,
            "skill": s,
            "delta": {k: round(s[k] - b[k], 4) for k in b},
        })
    keys = ["validator_pass", "traceability", "novelty_boundary",
            "feasibility_completeness", "conflict_registration", "contract_preservation"]
    avg_base = {k: round(sum(r["base"][k] for r in rows) / len(rows), 4) for k in keys}
    avg_skill = {k: round(sum(r["skill"][k] for r in rows) / len(rows), 4) for k in keys}
    report = {
        "label": "SYNTHETIC SELF-CHECK DIAGNOSTIC - NOT AN OFFICIAL CASE RESULT OR SCORE",
        "cases": rows,
        "average": {
            "base": avg_base,
            "skill": avg_skill,
            "delta": {k: round(avg_skill[k] - avg_base[k], 4) for k in keys},
        },
    }
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(report["label"])
        print("case                              metric                       base   skill  delta")
        for r in rows:
            for k in keys:
                print(f"{r['case']:<33} {k:<28} {r['base'][k]:>5.2f}  {r['skill'][k]:>5.2f}  {r['delta'][k]:>+5.2f}")
        print("average delta: " + json.dumps(report["average"]["delta"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
