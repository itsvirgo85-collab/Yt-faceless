#!/usr/bin/env python3
"""Generate a 30-day publishing calendar (channels/<slug>/calendar.md).

Build order comes from keywords.md; cadence from channel.yaml
(cadence: shorts_per_week, longs_per_week, production_day, review_day).
One row per day: date, type, keyword, title, status. Status comes from
queue.json / published.json where a video exists for that keyword,
otherwise "planned". No numbers are invented: dates, weekdays and
statuses all derive from the config and local files.

Publish-day pattern (the recipe rhythm): Longs on Monday + Thursday,
Shorts on Wednesday + Friday + Saturday; Tuesday is the production
day and Sunday the review day. The first `longs_per_week` Long slots
and the first `shorts_per_week` Short slots are used; the rest stay
blank. production_day / review_day from config are header notes only —
they do not move the publish slots.

Usage:
  python3 scripts/calendar_plan.py --channel channels/<slug> [--days 30] [--start YYYY-MM-DD]
"""
import argparse
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import (fail, load_channel_config, read_keywords,
                        read_published, read_queue)
except ImportError:
    import json as _j, yaml as _y
    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))
    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr); sys.exit(c)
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
    def read_queue(d):
        p=os.path.join(d,"queue.json")
        return _j.load(open(p)) if os.path.isfile(p) else {}

# Recipe publish slots (Monday=0). Longs: Monday + Thursday.
# Shorts: Wednesday + Friday + Saturday.
LONG_WEEKDAYS = (0, 3)
SHORT_WEEKDAYS = (2, 4, 5)


def _status_for(keyword, queue, published):
    kw = keyword.lower()
    for item in published:
        if isinstance(item, dict):
            if kw in str(item.get("keyword", "")).lower() or \
               kw in str(item.get("title", "")).lower():
                return "published"
        elif isinstance(item, str) and kw in item.lower():
            return "published"
    qvideos = None
    if isinstance(queue, dict):
        qvideos = queue.get("videos") or queue.get("queue")
    if isinstance(qvideos, list):
        for item in qvideos:
            if isinstance(item, dict):
                if kw in str(item.get("keyword", "")).lower() or \
                   kw in str(item.get("title", "")).lower():
                    return str(item.get("status", "queued"))
            elif isinstance(item, str) and kw in item.lower():
                return "queued"
    return "planned"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--days", type=int, default=30, help="Calendar length in days (default 30)")
    ap.add_argument("--start", default=None, help="Start date YYYY-MM-DD (default: today)")
    args = ap.parse_args()

    try:
        cfg, slug = load_channel_config(args.channel)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        fail(str(exc))
    channel_dir = os.path.abspath(args.channel if os.path.isdir(args.channel)
                                  else os.path.dirname(args.channel))
    keywords = read_keywords(channel_dir)
    if not keywords:
        fail("No keywords in %s/keywords.md — the calendar has nothing to schedule."
             % channel_dir)
    if args.start:
        try:
            start = date.fromisoformat(args.start)
        except ValueError:
            fail("--start must be YYYY-MM-DD, got %r" % args.start)
    else:
        start = date.today()

    cadence = cfg.get("cadence") or {}
    try:
        shorts_per_week = int(cadence.get("shorts_per_week", 3))
    except (TypeError, ValueError):
        shorts_per_week = 3
    try:
        longs_per_week = int(cadence.get("longs_per_week", 1))
    except (TypeError, ValueError):
        longs_per_week = 1
    production_day = cadence.get("production_day", "")
    review_day = cadence.get("review_day", "")

    # Publish-day pattern (recipe rhythm): Longs on Monday + Thursday,
    # Shorts on Wednesday + Friday + Saturday. Use the first
    # `longs_per_week` Long slots and the first `shorts_per_week`
    # Short slots; the rest stay blank.
    long_weekdays = set(LONG_WEEKDAYS[:max(longs_per_week, 0)])
    short_weekdays = set(SHORT_WEEKDAYS[:max(shorts_per_week, 0)])

    queue = read_queue(channel_dir)
    published = read_published(channel_dir)

    lines = ["# Publishing calendar — %s" % slug, "",
             "- Start: %s (%s)" % (start.isoformat(), start.strftime("%A")),
             "- Days: %d" % args.days,
             "- Cadence (from channel.yaml): %d shorts/week, %d long(s)/week"
             % (shorts_per_week, longs_per_week),
             "- Publish pattern: Long Mon+Thu, Short Wed/Fri/Sat (recipe rhythm)",
             "- Production day: %s" % (production_day or "not set (default Tuesday)"),
             "- Review day: %s" % (review_day or "not set"),
             "- Build order: keywords.md (%d keywords)" % len(keywords), "",
             "| Date | Weekday | Type | Keyword | Title | Status |",
             "|---|---|---|---|---|---|"]

    kw_index = 0
    for offset in range(args.days):
        day = start + timedelta(days=offset)
        wd = day.weekday()  # Monday=0
        if wd in long_weekdays:
            kind = "Long"
        elif wd in short_weekdays:
            kind = "Short"
        else:
            kind = "—"
        if kind == "—":
            lines.append("| %s | %s | %s | %s | %s | %s |" % (
                day.isoformat(), day.strftime("%A"), "—", "—", "—", "—"))
            continue
        keyword = keywords[kw_index % len(keywords)]
        kw_index += 1
        title = keyword.strip().title()
        status = _status_for(keyword, queue, published)
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            day.isoformat(), day.strftime("%A"), kind, keyword, title, status))
    lines.append("")
    lines.append("Status is 'published' only when the keyword appears in "
                 "published.json, 'queued'/other when it appears in queue.json, "
                 "otherwise 'planned'.")

    out_path = os.path.join(channel_dir, "calendar.md")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    n_rows = args.days
    print("Wrote %s (%d day rows from %s)" % (out_path, n_rows, start.isoformat()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
