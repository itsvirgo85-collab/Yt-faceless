#!/usr/bin/env python3
"""Trend radar: rising keywords, outlier videos and trending videos for a niche.

Calls only research vidIQ tools (no approval needed):
  vidiq_keyword_research (mode=rising), vidiq_outliers, vidiq_trending_videos.
Every number in the report comes from vidIQ; when a tool returns no
data the report says "no data available" instead of inventing a number.

Usage:
  python3 scripts/trend_radar.py --channel channels/<slug> [--country US] [--out reports/]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import (call_vidiq, ensure_reports_dir, fail, find_list,
                        fmt_num, fmt_score, get_niche, load_channel_config,
                        today_str)
except ImportError:  # fallback: minimal loader if common.py is absent
    import yaml as _yaml

    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _yaml.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))

    def get_niche(cfg):
        return str((cfg.get("channel") or {}).get("niche") or "")

    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr); sys.exit(c)

    def today_str():
        from datetime import date
        return date.today().isoformat()

    def ensure_reports_dir(d, out=None):
        p = os.path.join(d, out) if out else os.path.join(d, "reports")
        os.makedirs(p, exist_ok=True); return p

    def call_vidiq(t, a):
        import json as _j, subprocess as _s
        p = _s.run(["/opt/hatch/bin/vidiq-mcp", "call-tool", "--name", t,
                    "--arguments-json", _j.dumps(a or {})],
                   capture_output=True, text=True, timeout=180)
        try:
            env = _j.loads(p.stdout)
            sc = env.get("structuredContent")
            return sc if isinstance(sc, dict) else env
        except Exception:
            return None

    def find_list(data, *keys):
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for k in keys:
                if isinstance(data.get(k), list):
                    return data[k]
            for v in data.values():
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    return v
        return []

    def fmt_num(v):
        return "no data" if v is None else str(v)

    def fmt_score(v):
        return "no data" if v is None else str(v)


def _kw_row(row):
    kw = row.get("keyword") or row.get("term") or row.get("title") or "no data"
    vol = row.get("estimatedMonthlySearch", row.get("volume"))
    comp = row.get("competition")
    overall = row.get("overall", row.get("overallScore"))
    growth = row.get("searchDemandGrowthPct", row.get("growthPct"))
    return kw, vol, comp, overall, growth


def _vid_row(row):
    title = (row.get("title") or row.get("videoTitle") or row.get("name") or
             (row.get("snippet") or {}).get("title") if isinstance(row.get("snippet"), dict) else None) or "no data"
    chan = (row.get("channelTitle") or row.get("channelName") or row.get("channel") or "")
    if isinstance(chan, dict):
        chan = chan.get("title", "")
    views = row.get("viewCount", row.get("views"))
    vph = row.get("viewsPerHour", row.get("vph"))
    score = row.get("outlierScore", row.get("breakoutScore"))
    vid = row.get("videoId") or row.get("id") or ""
    return title, chan, views, vph, score, vid


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--country", default="US", help="ISO country code (default US)")
    ap.add_argument("--out", default="reports",
                    help="Report directory, relative to the channel dir (default reports)")
    ap.add_argument("--limit", type=int, default=15, help="Rows per section (default 15)")
    args = ap.parse_args()

    try:
        cfg, slug = load_channel_config(args.channel)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        fail(str(exc))
    channel_dir = os.path.abspath(args.channel if os.path.isdir(args.channel)
                                  else os.path.dirname(args.channel))
    niche = get_niche(cfg)
    if not niche:
        fail("No niche configured: set channel.niche in %s/channel.yaml"
             % channel_dir)

    print("Trend radar for channel '%s', niche '%s' (country %s)"
          % (slug, niche, args.country))

    rising = call_vidiq("vidiq_keyword_research", {
        "mode": "rising", "niche": niche, "limit": args.limit,
        "language": "all"})
    if rising is None:
        print("vidiq_keyword_research (rising): no data available", file=sys.stderr)
    outliers = call_vidiq("vidiq_outliers", {
        "keyword": niche, "limit": args.limit, "language": "en"})
    if outliers is None:
        print("vidiq_outliers: no data available", file=sys.stderr)
    trending = call_vidiq("vidiq_trending_videos", {
        "titleQuery": niche, "videoFormat": "long", "limit": args.limit,
        "sortBy": "recentVph"})
    if trending is None:
        print("vidiq_trending_videos: no data available", file=sys.stderr)

    rising_rows = find_list(rising or {}, "risingKeywords", "keywords",
                            "relatedKeywords", "results") if rising else []
    outlier_rows = find_list(outliers or {}, "videos", "outliers",
                             "results") if outliers else []
    trending_rows = find_list(trending or {}, "videos", "results") if trending else []

    lines = []
    lines.append("# Trend radar — %s" % slug)
    lines.append("")
    lines.append("- Date: %s" % today_str())
    lines.append("- Niche (from channel.yaml): %s" % niche)
    lines.append("- Country: %s" % args.country)
    lines.append("- Sources: vidiq_keyword_research (mode=rising), "
                 "vidiq_outliers, vidiq_trending_videos")
    lines.append("")

    lines.append("## Rising keywords")
    lines.append("")
    if not rising_rows:
        lines.append("No data available from vidIQ for this niche on this run.")
    else:
        lines.append("| Keyword | Monthly searches | Competition | Overall | Growth % |")
        lines.append("|---|---|---|---|---|")
        for row in rising_rows[:args.limit]:
            kw, vol, comp, overall, growth = _kw_row(row)
            lines.append("| %s | %s | %s | %s | %s |" % (
                kw, fmt_num(vol), fmt_score(comp), fmt_score(overall),
                fmt_score(growth)))
    lines.append("")

    lines.append("## Outlier videos (over-performing vs their channel average)")
    lines.append("")
    if not outlier_rows:
        lines.append("No data available from vidIQ for this niche on this run.")
    else:
        lines.append("| Title | Channel | Views | Views/hour | Outlier score | Video |")
        lines.append("|---|---|---|---|---|---|")
        for row in outlier_rows[:args.limit]:
            title, chan, views, vph, score, vid = _vid_row(row)
            link = ("https://www.youtube.com/watch?v=%s" % vid) if vid else "no data"
            lines.append("| %s | %s | %s | %s | %s | %s |" % (
                title.replace("|", "/"), chan, fmt_num(views), fmt_num(vph),
                fmt_score(score), link))
    lines.append("")

    lines.append("## Trending videos (fastest views/hour right now)")
    lines.append("")
    if not trending_rows:
        lines.append("No data available from vidIQ for this niche on this run.")
    else:
        lines.append("| Title | Channel | Views | Views/hour | Video |")
        lines.append("|---|---|---|---|---|")
        for row in trending_rows[:args.limit]:
            title, chan, views, vph, score, vid = _vid_row(row)
            link = ("https://www.youtube.com/watch?v=%s" % vid) if vid else "no data"
            lines.append("| %s | %s | %s | %s | %s |" % (
                title.replace("|", "/"), chan, fmt_num(views), fmt_num(vph), link))
    lines.append("")

    lines.append("## Act on (build before these saturate)")
    lines.append("")
    act = []
    for row in rising_rows:
        kw, vol, comp, overall, growth = _kw_row(row)
        try:
            comp_f, overall_f = float(comp), float(overall)
        except (TypeError, ValueError):
            continue
        if overall_f >= 50 and comp_f <= 45:
            act.append("- **%s** — overall %s, competition %s, monthly searches %s"
                       % (kw, fmt_score(overall), fmt_score(comp), fmt_num(vol)))
    if not act:
        for row in rising_rows[:5]:
            kw, vol, comp, overall, growth = _kw_row(row)
            act.append("- **%s** — overall %s, competition %s, monthly searches %s "
                       "(highest overall available; check competition before building)"
                       % (kw, fmt_score(overall), fmt_score(comp), fmt_num(vol)))
    if not act:
        lines.append("No data available — no rising keywords returned, so no "
                     "act-on topics can be recommended from this run.")
    else:
        lines.extend(act)
    lines.append("")
    lines.append("Note: every number above comes from vidIQ on this run. "
                 "Rows marked 'no data' mean vidIQ returned nothing for that field.")

    out_dir = ensure_reports_dir(channel_dir, args.out)
    out_path = os.path.join(out_dir, "trend-radar-%s.md" % today_str())
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote %s (%d rising, %d outliers, %d trending rows)"
          % (out_path, len(rising_rows), len(outlier_rows), len(trending_rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
