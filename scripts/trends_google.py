#!/usr/bin/env python3
"""Google Trends wrapper for the trend-radar function.

Built on flack0x/trendspyg (MIT, v1.9.0) — the modern pytrends
replacement. pytrends is CONFIRMED ARCHIVED: do not use it.

API NOTE (verified against trendspyg 1.9.0 installed 27 Nov 2026):
trendspyg 1.9.0 does NOT export a top-level ``TrendReq``. The native
API is:
  - ``download_google_trends_interest_over_time(keyword, geo, timeframe,
    gprop, engine=...)`` — one keyword per call, list of
    {date, value, is_partial} points, 0-100 relative interest.
  - ``download_google_trends_explore(...)`` — full envelope: interest +
    related queries (top + rising) + interest by region.
  - ``download_google_trends_comparison(keywords, ...)`` — 2-5 keywords
    on ONE shared 0-100 scale.
  - ``download_google_trends_rss(geo)`` — trending now (fast RSS path).
  A pytrends-compatible ``TrendReq`` exists only at
  ``trendspyg.compat.TrendReq`` (needs pandas); this script uses the
  native API instead.
ENGINE: this script always uses engine="http" (direct requests, never
starts Chrome). trendspyg's default engine="browser" drives Chrome and
is NOT used here. If Google refuses direct requests (RateLimitError),
wait and retry, or re-run with --engine auto on a browser-capable
machine (auto falls back to Chrome).

vidIQ stays the PRIMARY keyword source for this system; trendspyg adds
Google Trends as a second signal. No invented volume anywhere: Trends
returns relative interest (0-100), not search volume.

Usage:
  python3 scripts/trends_google.py --mode interest --keywords "cooking for one" --geo US
  python3 scripts/trends_google.py --mode youtube --keywords "how to pray" --geo US
  python3 scripts/trends_google.py --mode compare --keywords "a,b" --geo US
  python3 scripts/trends_google.py --mode related --keywords "cooking for one" --geo US
  python3 scripts/trends_google.py --mode trending --geo US
"""
import argparse
import json
import sys

try:
    from trendspyg import (download_google_trends_comparison,
                           download_google_trends_explore,
                           download_google_trends_interest_over_time,
                           download_google_trends_rss)
except ImportError:
    download_google_trends_interest_over_time = None


def fail(msg, code=2):
    print("ERROR: %s" % msg, file=sys.stderr)
    sys.exit(code)


def require_trendspyg():
    if download_google_trends_interest_over_time is None:
        fail("trendspyg is not installed. Run: "
             "pip install -r scripts/requirements-github.txt "
             "(or use the project venv).")


def run_guarded(label, fn):
    """Run a trendspyg call; translate its errors into a clean failure."""
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001 - report the library's error
        fail("%s failed: %s" % (label, exc))


def mode_interest(keywords, geo, timeframe, gprop, engine):
    if len(keywords) == 1:
        rows = run_guarded(
            "interest over time",
            lambda: download_google_trends_interest_over_time(
                keywords[0], geo=geo, timeframe=timeframe, gprop=gprop,
                engine=engine))
        return {"keywords": keywords, "geo": geo, "timeframe": timeframe,
                "gprop": gprop or "web", "rows": rows}
    env = run_guarded(
        "comparison",
        lambda: download_google_trends_comparison(
            keywords, geo=geo, timeframe=timeframe, gprop=gprop,
            engine=engine))
    return {"keywords": keywords, "geo": geo, "timeframe": timeframe,
            "gprop": gprop or "web", "comparison": env}


def mode_related(keywords, geo, timeframe, gprop, engine):
    env = run_guarded(
        "explore",
        lambda: download_google_trends_explore(
            keywords[0], geo=geo, timeframe=timeframe, gprop=gprop,
            engine=engine))
    return {"keywords": keywords, "geo": geo, "timeframe": timeframe,
            "gprop": gprop or "web", "explore": env}


def mode_trending(geo):
    trends = run_guarded(
        "trending now",
        lambda: download_google_trends_rss(geo=geo, cache=False))
    if isinstance(trends, dict):
        trends = trends.get("trends", [])
    out = []
    for t in trends or []:
        if isinstance(t, dict):
            out.append({"title": t.get("trend") or t.get("title"),
                        "traffic": t.get("traffic"),
                        "published": t.get("published")})
        else:
            out.append({"title": str(t)})
    return {"geo": geo, "trending": out}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", required=True,
                    choices=["interest", "related", "trending", "youtube",
                             "compare"],
                    help="interest: interest over time, one keyword (2+ "
                         "keywords auto-switch to compare); youtube: same "
                         "but YouTube search interest (gprop=youtube); "
                         "compare: 2-5 keywords on one scale; related: "
                         "related queries + regions; trending: trending now")
    ap.add_argument("--keywords", default="",
                    help="Comma-separated keywords (required except trending)")
    ap.add_argument("--geo", default="US",
                    help="Region code, e.g. US, GB, DE (default: US; "
                         "empty = worldwide)")
    ap.add_argument("--timeframe", default="today 12-m",
                    help="Timeframe, e.g. 'today 12-m', 'today 5-y' "
                         "(default: today 12-m)")
    ap.add_argument("--engine", default="http", choices=["http", "auto"],
                    help="trendspyg engine (default: http — direct requests, "
                         "never starts Chrome; auto falls back to Chrome)")
    ap.add_argument("--out", default="",
                    help="Write JSON output to this file (default: stdout only)")
    args = ap.parse_args()

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]
    if args.mode != "trending" and not keywords:
        fail("--keywords is required for mode %r" % args.mode)
    if args.mode == "compare" and not 2 <= len(keywords) <= 5:
        fail("--mode compare needs 2-5 keywords, got %d" % len(keywords))

    require_trendspyg()
    if args.mode in ("interest", "youtube"):
        result = mode_interest(keywords, args.geo, args.timeframe,
                               "youtube" if args.mode == "youtube" else "",
                               args.engine)
    elif args.mode == "compare":
        result = mode_interest(keywords, args.geo, args.timeframe, "",
                               args.engine)
    elif args.mode == "related":
        result = mode_related(keywords, args.geo, args.timeframe, "",
                              args.engine)
    else:
        result = mode_trending(args.geo)
    result["mode"] = args.mode

    text = json.dumps(result, indent=2, ensure_ascii=False, default=str)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("Wrote: %s" % args.out)
    print(text)
    rows = result.get("rows") or []
    if rows:
        vals = [r.get("value") for r in rows
                if isinstance(r.get("value"), int)]
        print("\nSummary: %d point(s), %s to %s; peak %s"
              % (len(rows), rows[0].get("date"), rows[-1].get("date"),
                 max(vals) if vals else "n/a"))
    if result.get("trending"):
        print("\nSummary: %d trending topic(s) for geo %s"
              % (len(result["trending"]), args.geo))


if __name__ == "__main__":
    main()
