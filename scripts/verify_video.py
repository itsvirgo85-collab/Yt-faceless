#!/usr/bin/env python3
"""Verify a rendered video (and, in --package mode, a whole package).

Usage:
    python3 scripts/verify_video.py --video <mp4>
        [--expect-duration SEC] [--expect-width W] [--expect-height H]
        [--frames 5,25,45] [--out-dir DIR]
    python3 scripts/verify_video.py --package <package-dir>
        [--expect-duration SEC] [--frames 5,25,45] [--out-dir DIR]

Checks via ffprobe: duration, resolution, fps, video codec, and that at
least one audio stream is present. Extracts frames at the given
timestamps and checks each frame file is non-empty and readable by PIL.
In --package mode it also verifies <package>/video.mp4 + thumbnail.jpg,
checks every voice clip exists, and checks scenes.yaml parses.
Writes a verification report to stdout and to verify.log in --out-dir
(or in the package dir in --package mode). Exits non-zero on any failure.
"""

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image

from common import die, ensure_dir, ffprobe_json, load_scenes

DEFAULT_FRAMES = [5, 25, 45]


def parse_frames(value):
    try:
        return [float(x) for x in str(value).split(",") if x.strip() != ""]
    except ValueError:
        die("--frames must be a comma-separated list of seconds, e.g. 5,25,45")


def check_video(path, expect_duration, expect_width, expect_height, frames, out_dir):
    """Run all checks on one mp4. Returns (failures list, report lines)."""
    failures, report = [], []

    def fail(msg):
        failures.append(msg)
        report.append("FAIL: " + msg)

    def ok(msg):
        report.append("PASS: " + msg)

    if not os.path.isfile(path):
        fail("video file not found: %s" % path)
        return failures, report

    try:
        info = ffprobe_json(path)
    except (FileNotFoundError, RuntimeError) as exc:
        fail("ffprobe failed: %s" % exc)
        return failures, report

    streams = info.get("streams", [])
    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    fmt = info.get("format", {})

    try:
        duration = float(fmt.get("duration"))
    except (TypeError, ValueError):
        duration = None
    if duration is None:
        fail("duration unreadable from ffprobe")
    else:
        report.append("INFO: duration=%.2fs" % duration)
        if expect_duration is not None and abs(duration - expect_duration) > 1.0:
            fail("duration %.2fs != expected %.2fs (tolerance 1s)"
                 % (duration, expect_duration))
        else:
            ok("duration %.2fs%s" % (duration,
                 " (matches expected %.2fs)" % expect_duration
                 if expect_duration is not None else ""))

    if not video_streams:
        fail("no video stream found")
        return failures, report
    vs = video_streams[0]
    width, height = vs.get("width"), vs.get("height")
    codec = vs.get("codec_name")
    fps_raw = vs.get("avg_frame_rate") or vs.get("r_frame_rate") or "0/1"
    try:
        num, den = fps_raw.split("/")
        fps = float(num) / float(den) if float(den) else 0.0
    except (ValueError, ZeroDivisionError):
        fps = 0.0
    report.append("INFO: resolution=%sx%s codec=%s fps=%.2f"
                  % (width, height, codec, fps))
    if expect_width is not None and width != expect_width:
        fail("width %s != expected %s" % (width, expect_width))
    elif expect_width is not None:
        ok("width %s matches expected" % width)
    if expect_height is not None and height != expect_height:
        fail("height %s != expected %s" % (height, expect_height))
    elif expect_height is not None:
        ok("height %s matches expected" % height)
    if codec:
        ok("video codec %s present" % codec)
    if fps:
        ok("fps %.2f" % fps)
    else:
        fail("fps unreadable")

    if audio_streams:
        ok("audio stream(s) present: %d (%s)"
           % (len(audio_streams), ", ".join(
               s.get("codec_name", "?") for s in audio_streams)))
    else:
        fail("no audio stream present")

    # Frame extraction + PIL readability.
    frames_dir = ensure_dir(os.path.join(out_dir, "frames"))
    for ts in frames:
        if duration is not None and ts >= duration:
            report.append("SKIP: frame at %.1fs beyond duration %.2fs" % (ts, duration))
            continue
        frame_path = os.path.join(frames_dir, "frame_%s.jpg" % str(ts).replace(".", "_"))
        result = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", str(ts), "-i", path,
             "-frames:v", "1", frame_path],
            capture_output=True, text=True)
        if result.returncode != 0 or not os.path.isfile(frame_path):
            fail("frame extraction failed at %.1fs: %s"
                 % (ts, (result.stderr or "").strip()))
            continue
        size = os.path.getsize(frame_path)
        if size == 0:
            fail("frame at %.1fs is empty: %s" % (ts, frame_path))
            continue
        try:
            with Image.open(frame_path) as im:
                im.verify()
            ok("frame at %.1fs readable by PIL (%d bytes): %s" % (ts, size, frame_path))
        except Exception as exc:  # noqa: BLE001
            fail("frame at %.1fs not readable by PIL: %s" % (ts, exc))
    return failures, report


