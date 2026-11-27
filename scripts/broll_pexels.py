#!/usr/bin/env python3
"""Optional Pexels B-roll fetcher (stock video URLs for a scene query).

Calls the Pexels REST API directly (the pattern MoneyPrinterTurbo uses
in app/services/material.py `search_videos_pexels`). There is no official
Python client worth adopting; the reference repo
anaskld/pexels-video-downloader (7 stars) is a reference only, not a
dependency.

The API key comes from the PEXELS_API_KEY environment variable and is
NEVER hard-coded or written to any file. Free tier: ~200 requests/hour,
20,000/month (key from pexels.com/api).

OPTIONAL B-roll source only — the system default stays original AI
images. Use stock footage only for scenes where AI images are weak
(landscapes, cities, nature).

LIVE FETCHING IS UNTESTED in this session: no Pexels key exists here.
The verified path is the no-key error below, plus the request shape.

Usage:
  PEXELS_API_KEY=... python3 scripts/broll_pexels.py --query "mountain lake" [--per-page 5] [--out broll.json]
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

API_BASE = "https://api.pexels.com/v1/videos/search"


def fail(msg, code=2):
    print("ERROR: %s" % msg, file=sys.stderr)
    sys.exit(code)


def search(query, per_page, orientation, api_key):
    params = urllib.parse.urlencode({
        "query": query, "per_page": per_page,
        "orientation": orientation, "size": "medium"})
    req = urllib.request.Request(
        "%s?%s" % (API_BASE, params),
        headers={"Authorization": api_key})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode("utf-8"))
        except Exception:  # noqa: BLE001 - fall back to the status line
            detail = {}
        fail("Pexels API returned HTTP %d: %s"
             % (exc.code, detail.get("message") or detail or exc.reason))
    except urllib.error.URLError as exc:
        fail("Could not reach the Pexels API: %s" % exc.reason)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", required=True,
                    help="Scene query, e.g. 'mountain lake'")
    ap.add_argument("--per-page", type=int, default=5,
                    help="Results to fetch, 1-80 (default: 5)")
    ap.add_argument("--orientation", default="portrait",
                    choices=["landscape", "portrait", "square"],
                    help="Orientation (default: portrait — vertical Shorts)")
    ap.add_argument("--out", default="",
                    help="Write the result manifest JSON here "
                         "(default: stdout only)")
    args = ap.parse_args()

    if not 1 <= args.per_page <= 80:
        fail("--per-page must be 1-80, got %d" % args.per_page)

    api_key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not api_key:
        fail("PEXELS_API_KEY is not set. Get a free key at "
             "https://www.pexels.com/api and run:\n"
             "  PEXELS_API_KEY=<key> python3 scripts/broll_pexels.py "
             "--query %r\n"
             "The key is read from the environment only and is never "
             "stored in any file." % args.query)

    data = search(args.query, args.per_page, args.orientation, api_key)
    videos = []
    for v in data.get("videos", []):
        files = v.get("video_files", [])
        best = None
        for f in files:
            if f.get("width") and f.get("height"):
                if best is None or (f["width"] * f["height"]
                                    > best["width"] * best["height"]):
                    best = f
        videos.append({
            "id": v.get("id"),
            "url": v.get("url"),
            "duration_seconds": v.get("duration"),
            "width": v.get("width"),
            "height": v.get("height"),
            "photographer": (v.get("user") or {}).get("name"),
            "best_file": (best or {}).get("link"),
            "best_file_size": (best or {}).get("size"),
            "attribution": "Video by %s on Pexels (%s)"
                           % ((v.get("user") or {}).get("name"), v.get("url")),
        })
    result = {"query": args.query, "orientation": args.orientation,
              "total_results": data.get("total_results"),
              "videos": videos}
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("Wrote: %s" % args.out)
    print(text)
    print("\nFound %d video(s) for %r. These are stock URLs — download "
          "only the ones you use, and keep the attribution line."
          % (len(videos), args.query))


if __name__ == "__main__":
    main()
