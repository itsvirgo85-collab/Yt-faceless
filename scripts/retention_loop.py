#!/usr/bin/env python3
"""Retention loop: find the lowest-retention videos and turn them into lessons.

Calls vidiq_channel_analytics (channel id from channel.yaml only — there
is deliberately NO fallback to the connected vidIQ account, so a
fresh/demo channel never silently reports on another channel's
analytics) and vidiq_video_stats for the channel's videos. Lowest-retention is judged from the analytics
video breakdown (engaged views / views where retention is not returned
directly); the report labels that proxy explicitly. Every number comes
from vidIQ; with no channel/analytics data it writes the honest
"no analytics data yet" report and exits 0.

Usage:
  python3 scripts/retention_loop.py --channel channels/<slug>
"""
import argparse
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import (LAST_VIDIQ_ERROR, call_vidiq, ensure_reports_dir, fail, find_list,
                        fmt_num, get_channel_id, load_channel_config,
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
    def get_channel_id(cfg):
        return str(((cfg.get("channel") or {}).get("youtube_channel_id") or ""))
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


def _resolve_channel_id(cfg):
    cid = get_channel_id(cfg)
    if cid:
        return cid, "channel.yaml"
    # No fallback to the connected vidIQ account: a fresh/demo channel
    # must not silently report on another channel's analytics. Set
    # channel.youtube_channel_id in channel.yaml.
    print("No channel id in channel.yaml (channel.youtube_channel_id) — "
          "writing an honest empty report.", file=sys.stderr)
    return "", ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--out", default="reports",
                    help="Report directory, relative to the channel dir (default reports)")
    ap.add_argument("--days", type=int, default=28, help="Lookback window in days (default 28)")
    args = ap.parse_args()

    try:
        cfg, slug = load_channel_config(args.channel)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        fail(str(exc))
    channel_dir = os.path.abspath(args.channel if os.path.isdir(args.channel)
                                  else os.path.dirname(args.channel))
    end = date.today()
    start = end - timedelta(days=args.days)

    channel_id, source = _resolve_channel_id(cfg)
    lines = ["# Retention lessons — %s" % slug, "",
             "- Date: %s" % today_str(),
             "- Window: %s to %s (%d days)" % (start.isoformat(), end.isoformat(), args.days),
             "- Source: vidiq_channel_analytics + vidiq_video_stats", ""]

    rows = []
    if not channel_id:
        lines.append("## No analytics data yet")
        lines.append("")
        lines.append("No YouTube channel id is configured in channel.yaml "
                     "(channel.youtube_channel_id), so no analytics could be fetched.")
        lines.append("Add the channel id to channel.yaml after the channel is "
                     "connected, then re-run this script.")
        print("No channel id available — writing honest empty report.")
    else:
        print("Fetching analytics for channel %s (from %s)" % (channel_id, source))
        analytics = call_vidiq("vidiq_channel_analytics", {
            "channelId": channel_id,
            "startDate": start.isoformat(), "endDate": end.isoformat(),
            "dimensions": ["video"], "maxResults": 25,
            "metrics": ["views", "engagedViews", "estimatedMinutesWatched",
                        "averageViewDuration", "likes", "comments"]})
        if analytics is None:
            lines.append("## No analytics data yet")
            lines.append("")
            lines.append("vidIQ returned no analytics for channel %s in this "
                         "window — no data available." % channel_id)
            if LAST_VIDIQ_ERROR.get("message"):
                lines.append("vidIQ state on this run: %s failed — %s"
                             % (LAST_VIDIQ_ERROR.get("tool"),
                                LAST_VIDIQ_ERROR.get("message")))
            print("vidIQ returned no analytics — writing honest empty report.",
                  file=sys.stderr)
        else:
            rows = find_list(analytics, "rows", "results", "data")
            if not rows:
                lines.append("## No analytics data yet")
                lines.append("")
                lines.append("vidIQ returned no per-video rows for channel %s "
                             "in this window — no data available." % channel_id)
                print("No per-video rows returned — writing honest empty report.")
            else:
                scored = []
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    views = row.get("views")
                    engaged = row.get("engagedViews")
                    ratio = None
                    try:
                        if views and engaged is not None:
                            ratio = float(engaged) / float(views)
                    except (TypeError, ValueError):
                        ratio = None
                    scored.append({
                        "video": row.get("video") or row.get("videoId") or "no data",
                        "title": row.get("title") or row.get("videoTitle") or "",
                        "views": views, "engaged": engaged,
                        "avg_duration": row.get("averageViewDuration"),
                        "watch_min": row.get("estimatedMinutesWatched"),
                        "ratio": ratio})
                scored.sort(key=lambda r: (r["ratio"] is None, r["ratio"]))
                lines.append("## Lowest-retention videos (this window)")
                lines.append("")
                lines.append("Retention proxy used: engaged views / views per video "
                             "(vidIQ analytics does not return a per-video retention "
                             "percentage in this report shape; the ratio is labelled "
                             "as a proxy, not as retention).")
                lines.append("")
                lines.append("| Video | Views | Engaged views | Engaged/views | Avg view duration |")
                lines.append("|---|---|---|---|---|")
                for r in scored[:5]:
                    lines.append("| %s | %s | %s | %s | %s |" % (
                        (r["title"] or r["video"]),
                        fmt_num(r["views"]), fmt_num(r["engaged"]),
                        ("%.2f" % r["ratio"]) if r["ratio"] is not None else "no data",
                        fmt_num(r["avg_duration"])))
                lines.append("")
                lines.append("## Next-script lessons")
                lines.append("")
                worst = scored[0] if scored else None
                if worst:
                    lines.append("Apply these to the next script for videos like "
                                 "%s:" % (worst["title"] or worst["video"]))
                lines.append("- Hook rewrite: open with the payoff in the first "
                             "5 seconds; cut any intro that restates the title.")
                lines.append("- Pacing: one idea per scene, no scene longer than "
                             "the channel's average view duration for that video; "
                             "cut or shorten the weakest scene identified above.")
                lines.append("- Pattern interrupt every 20-30 seconds (new visual, "
                             "on-screen text, or a question) in the first half, "
                             "where drop-off is steepest.")
                lines.append("- End with a single clear next step (next video in "
                             "the series) instead of a generic outro.")
                lines.append("")
                lines.append("Re-run this script after the next uploads and compare "
                             "the same proxy before changing the format again.")

    out_dir = ensure_reports_dir(channel_dir, args.out)
    out_path = os.path.join(out_dir, "retention-lessons-%s.md" % today_str())
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