def main():
    parser = argparse.ArgumentParser(
        description="Verify a rendered video (ffprobe + frame checks)."
    )
    parser.add_argument("--video", default=None, help="MP4 file to verify.")
    parser.add_argument("--package", default=None,
                        help="Video package dir: verifies video.mp4 + thumbnail.jpg "
                             "+ voice clips + scenes.yaml.")
    parser.add_argument("--expect-duration", type=float, default=None,
                        help="Expected duration in seconds (tolerance 1s).")
    parser.add_argument("--expect-width", type=int, default=None)
    parser.add_argument("--expect-height", type=int, default=None)
    parser.add_argument("--frames", default="5,25,45",
                        help="Comma-separated frame timestamps in seconds "
                             "(default: 5,25,45).")
    parser.add_argument("--out-dir", default=None,
                        help="Directory for frames/ + verify.log "
                             "(default: <package>/frames or ./verify_out).")
    args = parser.parse_args()

    if bool(args.video) == bool(args.package):
        die("Pass exactly one of --video or --package.")
    frames = parse_frames(args.frames)

    if args.package:
        pkg = os.path.abspath(args.package)
        if not os.path.isdir(pkg):
            die("Package dir not found: %s" % pkg)
        video = os.path.join(pkg, "video.mp4")
        out_dir = args.out_dir or pkg
    else:
        video = os.path.abspath(args.video)
        out_dir = args.out_dir or os.path.join(os.getcwd(), "verify_out")
    ensure_dir(out_dir)

    failures, report = check_video(video, args.expect_duration,
                                   args.expect_width, args.expect_height,
                                   frames, out_dir)

    if args.package:
        # Thumbnail check.
        thumb = os.path.join(pkg, "thumbnail.jpg")
        if not os.path.isfile(thumb):
            failures.append("thumbnail.jpg missing: %s" % thumb)
            report.append("FAIL: thumbnail.jpg missing: %s" % thumb)
        elif os.path.getsize(thumb) == 0:
            failures.append("thumbnail.jpg is empty")
            report.append("FAIL: thumbnail.jpg is empty")
        else:
            try:
                with Image.open(thumb) as im:
                    w, h = im.size
                    im.verify()
                if (w, h) != (1280, 720):
                    failures.append("thumbnail.jpg is %dx%d, expected 1280x720" % (w, h))
                    report.append("FAIL: thumbnail.jpg is %dx%d, expected 1280x720" % (w, h))
                else:
                    report.append("PASS: thumbnail.jpg readable by PIL, 1280x720, %d bytes"
                                  % os.path.getsize(thumb))
            except Exception as exc:  # noqa: BLE001
                failures.append("thumbnail.jpg not readable by PIL: %s" % exc)
                report.append("FAIL: thumbnail.jpg not readable by PIL: %s" % exc)
        # scenes.yaml + voice clips.
        try:
            scenes, _meta = load_scenes(pkg)
            report.append("PASS: scenes.yaml parses (%d scene(s))" % len(scenes))
            for i in range(len(scenes)):
                clip = os.path.join(pkg, "voice", "c%d.mp3" % i)
                if os.path.isfile(clip) and os.path.getsize(clip) > 0:
                    report.append("PASS: voice clip c%d.mp3 exists (%d bytes)"
                                  % (i, os.path.getsize(clip)))
                else:
                    failures.append("voice clip missing or empty: %s" % clip)
                    report.append("FAIL: voice clip missing or empty: %s" % clip)
        except ValueError as exc:
            failures.append("scenes.yaml error: %s" % exc)
            report.append("FAIL: scenes.yaml error: %s" % exc)

    print("\n".join(report))
    log_path = os.path.join(out_dir, "verify.log")
    with open(log_path, "w", encoding="utf-8") as fh:
        fh.write("verify_video.py %s\n" % video)
        fh.write("\n".join(report) + "\n")
        fh.write("RESULT: %s (%d failure(s))\n"
                 % ("FAIL" if failures else "PASS", len(failures)))
    print("\nRESULT: %s (%d failure(s))" % ("FAIL" if failures else "PASS", len(failures)))
    print("Verification report: %s" % log_path)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
