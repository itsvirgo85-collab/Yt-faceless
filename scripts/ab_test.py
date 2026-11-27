#!/usr/bin/env python3
"""A/B test titles and thumbnails with vidIQ scores.

Calls only research vidIQ tools (no approval needed):
  vidiq_score_title (per title), vidiq_score_thumbnail (per thumbnail).

THUMBNAIL SCHEMA FACT (checked 2026-11-27 with `vidiq-mcp list-tools`):
vidiq_score_thumbnail REQUIRES videoId + title. Its `image` argument is
a public image URL, or an uploaded image object {download_url, file_id}
from the vidIQ image library — it does NOT accept a local file path.
So a local thumbnail file is verified to exist and its dimensions are
recorded, but it is NOT scored unless the caller also supplies a public
URL (--thumbnail-urls) or a vidIQ imageId (--thumbnail-image-ids).
No score is ever invented for a local file.

Writes the result into the package upload-sheet.md (appended "A/B test"
section) and into <package>/ab-test-log.md (winner + evidence + losers).

Usage:
  python3 scripts/ab_test.py --channel channels/<slug> --video channels/<slug>/videos/NNN-slug \
      --titles "Title 1|Title 2|Title 3" [--type short|long] \
      [--thumbnails thumbA.jpg,thumbB.jpg] [--video-id <id>] \
      [--thumbnail-urls <url1>,<url2>] [--thumbnail-image-ids <id1>,<id2>]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import call_vidiq, fail, load_channel_config, today_str
except ImportError:
    import json as _j, subprocess as _s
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
        import yaml as _y
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))
    def today_str():
        from datetime import date
        return date.today().isoformat()


def _score_of(result):
    if not isinstance(result, dict):
        return None
    for key in ("score", "overallScore", "titleScore", "thumbnailScore"):
        if result.get(key) is not None:
            try:
                return float(result[key])
            except (TypeError, ValueError):
                pass
    return None


def _image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return "%dx%d" % im.size
    except Exception:
        return "unknown size"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--video", required=True,
                    help="Video package directory (channels/<slug>/videos/NNN-slug)")
    ap.add_argument("--titles", required=True,
                    help='Titles separated by "|", e.g. "T1|T2|T3" (3 expected per config ab_test.title_variants)')
    ap.add_argument("--type", dest="vtype", choices=["short", "long"],
                    default=None, help="Video format for scoring (default: short if package name contains 'short', else long)")
    ap.add_argument("--thumbnails", default="",
                    help="Comma-separated local thumbnail files to check (existence + size only; see docstring)")
    ap.add_argument("--thumbnail-urls", default="",
                    help="Comma-separated PUBLIC image URLs, one per thumbnail, to actually score")
    ap.add_argument("--thumbnail-image-ids", default="",
                    help="Comma-separated vidIQ image library IDs, one per thumbnail, to actually score")
    ap.add_argument("--video-id", default="",
                    help="Published YouTube video ID (required to score thumbnails; improves title scoring)")
    args = ap.parse_args()

    try:
        cfg, slug = load_channel_config(args.channel)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        fail(str(exc))
    pkg = os.path.abspath(args.video)
    if not os.path.isdir(pkg):
        fail("Video package directory not found: %s" % pkg)
    titles = [t.strip() for t in args.titles.split("|") if t.strip()]
    if len(titles) < 2:
        fail("Need at least 2 titles separated by '|'; got %d" % len(titles))
    expected = ((cfg.get("ab_test") or {}).get("title_variants") or 3)
    if len(titles) != expected:
        print("Note: config ab_test.title_variants=%s but %d titles supplied; "
              "scoring the %d supplied." % (expected, len(titles), len(titles)))
    vtype = args.vtype
    if vtype is None:
        vtype = "short" if "short" in os.path.basename(pkg).lower() else "long"
    channel_id = ((cfg.get("channel") or {}).get("youtube_channel_id") or "")

    print("Scoring %d titles (%s) for package %s" % (len(titles), vtype, pkg))
    title_results = []
    for title in titles:
        payload = {"title": title, "type": vtype}
        if args.video_id:
            payload["videoId"] = args.video_id
        elif channel_id:
            payload["channelId"] = channel_id
        result = call_vidiq("vidiq_score_title", payload)
        score = _score_of(result)
        if score is None:
            print("  no score returned for title: %s" % title, file=sys.stderr)
        else:
            print("  %s -> %s" % (score, title))
        title_results.append({"title": title, "score": score, "raw": result})

    thumb_files = [t.strip() for t in args.thumbnails.split(",") if t.strip()]
    thumb_urls = [t.strip() for t in args.thumbnail_urls.split(",") if t.strip()]
    thumb_ids = [t.strip() for t in args.thumbnail_image_ids.split(",") if t.strip()]
    thumb_results = []
    for i, path in enumerate(thumb_files):
        full = path if os.path.isabs(path) else os.path.join(pkg, path)
        exists = os.path.isfile(full)
        info = {"file": path, "exists": exists,
                "size": _image_size(full) if exists else "missing",
                "score": None, "note": ""}
        if not exists:
            info["note"] = "File not found — not scored."
            print("  thumbnail %s: file not found" % path, file=sys.stderr)
        elif not args.video_id:
            info["note"] = ("NOT SCORED: vidiq_score_thumbnail requires a videoId "
                            "(plus title). No --video-id was given, and the tool "
                            "does not accept a local file path — it needs a public "
                            "image URL or a vidIQ image-library imageId.")
            print("  thumbnail %s (%s): not scored — needs --video-id + URL/imageId"
                  % (path, info["size"]))
        else:
            payload = {"videoId": args.video_id, "title": titles[0]}
            if i < len(thumb_urls):
                payload["image"] = thumb_urls[i]
            elif i < len(thumb_ids):
                payload["imageId"] = thumb_ids[i]
            else:
                info["note"] = ("NOT SCORED: no public URL (--thumbnail-urls) or "
                                "vidIQ imageId (--thumbnail-image-ids) supplied for "
                                "this file. vidiq_score_thumbnail does not accept "
                                "local file paths.")
                print("  thumbnail %s: not scored — no URL/imageId supplied" % path)
                thumb_results.append(info)
                continue
            result = call_vidiq("vidiq_score_thumbnail", payload)
            info["score"] = _score_of(result)
            info["raw"] = result
            print("  thumbnail %s -> %s" % (path, info["score"]))
        thumb_results.append(info)

    scored_titles = [r for r in title_results if r["score"] is not None]
    winner = max(scored_titles, key=lambda r: r["score"]) if scored_titles else None
    scored_thumbs = [r for r in thumb_results if r.get("score") is not None]
    thumb_winner = max(scored_thumbs, key=lambda r: r["score"]) if scored_thumbs else None

    lines = ["", "## A/B test — %s" % today_str(), "",
             "Video type: %s" % vtype,
             "Scored with: vidiq_score_title%s"
             % (" + vidiq_score_thumbnail" if scored_thumbs else
                " (thumbnails not scored — see note below)"), ""]
    lines.append("### Titles")
    lines.append("")
    lines.append("| Title | vidIQ score (0-100) |")
    lines.append("|---|---|")
    for r in title_results:
        lines.append("| %s | %s |" % (r["title"].replace("|", "/"),
                                      ("%.1f" % r["score"]) if r["score"] is not None else "no data"))
    lines.append("")
    if winner:
        lines.append("**Title winner: \"%s\" (score %.1f).**" % (winner["title"], winner["score"]))
        losers = [r for r in title_results if r is not winner]
        if losers:
            lines.append("Losers: " + "; ".join(
                '"%s" (%s)' % (r["title"], ("%.1f" % r["score"]) if r["score"] is not None else "no data")
                for r in losers))
    else:
        lines.append("No title winner: vidIQ returned no scores on this run.")
    lines.append("")
    lines.append("### Thumbnails")
    lines.append("")
    if not thumb_results:
        lines.append("No thumbnail files supplied.")
    else:
        lines.append("| File | Size | vidIQ score (0-100) | Note |")
        lines.append("|---|---|---|---|")
        for r in thumb_results:
            lines.append("| %s | %s | %s | %s |" % (
                r["file"], r["size"],
                ("%.1f" % r["score"]) if r.get("score") is not None else "not scored",
                r.get("note", "")))
        lines.append("")
        if thumb_winner:
            lines.append("**Thumbnail winner: %s (score %.1f).**"
                         % (thumb_winner["file"], thumb_winner["score"]))
        else:
            lines.append("No thumbnail winner: local files cannot be scored by "
                         "vidiq_score_thumbnail (it requires a videoId + title and "
                         "a public image URL or vidIQ image-library imageId, not a "
                         "local path). Re-run with --video-id plus --thumbnail-urls "
                         "or --thumbnail-image-ids to get real thumbnail scores.")
    lines.append("")

    sheet = os.path.join(pkg, "upload-sheet.md")
    with open(sheet, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    log_path = os.path.join(pkg, "ab-test-log.md")
    log_lines = ["# A/B test log — %s" % os.path.basename(pkg), "",
                 "- Date: %s" % today_str(), "- Channel: %s" % slug,
                 "- Video type: %s" % vtype, ""]
    log_lines.append("## Winner")
    log_lines.append("")
    if winner:
        log_lines.append('- Title: "%s" — vidIQ score %.1f (vidiq_score_title)'
                         % (winner["title"], winner["score"]))
    else:
        log_lines.append("- Title: no data — vidIQ returned no title scores.")
    if thumb_winner:
        log_lines.append("- Thumbnail: %s — vidIQ score %.1f (vidiq_score_thumbnail)"
                         % (thumb_winner["file"], thumb_winner["score"]))
    else:
        log_lines.append("- Thumbnail: not scored (local file path is not accepted "
                         "by vidiq_score_thumbnail; see note in the A/B section).")
    log_lines.append("")
    log_lines.append("## Evidence")
    log_lines.append("")
    for r in title_results:
        log_lines.append('- Title "%s": %s' % (r["title"],
                         ("%.1f" % r["score"]) if r["score"] is not None else "no data"))
    for r in thumb_results:
        if r.get("score") is not None:
            log_lines.append('- Thumbnail %s (%s): %.1f' % (
                r["file"], r["size"], r["score"]))
        else:
            log_lines.append('- Thumbnail %s (%s): %s' % (
                r["file"], r["size"], r.get("note") or "not scored"))
    log_lines.append("")
    log_lines.append("## Losers")
    log_lines.append("")
    if winner:
        for r in title_results:
            if r is not winner:
                log_lines.append('- "%s" (%s)' % (r["title"],
                                 ("%.1f" % r["score"]) if r["score"] is not None else "no data"))
    else:
        log_lines.append("No scores returned, so no losers can be named.")
    with open(log_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log_lines) + "\n")
    print("Appended A/B section to %s" % sheet)
    print("Wrote %s" % log_path)
    if winner:
        print('Title winner: "%s" (%.1f)' % (winner["title"], winner["score"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
