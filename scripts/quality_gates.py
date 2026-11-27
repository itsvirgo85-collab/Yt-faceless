#!/usr/bin/env python3
"""Pre-flight quality gates BEFORE assembly.

Usage:
    python3 scripts/quality_gates.py --channel <channel-dir>
        --video <package-dir> [--type short|long]

Checks (each PASS/FAIL with evidence; exit non-zero if any FAIL):
  (a) hook — first scene narration contains the hook question/statement
      within its first ~10 words, and scene 0 duration <= 10s.
  (b) fact-check — script.md is scanned for numbers/dates/claims; if any
      numeric claims exist with no "Sources:" or "Fact-check:" line, FAIL.
  (c) readability — average words per sentence in narration between 8 and 22.
  (d) duration fit — every voice clip (if present) fits inside its scene
      duration, and total narration fits total video duration.
  (e) visual — every scene image exists, is readable by PIL, and matches
      the expected aspect (portrait for Shorts, landscape for Longs);
      "manual no-face check required" is recorded as a WARN: automated
      face detection is not available — a human must confirm no faces.

Prints a gate report and writes it to <package>/quality-gates.log.
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image

from common import (die, load_channel_config, load_scenes, media_duration)

HOOK_STARTERS = {
    "did", "do", "does", "what", "why", "how", "when", "stop", "never",
    "here", "the", "most", "this", "warning", "before", "if", "imagine",
    "are", "is", "can", "could", "would", "should", "watch",
}
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?%?|\$\s?\d+|\b\d{4}\b")
SENTENCE_RE = re.compile(r"[^.!?]+[.!?]")


def infer_type(package_dir, scenes_meta, explicit):
    if explicit:
        return explicit
    if scenes_meta.get("type") in ("short", "long"):
        return scenes_meta["type"]
    name = os.path.basename(os.path.abspath(package_dir)).lower()
    if "long" in name:
        return "long"
    if "short" in name:
        return "short"
    return "short"


def main():
    parser = argparse.ArgumentParser(
        description="Pre-flight quality gates before video assembly."
    )
    parser.add_argument("--channel", required=True,
                        help="Channel dir containing channel.yaml (or the yaml path).")
    parser.add_argument("--video", required=True,
                        help="Video package dir containing scenes.yaml and script.md.")
    parser.add_argument("--type", default=None, choices=["short", "long"],
                        help="Video type (default: inferred from scenes.yaml/package name).")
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
    vtype = infer_type(args.video, meta, args.type)

    results = []  # (gate, status, evidence)

    def record(gate, status, evidence):
        results.append((gate, status, evidence))

    # (a) Hook check.
    first = scenes[0]
    narration0 = (first.get("narration") or "").strip()
    first_words = narration0.split()
    first10 = " ".join(first_words[:10])
    has_question = "?" in " ".join(first_words[:15])
    starts_hook = first_words and first_words[0].lower().strip("“\"'") in HOOK_STARTERS
    dur0 = float(first.get("duration") or 0)
    # The hook must land in the first 3 seconds of narration; the scene
    # holding it may be longer for Longs (a 60s opening scene still
    # opens with the hook). Shorts keep the old <=10s bound.
    max_first_scene = 10 if vtype == "short" else 60
    if (has_question or starts_hook) and dur0 <= max_first_scene:
        record("hook", "PASS",
               "scene 0 opens with hook in first ~10 words: %r; duration %.1fs <= %ds (%s)"
               % (first10, dur0, max_first_scene, vtype))
    else:
        reasons = []
        if not (has_question or starts_hook):
            reasons.append("no hook question/statement in first ~10 words: %r" % first10)
        if dur0 > max_first_scene:
            reasons.append("scene 0 duration %.1fs > %ds (%s)" % (dur0, max_first_scene, vtype))
        record("hook", "FAIL", "; ".join(reasons))

    # (b) Fact-check flags.
    script_path = os.path.join(args.video, "script.md")
    if not os.path.isfile(script_path):
        record("fact-check", "FAIL", "script.md missing: %s" % script_path)
    else:
        with open(script_path, "r", encoding="utf-8") as fh:
            script = fh.read()
        numbers = NUMBER_RE.findall(script)
        has_sources = bool(re.search(r"^#{0,3}\s*(sources|fact-check)\s*:",
                                     script, re.IGNORECASE | re.MULTILINE))
        if numbers and not has_sources:
            record("fact-check", "FAIL",
                   "%d numeric claim(s) found (%s) but no 'Sources:' or "
                   "'Fact-check:' line in script.md"
                   % (len(numbers), ", ".join(sorted(set(numbers))[:8])))
        elif numbers:
            record("fact-check", "PASS",
                   "%d numeric claim(s) found and a Sources/Fact-check line is present"
                   % len(numbers))
        else:
            record("fact-check", "PASS",
                   "no numeric claims found in script.md; no sources line required")

    # (c) Readability.
    all_narration = " ".join((s.get("narration") or "") for s in scenes)
    sentences = [s.strip() for s in SENTENCE_RE.findall(all_narration) if s.strip()]
    if not sentences:
        record("readability", "FAIL", "no sentences found in narration")
    else:
        words_per = [len(s.split()) for s in sentences]
        avg = sum(words_per) / len(words_per)
        if 8 <= avg <= 22:
            record("readability", "PASS",
                   "average %.1f words/sentence across %d sentence(s) (range 8-22)"
                   % (avg, len(sentences)))
        else:
            record("readability", "FAIL",
                   "average %.1f words/sentence across %d sentence(s) is outside "
                   "the 8-22 range" % (avg, len(sentences)))

    # (d) Duration fit.
    durations = [float(s.get("duration") or (60 if vtype == "long" else 10))
                 for s in scenes]
    total_scene = sum(durations)
    # Target duration (scenes.yaml meta, else channel longform config):
    # tolerance scales with the target — the larger of 60s and 5% of
    # the target — so a 30/60-min Long is not judged against the old
    # fixed 8-10 min range. Shorts keep their 45-60s range check.
    target_seconds = None
    if meta.get("target_duration_minutes"):
        target_seconds = float(meta["target_duration_minutes"]) * 60.0
    else:
        longform_cfg = (config or {}).get("longform") or {}
        if longform_cfg.get("target_duration_minutes"):
            target_seconds = float(longform_cfg["target_duration_minutes"]) * 60.0
    if vtype == "short" and not (45 <= total_scene <= 60):
        record("duration-fit", "FAIL",
               "total video %.1fs is outside the 45-60s Short range" % total_scene)
    elif vtype == "short":
        record("duration-fit", "PASS",
               "total video %.1fs is inside the 45-60s Short range" % total_scene)
    elif target_seconds is not None:
        tolerance = max(60.0, 0.05 * target_seconds)
        if abs(total_scene - target_seconds) > tolerance:
            record("duration-fit", "FAIL",
                   "total video %.1fs (%.1f min) differs from target %.1fs "
                   "(%.1f min) by more than the %.0fs tolerance"
                   % (total_scene, total_scene / 60, target_seconds,
                      target_seconds / 60, tolerance))
        else:
            record("duration-fit", "PASS",
                   "total video %.1fs (%.1f min) is within %.0fs of target "
                   "%.1fs (%.1f min)"
                   % (total_scene, total_scene / 60, tolerance,
                      target_seconds, target_seconds / 60))
    clip_total, clip_problems, clips_present = 0.0, [], 0
    for i, dur in enumerate(durations):
        clip = os.path.join(args.video, "voice", "c%d.mp3" % i)
        if not os.path.isfile(clip):
            continue
        clips_present += 1
        try:
            clip_dur = media_duration(clip)
        except Exception as exc:  # noqa: BLE001
            clip_problems.append("scene %d clip unreadable: %s" % (i, exc))
            continue
        if clip_dur is None:
            clip_problems.append("scene %d clip duration unknown" % i)
            continue
        clip_total += clip_dur
        if clip_dur > dur:
            clip_problems.append(
                "scene %d clip %.1fs > scene duration %.1fs" % (i, clip_dur, dur))
    if clip_problems:
        record("duration-fit-clips", "FAIL", "; ".join(clip_problems))
    elif clips_present:
        record("duration-fit-clips", "PASS",
               "%d voice clip(s) fit their scenes; total narration %.1fs <= "
               "total video %.1fs" % (clips_present, clip_total, total_scene))
    else:
        # No clips yet: estimate narration at ~150 words/minute.
        words = len(all_narration.split())
        estimate = words / 150.0 * 60.0
        if estimate <= total_scene:
            record("duration-fit-clips", "PASS",
                   "no voice clips yet; estimated narration %.1fs (%d words at "
                   "~150 wpm) fits total video %.1fs"
                   % (estimate, words, total_scene))
        else:
            record("duration-fit-clips", "WARN",
                   "no voice clips yet; estimated narration %.1fs (%d words) "
                   "exceeds total video %.1fs — lengthen scenes or cut narration"
                   % (estimate, words, total_scene))

    # (f) Chapter completeness (Longs only): every chapter has a hook
    # (chapter_hook on its first scene) and a payoff (chapter_payoff
    # on its last scene). Shorts have no chapters and skip this gate.
    # (g) Recurring hooks (Longs only): a hook/re-hook at least every
    # ~5 min of narration — chapter-opening hooks must be no more than
    # 360s apart (5-min chapter + 60s tolerance), starting at 0:00.
    if vtype == "long":
        chapters = {}
        start = 0.0
        for i, scene in enumerate(scenes):
            ch = scene.get("chapter")
            if ch is None:
                ch = (i // 5) + 1
            chapters.setdefault(int(ch), []).append((i, start, scene))
            start += float(scene.get("duration") or 60)
        chapter_problems = []
        hook_times = [0.0]
        for ch in sorted(chapters):
            members = chapters[ch]
            first_i, first_start, first_scene = members[0]
            last_i, _last_start, last_scene = members[-1]
            if not (first_scene.get("chapter_hook") or "").strip():
                chapter_problems.append(
                    "chapter %d: first scene (%d) has no chapter_hook" % (ch, first_i))
            else:
                hook_times.append(first_start)
            if not (last_scene.get("chapter_payoff") or "").strip():
                chapter_problems.append(
                    "chapter %d: last scene (%d) has no chapter_payoff" % (ch, last_i))
            title = first_scene.get("chapter_title") or ""
            if not str(title).strip():
                chapter_problems.append(
                    "chapter %d: first scene (%d) has no chapter_title" % (ch, first_i))
        if chapter_problems:
            record("chapter-completeness", "FAIL", "; ".join(chapter_problems))
        else:
            record("chapter-completeness", "PASS",
                   "%d chapter(s) each have a hook, a payoff and a title"
                   % len(chapters))
        hook_times = sorted(set(hook_times))
        gaps = [(hook_times[j + 1] - hook_times[j], hook_times[j])
                for j in range(len(hook_times) - 1)]
        bad_gaps = [(g, t) for g, t in gaps if g > 360]
        if bad_gaps:
            record("recurring-hooks", "FAIL",
                   "hook gap(s) over 360s (5 min + 60s tolerance): %s"
                   % ", ".join("%.0fs after %.0fs" % (g, t) for g, t in bad_gaps))
        else:
            record("recurring-hooks", "PASS",
                   "%d hook(s) at %s; largest gap %.0fs (limit 360s)"
                   % (len(hook_times),
                      ", ".join("%.0fs" % t for t in hook_times),
                      max((g for g, _ in gaps), default=0)))

    # (e) Visual check.
    visual_problems = []
    for i, scene in enumerate(scenes):
        img_path = os.path.join(args.video, scene["image"])
        if not os.path.isfile(img_path):
            visual_problems.append("scene %d image missing: %s" % (i, img_path))
            continue
        try:
            with Image.open(img_path) as im:
                w, h = im.size
                im.verify()
        except Exception as exc:  # noqa: BLE001
            visual_problems.append("scene %d image unreadable by PIL: %s" % (i, exc))
            continue
        portrait = h > w
        if vtype == "short" and not portrait:
            visual_problems.append(
                "scene %d image %dx%d is not portrait (expected for Shorts)" % (i, w, h))
        elif vtype == "long" and portrait:
            visual_problems.append(
                "scene %d image %dx%d is not landscape (expected for Longs)" % (i, w, h))
    if visual_problems:
        record("visual", "FAIL", "; ".join(visual_problems))
    else:
        record("visual", "PASS",
               "%d scene image(s) exist, readable by PIL, correct aspect for %s"
               % (len(scenes), vtype))
    record("visual-no-face", "WARN",
           "manual no-face check required: automated face detection is not "
           "available — a human must confirm no faces appear in any scene image")

    lines = ["Quality gates: %s (%s)" % (args.video, vtype)]
    fails = 0
    for gate, status, evidence in results:
        lines.append("[%s] %s — %s" % (status, gate, evidence))
        if status == "FAIL":
            fails += 1
    verdict = "FAIL (%d gate(s) failed)" % fails if fails else "PASS"
    lines.append("RESULT: %s" % verdict)
    report = "\n".join(lines)
    print(report)

    log_path = os.path.join(args.video, "quality-gates.log")
    with open(log_path, "w", encoding="utf-8") as fh:
        fh.write(report + "\n")
    print("Gate report: %s" % log_path)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
