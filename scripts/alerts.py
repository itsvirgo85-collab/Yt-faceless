#!/usr/bin/env python3
"""Alerts: flag published videos beating the channel average.

Reads published.json and calls vidiq_video_stats for each published
video id. A video is flagged when its recent views beat the channel
average (over the published videos with stats) by >=
alerts.velocity_multiplier within alerts.window_days. CTR is reported
only where vidIQ returns it. With no published videos or no stats it
writes the honest empty report and exits 0.

Usage:
  python3 scripts/alerts.py --channel channels/<slug>
"""
import argparse
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import (call_vidiq, ensure_reports_dir, fail, find_list,
                        fmt_num, load_channel_config, read_published,
                        today_str)
except ImportError:
    import json as _j, subprocess as _s, yaml as _y
    def call_vidiq(t, a):
        p = _s.run(["/opt/hatch/bin/vidiq-mcp", "call-tool", "--name", t,
                    "--arguments-json", _j.dumps(a or {})],
                   capture_output=True, text=True, timeout=180)
        try:
            env = _j.loads(p.stdout); sc = env.get("structuredContent")
            return sc if isinstance(sc, dict) else env
        except Exception:
            return None
    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr); sys.exit(c)
    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))
    def read_published(d):
        p=os.path.join(d,"published.json")
        return _j.load(open(p)) if os.path.isfile(p) else []
    def today_str():
        from datetime import date as _d
        return _d.today().isoformat()
    def ensure_reports_dir(d, out=None):
        p = os.path.join(d, out) if out else os.path.join(d, "reports")
        os.makedirs(p, exist_ok=True); return p
    def find_list(data, *keys):
        if isinstance(data, list): return data
        if isinstance(data, dict):
            for k in keys:
                if isinstance(data.get(k), list): return data[k]
            for v in data.values():
                if isinstance(v, list) and v and isinstance(v[0], dict): return v
        return []
    def fmt_num(v): return "no data" if v is None else str(v)


def _video_views_from_stats(result):
    """Sum views over the returned stats points, or take the latest total."""
    rows = find_list(result or {}, "stats", "data", "results", "points")
    if not rows:
        if isinstance(result, dict):
            for key in ("views", "viewCount", "totalViews"):
                if result.get(key) is not None:
                    return result[key], len(rows)
        return None, 0
    total = None
    latest = None
    for row in rows:
        if not isinstance(row, dict):
            continue
        v = row.get("views", row.get("viewCount"))
        if v is not None:
            try:
                latest = float(v)
            except (TypeError, ValueError):
                pass
    # Stats points are snapshots: the latest point is the current total.
    return latest, len(rows)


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
    alerts_cfg = cfg.get("alerts") or {}
    try:
        multiplier = float(alerts_cfg.get("velocity_multiplier", 2.0))
    except (TypeError, ValueError):
        multiplier = 2.0
    try:
        window_days = int(alerts_cfg.get("window_days", 7))
    except (TypeError, ValueError):
        window_days = 7

    end = date.today()
    start = end - timedelta(days=window_days)
    published = read_published(channel_dir)

    lines = ["# Alerts — %s" % slug, "",
             "- Date: %s" % today_str(),
             "- Window: %s to %s (%d days)" % (start.isoformat(), end.isoformat(), window_days),
             "- Velocity multiplier (alerts.velocity_multiplier): %s" % multiplier,
             "- Published videos in published.json: %d" % len(published), ""]

    with_ids = [p for p in published if isinstance(p, dict) and p.get("video_id")]
    if not published:
        lines.append("## No published videos yet")
        lines.append("")
        lines.append("published.json is empty, so there is nothing to check for "
                     "velocity alerts. Add published videos (video_id, title, "
                     "published_date) and re-run.")
        print("No published videos — writing honest empty report.")
    elif not with_ids:
        lines.append("## No video ids to check")
        lines.append("")
        lines.append("%d published video(s) are listed, but none has a video_id, "
                     "so vidIQ stats cannot be fetched. Add video_id values to "
                     "published.json and re-run." % len(published))
        print("Published videos have no video_id — writing honest empty report.")
    else:
        stats = {}
        for item in with_ids:
            vid = item["video_id"]
            result = call_vidiq("vidiq_video_stats", {
                "videoId": vid, "granularity": "daily",
                "from": start.isoformat() + "T00:00:00Z",
                "to": end.isoformat() + "T00:00:00Z"})
            views, npts = _video_views_from_stats(result)
            stats[vid] = {"title": item.get("title") or vid, "views": views, "points": npts}
            print("  %s: views=%s (stats points=%d)"
                  % (vid, fmt_num(views), npts))
        known = [v["views"] for v in stats.values() if v["views"] is not None]
        if not known:
            lines.append("## No stats available")
            lines.append("")
            lines.append("vidIQ returned no view stats for any of the %d published "
                         "video(s) in this window — no data available." % len(with_ids))
            print("No stats returned — writing honest empty report.", file=sys.stderr)
        else:
            avg = sum(float(v) for v in known) / len(known)
            lines.append("- Channel average views (across %d video(s) with stats): %s"
                         % (len(known), fmt_num(avg)))
            lines.append("- Alert threshold: %.1fx average = %s views"
                         % (multiplier, fmt_num(avg * multiplier)))
            lines.append("")
            lines.append("## Flagged videos (beating the average by >= %.1fx)" % multiplier)
            lines.append("")
            flagged = [(vid, s) for vid, s in stats.items()
                       if s["views"] is not None and float(s["views"]) >= avg * multiplier]
            if not flagged:
                lines.append("None in this window.")
            else:
                for vid, s in flagged:
                    ratio = float(s["views"]) / avg if avg else 0
                    lines.append("### %s" % s["title"])
                    lines.append("- Video: https://www.youtube.com/watch?v=%s" % vid)
                    lines.append("- Views: %s (%.1fx channel average)" % (fmt_num(s["views"]), ratio))
                    lines.append("- CTR: no data (vidIQ video stats does not return CTR here)")
                    lines.append("- Follow-up: make a part 2 on the same topic; pin a "
                                 "comment linking the follow-up; post a community post "
                                 "while the video is hot.")
                    lines.append("")
            lines.append("## All checked videos")
            lines.append("")
            lines.append("| Title | Video | Views |")
            lines.append("|---|---|---|")
            for vid, s in stats.items():
                lines.append("| %s | %s | %s |" % (
                    str(s["title"]).replace("|", "/"), vid, fmt_num(s["views"])))
            lines.append("")

    out_dir = ensure_reports_dir(channel_dir, args.out)
    out_path = os.path.join(out_dir, "alerts-%s.md" % today_str())
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
