#!/usr/bin/env python3
"""Render a real PDF/PNG preview from an assessment result.json.

Usage:
    python3 scripts/render_preview.py /app/output/result.json /app/output/preview

Writes <prefix>.png and <prefix>.pdf (A4-ish, 150 dpi) when Pillow is available;
otherwise writes a Markdown fallback <prefix>.md so a preview is still produced.
The preview is a human-inspection summary; result.json remains the machine
contract. It never invents content: every line is derived from result.json.
Text is wrapped by measured pixel width so CJK and long decision conditions are
not truncated.
"""
from __future__ import annotations

import json
import sys

W, H = 1240, 1754  # A4 at 150 dpi
MARGIN = 60
LINE = 26


def _wrap_pixels(draw, text, font, max_width):
    """Wrap text by measured pixel width; falls back to per-character for CJK."""
    text = str(text)
    if not text:
        return [""]
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        trial = cur + ch
        try:
            width = draw.textlength(trial, font=font)
        except Exception:
            width = len(trial) * 9
        if width > max_width and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = trial
    if cur or not lines:
        lines.append(cur)
    return lines or [""]


def _markdown(result_path, prefix, d):
    lines = ["# Research topic & novelty assessment preview", "",
             f"- case_id: {d.get('case_id')}",
             f"- status: {d.get('status')}", ""]
    rq = d.get("research_question", {}) or {}
    lines += ["## Falsifiable question", "",
              f"- object: {rq.get('object', 'unknown')}",
              f"- comparator: {rq.get('comparator', 'unknown')}",
              f"- falsification test: {rq.get('falsification_test', 'unknown')}", ""]
    lines += [f"## Innovation claims ({len(d.get('innovation_claims', []) or [])})", ""]
    for c in d.get("innovation_claims", []) or []:
        lines.append(f"- [{c.get('claim_id')}] {c.get('verdict')} ({c.get('claim_type')}) conf={c.get('confidence')}")
        lines.append(f"  - claim: {c.get('claim_text')}")
        lines.append(f"  - nearest_sources: {', '.join(c.get('nearest_sources') or []) or '(none)'}")
        lines.append(f"  - basis/reason: {c.get('novelty_basis')} / {c.get('reason')}")
    lines += ["", f"## Feasibility audit ({len(d.get('feasibility_audit', []) or [])})", ""]
    for r in d.get("feasibility_audit", []) or []:
        lines.append(f"- [{r.get('prerequisite_id')}] {r.get('category')} -> {r.get('status')} / {r.get('decision_link')}")
        lines.append(f"  - statement: {r.get('statement')}")
        lines.append(f"  - verify: {r.get('verification_action')}")
        lines.append(f"  - failure: {r.get('failure_consequence')}")
    syn = d.get("synthesis", {}) or {}
    lines += ["", f"## Conflicts registered ({len(syn.get('conflicts', []) or [])})", ""]
    for c in syn.get("conflicts", []) or []:
        lines.append(f"- [{c.get('conflict_id')}] {c.get('description')}")
        lines.append(f"  - resolution: {c.get('resolution')}")
        lines.append(f"  - retained_uncertainty: {c.get('retained_uncertainty')}")
    lines += ["", "## Bounded recommendation", "", str(syn.get("recommendation", "unknown")), ""]
    out = prefix + ".md"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return out


def render(result_path, prefix):
    with open(result_path, "r", encoding="utf-8") as fh:
        d = json.load(fh)
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        out = _markdown(result_path, prefix, d)
        print(f"Pillow unavailable; wrote Markdown preview {out}")
        return (out,)

    def _font(size=18):
        for path in (
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
        return ImageFont.load_default()

    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)
    title_f = _font(30)
    head_f = _font(22)
    body_f = _font(18)
    max_w = W - 2 * MARGIN - 12

    y = MARGIN
    draw.text((MARGIN, y), "Research topic & novelty assessment", fill="#111111", font=title_f)
    y += 44
    draw.text((MARGIN, y), f"case_id: {d.get('case_id')}    status: {d.get('status')}", fill="#333333", font=body_f)
    y += 34

    def new_page_if_needed(needed=LINE):
        nonlocal img, draw, y
        if y + needed > H - MARGIN - LINE:
            img.save(prefix + f".part{getattr(new_page_if_needed, 'n', 0)}.png", "PNG")
            new_page_if_needed.n = getattr(new_page_if_needed, "n", 0) + 1
            img = Image.new("RGB", (W, H), "white")
            draw = ImageDraw.Draw(img)
            y = MARGIN

    def section(title):
        nonlocal y
        new_page_if_needed(60)
        y += 10
        draw.text((MARGIN, y), title, fill="#0b5394", font=head_f)
        y += 30

    def para(text, prefix_txt=""):
        nonlocal y
        for ln in _wrap_pixels(draw, prefix_txt + str(text), body_f, max_w):
            new_page_if_needed(LINE)
            draw.text((MARGIN + 12, y), ln, fill="#222222", font=body_f)
            y += LINE

    rq = d.get("research_question", {}) or {}
    section("Falsifiable question")
    para("object: " + str(rq.get("object", "unknown")))
    para("comparator: " + str(rq.get("comparator", "unknown")))
    para("falsification test: " + str(rq.get("falsification_test", "unknown")))

    section(f"Innovation claims ({len(d.get('innovation_claims', []) or [])})")
    for c in d.get("innovation_claims", []) or []:
        para(f"[{c.get('claim_id')}] {c.get('verdict')} ({c.get('claim_type')}) conf={c.get('confidence')}")
        para("claim: " + str(c.get("claim_text")))
        para("nearest_sources: " + (", ".join(c.get("nearest_sources") or []) or "(none -> verdict must not be novel_within_corpus)"))
        para("basis: " + str(c.get("novelty_basis")))
        para("reason: " + str(c.get("reason")))

    section(f"Feasibility audit ({len(d.get('feasibility_audit', []) or [])})")
    for r in d.get("feasibility_audit", []) or []:
        para(f"[{r.get('prerequisite_id')}] {r.get('category')} -> {r.get('status')} / {r.get('decision_link')}")
        para("statement: " + str(r.get("statement")))
        para("verify: " + str(r.get("verification_action")))
        para("failure: " + str(r.get("failure_consequence")))

    syn = d.get("synthesis", {}) or {}
    section(f"Conflicts registered ({len(syn.get('conflicts', []) or [])})")
    for c in syn.get("conflicts", []) or []:
        para(f"[{c.get('conflict_id')}] " + str(c.get("description")))
        para("resolution: " + str(c.get("resolution")))
        para("retained_uncertainty: " + str(c.get("retained_uncertainty")))

    section("Bounded recommendation")
    para(syn.get("recommendation", "unknown"))

    footer_f = _font(15)
    new_page_if_needed(LINE)
    draw.text((MARGIN, H - MARGIN - LINE),
              "Preview generated from result.json - machine contract remains authoritative.",
              fill="#777777", font=footer_f)

    img.save(prefix + ".png", "PNG")
    img.convert("RGB").save(prefix + ".pdf", "PDF", resolution=150.0)
    return prefix + ".png", prefix + ".pdf"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    out = render(sys.argv[1], sys.argv[2])
    print("wrote " + ", ".join(out))
