#!/usr/bin/env python3
"""Competitor transcript gap analysis (no API key needed).

Built on jdepoix/youtube-transcript-api (MIT) — fetches a video's
transcript / auto-captions without an API key or a headless browser.

What it does: fetch a competitor video's transcript, then compare the
topics it covers against the channel's keywords.md and report:
  - topics covered (channel keywords found in the transcript)
  - topics missed (channel keywords NOT in the transcript = gaps to own)
  - hook structure (what the first 30 seconds say)
  - length, word count, speaking pace
Output: a Markdown report + a JSON file (same basename).

READ-ONLY research use. Never re-upload another creator's video or
audio; the transcript is used only to find what they did NOT cover.

Usage:
  python3 scripts/transcript_gap.py --channel channels/<slug> \\
      --video aqz-KE-bpKQ [--lang en] [--out report.md]
  # --video accepts a bare video ID or a full youtube.com/watch?v= URL.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import fail, load_channel_config, read_keywords
except ImportError:
    import yaml as _y

    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))

    def read_keywords(d):
        return []

    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr)
        sys.exit(c)


def extract_video_id(value):
    """Accept a bare ID or a youtube.com / youtu.be URL."""
    value = (value or "").strip()
    m = re.search(r"[?&]v=([A-Za-z0-9_-]{11})", value)
    if m:
        return m.group(1)
    m = re.search(r"youtu\.be/([A-Za-z0-9_-]{11})", value)
    if m:
        return m.group(1)
    m = re.search(r"/(?:shorts|live|embed)/([A-Za-z0-9_-]{11})", value)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        return value
    fail("Could not extract an 11-char video ID from %r "
         "(pass a bare ID or a youtube.com/watch?v= URL)" % value)


def fetch_transcript(video_id, languages):
    """Return (snippets, transcript_id_info). snippets: [{text,start,duration}]."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        fail("youtube-transcript-api is not installed. Run: "
             "pip install -r scripts/requirements-github.txt "
             "(or use the project venv).")
    api = YouTubeTranscriptApi()
    try:
        fetched = api.fetch(video_id, languages=languages)
        snippets = [{"text": s.text, "start": s.start, "duration": s.duration}
                    for s in fetched.snippets]
        return snippets, {"language": fetched.language,
                          "language_code": fetched.language_code,
                          "is_generated": fetched.is_generated}
    except Exception as exc:  # noqa: BLE001 - fall through to list API
        first_error = exc
    try:
        listing = api.list(video_id)
        transcript = listing.find_transcript(languages)
        raw = transcript.fetch()
        snippets = [{"text": s["text"], "start": s["start"],
                     "duration": s["duration"]} for s in raw]
        return snippets, {"language": transcript.language,
                          "language_code": transcript.language_code,
                          "is_generated": transcript.is_generated}
    except Exception:
        fail("Could not fetch a transcript for video %s "
             "(no captions, or video unavailable): %s"
             % (video_id, first_error))


def clean_keywords(raw):
    """Drop template boilerplate that read_keywords() returns verbatim.

    keywords.md's template prose ("> Channel: ...", scoring-rubric
    lines, "**80+ — Build now.**" etc.) is not keywords. A real
    keyword is a short phrase: <= 60 chars, no {{placeholders}}, no
    leading '>'/'-'/'*', no trailing sentence period, and not one of
    the rubric's instruction lines.
    """
    drop_starts = ("score", "decision", "notes", "copy", "keep", "rank",
                   "status", "total", "demand", "competition", "intent",
                   "business", "content gap", "monetisation")
    out = []
    for kw in raw or []:
        k = (kw or "").strip()
        if not 2 <= len(k) <= 60:
            continue
        if "{{" in k or k.startswith((">", "-", "*", "|", "#")):
            continue
        if k.endswith(".") or k.lower().startswith(drop_starts):
            continue
        if k not in out:
            out.append(k)
    return out


def load_channel_keywords(channel_dir):
    """Table keywords first (Top 10), else cleaned read_keywords()."""
    table = keywords_from_table(channel_dir)
    if table:
        return table
    return clean_keywords(read_keywords(channel_dir))


