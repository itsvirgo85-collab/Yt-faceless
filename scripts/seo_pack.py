#!/usr/bin/env python3
"""Generate an SEO pack (title, description, tags, end screen, cards).

Usage:
    python3 scripts/seo_pack.py --channel <channel-dir> --video <package-dir>
        --keyword "..." [--cluster-file PATH] [--related-questions PATH]
        [--title "Winning title from A/B testing"]

Writes the pack into the package upload-sheet.md and prints it.
Title is keyword-first, max 100 chars (truncated with a warning if
longer) — unless --title is given, in which case the A/B-winning title
is used verbatim (still capped at 100 chars). Description = hook line +
steps summary from scenes.yaml + subscribe CTA from config + default
hashtags. Tags: 10 total — primary keyword + variants from the cluster
file if given + the channel tag.
End screen suggests the next video in queue / a playlist from config;
card suggests a related video. No volume/KD/CPC is ever invented: if
cluster/related files are absent, that is stated and the pack is built
from the keyword + scenes only.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import die, load_channel_config, load_scenes


def read_lines(path, label):
    if not path:
        return [], "%s file not given." % label
    if not os.path.isfile(path):
        print("NOTE: %s file not found: %s — continuing without it." % (label, path))
        return [], "%s file not found (%s)." % (label, path)
    with open(path, "r", encoding="utf-8") as fh:
        items = [ln.strip() for ln in fh if ln.strip()]
    return items, "%s file supplied: %s (%d item(s))." % (label, path, len(items))


def read_queue_next(channel_dir, current_package):
    """Return the next queued video entry after the current package, if any."""
    queue_path = os.path.join(channel_dir, "queue.json")
    if not os.path.isfile(queue_path):
        return None
    try:
        with open(queue_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (json.JSONDecodeError, OSError):
        return None
    entries = data.get("queue") or []
    current = os.path.basename(os.path.abspath(current_package))
    for i, entry in enumerate(entries):
        pkg = os.path.basename(str(entry.get("package", "")))
        if pkg == current and i + 1 < len(entries):
            return entries[i + 1]
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Generate an SEO pack into upload-sheet.md."
    )
    parser.add_argument("--channel", required=True,
                        help="Channel dir containing channel.yaml (or the yaml path).")
    parser.add_argument("--video", required=True,
                        help="Video package dir containing scenes.yaml.")
    parser.add_argument("--keyword", required=True, help="Primary keyword.")
    parser.add_argument("--cluster-file", default=None,
                        help="Optional file with related keywords, one per line.")
    parser.add_argument("--related-questions", default=None,
                        help="Optional file with related questions, one per line.")
    parser.add_argument("--title", default=None,
                        help="Optional explicit title (e.g. the A/B-winning title). "
                             "Used verbatim, capped at 100 chars; overrides the "
                             "keyword-first default.")
    args = parser.parse_args()

    try:
        config, _slug = load_channel_config(args.channel)
    except (ValueError, FileNotFoundError) as exc:
        die(str(exc))
    if not os.path.isdir(args.video):
        die("Video package dir not found: %s" % args.video)
    try:
        scenes, meta = load_scenes(args.video)
    except ValueError as exc:
        die(str(exc))

    cluster, cluster_note = read_lines(args.cluster_file, "Cluster")
    questions, questions_note = read_lines(args.related_questions, "Related-questions")
    print("NOTE: " + cluster_note)
    print("NOTE: " + questions_note)
    if not cluster and not questions:
        print("NOTE: No cluster/related files supplied — building the pack from "
              "the keyword + scenes only. No volume, difficulty, or CPC data "
              "is invented.")

    keyword = args.keyword.strip()
    title_base = meta.get("title") or keyword
    # Title: an explicit --title (the A/B winner) wins verbatim;
    # otherwise keyword-first.
    if args.title and args.title.strip():
        title = args.title.strip()
    elif title_base.lower().startswith(keyword.lower()):
        title = title_base
    else:
        title = "%s: %s" % (keyword, title_base) \
            if title_base.lower() != keyword.lower() else keyword
    truncated = False
    if len(title) > 100:
        title = title[:97].rstrip() + "..."
        truncated = True
        print("WARNING: title exceeded 100 chars and was truncated to: %s" % title)

    # Description: hook line + steps summary + subscribe CTA + hashtags.
    hook = (scenes[0].get("narration") or "").strip()
    steps = []
    for i, scene in enumerate(scenes):
        first_line = ""
        for line in scene.get("lines") or []:
            first_line = line.get("text", "")
            break
        steps.append("%d. %s" % (i + 1, first_line or (scene.get("narration") or "")[:80]))
    seo = config.get("seo", {})
    cta = seo.get("subscribe_cta") or "Subscribe for more videos like this."
    hashtags = seo.get("default_hashtags") or []
    hashtag_str = " ".join(h if h.startswith("#") else "#" + h for h in hashtags)
    description = "\n\n".join(
        [hook, "In this video:"] +
        ["\n".join(steps)] +
        [cta] +
        ([hashtag_str] if hashtag_str else [])
    )

    # Tags: 10 total — keyword + cluster variants + channel tag.
    tags = [keyword]
    for item in cluster:
        if item.lower() != keyword.lower() and item not in tags:
            tags.append(item)
    channel_tag = seo.get("channel_tag")
    if channel_tag and channel_tag not in tags:
        tags.append(channel_tag)
    fillers = ["%s explained" % keyword, "%s tutorial" % keyword,
               "%s step by step" % keyword, "%s for beginners" % keyword,
               "%s guide" % keyword, "%s tips" % keyword,
               "%s at home" % keyword, "%s easy method" % keyword,
               "%s mistakes to avoid" % keyword, "%s best way" % keyword]
    for filler in fillers:
        if len(tags) >= 10:
            break
        if filler not in tags:
            tags.append(filler)
    tags = tags[:10]

    # End screen + card.
    playlists = config.get("playlists") or []
    playlist_name = playlists[0].get("name") if playlists else ""
    next_entry = read_queue_next(config["_channel_dir"], args.video)
    if next_entry:
        end_screen = ("Next video in queue: \"%s\" (%s) — add it as the end-screen "
                      "video element." % (next_entry.get("title"),
                                          next_entry.get("package")))
    elif playlist_name:
        end_screen = ("No next video queued — point the end screen at the "
                      "playlist \"%s\"." % playlist_name)
    else:
        end_screen = "No next video or playlist available — use a subscribe element."
    if questions:
        card = "Related question to card: \"%s\"" % questions[0]
    elif cluster:
        card = "Related topic to card: \"%s\"" % cluster[0]
    elif next_entry:
        card = "Card: next video \"%s\"." % next_entry.get("title")
    else:
        card = "No related question/cluster available — no card suggested."

    sheet = (
        "# Upload sheet — %s\n\n"
        "Keyword: %s\n"
        "Channel: %s\n\n"
        "## Title\n\n%s\n\n"
        "## Description\n\n%s\n\n"
        "## Tags\n\n%s\n\n"
        "## Playlist\n\n%s\n\n"
        "## End screen\n\n%s\n\n"
        "## Cards\n\n%s\n\n"
        "## Checklist\n\n"
        "- [ ] Video reviewed (visual + audio)\n"
        "- [ ] Thumbnail reviewed (no faces, text readable)\n"
        "- [ ] Copyright check done\n"
        "- [ ] Approved before publish\n"
        % (title, keyword, config["channel"]["name"], title, description,
           ", ".join(tags), playlist_name or "—", end_screen, card)
    )
    out_path = os.path.join(args.video, "upload-sheet.md")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(sheet)

    print("\nSEO pack for %s" % args.video)
    print("Title (%d chars): %s" % (len(title), title))
    print("Description:\n%s" % description)
    print("Tags (%d): %s" % (len(tags), ", ".join(tags)))
    print("End screen: %s" % end_screen)
    print("Card: %s" % card)
    print("\nWrote: %s (%d bytes)" % (out_path, os.path.getsize(out_path)))
    if truncated:
        print("WARNING: title was truncated to fit the 100-char limit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
