#!/usr/bin/env python3
"""Channel health dashboard: subs, views, CTR, retention, best/worst video.

Calls vidiq_channel_analytics (channel id from channel.yaml only — there
is deliberately NO fallback to the connected vidIQ account, so a
fresh/demo channel never silently reports on another channel's
analytics). Every number comes
from vidIQ or is marked "no data". With no channel/analytics data it
writes the honest empty dashboard and exits 0.

Usage:
  python3 scripts/health_dashboard.py --channel channels/<slug>
"""
import argparse
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import (LAST_VIDIQ_ERROR, call_vidiq, ensure_reports_dir, fail, find_list,
                        fmt_num, get_channel_id, load_channel_config,
                        today_str, week_label)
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
    def week_label(d=None):
        from datetime import date as _d
        d = d or _d.today(); iso = d.isocalendar()
        return "%04d-W%02d" % (iso[0], iso[1])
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


def _totals(result):
    """Pull totals out of an analytics result, generically."""
    totals = {}
    if not isinstance(result, dict):
        return totals
    for key in ("views", "engagedViews", "subscribersGained", "subscribersLost",
                "estimatedMinutesWatched", "averageViewDuration", "likes",
                "comments", "subscribers", "impressions", "averagePercentageViewed"):
        if result.get(key) is not None:
            totals[key] = result[key]
    rows = find_list(result, "rows", "results", "data")
    if rows and not totals:
        agg = {}
        for row in rows:
            if isinstance(row, dict):
                for k, v in row.items():
                    if isinstance(v, (int, float)):
                        agg[k] = agg.get(k, 0) + v
        totals.update(agg)
    return totals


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

    channel_id = get_channel_id(cfg)
    channel_source = "channel.yaml"
    # No fallback to the connected vidIQ account: a fresh/demo channel
    # must not silently report on another channel's analytics. Set
    # channel.youtube_channel_id in channel.yaml.
    if not channel_id:
        print("No channel id in channel.yaml (channel.youtube_channel_id) — "
              "writing an honest empty dashboard.", file=sys.stderr)

    lines = ["# Health dashboard — %s (%s)" % (slug, week_label()), "",
             "- Date: %s" % today_str(),
             "- Window: %s to %s (%d days)" % (start.isoformat(), end.isoformat(), args.days),
             "- Source: vidiq_channel_analytics", ""]

    if not channel_id:
        lines.append("## No analytics data yet")
        lines.append("")
        lines.append("No YouTube channel id is configured in channel.yaml "
                     "(channel.youtube_channel_id), so no analytics could be fetched.")
        lines.append("Subscribers, views, CTR, retention, best video and worst "
                     "video are all: no data.")
        lines.append("")
        lines.append("## Next actions")
        lines.append("")
        lines.append("- Connect the channel to vidIQ (or set channel.youtube_channel_id) and re-run.")
        print("No channel id available — writing honest empty dashboard.")
    else:
        print("Fetching analytics for channel %s (from %s)" % (channel_id, channel_source))
        analytics = call_vidiq("vidiq_channel_analytics", {
            "channelId": channel_id,
            "startDate": start.isoformat(), "endDate": end.isoformat(),
            "metrics": ["views", "engagedViews", "estimatedMinutesWatched",
                        "subscribersGained", "subscribersLost", "likes",
                        "comments", "averageViewDuration"]})
        per_video = call_vidiq("vidiq_channel_analytics", {
            "channelId": channel_id,
            "startDate": start.isoformat(), "endDate": end.isoformat(),
            "dimensions": ["video"], "maxResults": 25,
            "metrics": ["views", "engagedViews", "estimatedMinutesWatched",
                        "averageViewDuration"]})
        totals = _totals(analytics) if analytics else {}
        if analytics is None and per_video is None:
            lines.append("## No analytics data yet")
            lines.append("")
            lines.append("vidIQ returned no analytics for channel %s in this "
                         "window — no data available." % channel_id)
            if LAST_VIDIQ_ERROR.get("message"):
                lines.append("vidIQ state on this run: %s failed — %s"
                             % (LAST_VIDIQ_ERROR.get("tool"),
                                LAST_VIDIQ_ERROR.get("message")))
            print("vidIQ returned no analytics — writing honest empty dashboard.",
                  file=sys.stderr)
        else:
            subs_gained = totals.get("subscribersGained")
            subs_lost = totals.get("subscribersLost")
            net_subs = None
            try:
                if subs_gained is not None and subs_lost is not None:
                    net_subs = float(subs_gained) - float(subs_lost)
            except (TypeError, ValueError):
                net_subs = None
            views = totals.get("views")
            engaged = totals.get("engagedViews")
            ctr = totals.get("averagePercentageViewed")
            retention = None
            try:
                if views and engaged is not None:
                    retention = float(engaged) / float(views)
            except (TypeError, ValueError):
                retention = None
            lines.append("## Metrics (last %d days)" % args.days)
            lines.append("")
            lines.append("| Metric | Value |")
            lines.append("|---|---|")
            lines.append("| Views | %s |" % fmt_num(views))
            lines.append("| Engaged views | %s |" % fmt_num(engaged))
            lines.append("| Subscribers gained | %s |" % fmt_num(subs_gained))
            lines.append("| Subscribers lost | %s |" % fmt_num(subs_lost))
            lines.append("| Net subscribers | %s |" % fmt_num(net_subs))
            lines.append("| Watch time (minutes) | %s |" % fmt_num(totals.get("estimatedMinutesWatched")))
            lines.append("| Average view duration | %s |" % fmt_num(totals.get("averageViewDuration")))
            lines.append("| CTR | no data (vidIQ analytics does not return CTR in this report shape) |")
            lines.append("| Retention (engaged/views proxy) | %s |" %
                         (("%.2f" % retention) if retention is not None else "no data"))
            lines.append("")
            lines.append("Note: total subscriber count is not returned by this "
                         "analytics call; only gained/lost in the window are shown.")
            lines.append("")
            vrows = find_list(per_video or {}, "rows", "results", "data") if per_video else []
            lines.append("## Best / worst video (by views, this window)")
            lines.append("")
            if not vrows:
                lines.append("Best video: no data — vidIQ returned no per-video rows.")
                lines.append("Worst video: no data — vidIQ returned no per-video rows.")
            else:
                def _views(r):
                    try:
                        return float(r.get("views") or 0)
                    except (TypeError, ValueError):
                        return 0
                best = max(vrows, key=_views)
                worst = min(vrows, key=_views)
                lines.append("- Best video: %s — %s views" % (
                    best.get("title") or best.get("video") or "no data",
                    fmt_num(best.get("views"))))
                lines.append("- Worst video: %s — %s views" % (
                    worst.get("title") or worst.get("video") or "no data",
                    fmt_num(worst.get("views"))))
            lines.append("")
            lines.append("## Next actions")
            lines.append("")
            if not vrows:
                lines.append("- No per-video data yet — publish the next batch, then re-run.")
            else:
                lines.append("- Study the best video's hook and title; reuse that pattern "
                             "for the next two uploads.")
                lines.append("- Apply the retention lessons to the worst video's topic "
                             "before remaking it (see retention-lessons report).")
                lines.append("- Keep the publishing cadence from calendar.md; do not "
                             "change format on one week's data.")

    out_dir = ensure_reports_dir(channel_dir, args.out)
    out_path = os.path.join(out_dir, "health-%s.md" % week_label())
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
