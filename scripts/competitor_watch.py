#!/usr/bin/env python3
"""Competitor watch: what competitors covered that this channel has not.

Reads competitors from channel.yaml (competitors: list of
{name, handle_or_id, url}). For each one, calls vidiq_channel_videos
(and vidiq_get_channels_by_ids when a UC id is known) and compares
recent titles against published.json + keywords.md. A competitor
whose handle/id cannot be resolved is logged and skipped, never a crash.

Usage:
  python3 scripts/competitor_watch.py --channel channels/<slug>
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import (call_vidiq, ensure_reports_dir, fail, find_list,
                        fmt_num, load_channel_config, published_titles,
                        read_keywords, read_published, today_str)
except ImportError:
    import json as _j, yaml as _y
    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))
    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr); sys.exit(c)
    def today_str():
        from datetime import date
        return date.today().isoformat()
    def ensure_reports_dir(d, out=None):
        p = os.path.join(d, out) if out else os.path.join(d, "reports")
        os.makedirs(p, exist_ok=True); return p
    def call_vidiq(t, a):
        import subprocess as _s
        p = _s.run(["/opt/hatch/bin/vidiq-mcp", "call-tool", "--name", t,
                    "--arguments-json", _j.dumps(a or {})],
                   capture_output=True, text=True, timeout=180)
        try:
            env = _j.loads(p.stdout); sc = env.get("structuredContent")
            return sc if isinstance(sc, dict) else env
        except Exception:
            return None
    def find_list(data, *keys):
        if isinstance(data, list): return data
        if isinstance(data, dict):
            for k in keys:
                if isinstance(data.get(k), list): return data[k]
            for v in data.values():
                if isinstance(v, list) and v and isinstance(v[0], dict): return v
        return []
    def fmt_num(v): return "no data" if v is None else str(v)
    def read_keywords(d):
        p = os.path.join(d, "keywords.md"); out=[]
        if os.path.isfile(p):
            for line in open(p, encoding="utf-8"):
                line=line.strip().lstrip("- ").strip()
                if line and not line.startswith("#"): out.append(line)
        return out
    def read_published(d):
        p=os.path.join(d,"published.json")
        return _j.load(open(p)) if os.path.isfile(p) else []
    def published_titles(d):
        return {str(x.get("title","")).lower() for x in read_published(d) if isinstance(x, dict)}


def _words(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _covered(title, own_titles, own_keywords):
    t = title.lower()
    if t in own_titles:
        return True
    for kw in own_keywords:
        if kw and kw.lower() in t:
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--out", default="reports",
                    help="Report directory, relative to the channel dir (default reports)")
    args = ap.parse_args()

    try:
        cfg, slug = load_channel_config(args.channel)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        fail(str(exc))
    channel_dir = os.path.abspath(args.channel if os.path.isdir(args.channel)
                                  else os.path.dirname(args.channel))
    competitors = cfg.get("competitors") or []
    own_titles = published_titles(channel_dir)
    own_keywords = read_keywords(channel_dir)

    lines = ["# Competitor watch — %s" % slug, "",
             "- Date: %s" % today_str(),
             "- Competitors configured: %d" % len(competitors),
             "- Own published videos (published.json): %d" % len(read_published(channel_dir)),
             "- Own keywords (keywords.md): %d" % len(own_keywords), ""]

    if not competitors:
        lines.append("No competitors configured in channel.yaml "
                     "(competitors: list of {name, handle_or_id, url}).")
        lines.append("Add at least one competitor to enable this watch.")
        print("No competitors configured for channel '%s' — writing empty report." % slug)
    else:
        lines.append("## Topics competitors covered that this channel has not")
        lines.append("")
        uncovered_any = False
        for comp in competitors:
            if isinstance(comp, str):
                comp = {"name": comp, "handle_or_id": comp}
            name = comp.get("name") or comp.get("handle_or_id") or "unknown"
            handle = comp.get("handle_or_id") or comp.get("url") or ""
            print("Checking competitor: %s (%s)" % (name, handle or "no handle/id"))
            lines.append("### %s" % name)
            if handle:
                lines.append("- Handle/ID/URL (from config): %s" % handle)
            if not handle:
                lines.append("- No handle_or_id in config — skipped (cannot resolve).")
                print("  skipped: no handle_or_id", file=sys.stderr)
                continue
            meta = None
            if str(handle).startswith("UC"):
                meta = call_vidiq("vidiq_get_channels_by_ids",
                                  {"channelIds": [str(handle)]})
            videos = call_vidiq("vidiq_channel_videos",
                                {"channelId": str(handle), "videoFormat": "long"})
            if videos is None:
                lines.append("- vidIQ returned no data for this competitor "
                             "(handle may not resolve) — skipped, not an error.")
                print("  no data from vidIQ for %s — skipped" % name, file=sys.stderr)
                continue
            rows = find_list(videos, "videos", "results")
            if meta:
                meta_rows = find_list(meta, "channels", "results")
                if meta_rows:
                    m = meta_rows[0]
                    lines.append("- Subscribers: %s | Total views: %s | Videos: %s"
                                 % (fmt_num(m.get("subscriberCount")),
                                    fmt_num(m.get("viewCount")),
                                    fmt_num(m.get("videoCount"))))
            if not rows:
                lines.append("- No recent videos returned by vidIQ.")
                continue
            lines.append("")
            lines.append("| Recent title | Views | Covered by us? |")
            lines.append("|---|---|---|")
            for row in rows[:10]:
                title = row.get("title") or "no data"
                covered = _covered(title, own_titles, own_keywords)
                if not covered:
                    uncovered_any = True
                lines.append("| %s | %s | %s |" % (
                    str(title).replace("|", "/"), fmt_num(row.get("viewCount")),
                    "yes" if covered else "**NO — gap**"))
            lines.append("")
        if not uncovered_any and competitors:
            lines.append("No gaps found in the recent titles vidIQ returned "
                         "for the configured competitors on this run.")

    out_dir = ensure_reports_dir(channel_dir, args.out)
    out_path = os.path.join(out_dir, "competitor-watch-%s.md" % today_str())
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
