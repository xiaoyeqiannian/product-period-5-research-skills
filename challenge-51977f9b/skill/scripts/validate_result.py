#!/usr/bin/env python3
"""validate_result.py — machine-check the artifacts of a systematic-literature-review run.

Intended to be invoked by the running Agent (or a human) against one case output dir:

    python3 /skills/weekly-skill/scripts/validate_result.py /app/output/<case_id> [--write]

It re-derives counts from the actual emitted files (screening.csv, evidence_matrix.csv,
claims.jsonl, result.json, synthesis.md) instead of trusting prose summaries, and writes a
verification.json next to result.json so the review is independently re-runnable.

Exit code 0 = every applicable check passes; 1 = at least one check failed.
"""
import argparse
import csv
import json
import os
import sys
import datetime

PLACEHOLDER_CASE_IDS = {"", "runtime-assigned", "example", "example-001", "unknown"}


def _is_placeholder(case_id):
    if not case_id:
        return True
    c = str(case_id).strip().lower()
    return c in PLACEHOLDER_CASE_IDS or c.startswith("example")


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                rows.append({"__error__": str(e), "__line__": lineno})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("output_dir", nargs="?", default=".")
    ap.add_argument("--write", action="store_true", help="write verification.json into output_dir")
    args = ap.parse_args(argv)

    out = os.path.abspath(args.output_dir)
    def p(name):
        return os.path.join(out, name)

    checks = {}
    counts = {}
    problems = []

    def check(name, ok, detail=""):
        checks[name] = bool(ok)
        if not ok:
            problems.append(f"{name}: {detail}")

    # ---- screening.csv ----
    screened_ids = []
    included_ids = set()
    dual = {"records_with_dual_review": 0, "agreements": 0, "disagreements": 0, "adjudicated": 0}

    def _norm_dec(v):
        return (v or "").strip().lower()

    def _norm_flag(v):
        v = (v or "").strip().lower()
        if v in ("true", "1", "yes", "y"):
            return True
        if v in ("false", "0", "no", "n", ""):
            return False
        return None  # unparseable flag

    if os.path.exists(p("screening.csv")):
        rows = read_csv(p("screening.csv"))
        for i, r in enumerate(rows, 1):
            rid = (r.get("record_id") or "").strip()
            if not rid:
                check("screened_records_have_ids", False, f"screening row {i} missing record_id")
                continue
            screened_ids.append(rid)
            ta_decision = _norm_dec(r.get("title_abstract_decision"))
            ft_decision = _norm_dec(r.get("full_text_decision"))
            if ta_decision == "exclude" and not (r.get("title_abstract_reason") or "").strip():
                check("excluded_records_have_reason", False, f"{rid}: title/abstract excluded but no reason")
            if ft_decision == "exclude" and not (r.get("full_text_reason") or "").strip():
                check("excluded_records_have_reason", False, f"{rid}: full-text excluded but no reason")
            if ft_decision == "include":
                included_ids.add(rid)

            # ---- dual-reviewer disagreement checks ----
            dec_a = _norm_dec(r.get("decision_a"))
            dec_b = _norm_dec(r.get("decision_b"))
            flag = _norm_flag(r.get("disagreement"))
            has_dual = bool(dec_a or dec_b)
            dedup_status = (r.get("dedup_status") or "").strip().lower()
            if dedup_status != "duplicate" and (ta_decision or ft_decision) and not has_dual:
                check("dual_review_required", False,
                      f"{rid}: screened but missing independent dual review "
                      f"(decision_a={dec_a!r}, decision_b={dec_b!r})")
            if has_dual:
                dual["records_with_dual_review"] += 1
                if not dec_a or not dec_b:
                    check("dual_review_both_decisions", False,
                          f"{rid}: decision_a={dec_a!r} decision_b={dec_b!r} — need both reviewer decisions")
                elif dec_a == dec_b:
                    dual["agreements"] += 1
                    if flag is True:
                        check("disagreement_flag_consistent", False,
                              f"{rid}: decision_a == decision_b but disagreement=true")
                else:
                    dual["disagreements"] += 1
                    if flag is not True:
                        check("disagreements_flagged", False,
                              f"{rid}: decision_a != decision_b but disagreement is not true")
                    if dec_a == "exclude" and not (r.get("reason_a") or "").strip():
                        check("reviewer_reasons_present", False, f"{rid}: reviewer A excluded without reason_a")
                    if dec_b == "exclude" and not (r.get("reason_b") or "").strip():
                        check("reviewer_reasons_present", False, f"{rid}: reviewer B excluded without reason_b")
                    adj_decision = _norm_dec(r.get("adjudication_decision"))
                    adj_reason = (r.get("adjudication_reason") or "").strip()
                    adjudicator = (r.get("adjudicator") or "").strip()
                    if not adj_decision or not adj_reason or not adjudicator:
                        check("disagreements_have_adjudication", False,
                              f"{rid}: disagreement but adjudication incomplete "
                              f"(decision={adj_decision!r}, reason={bool(adj_reason)}, adjudicator={bool(adjudicator)})")
                    else:
                        dual["adjudicated"] += 1
            if flag is True and not has_dual:
                check("disagreement_flag_consistent", False,
                      f"{rid}: disagreement=true but no decision_a/decision_b")
        counts["screened"] = len(screened_ids)
        counts["included"] = len(included_ids)
    else:
        check("screening_file_exists", False, "screening.csv missing")
        counts.update({"screened": 0, "included": 0})
    counts["screening_agreement"] = dual

    # ---- evidence_matrix.csv ----
    evidence_ids = set()
    if os.path.exists(p("evidence_matrix.csv")):
        rows = read_csv(p("evidence_matrix.csv"))
        for i, r in enumerate(rows, 1):
            rid = (r.get("record_id") or "").strip()
            if not rid:
                check("evidence_rows_have_ids", False, f"evidence row {i} missing record_id")
                continue
            evidence_ids.add(rid)
            if rid not in included_ids:
                check("evidence_only_for_included", False,
                      f"{rid}: evidence row for a record that is not full-text included")
        counts["evidence_rows"] = len(evidence_ids)
    else:
        check("evidence_file_exists", False, "evidence_matrix.csv missing")
        counts["evidence_rows"] = 0

    # ---- claims.jsonl ----
    if os.path.exists(p("claims.jsonl")):
        claims = read_jsonl(p("claims.jsonl"))
        claim_ids = []
        for i, c in enumerate(claims, 1):
            if "__error__" in c:
                check("claims_parse", False, f"line {c.get('__line__')}: {c.get('__error__')}")
                continue
            cid = (c.get("claim_id") or "").strip()
            claim_ids.append(cid)
            recs = c.get("record_ids") or []
            locs = c.get("evidence_locations") or []
            if not cid:
                check("claims_have_ids", False, f"claim #{i} missing claim_id")
            if not recs:
                check("claims_have_record", False, f"{cid or i}: no record_ids")
            if not locs:
                check("claims_have_location", False, f"{cid or i}: no evidence_locations")
            for rid in recs:
                if isinstance(rid, str) and rid not in evidence_ids:
                    check("claim_records_are_evidence_backed", False,
                          f"{cid or i}: references {rid} which is not in evidence_matrix")
        counts["claims"] = len(claim_ids)
    else:
        check("claims_file_exists", False, "claims.jsonl missing")
        counts["claims"] = 0
        claim_ids = []

    # ---- synthesis.md covers claims ----
    if os.path.exists(p("synthesis.md")):
        synth = open(p("synthesis.md"), encoding="utf-8", errors="replace").read()
        missing = [cid for cid in claim_ids if cid and cid not in synth]
        check("claims_referenced_in_synthesis", not missing,
              f"claim ids absent from synthesis.md: {missing}")
    else:
        check("synthesis_file_exists", False, "synthesis.md missing")

    # ---- conflict_matrix.csv ----
    conflict_ids_seen = set()
    conflict_count = 0
    synth_txt = ""
    if os.path.exists(p("synthesis.md")):
        synth_txt = open(p("synthesis.md"), encoding="utf-8", errors="replace").read()
    if os.path.exists(p("conflict_matrix.csv")):
        rows = read_csv(p("conflict_matrix.csv"))
        conflict_count = len(rows)
        for i, r in enumerate(rows, 1):
            cid_cf = (r.get("conflict_id") or "").strip()
            if not cid_cf:
                check("conflict_rows_have_ids", False, f"conflict row {i} missing conflict_id")
                continue
            conflict_ids_seen.add(cid_cf)
            claim_ref = (r.get("claim_id") or "").strip()
            rec_a = (r.get("record_a") or "").strip()
            rec_b = (r.get("record_b") or "").strip()
            dir_a = (r.get("direction_a") or "").strip()
            dir_b = (r.get("direction_b") or "").strip()
            ctype = (r.get("conflict_type") or "").strip()
            res = (r.get("resolution") or "").strip()
            rationale = (r.get("resolution_rationale") or "").strip()
            loc_a = (r.get("evidence_location_a") or "").strip()
            loc_b = (r.get("evidence_location_b") or "").strip()
            if not rec_a or not rec_b:
                check("conflict_records_present", False, f"{cid_cf}: missing record_a or record_b")
            elif rec_a == rec_b:
                check("conflict_records_distinct", False, f"{cid_cf}: record_a == record_b == {rec_a}")
            for rr in (rec_a, rec_b):
                if rr and rr not in evidence_ids:
                    check("conflict_records_are_evidence_backed", False,
                          f"{cid_cf}: references {rr} which is not in evidence_matrix.csv")
            if not dir_a or not dir_b:
                check("conflict_directions_present", False, f"{cid_cf}: missing direction_a/direction_b")
            if not ctype:
                check("conflict_type_present", False, f"{cid_cf}: missing conflict_type")
            if not res or not rationale:
                check("conflict_resolution_present", False,
                      f"{cid_cf}: missing resolution or resolution_rationale")
            if not loc_a or not loc_b:
                check("conflict_evidence_locations_present", False,
                      f"{cid_cf}: missing evidence_location_a or evidence_location_b")
            if claim_ref and claim_ref not in claim_ids:
                check("conflict_claim_backed", False,
                      f"{cid_cf}: claim_id {claim_ref!r} not present in claims.jsonl")
        missing_cf = [c for c in conflict_ids_seen if c and c not in synth_txt]
        check("conflict_referenced_in_synthesis", not missing_cf,
              f"conflict ids absent from synthesis.md: {missing_cf}")
    # any claim whose 'conflicts' names a CF-* id must resolve to a matrix row
    if os.path.exists(p("claims.jsonl")):
        for c in read_jsonl(p("claims.jsonl")):
            if "__error__" in c:
                continue
            cf_field = c.get("conflicts") or []
            if isinstance(cf_field, str):
                cf_field = [cf_field]
            for tok in cf_field:
                if isinstance(tok, str) and tok.strip().startswith("CF-"):
                    if tok.strip() not in conflict_ids_seen:
                        check("conflict_claims_have_matrix_rows", False,
                              f"{c.get('claim_id')}: conflicts names {tok.strip()} with no conflict_matrix row")
    counts["conflicts"] = conflict_count

    # ---- result.json ----
    case_id = None
    if os.path.exists(p("result.json")):
        try:
            res = json.load(open(p("result.json"), encoding="utf-8"))
        except json.JSONDecodeError as e:
            res = {}
            check("result_json_parse", False, str(e))
        case_id = res.get("case_id")
        check("case_id_not_placeholder", not _is_placeholder(case_id),
              f"case_id={case_id!r}")
        check("status_present", bool(res.get("status")), f"status={res.get('status')!r}")
        for k in ("summary", "sources", "uncertainty", "change_log"):
            if k not in res:
                check("output_contract_fields_present", False, f"result.json missing {k!r}")
        # if result.json itself carries counts, they must agree with the files
        if isinstance(res.get("counts"), dict):
            for k, v in res["counts"].items():
                if k not in counts:
                    continue
                derived = counts[k]
                if isinstance(derived, dict) and isinstance(v, dict):
                    for kk, vv in v.items():
                        if kk in derived and isinstance(vv, (int, float)) and int(vv) != derived[kk]:
                            check("summary_counts_match_files", False,
                                  f"result.json counts.{k}.{kk}={vv} != file-derived {derived[kk]}")
                elif isinstance(v, (int, float)) and int(v) != derived:
                    check("summary_counts_match_files", False,
                          f"result.json counts.{k}={v} != file-derived {derived}")
    else:
        check("result_file_exists", False, "result.json missing")

    verification = {
        "at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "case_id": case_id,
        "checks": checks,
        "counts": counts,
        "problems": problems,
        "status": "pass" if not problems else "fail",
    }
    if args.write:
        with open(p("verification.json"), "w", encoding="utf-8") as fh:
            json.dump(verification, fh, ensure_ascii=False, indent=2)
    print(json.dumps(verification, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())