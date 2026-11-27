#!/usr/bin/env python3
"""Repurpose a Long into vertical Shorts clips with ffmpeg (verified path).

PUBLISHING NOTE — Postiz (verified 2026-11-27): Postiz is connected,
but its groupList and integrationList both return EMPTY — zero
integrations. So no Postiz clip/publish path could be verified, and
this script does NOT claim Postiz publishing works. The verified path
is ffmpeg: trim + scale to 1080x1920 + optional burned-in captions
from an .srt in the package. Clips are local files + upload sheets;
publishing them is a separate, manual/approved step.

Each clip in clips.yaml is {start, end, hook, title} (times as
seconds or HH:MM:SS). Output per clip: a clip package
channels/<slug>/videos/<base>-clipN/ with clip.mp4 + upload sheet.

Usage:
  python3 scripts/repurpose.py --channel channels/<slug> --video channels/<slug>/videos/NNN-slug \
      --clips clips.yaml [--srt captions.srt]
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import fail, load_channel_config, slugify
except ImportError:
    import yaml as _y
    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))
    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr); sys.exit(c)
    def slugify(t):
        import re as _r
        return _r.sub(r"[^a-z0-9]+", "-", (t or "").lower()).strip("-") or "clip"


def _to_seconds(value):
    if isinstance(value, (int, float)):
        return float(value)
    parts = str(value).strip().split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        raise ValueError("Bad clip time %r (use seconds or HH:MM:SS)" % (value,))
    total = 0.0
    for n in nums:
        total = total * 60 + n
    return total


def _ffprobe_duration(path):
    proc = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True)
    try:
        info = json.loads(proc.stdout or "{}")
        return float(info["format"]["duration"]), info
    except (ValueError, KeyError, TypeError):
        return None, {}


def _run(cmd, label):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        fail("%s failed: %s" % (label, (proc.stderr or "").strip()[-500:]))
    return proc


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--video", required=True,
                    help="Long video package directory containing video.mp4")
    ap.add_argument("--clips", required=True,
                    help="clips.yaml: list of {start, end, hook, title}")
    ap.add_argument("--srt", default="",
                    help="Optional .srt in the package to burn in as captions")
    args = ap.parse_args()

    try:
        cfg, slug = load_channel_config(args.channel)
    except (FileNotFoundError, ValueError, ImportError) as exc:
        fail(str(exc))
    try:
        import yaml
    except ImportError:
        fail("PyYAML is required (python3 -m pip install pyyaml)")
    pkg = os.path.abspath(args.video)
    src = os.path.join(pkg, "video.mp4")
    if not os.path.isfile(src):
        fail("Source video not found: %s" % src)
    if not os.path.isfile(args.clips):
        fail("clips.yaml not found: %s" % args.clips)
    with open(args.clips, encoding="utf-8") as fh:
        clip_data = yaml.safe_load(fh) or {}
    clips = clip_data.get("clips") if isinstance(clip_data, dict) else clip_data
    if not isinstance(clips, list) or not clips:
        fail("clips.yaml must contain a non-empty list of clips "
             "({start, end, hook, title})")

    srt_path = ""
    if args.srt:
        srt_path = args.srt if os.path.isabs(args.srt) else os.path.join(pkg, args.srt)
        if not os.path.isfile(srt_path):
            fail("Captions file not found: %s" % srt_path)
    else:
        for cand in ("captions.srt", "clip-captions.srt"):
            if os.path.isfile(os.path.join(pkg, cand)):
                srt_path = os.path.join(pkg, cand)
                break

    src_dur, _ = _ffprobe_duration(src)
    print("Source: %s (duration %s s)"
          % (src, ("%.1f" % src_dur) if src_dur else "unknown"))
    print("Postiz status: UNTESTED/UNAVAILABLE — Postiz groupList and "
          "integrationList returned empty on 2026-11-27 (zero integrations); "
          "clips are produced locally with ffmpeg only.")

    channel_dir = os.path.abspath(args.channel if os.path.isdir(args.channel)
                                  else os.path.dirname(args.channel))
    videos_dir = os.path.join(channel_dir, "videos")
    os.makedirs(videos_dir, exist_ok=True)
    base = os.path.basename(pkg.rstrip("/"))
    template = os.path.join(os.path.dirname(channel_dir), "templates",
                            "clip-upload-sheet.md")
    if not os.path.isfile(template):
        template = os.path.join(channel_dir, "templates", "clip-upload-sheet.md")

    made = []
    for i, clip in enumerate(clips, 1):
        if not isinstance(clip, dict):
            fail("Clip %d in clips.yaml is not a mapping: %r" % (i, clip))
        try:
            start = _to_seconds(clip["start"])
            end = _to_seconds(clip["end"])
        except (KeyError, ValueError) as exc:
            fail("Clip %d has a bad/missing time: %s" % (i, exc))
        if end <= start:
            fail("Clip %d: end (%s) must be after start (%s)" % (i, end, start))
        title = str(clip.get("title") or "Clip %d" % i)
        hook = str(clip.get("hook") or "")
        clip_dir = os.path.join(videos_dir, "%s-clip%d" % (base, i))
        os.makedirs(clip_dir, exist_ok=True)
        out_mp4 = os.path.join(clip_dir, "clip.mp4")

        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
        if srt_path:
            escaped = srt_path.replace("'", "'\\''").replace(":", "\\:")
            vf += ",subtitles='%s'" % escaped
        cmd = ["ffmpeg", "-y", "-v", "error",
               "-ss", str(start), "-to", str(end), "-i", src,
               "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "20", "-c:a", "aac", "-b:a", "128k",
               "-movflags", "+faststart", out_mp4]
        _run(cmd, "ffmpeg clip %d" % i)
        dur, info = _ffprobe_duration(out_mp4)
        streams = info.get("streams", []) if info else []
        width = next((s.get("width") for s in streams if s.get("codec_type") == "video"), None)
        height = next((s.get("height") for s in streams if s.get("codec_type") == "video"), None)
        has_audio = any(s.get("codec_type") == "audio" for s in streams)
        print("Clip %d: %s (%.1fs, %sx%s, audio=%s) — %s"
              % (i, out_mp4, dur or -1, width, height, has_audio, title))
        if (width, height) != (1080, 1920):
            print("  WARNING: clip %d is %sx%s, not 1080x1920" % (i, width, height),
                  file=sys.stderr)

        if os.path.isfile(template):
            with open(template, encoding="utf-8") as fh:
                sheet = fh.read()
            for key, val in (("{{TITLE}}", title), ("{{title}}", title),
                             ("{{HOOK}}", hook), ("{{clip_hook}}", hook),
                             ("{{SOURCE}}", base), ("{{CLIP}}", "clip%d" % i),
                             ("{{clip_number}}", str(i))):
                sheet = sheet.replace(key, val)
        else:
            sheet = ("# Upload sheet — %s\n\n- Title: %s\n- Hook: %s\n"
                     "- Source long: %s (%ss–%ss)\n- Format: Short, 1080x1920\n"
                     "- File: clip.mp4\n- Status: unrendered? No — rendered, awaiting review/publish.\n"
                     % (os.path.basename(clip_dir), title, hook, base, start, end))
        with open(os.path.join(clip_dir, "upload-sheet.md"), "w", encoding="utf-8") as fh:
            fh.write(sheet)
        with open(os.path.join(clip_dir, "script.md"), "w", encoding="utf-8") as fh:
            fh.write("# %s\n\nHook: %s\n\nSource: %s, %ss–%ss.\n" % (title, hook, base, start, end))
        made.append((clip_dir, out_mp4, dur, width, height, has_audio, title))

    print("Made %d clip package(s):" % len(made))
    for clip_dir, out_mp4, dur, w, h, has_audio, title in made:
        print("  - %s | %.1fs | %sx%s | audio=%s | %s"
              % (out_mp4, dur or -1, w, h, has_audio, title))
    return 0


if __name__ == "__main__":
    sys.exit(main())
