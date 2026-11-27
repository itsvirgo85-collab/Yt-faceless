#!/usr/bin/env python3
"""Batch-produce a full week queue of video packages.

Reads queue.json + keywords.md and the batch.week_queue setting
(shorts + longs) from channel.yaml. Scaffolds each video as a new
package (script.md + scenes.yaml + upload-sheet.md, from templates/
when present, otherwise minimal equivalents — noted in the report).
Runs quality_gates.py + seo_pack.py per video as subprocesses when
those scripts exist alongside this one; when missing they are noted
as skipped, never faked. Writes ONE verification report
reports/batch-YYYY-Www.md listing every video, gate results, and
what is still unrendered.

Default mode scaffolds + verifies WITHOUT full video render.
--render renders Shorts only (Longs stay scaffolded) and says so;
it calls build_short.py when present, otherwise Shorts stay scaffolded.

Usage:
  python3 scripts/batch_produce.py --channel channels/<slug> [--week YYYY-Www] [--render]
"""
import argparse
import os
import subprocess
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import (ensure_reports_dir, fail, load_channel_config,
                        read_keywords, read_queue, slugify, today_str,
                        week_label)
except ImportError:
    import json as _j, yaml as _y
    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))
    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr); sys.exit(c)
    def today_str():
        from datetime import date as _d
        return _d.today().isoformat()
    def week_label(d=None):
        d = d or date.today(); iso = d.isocalendar()
        return "%04d-W%02d" % (iso[0], iso[1])
    def ensure_reports_dir(d, out=None):
        p = os.path.join(d, out) if out else os.path.join(d, "reports")
        os.makedirs(p, exist_ok=True); return p
    def read_keywords(d):
        p = os.path.join(d, "keywords.md"); out=[]
        if os.path.isfile(p):
            for line in open(p, encoding="utf-8"):
                line=line.strip().lstrip("- ").strip()
                if line and not line.startswith("#"): out.append(line)
        return out
    def read_queue(d):
        p=os.path.join(d,"queue.json")
        return _j.load(open(p)) if os.path.isfile(p) else {}
    def slugify(t):
        import re as _r
        return _r.sub(r"[^a-z0-9]+", "-", (t or "").lower()).strip("-") or "video"


def _next_number(videos_dir):
    n = 0
    if os.path.isdir(videos_dir):
        for name in os.listdir(videos_dir):
            head = name.split("-")[0]
            if head.isdigit():
                n = max(n, int(head))
    return n + 1


def _load_template(channel_dir, name):
    base_dir = os.path.dirname(os.path.dirname(channel_dir))
    for cand in (os.path.join(base_dir, "templates", name),
                 os.path.join(channel_dir, "templates", name)):
        if os.path.isfile(cand):
            with open(cand, encoding="utf-8") as fh:
                return fh.read(), cand
    return None, None


def _fill(text, title, keyword, kind, channel_name):
    repl = {"{{TITLE}}": title, "{{title}}": title,
            "{{KEYWORD}}": keyword, "{{keyword}}": keyword,
            "{{TYPE}}": kind, "{{type}}": kind,
            "{{HOOK}}": "Hook for: %s" % keyword,
            "{{CHANNEL_NAME}}": channel_name,
            "{{DATE}}": today_str(),
            "{{TITLE_SHORT}}": title[:40]}
    for key, val in repl.items():
        text = text.replace(key, val)
    return text


