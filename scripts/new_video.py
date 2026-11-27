#!/usr/bin/env python3
"""Scaffold a new video package from the templates in templates/.

Usage:
    python3 scripts/new_video.py --channel <channel-dir> --type short|long
        --keyword "..." --title "..." [--number N]

Creates channels/<slug>/videos/NNN-<slug>/ with script.md, scenes.yaml
and upload-sheet.md rendered from templates/script.md.tpl,
templates/scenes.yaml.tpl and templates/upload-sheet.md.tpl (template
text lives in those files, not in this code). The package number comes
from channels/<slug>/queue.json next_number, or from --number.
Updates queue.json (adds the entry, bumps next_number).
"""

import argparse
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import (chapter_of_scene, die, ensure_dir, load_channel_config,
                    plan_longform)

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


def slugify(text):
    text = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return text or "video"


def render_template(path, values):
    with open(path, "r", encoding="utf-8") as fh:
        content = fh.read()
    for key, val in values.items():
        content = content.replace("{{%s}}" % key, str(val))
    return content


def load_queue(channel_dir):
    queue_path = os.path.join(channel_dir, "queue.json")
    if not os.path.isfile(queue_path):
        return {"next_number": 1, "queue": []}, queue_path
    try:
        with open(queue_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        die("queue.json is unreadable (%s): %s" % (queue_path, exc))
    if not isinstance(data, dict):
        die("queue.json must be a JSON object: %s" % queue_path)
    data.setdefault("next_number", 1)
    data.setdefault("queue", [])
    return data, queue_path


def main():
    parser = argparse.ArgumentParser(
        description="Scaffold a new video package from templates/."
    )
    parser.add_argument("--channel", required=True,
                        help="Channel dir containing channel.yaml (or the yaml path).")
    parser.add_argument("--type", required=True, choices=["short", "long"],
                        help="Video type: short or long.")
    parser.add_argument("--keyword", required=True, help="Primary keyword.")
    parser.add_argument("--title", required=True, help="Video title.")
    parser.add_argument("--number", type=int, default=None,
                        help="Package number (default: next_number from queue.json).")
    parser.add_argument("--duration-minutes", type=float, default=None,
                        help="Target duration in minutes for --type long "
                             "(presets: 10, 30, 60; any positive number "
                             "accepted). Default: the channel's "
                             "longform.target_duration_minutes, else 10. "
                             "Scene count is computed from this and "
                             "--scene-seconds (Long scenes are 30-60s).")
    parser.add_argument("--scene-seconds", type=float, default=None,
                        help="Seconds per scene for a long (default: the "
                             "channel's longform.scene_seconds, else 60).")
    parser.add_argument("--chapter-minutes", type=float, default=None,
                        help="Minutes per chapter for a long (default: the "
                             "channel's longform.chapter_minutes, else 5).")
    args = parser.parse_args()

    try:
        config, _slug = load_channel_config(args.channel)
    except (ValueError, FileNotFoundError) as exc:
        die(str(exc))
    channel_dir = config["_channel_dir"]

    # templates/ lives at the automation base dir (<base>/templates/),
    # resolved from this script's location (<base>/scripts/new_video.py)
    # so it works whatever channel dir is passed.
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    templates_dir = os.path.join(base_dir, "templates")
    for name in ("script.md.tpl", "scenes.yaml.tpl", "upload-sheet.md.tpl"):
        if not os.path.isfile(os.path.join(templates_dir, name)):
            die("Template missing: %s (expected under %s)"
                % (name, templates_dir))

    queue, queue_path = load_queue(channel_dir)
    number = args.number if args.number is not None else int(queue["next_number"])
    if number < 1:
        die("--number must be >= 1, got %d" % number)

    slug = slugify(config["channel"]["handle"] or config["channel"]["name"])
    pkg_name = "%03d-%s" % (number, slug)
    pkg_dir = os.path.join(channel_dir, "videos", pkg_name)
    if os.path.exists(pkg_dir):
        die("Package dir already exists: %s (pick another --number)" % pkg_dir)
    ensure_dir(pkg_dir)
    ensure_dir(os.path.join(pkg_dir, "images"))
    ensure_dir(os.path.join(pkg_dir, "voice"))
    ensure_dir(os.path.join(pkg_dir, "frames"))

    hook = args.title if args.title.rstrip().endswith("?") else args.title + "?"
    values = {
        "KEYWORD": args.keyword,
        "TITLE": args.title,
        "TITLE_SHORT": args.title[:60],
        "TYPE": args.type,
        "CHANNEL_NAME": config["channel"]["name"],
        "DATE": datetime.date.today().isoformat(),
        "HOOK": hook,
        "NUMBER": number,
    }
    written = []
    for tpl, out in (("script.md.tpl", "script.md"),
                     ("scenes.yaml.tpl", "scenes.yaml"),
                     ("upload-sheet.md.tpl", "upload-sheet.md")):
        content = render_template(os.path.join(templates_dir, tpl), values)
        out_path = os.path.join(pkg_dir, out)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(content)
        written.append((out_path, os.path.getsize(out_path)))

    # Long-form: expand scenes.yaml to the planned scene/chapter count.
    # The template ships 2 stub scenes; a 30-min Long at 60s/scene needs
    # 30 scenes in 6 chapters of ~5 min. Every scene gets chapter +
    # chapter_title; the first scene of each chapter carries a
    # chapter_hook placeholder and the last a chapter_payoff placeholder
    # (the operator fills the real text; quality_gates.py enforces it).
    longform_plan = None
    if args.type == "long":
        longform_cfg = config.get("longform") or {}
        duration = args.duration_minutes
        if duration is None:
            duration = longform_cfg.get("target_duration_minutes") or 10
        scene_seconds = args.scene_seconds
        if scene_seconds is None:
            scene_seconds = longform_cfg.get("scene_seconds") or 60
        chapter_minutes = args.chapter_minutes
        if chapter_minutes is None:
            chapter_minutes = longform_cfg.get("chapter_minutes") or 5
        try:
            longform_plan = plan_longform(duration, scene_seconds, chapter_minutes)
        except ValueError as exc:
            die(str(exc))
        if yaml is None:
            die("PyYAML is required to scaffold a long-form package.")
        scenes_path = os.path.join(pkg_dir, "scenes.yaml")
        with open(scenes_path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        data["target_duration_minutes"] = longform_plan["duration_minutes"]
        data["scene_seconds"] = longform_plan["scene_seconds"]
        data["chapter_minutes"] = longform_plan["chapter_minutes"]
        data["chapter_count"] = longform_plan["chapter_count"]
        scenes = data.get("scenes") or []
        # Normalise the template's stub scenes to the long-form pacing.
        for i, scene in enumerate(scenes):
            scene["duration"] = longform_plan["scene_seconds"]
            scene["chapter"] = chapter_of_scene(
                i, longform_plan["scenes_per_chapter"])
            scene["chapter_title"] = "Chapter %d" % scene["chapter"]
        # Append stub scenes up to the planned count.
        while len(scenes) < longform_plan["scene_count"]:
            i = len(scenes)
            chapter = chapter_of_scene(i, longform_plan["scenes_per_chapter"])
            scenes.append({
                "image": "images/scene%d.webp" % i,
                "duration": longform_plan["scene_seconds"],
                "chapter": chapter,
                "chapter_title": "Chapter %d" % chapter,
                "narration": "TODO: write the narration for scene %d." % i,
                "lines": [{"text": "TODO", "size": 48,
                           "color": "white", "y": 540}],
            })
        # First scene of each chapter: hook placeholder; last scene of
        # each chapter: payoff placeholder.
        for ch in range(1, longform_plan["chapter_count"] + 1):
            idxs = [i for i, s in enumerate(scenes) if s.get("chapter") == ch]
            if not idxs:
                continue
            scenes[idxs[0]]["chapter_hook"] = (
                "TODO: one-sentence hook opening chapter %d." % ch)
            scenes[idxs[-1]]["chapter_payoff"] = (
                "TODO: one-sentence payoff closing chapter %d." % ch)
        data["scenes"] = scenes
        with open(scenes_path, "w", encoding="utf-8") as fh:
            yaml.safe_dump(data, fh, sort_keys=False, allow_unicode=True)
        print("Long-form plan: %d min = %d scene(s) x %.0fs, %d chapter(s) "
              "x ~%.0f min (%d scenes/chapter)"
              % (longform_plan["duration_minutes"],
                 longform_plan["scene_count"],
                 longform_plan["scene_seconds"],
                 longform_plan["chapter_count"],
                 longform_plan["chapter_minutes"],
                 longform_plan["scenes_per_chapter"]))

    queue["queue"].append({
        "number": number,
        "type": args.type,
        "keyword": args.keyword,
        "title": args.title,
        "package": "videos/%s" % pkg_name,
        "status": "scaffolded",
        "created": datetime.date.today().isoformat(),
    })
    if longform_plan is not None:
        queue["queue"][-1]["target_duration_minutes"] = \
            longform_plan["duration_minutes"]
        queue["queue"][-1]["scene_count"] = longform_plan["scene_count"]
        queue["queue"][-1]["chapter_count"] = longform_plan["chapter_count"]
    if number >= int(queue["next_number"]):
        queue["next_number"] = number + 1
    with open(queue_path, "w", encoding="utf-8") as fh:
        json.dump(queue, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    print("Created package: %s" % pkg_dir)
    for path, size in written:
        print("  %s (%d bytes)" % (path, size))
    print("queue.json updated: %s (next_number=%d)" % (queue_path, queue["next_number"]))
    print("\nNext steps:")
    print("  1. Edit script.md and scenes.yaml (fill narrations, images, lines).")
    print("  2. Add scene images to %s" % os.path.join(pkg_dir, "images"))
    print("  3. python3 scripts/make_voice.py --channel %s --video %s"
          % (channel_dir, pkg_dir))
    print("  4. python3 scripts/quality_gates.py --channel %s --video %s"
          % (channel_dir, pkg_dir))
    print("  5. python3 scripts/build_%s.py --channel %s --video %s"
          % (args.type, channel_dir, pkg_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
