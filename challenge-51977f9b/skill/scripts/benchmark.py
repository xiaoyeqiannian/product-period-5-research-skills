#!/usr/bin/env python3
"""benchmark.py — self-check gain harness for the systematic-literature-review Skill.

Fair, re-runnable base-vs-skill comparison over a reusable benchmark case set
(题集). For every case directory that contains `base/` and `skill/` output dirs,
it applies the SAME validator (validate_result.py) and the SAME traceability
metrics to both, then reports the per-metric delta. base/ reproduces the recurring
failures the rubric attributes to a base Agent; skill/ is the compliant output.

This is a LOCAL SELF-CHECK packaged with the Skill. Its numbers are machine-checked,
synthetic diagnostics — NOT official scores, NOT formal test outputs, and no base/
skill/ file is a live model run.

Usage:
    python3 benchmark.py <cases_dir> [--out-dir <dir>]
    # <cases_dir> is usually references/benchmark-cases/
    # writes <out-dir>/benchmark-report.{json,md} (default out-dir = cases_dir)
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
VALIDATOR = os.path.join(HERE, "validate_result.py")

METRIC_ORDER = [
    "validator_pass_rate",
    "exclusion_reason_coverage",
    "claim_backlink_coverage",
    "claim_synthesis_coverage",
    "evidence_utilization",
    "dual_review_present_rate",
    "dual_adjudication_rate",
    "conflict_matrix_complete",
    "synthesis_section_coverage",
    "constraints_enumerated",
    "proposal_separated",
]

REQUIRED_SECTIONS = [
    "research question",
    "search protocol",
    "screening flow",
    "included evidence",
    "findings",
    "conflicting evidence",
    "research gaps",
    "conclusion",
]


def read_csv(path):
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    except Exception:
        return []


def read_jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    except Exception:
        pass
    return out


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except Exception:
        return ""


def flag(v):
    v = (v or "").strip().lower()
    return v in ("true", "1", "yes", "y")


def _synthesis_declares_conflict(synth):
    """True when the 'Conflicting evidence' section has a substantive conflicting bullet."""
    m = re.search(r"#{1,6}\s*conflicting evidence\b(.*?)(?=#{1,6}\s|\Z)", synth, re.I | re.S)
    if not m:
        return False
    bullets = [ln.strip() for ln in m.group(1).splitlines() if ln.strip().startswith("-")]
    negative = ("no conflict", "no conflicting", "none", "no contradiction", "无冲突", "无矛盾", "无相互矛盾")
    substantive = [b for b in bullets if not any(neg in b.lower() for neg in negative)]
    return bool(substantive)


def metrics_for(out_dir):
    """Compute the fixed metric vector for one output dir. Values are float or None (n/a)."""
    m = {}

    # 1) validator pass rate (same validator, both arms)
    try:
        proc = subprocess.run(
            [sys.executable, VALIDATOR, out_dir],
            capture_output=True, text=True, timeout=120,
        )
        try:
            vd = json.loads(proc.stdout)
        except json.JSONDecodeError:
            vd = {}
        checks = vd.get("checks", {})
        if checks:
            true_n = sum(1 for v in checks.values() if v is True)
            m["validator_pass_rate"] = true_n / len(checks)
        else:
            m["validator_pass_rate"] = 1.0 if proc.returncode == 0 else 0.0
        m["_validator"] = {
            "status": vd.get("status"),
            "exit_code": proc.returncode,
            "problems": vd.get("problems", []),
        }
    except Exception as e:
        m["validator_pass_rate"] = 0.0
        m["_validator"] = {"status": "error", "problems": [str(e)]}

    # ---- screening.csv ----
    screening = read_csv(os.path.join(out_dir, "screening.csv"))
    excl = [r for r in screening if (r.get("title_abstract_decision") or "").strip().lower() == "exclude"]
    if excl:
        with_reason = [r for r in excl if (r.get("title_abstract_reason") or "").strip()]
        m["exclusion_reason_coverage"] = len(with_reason) / len(excl)
    else:
        m["exclusion_reason_coverage"] = None

    if screening:
        dual_present = [r for r in screening
                        if (r.get("decision_a") or "").strip() and (r.get("decision_b") or "").strip()]
        m["dual_review_present_rate"] = len(dual_present) / len(screening)
        disagreements = [r for r in screening if flag(r.get("disagreement"))]
        if disagreements:
            adj = [r for r in disagreements
                   if (r.get("adjudication_decision") or "").strip()
                   and (r.get("adjudication_reason") or "").strip()
                   and (r.get("adjudicator") or "").strip()]
            m["dual_adjudication_rate"] = len(adj) / len(disagreements)
        else:
            m["dual_adjudication_rate"] = None
    else:
        m["dual_review_present_rate"] = None
        m["dual_adjudication_rate"] = None

    # ---- claims.jsonl ----
    claims = read_jsonl(os.path.join(out_dir, "claims.jsonl"))
    if claims:
        backed = [c for c in claims
                  if (c.get("record_ids") or []) and (c.get("evidence_locations") or [])]
        m["claim_backlink_coverage"] = len(backed) / len(claims)
        claim_ids = [c.get("claim_id") for c in claims if c.get("claim_id")]
        synth = read_text(os.path.join(out_dir, "synthesis.md"))
        cited = [cid for cid in claim_ids if cid and cid in synth]
        m["claim_synthesis_coverage"] = (len(cited) / len(claim_ids)) if claim_ids else None
    else:
        m["claim_backlink_coverage"] = None
        m["claim_synthesis_coverage"] = None
        claim_ids = []

    # ---- evidence utilization ----
    evidence = read_csv(os.path.join(out_dir, "evidence_matrix.csv"))
    ev_ids = [r.get("record_id") for r in evidence if r.get("record_id")]
    if ev_ids:
        used = set()
        for c in claims:
            for rid in (c.get("record_ids") or []):
                used.add(str(rid))
        m["evidence_utilization"] = sum(1 for e in ev_ids if str(e) in used) / len(ev_ids)
    else:
        m["evidence_utilization"] = None

    # ---- conflict evidence matrix ----
    conflict = read_csv(os.path.join(out_dir, "conflict_matrix.csv"))
    if conflict:
        complete = 0
        for r in conflict:
            cid = (r.get("conflict_id") or "").strip()
            rec_a = (r.get("record_a") or "").strip()
            rec_b = (r.get("record_b") or "").strip()
            da = (r.get("direction_a") or "").strip()
            db = (r.get("direction_b") or "").strip()
            ct = (r.get("conflict_type") or "").strip()
            res = (r.get("resolution") or "").strip()
            rat = (r.get("resolution_rationale") or "").strip()
            la = (r.get("evidence_location_a") or "").strip()
            lb = (r.get("evidence_location_b") or "").strip()
            claim_ref = (r.get("claim_id") or "").strip()
            ok = all([cid, rec_a, rec_b, da, db, ct, res, rat, la, lb])
            ok = ok and rec_a != rec_b
            ok = ok and rec_a in ev_ids and rec_b in ev_ids
            ok = ok and (not claim_ref or claim_ref in claim_ids)
            if ok:
                complete += 1
        m["conflict_matrix_complete"] = complete / len(conflict)
    else:
        synth_cm = read_text(os.path.join(out_dir, "synthesis.md"))
        m["conflict_matrix_complete"] = 0.0 if _synthesis_declares_conflict(synth_cm) else None

    # ---- synthesis sections / assess-proposed signal ----
    synth = read_text(os.path.join(out_dir, "synthesis.md"))
    m["synthesis_section_coverage"] = sum(
        1 for s in REQUIRED_SECTIONS if s in synth.lower()) / len(REQUIRED_SECTIONS)
    m["constraints_enumerated"] = (
        1.0 if (re.search(r"^#{1,6}.*constraint", synth, re.I | re.M) and re.search(r"^-\s", synth, re.M)) else 0.0)
    m["proposal_separated"] = (
        1.0 if re.search(r"^#{1,6}.*(propos|recommend)", synth, re.I | re.M) else 0.0)

    return m


def composite(metrics):
    vals = [metrics[k] for k in METRIC_ORDER if metrics.get(k) is not None]
    return (sum(vals) / len(vals)) if vals else 0.0


def summarize_case(path):
    case_json = {}
    cj = os.path.join(path, "case.json")
    if os.path.exists(cj):
        try:
            case_json = json.load(open(cj, encoding="utf-8"))
        except Exception:
            case_json = {}
    base = metrics_for(os.path.join(path, "base"))
    skill = metrics_for(os.path.join(path, "skill"))
    base_public = {k: v for k, v in base.items() if not k.startswith("_")}
    skill_public = {k: v for k, v in skill.items() if not k.startswith("_")}
    gain = {}
    for k in METRIC_ORDER:
        b, s = base_public.get(k), skill_public.get(k)
        if b is None and s is None:
            gain[k] = None
        elif b is None:
            gain[k] = round(s, 4)
        elif s is None:
            gain[k] = round(-b, 4)
        else:
            gain[k] = round(s - b, 4)
    return {
        "case_id": case_json.get("case_id", os.path.basename(path)),
        "dispatch": case_json.get("dispatch"),
        "focus": case_json.get("focus"),
        "base": {"metrics": base_public,
                 "validator": base.get("_validator")},
        "skill": {"metrics": skill_public,
                  "validator": skill.get("_validator")},
        "gain": gain,
        "base_composite": round(composite(base_public), 4),
        "skill_composite": round(composite(skill_public), 4),
        "composite_gain": round(composite(skill_public) - composite(base_public), 4),
    }


def render_report(cases, overall, out_dir, at):
    json_path = os.path.join(out_dir, "benchmark-report.json")
    md_path = os.path.join(out_dir, "benchmark-report.md")
    payload = {
        "harness": "SystematicLiteratureReview benchmark.py self-check",
        "at": at,
        "fairness_note": ("same validator and same metric functions applied identically to base/ and skill/ "
                          "of the same case; synthetic exemplar outputs, not official scores or formal test outputs."),
        "metrics": METRIC_ORDER,
        "overall": overall,
        "cases": cases,
    }
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    lines = [
        "# Skill self-check benchmark report (synthetic)",
        "",
        f"- generated: {at}",
        f"- cases dir: {cases_dir}",
        "- fairness: same validator + same metrics on base/ vs skill/ of each case; "
          "synthetic exemplars, NOT official scores / NOT formal test outputs.",
        "",
        "| case | dispatch | focus | base→skill composite | validator(base) | validator(skill) |",
        "|-|-|-|-|-|-|",
    ]
    for c in cases:
        lines.append(
            f"| {c['case_id']} | {c['dispatch']} | {c['focus']} | "
            f"{c['base_composite']} → {c['skill_composite']} (Δ {c['composite_gain']:+}) | "
            f"{c['base']['validator']['status']} | {c['skill']['validator']['status']} |")
    lines += [
        "",
        "## Metric deltas (skill − base; `null` = not applicable in one arm)",
        "",
    ]
    names = [c["case_id"] for c in cases]
    lines.append("| metric | " + " | ".join(names) + " |")
    lines.append("|-" + "|-".join("-" * len(n) for n in names) + "|")
    for k in METRIC_ORDER:
        cells = []
        for c in cases:
            v = c["gain"].get(k)
            cells.append("" if v is None else f"{v:+.3f}")
        lines.append("| " + k + " | " + " | ".join(cells) + " |")
    lines += [
        "",
        f"## Overall composite gain: {overall['mean_composite_gain']:+.4f} "
        f"(mean of {overall['n_cases']} case composite gains)",
        "",
        "## Re-run",
        "",
        "```",
        f"python3 scripts/benchmark.py references/benchmark-cases --out-dir <dir>",
        "```",
        "",
    ]
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return json_path, md_path, payload


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cases_dir")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args(argv)

    global cases_dir
    cases_dir = os.path.abspath(args.cases_dir)
    out_dir = os.path.abspath(args.out_dir) if args.out_dir else cases_dir
    os.makedirs(out_dir, exist_ok=True)

    case_paths = sorted(
        (p for p in os.scandir(cases_dir)
         if p.is_dir() and os.path.isdir(os.path.join(p.path, "base"))
         and os.path.isdir(os.path.join(p.path, "skill"))),
        key=lambda p: p.name,
    )
    if not case_paths:
        print(f"no cases with base/ and skill/ found under {cases_dir}", file=sys.stderr)
        return 2

    at = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    cases = [summarize_case(p.path) for p in case_paths]
    gains = [c["composite_gain"] for c in cases if c["composite_gain"] is not None]
    overall = {
        "n_cases": len(cases),
        "mean_composite_gain": round(sum(gains) / len(gains), 4) if gains else 0.0,
    }
    json_path, md_path, payload = render_report(cases, overall, out_dir, at)

    # stdout summary
    print(json.dumps({
        "at": at,
        "cases_dir": cases_dir,
        "out_dir": out_dir,
        "overall": overall,
        "per_case": [
            {"case_id": c["case_id"], "base_composite": c["base_composite"],
             "skill_composite": c["skill_composite"], "composite_gain": c["composite_gain"],
             "validator": [c["base"]["validator"]["status"], c["skill"]["validator"]["status"]]}
            for c in cases
        ],
    }, ensure_ascii=False, indent=2))
    print(f"REPORT_WRITTEN={json_path}")
    print(f"REPORT_MD={md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())