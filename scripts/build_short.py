#!/usr/bin/env python3
"""Assemble a vertical Short (1080x1920, 30fps, 45-60s) from images + voice.

Usage:
    python3 scripts/build_short.py --channel <channel-dir> --video <package-dir>

Method (per scene): still image scaled to 1.2x target (1296x2304) then
zoompan to 1080x1920 with z='1+0.08*on/300', drawtext lines from
scenes.yaml, fade in 0.5s + fade out last 0.5s. Segments are concatenated
(concat demuxer, -c copy), per-scene voice clips are mixed with
adelay=<scene_start_ms>:all=1 + amix normalize=0, and video+audio are
muxed with -c:v copy -c:a aac -movflags +faststart -t <total duration>.

Writes <package>/video.mp4 (plus a hardlink/copy named
<package-dir-name>-voiced.mp4) and <package>/build.log.
Refuses to build if any scene image or voice clip is missing.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import (die, ensure_dir, escape_drawtext, hex_to_ffmpeg,
                    load_channel_config, load_scenes, resolve_color, run)

TARGET_W, TARGET_H = 1080, 1920
SCALE_W, SCALE_H = 1296, 2304
FPS = 30


def build_segment(scene, index, config, seg_path, log, total_duration):
    """Render one scene segment (video only, no audio) with ffmpeg."""
    duration = float(scene.get("duration") or 10)
    frames = int(round(duration * FPS))
    image = scene["image"]
    primary = config["brand"]["primary"]
    font = config["brand"].get("font_bold") or \
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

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
        y = int(line.get("y", 1020))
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


def main():
    parser = argparse.ArgumentParser(
        description="Assemble a 1080x1920 30fps Short (45-60s) from images + voice clips."
    )
    parser.add_argument("--channel", required=True,
                        help="Channel dir containing channel.yaml (or the yaml path).")
    parser.add_argument("--video", required=True,
                        help="Video package dir containing scenes.yaml, images/, voice/.")
    args = parser.parse_args()

    try:
        config, _slug = load_channel_config(args.channel)
    except (ValueError, FileNotFoundError) as exc:
        die(str(exc))
    if not os.path.isdir(args.video):
        die("Video package dir not found: %s" % args.video)
    try:
        scenes, _meta = load_scenes(args.video)
    except ValueError as exc:
        die(str(exc))

    # Refuse to build with anything missing; list it all at once.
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

    durations = [float(s.get("duration") or 10) for s in scenes]
    total = sum(durations)
    if not (45 <= total <= 60):
        print("WARNING: total duration %.1fs is outside the 45-60s Short range; "
              "building anyway." % total)

    pkg = os.path.abspath(args.video)
    tmpdir = ensure_dir(os.path.join(pkg, ".build_tmp"))
    log_path = os.path.join(pkg, "build.log")
    with open(log_path, "w", encoding="utf-8") as log:
        log.write("build_short.py %s\ntotal_duration=%.2f\n" % (pkg, total))
        segments = []
        for i, scene in enumerate(scenes):
            seg = os.path.join(tmpdir, "seg%d.mp4" % i)
            print("Scene %d: rendering segment %.1fs -> %s" % (i, durations[i], seg))
            # build_segment needs the absolute image path; patch scene copy.
            scene_abs = dict(scene)
            scene_abs["image"] = os.path.join(pkg, scene["image"])
            build_segment(scene_abs, i, config, seg, log, total)
            segments.append(seg)

        concat_path = os.path.join(tmpdir, "concat.txt")
        with open(concat_path, "w", encoding="utf-8") as fh:
            for seg in segments:
                fh.write("file '%s'\n" % seg)
        video_only = os.path.join(tmpdir, "video_only.mp4")
        print("Concatenating %d segments -> %s" % (len(segments), video_only))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", concat_path, "-c", "copy", video_only], log=log)

        # Mix per-scene voice clips with adelay + amix.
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

    # Second name from the package dir, e.g. 001-<slug>-short-voiced.mp4.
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

    print("\nDone: %s (%d bytes, %.1fs, %dx%d)"
          % (out_path, os.path.getsize(out_path), total, TARGET_W, TARGET_H))
    print("Also available as: %s" % voiced_path)
    print("Build log: %s" % log_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