def _run_optional(script_path, pkg, channel_dir, extra_args=None):
    """Run a gate script if present. Returns (status, detail)."""
    if not os.path.isfile(script_path):
        return "skipped", "script not present: %s" % os.path.basename(script_path)
    proc = subprocess.run([sys.executable, script_path, "--channel", channel_dir,
                           "--video", pkg] + list(extra_args or []),
                          capture_output=True, text=True, timeout=300)
    tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
    detail = tail[-1] if tail else ""
    return ("pass" if proc.returncode == 0 else "FAIL"), detail


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--week", default=None, help="Week label YYYY-Www (default: current week)")
    ap.add_argument("--render", action="store_true",
                    help="Also render Shorts (Longs stay scaffolded); needs build_short.py")
    args = ap.parse_args()

    try:
        cfg, slug = load_channel_config(args.channel)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        fail(str(exc))
    channel_dir = os.path.abspath(args.channel if os.path.isdir(args.channel)
                                  else os.path.dirname(args.channel))
    week = args.week or week_label()
    keywords = read_keywords(channel_dir)
    queue = read_queue(channel_dir)
    batch_cfg = cfg.get("batch") or {}
    week_queue = batch_cfg.get("week_queue") or {}
    n_shorts = int(week_queue.get("shorts", 3))
    n_longs = int(week_queue.get("longs", 1))
    print("Batch %s for '%s': %d shorts + %d longs (from batch.week_queue)"
          % (week, slug, n_shorts, n_longs))
    if not keywords:
        fail("No keywords in %s/keywords.md — nothing to build the queue from."
             % channel_dir)

    videos_dir = os.path.join(channel_dir, "videos")
    os.makedirs(videos_dir, exist_ok=True)
    scripts_dir = os.path.dirname(os.path.abspath(__file__))
    quality_path = os.path.join(scripts_dir, "quality_gates.py")
    seo_path = os.path.join(scripts_dir, "seo_pack.py")
    build_short = os.path.join(scripts_dir, "build_short.py")

    plan = ([("short", kw) for kw in keywords[:n_shorts]] +
            [("long", kw) for kw in keywords[n_shorts:n_shorts + n_longs]])
    if len(plan) < n_shorts + n_longs:
        print("WARNING: only %d keyword(s) available for %d planned videos; "
              "scaffolding %d." % (len(keywords), n_shorts + n_longs, len(plan)),
              file=sys.stderr)

    rows = []
    num = _next_number(videos_dir)
    for kind, keyword in plan:
        pkg_name = "%03d-%s-%s" % (num, slugify(keyword)[:40], kind)
        pkg = os.path.join(videos_dir, pkg_name)
        os.makedirs(os.path.join(pkg, "images"), exist_ok=True)
        os.makedirs(os.path.join(pkg, "voice"), exist_ok=True)
        os.makedirs(os.path.join(pkg, "frames"), exist_ok=True)
        title = keyword.strip().title()
        script_tpl, script_src = _load_template(channel_dir, "script.md")
        scenes_tpl, scenes_src = _load_template(channel_dir, "scenes.yaml")
        sheet_tpl, sheet_src = _load_template(channel_dir, "upload-sheet.md")
        if script_tpl:
            content = _fill(script_tpl, title, keyword, kind, cfg.get("channel", {}).get("name", slug))
        else:
            content = ("# %s\n\nKeyword: %s\n\n[Script to be written — scaffolded by "
                       "batch_produce.py; no template script.md was found.]\n"
                       % (title, keyword))
        with open(os.path.join(pkg, "script.md"), "w", encoding="utf-8") as fh:
            fh.write(content)
        if scenes_tpl:
            content = _fill(scenes_tpl, title, keyword, kind, cfg.get("channel", {}).get("name", slug))
        else:
            # Schema-valid minimal scaffold (matches load_scenes: each scene
            # needs image + duration + narration). Images/voice do not exist
            # yet, so quality gates will fail on the missing files until the
            # package is built — that failure is expected and reported.
            content = ("type: %s\nkeyword: \"%s\"\ntitle: \"%s\"\nscenes:\n"
                       "  - image: \"images/scene0.webp\"\n    duration: 10\n"
                       "    narration: \"[Hook for: %s]\"\n"
                       "  - image: \"images/scene1.webp\"\n    duration: 10\n"
                       "    narration: \"[Main point for: %s]\"\n"
                       "  - image: \"images/scene2.webp\"\n    duration: 10\n"
                       "    narration: \"[Close for: %s]\"\n"
                       % (kind, keyword, title, keyword, keyword, keyword))
        with open(os.path.join(pkg, "scenes.yaml"), "w", encoding="utf-8") as fh:
            fh.write(content)
        if sheet_tpl:
            content = _fill(sheet_tpl, title, keyword, kind, cfg.get("channel", {}).get("name", slug))
        else:
            content = ("# Upload sheet — %s\n\n- Title: %s\n- Keyword: %s\n"
                       "- Type: %s\n- Status: scaffolded, unrendered\n"
                       % (pkg_name, title, keyword, kind))
        with open(os.path.join(pkg, "upload-sheet.md"), "w", encoding="utf-8") as fh:
            fh.write(content)
        template_note = ("templates used" if script_src else
                         "no templates found — minimal scaffold used")

        q_status, q_detail = _run_optional(quality_path, pkg, channel_dir)
        s_status, s_detail = _run_optional(seo_path, pkg, channel_dir,
                                             ["--keyword", keyword])

        rendered = "no (scaffold only)"
        if args.render and kind == "short":
            if os.path.isfile(build_short):
                proc = subprocess.run([sys.executable, build_short, "--channel",
                                       channel_dir, "--video", pkg],
                                      capture_output=True, text=True, timeout=900)
                rendered = ("yes" if proc.returncode == 0 and
                            os.path.isfile(os.path.join(pkg, "video.mp4"))
                            else "FAILED: %s" % ((proc.stderr or "").strip()[-200:]))
            else:
                rendered = "no — build_short.py not present; Short stays scaffolded"
        elif args.render and kind == "long":
            rendered = "no — --render renders Shorts only; Longs stay scaffolded"

        print("  %s (%s): %s | quality=%s seo=%s | rendered: %s"
              % (pkg_name, kind, keyword, q_status, s_status, rendered))
        rows.append({"pkg": pkg_name, "kind": kind, "keyword": keyword,
                     "quality": q_status, "quality_detail": q_detail,
                     "seo": s_status, "seo_detail": s_detail,
                     "rendered": rendered, "templates": template_note})
        num += 1

    lines = ["# Batch verification — %s (%s)" % (slug, week), "",
             "- Date: %s" % today_str(),
             "- Planned: %d shorts + %d longs (batch.week_queue)" % (n_shorts, n_longs),
             "- Scaffolded: %d video package(s)" % len(rows),
             "- Mode: %s" % ("render Shorts" if args.render else "scaffold + verify only (no full render)"),
             "",
             "| Package | Type | Keyword | Quality gates | SEO pack | Rendered |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            r["pkg"], r["kind"], r["keyword"], r["quality"], r["seo"], r["rendered"]))
    lines.append("")
    for r in rows:
        lines.append("### %s" % r["pkg"])
        lines.append("- Templates: %s" % r["templates"])
        lines.append("- Quality gates: %s%s" % (r["quality"],
                     (" — " + r["quality_detail"]) if r["quality_detail"] else ""))
        lines.append("- SEO pack: %s%s" % (r["seo"],
                     (" — " + r["seo_detail"]) if r["seo_detail"] else ""))
        lines.append("- Rendered: %s" % r["rendered"])
        lines.append("")
    lines.append("## Still unrendered")
    lines.append("")
    unrendered = [r["pkg"] for r in rows if not str(r["rendered"]).startswith("yes")]
    if unrendered:
        lines.extend("- %s" % p for p in unrendered)
    else:
        lines.append("None — every package in this batch rendered.")
    lines.append("")
    lines.append("Gate/SEO scripts not present are reported as 'skipped', never "
                 "as a pass — re-run after quality_gates.py / seo_pack.py exist.")

    out_dir = ensure_reports_dir(channel_dir, "reports")
    out_path = os.path.join(out_dir, "batch-%s.md" % week)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
