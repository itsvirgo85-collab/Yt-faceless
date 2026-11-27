#!/usr/bin/env python3
"""Assemble a landscape Long (1920x1080, 30fps) from images + voice.

Usage:
    python3 scripts/build_long.py --channel <channel-dir> --video <package-dir>
        [--motion zoom|still] [--force]

Target duration comes from scenes.yaml (target_duration_minutes) or the
channel's longform.target_duration_minutes — NOT a hardcoded 8-10 min
range. Longs are configurable to 10, 30, 60 minutes and beyond.

Method (per scene): still image scaled to 1.2x target (2304x1296) then
zoompan to 1920x1080 with z='1+0.08*on/300', drawtext lines from
scenes.yaml, fade in 0.5s + fade out last 0.5s (--motion zoom, the
default); or a static image hold at target size (--motion still).
Per-scene durations come from scenes.yaml (default 60s). Segments are
rendered per scene, grouped into ~5-minute chapters for progress
reporting, then concatenated (concat demuxer, -c copy); per-scene
voice clips are mixed with adelay=<scene_start_ms>:all=1 + amix
normalize=0, and video+audio are muxed with -c:v copy -c:a aac
-movflags +faststart -t <total duration>.

Resume: a segment that already exists and is valid (non-empty, ffprobe
duration within 2s of its scene duration) is skipped, unless --force.
Progress prints chapter x/y + elapsed time per segment.

Measured 27 Nov 2026 on this VM (60s segment, 1920x1080, 1.5 shared
CPUs): zoompan 51.8s wall, still 58.9s wall — i.e. BOTH run at roughly
1x realtime here, so --motion still is NOT a speed lever on this
machine; it is a visual/file-size choice (60s still segment 154 KB
vs zoompan 424 KB). A 30-min Long therefore renders in ~26-30 min
and a 60-min Long in ~52-60 min on this VM, either way. See
docs/long-form.md.

Writes <package>/video.mp4 (plus a hardlink/copy named
<package-dir-name>-voiced.mp4) and <package>/build.log.
Refuses to build if any scene image or voice clip is missing.
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import (chapter_of_scene, clip_is_valid, die, ensure_dir,
                    escape_drawtext, hex_to_ffmpeg, load_channel_config,
                    load_scenes, plan_longform, resolve_color, run)

TARGET_W, TARGET_H = 1920, 1080
SCALE_W, SCALE_H = 2304, 1296
FPS = 30
DEFAULT_SCENE_DURATION = 60


def build_segment(scene, index, config, seg_path, log, motion="zoom"):
    """Render one scene segment (video only, no audio) with ffmpeg."""
    duration = float(scene.get("duration") or DEFAULT_SCENE_DURATION)
    frames = int(round(duration * FPS))
    image = scene["image"]
    primary = config["brand"]["primary"]
    font = config["brand"].get("font_bold") or \
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    if motion == "still":
        # Static image hold: no zoompan. Measured ~same wall time as
        # zoompan on this VM (see module docstring) but ~2.7x smaller
        # files for flat/title-card images; use it for long static
        # sections where motion adds nothing.
        vf = ("scale=%d:%d:force_original_aspect_ratio=increase,"
              "crop=%d:%d,fps=%d,format=yuv420p"
              % (TARGET_W, TARGET_H, TARGET_W, TARGET_H, FPS))
    else:
        vf = (
            "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,"
            "zoompan=z='1+0.08*on/300':d=%d:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            "s=%dx%d:fps=%d,format=yuv420p"
            % (SCALE_W, SCALE_H, SCALE_W, SCALE_H, frames, TARGET_W, TARGET_H, FPS)
        )
    for line in scene.get("lines") or []:
        text = escape_drawtext(line.get("text", ""))
        size = int(line.get("size", 56))
        color = resolve_color(line.get("color", "white"), config)
        y = int(line.get("y", 540))
        vf += (
            ",drawtext=fontfile=%s:text='%s':fontsize=%d:fontcolor=%s:"
            "x=(w-text_w)/2:y=%d:box=1:boxcolor=%s@0.85:boxborderw=24"
            % (font, text, size, color, y, hex_to_ffmpeg(primary))
        )
    fade_out_start = max(0.0, duration - 0.5)
    vf += ",fade=t=in:st=0:d=0.5,fade=t=out:st=%.2f:d=0.5" % fade_out_start

    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", image,
         "-vf", vf, "-t", str(duration), "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", seg_path], log=log)


def target_duration_seconds(scenes_meta, config):
    """Target duration in seconds from scenes.yaml meta, else channel
    longform config, else None (no target known)."""
    target = scenes_meta.get("target_duration_minutes")
    if target:
        return float(target) * 60.0
    longform = (config or {}).get("longform") or {}
    if longform.get("target_duration_minutes"):
        return float(longform["target_duration_minutes"]) * 60.0
    return None



def main():
    parser = argparse.ArgumentParser(
        description="Assemble a 1920x1080 30fps Long from images + voice clips."
    )
    parser.add_argument("--channel", required=True,
                        help="Channel dir containing channel.yaml (or the yaml path).")
    parser.add_argument("--video", required=True,
                        help="Video package dir containing scenes.yaml, images/, voice/.")
    parser.add_argument("--motion", default="zoom", choices=["zoom", "still"],
                        help="Per-scene motion: zoom (slow zoompan, default) "
                             "or still (static image hold). Measured on this "
                             "VM both render at ~1x realtime; still gives "
                             "~2.7x smaller files for flat images. See "
                             "docs/long-form.md.")
    parser.add_argument("--force", action="store_true",
                        help="Re-render all segments even if valid ones exist.")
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

    missing = []
    for i, scene in enumerate(scenes):
        img = os.path.join(args.video, scene["image"])
        if not os.path.isfile(img):
            missing.append("scene %d image: %s" % (i, img))
        clip = os.path.join(args.video, "voice", "c%d.mp3" % i)
        if not os.path.isfile(clip):
            missing.append("scene %d voice clip: %s" % (i, clip))
    if missing:
        die("Cannot build: %d file(s) missing:\n  - %s"
            % (len(missing), "\n  - ".join(missing)))

    durations = [float(s.get("duration") or DEFAULT_SCENE_DURATION) for s in scenes]
    total = sum(durations)
    # Duration-fit warning scales with the target: tolerance is the
    # larger of 60s and 5% of the target (a fixed 8-10 min range would
    # wrongly flag every 30/60-min Long).
    target = target_duration_seconds(meta, config)
    if target:
        tolerance = max(60.0, 0.05 * target)
        if abs(total - target) > tolerance:
            print("WARNING: total duration %.1fs (%.1f min) differs from the "
                  "target %.1fs (%.1f min) by more than the %.0fs tolerance; "
                  "building anyway." % (total, total / 60, target,
                                        target / 60, tolerance))
        else:
            print("Duration: %.1fs (%.1f min) vs target %.1fs (%.1f min) — "
                  "within %.0fs tolerance." % (total, total / 60, target,
                                               target / 60, tolerance))
    else:
        print("Duration: %.1fs (%.1f min); no target duration in "
              "scenes.yaml or channel longform config." % (total, total / 60))

    # Chapter grouping for progress reporting (scenes carry chapter +
    # chapter_title; fall back to the plan from scene pacing).
    scenes_per_chapter = None
    if meta.get("scene_seconds") and meta.get("chapter_minutes"):
        scenes_per_chapter = int(round(float(meta["chapter_minutes"]) * 60
                                       / float(meta["scene_seconds"])))
    if not scenes_per_chapter:
        try:
            plan = plan_longform(max(total / 60.0, 1),
                                 scenes[0].get("duration") or 60, 5)
            scenes_per_chapter = plan["scenes_per_chapter"]
        except ValueError:
            scenes_per_chapter = 5
    chapter_count = max((s.get("chapter") or chapter_of_scene(i, scenes_per_chapter))
                        for i, s in enumerate(scenes))

    pkg = os.path.abspath(args.video)
    tmpdir = ensure_dir(os.path.join(pkg, ".build_tmp"))
    log_path = os.path.join(pkg, "build.log")
    build_started = time.time()
    rendered, reused = [], []
    with open(log_path, "w", encoding="utf-8") as log:
        log.write("build_long.py %s\ntotal_duration=%.2f\nmotion=%s\n"
                  % (pkg, total, args.motion))
        segments = []
        for i, scene in enumerate(scenes):
            seg = os.path.join(tmpdir, "seg%d.mp4" % i)
            chapter = scene.get("chapter") or chapter_of_scene(i, scenes_per_chapter)
            elapsed = time.time() - build_started
            if os.path.isfile(seg) and not args.force:
                # Resume: skip segments that already exist and are valid.
                from common import media_duration as _md
                try:
                    seg_dur = _md(seg)
                except Exception:  # noqa: BLE001 - unreadable means re-render
                    seg_dur = None
                if (clip_is_valid(seg) and seg_dur is not None
                        and abs(seg_dur - durations[i]) <= 2.0):
                    print("Chapter %d/%d — scene %d/%d: REUSE segment %.1fs "
                          "-> %s (elapsed %.0fs)"
                          % (chapter, chapter_count, i + 1, len(scenes),
                             durations[i], seg, elapsed))
                    segments.append(seg)
                    reused.append(seg)
                    continue
                print("Chapter %d/%d — scene %d/%d: existing segment invalid, "
                      "re-rendering." % (chapter, chapter_count, i + 1, len(scenes)))
            print("Chapter %d/%d — scene %d/%d: rendering segment %.1fs "
                  "-> %s (elapsed %.0fs)"
                  % (chapter, chapter_count, i + 1, len(scenes),
                     durations[i], seg, elapsed))
            scene_abs = dict(scene)
            scene_abs["image"] = os.path.join(pkg, scene["image"])
            seg_started = time.time()
            build_segment(scene_abs, i, config, seg, log, motion=args.motion)
            log.write("segment %d: %.1fs render in %.1fs\n"
                      % (i, durations[i], time.time() - seg_started))
            segments.append(seg)
            rendered.append(seg)
        log.write("segments_rendered=%d segments_reused=%d build_elapsed=%.1f\n"
                  % (len(rendered), len(reused), time.time() - build_started))

        concat_path = os.path.join(tmpdir, "concat.txt")
        with open(concat_path, "w", encoding="utf-8") as fh:
            for seg in segments:
                fh.write("file '%s'\n" % seg)
        video_only = os.path.join(tmpdir, "video_only.mp4")
        print("Concatenating %d segments -> %s" % (len(segments), video_only))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", concat_path, "-c", "copy", video_only], log=log)

        inputs, filt, labels = [], [], []
        start_ms = 0
        for i, dur in enumerate(durations):
            clip = os.path.join(pkg, "voice", "c%d.mp3" % i)
            inputs += ["-i", clip]
            filt.append("[%d:a]adelay=%d:all=1[a%d];" % (i, start_ms, i))
            labels.append("[a%d]" % i)
            start_ms += int(round(dur * 1000))
        if len(scenes) == 1:
            filt_str = "[0:a]adelay=0:all=1[aout]"
        else:
            filt_str = "".join(filt) + "".join(labels) + \
                "amix=inputs=%d:normalize=0[aout]" % len(scenes)
        mixed = os.path.join(tmpdir, "mixed.m4a")
        print("Mixing %d voice clip(s) -> %s" % (len(scenes), mixed))
        run(["ffmpeg", "-y", "-v", "error"] + inputs +
            ["-filter_complex", filt_str, "-map", "[aout]",
             "-c:a", "aac", "-t", str(total), mixed], log=log)

        out_path = os.path.join(pkg, "video.mp4")
        print("Muxing video + audio -> %s" % out_path)
        run(["ffmpeg", "-y", "-v", "error", "-i", video_only, "-i", mixed,
             "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart",
             "-t", str(total), out_path], log=log)
        log.write("output=%s size=%d\n" % (out_path, os.path.getsize(out_path)))
        log.write("total_elapsed=%.1f\n" % (time.time() - build_started))

    voiced_name = os.path.basename(pkg.rstrip(os.sep)) + "-voiced.mp4"
    voiced_path = os.path.join(pkg, voiced_name)
    if voiced_path != out_path:
        try:
            if os.path.exists(voiced_path):
                os.remove(voiced_path)
            os.link(out_path, voiced_path)
        except OSError:
            import shutil
            shutil.copyfile(out_path, voiced_path)

    print("\nDone: %s (%d bytes, %.1fs = %.1f min, %dx%d)"
          % (out_path, os.path.getsize(out_path), total, total / 60,
             TARGET_W, TARGET_H))
    print("Segments: %d rendered, %d reused; motion=%s; total wall time "
          "%.1fs (%.1f min)" % (len(rendered), len(reused), args.motion,
                                time.time() - build_started,
                                (time.time() - build_started) / 60))
    print("Also available as: %s" % voiced_path)
    print("Build log: %s" % log_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