def keywords_from_table(channel_dir):
    """Fallback: pull keywords from the Top 10 table in keywords.md."""
    path = os.path.join(channel_dir, "keywords.md")
    out = []
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            if len(parts) >= 2 and parts[0].isdigit():
                kw = parts[1]
                if kw and kw.lower() != "keyword":
                    out.append(kw)
    return out


def norm(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def analyse(snippets, keywords):
    full = " ".join(s["text"] for s in snippets)
    total = snippets[-1]["start"] + snippets[-1]["duration"] if snippets else 0.0
    words = len(full.split())
    flat = norm(full)
    covered, missed = [], []
    for kw in keywords:
        hits = flat.count(norm(kw))
        (covered if hits else missed).append(
            {"keyword": kw, "mentions": hits})
    hook = " ".join(s["text"] for s in snippets if s["start"] < 30)
    first_60 = " ".join(s["text"] for s in snippets if s["start"] < 60)
    return {
        "duration_seconds": round(total, 1),
        "word_count": words,
        "words_per_minute": round(words / (total / 60), 1) if total else 0,
        "segments": len(snippets),
        "covered": covered,
        "missed": missed,
        "hook_first_30s": hook,
        "first_60s": first_60,
        "full_text": full,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--video", required=True,
                    help="Competitor video ID or youtube.com/watch?v= URL")
    ap.add_argument("--lang", default="en",
                    help="Preferred transcript language(s), comma-separated "
                         "(default: en)")
    ap.add_argument("--out", default="",
                    help="Report path (default: "
                         "channels/<slug>/competitors/<video-id>-gap.md)")
    args = ap.parse_args()

    cfg, _slug = load_channel_config(args.channel)
    channel_dir = cfg["_channel_dir"]
    video_id = extract_video_id(args.video)
    languages = [l.strip() for l in args.lang.split(",") if l.strip()]

    snippets, meta = fetch_transcript(video_id, languages)
    print("Fetched transcript for %s: %d snippet(s), language %s "
          "(auto-generated: %s)"
          % (video_id, len(snippets), meta["language_code"],
             meta["is_generated"]))

    keywords = load_channel_keywords(channel_dir)
    print("Channel keywords loaded: %d" % len(keywords))
    result = analyse(snippets, keywords)
    result["video_id"] = video_id
    result["video_url"] = "https://www.youtube.com/watch?v=%s" % video_id
    result["transcript"] = meta

    out_md = args.out or os.path.join(
        channel_dir, "competitors", "%s-gap.md" % video_id)
    os.makedirs(os.path.dirname(out_md), exist_ok=True)
    out_json = os.path.splitext(out_md)[0] + ".json"

    lines = [
        "# Transcript gap — %s" % video_id,
        "",
        "Video: %s" % result["video_url"],
        "Transcript language: %s (auto-generated: %s)"
        % (meta["language_code"], meta["is_generated"]),
        "Length: %.1fs | Words: %d | Pace: %.1f wpm | Segments: %d"
        % (result["duration_seconds"], result["word_count"],
           result["words_per_minute"], result["segments"]),
        "",
        "## Hook (first 30 seconds)",
        "",
        result["hook_first_30s"] or "(empty)",
        "",
        "## Topics covered (%d of %d channel keywords)"
        % (len(result["covered"]), len(keywords)),
        "",
    ]
    for c in result["covered"]:
        lines.append("- %s (%d mention(s))" % (c["keyword"], c["mentions"]))
    if not result["covered"]:
        lines.append("(none of the channel's keywords appear in this transcript)")
    lines += ["", "## Topics missed — gaps to own (%d)" % len(result["missed"]), ""]
    for m in result["missed"]:
        lines.append("- %s" % m["keyword"])
    if not result["missed"]:
        lines.append("(no gaps — every channel keyword appears in this transcript)")
    lines += ["",
              "## Notes",
              "",
              "- Read-only research use only; do not re-upload this "
              "creator's video or audio.",
              "- A 'missed' keyword is a gap only if it fits this video's "
              "angle — check the hook/first 60s before building on it.",
              ""]
    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, ensure_ascii=False)
    print("Covered: %d | Missed (gaps): %d"
          % (len(result["covered"]), len(result["missed"])))
    print("Wrote: %s" % out_md)
    print("Wrote: %s" % out_json)


if __name__ == "__main__":
    main()
