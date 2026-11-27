#!/usr/bin/env python3
"""Long-to-Shorts repurposing adapter (openshorts engine + ffmpeg fallback).

Built around mutonby/openshorts (MIT) — the open-source OpusClip
alternative: Gemini moment detection over the transcript, face-tracked
9:16 reframing (MediaPipe + YOLOv8), faster-whisper captions, dubbing,
and an MCP/REST API. Self-hosted via Docker; needs a Gemini key (or a
local LLM via LLM_BASE_URL) for moment detection, plus ElevenLabs /
fal.ai keys only for dubbing and AI-actor features.

TWO PATHS — the adapter reports exactly which one ran:
  (a) openshorts engine, when it is actually available: a PATH-installed
      `openshorts` CLI (pip install openshorts) or a reachable
      OpenShorts API (OPENSHORTS_API_URL, e.g. a self-hosted instance
      or the hosted API with OPENSHORTS_API_KEY). The engine does moment
      detection, reframing and captioning itself.
  (b) ffmpeg fallback (the system's own clip path, same as
      scripts/repurpose.py): cut the given time ranges, crop/scale to
      1080x1920, optionally burn an .srt. Used whenever the engine is
      not installed — which is the state of this session (the engine was
      studied from a read-only clone; it was NOT installed or executed
      here, so no end-to-end engine run is claimed).

SAFETY: the adapter NEVER runs code from a study clone directory. Only
a PATH-installed `openshorts` CLI or a remote API endpoint is used. If
you only have a clone, set OPENSHORTS_DIR to it and the adapter will
print the exact Docker command to run instead of executing it.

Usage:
  python3 scripts/repurpose_openshorts.py --channel channels/<slug> \\
      --video long.mp4 --segments 12-48,90-130 [--srt captions.srt]
      [--out-dir clips/] [--engine auto|openshorts|ffmpeg]
  python3 scripts/repurpose_openshorts.py --channel channels/<slug> \\
      --video long.mp4 --count 3 [--engine openshorts]
      # --count splits the long evenly (no moment detection — the
      # ffmpeg fallback cannot rank moments; use the engine for that).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import fail, load_channel_config
except ImportError:
    import yaml as _y

    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))

    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr)
        sys.exit(c)


def parse_time(value):
    if isinstance(value, (int, float)):
        return float(value)
    parts = str(value).strip().split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        raise ValueError("Bad time %r (use seconds or HH:MM:SS)" % (value,))
    total = 0.0
    for n in nums:
        total = total * 60 + n
    return total


def parse_segments(spec):
    segs = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "-" not in chunk:
            fail("Segment %r must be START-END (seconds or HH:MM:SS)" % chunk)
        start, end = chunk.split("-", 1)
        s, e = parse_time(start), parse_time(end)
        if e <= s:
            fail("Segment %r: end must be after start" % chunk)
        segs.append((s, e))
    if not segs:
        fail("No segments given: use --segments START-END,... or --count N")
    return segs


def ffprobe_duration(path):
    proc = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", path], capture_output=True, text=True)
    try:
        return float(json.loads(proc.stdout or "{}")["format"]["duration"])
    except (ValueError, KeyError, TypeError):
        fail("ffprobe could not read %s" % path)


def detect_engine():
    """Return (engine, detail). Engine is 'openshorts' only when a real
    installed CLI or a remote API endpoint is present — never a clone."""
    cli = shutil.which("openshorts")
    if cli:
        return "openshorts", "CLI found on PATH: %s" % cli
    api_url = os.environ.get("OPENSHORTS_API_URL", "")
    if api_url:
        return "openshorts", "API endpoint set: %s" % api_url
    return "ffmpeg", "no openshorts CLI on PATH and no OPENSHORTS_API_URL set"


def run_openshorts(video, count, out_dir):
    """Hand the job to the installed openshorts engine. Returns manifest."""
    cli = shutil.which("openshorts")
    if cli:
        cmd = [cli, "process", os.path.abspath(video), "--wait"]
        print("Running openshorts engine: %s" % " ".join(cmd))
        print("NOTE: the engine does moment detection + reframing + "
              "captions itself; --count/--segments are advisory only.")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            fail("openshorts CLI failed: %s"
                 % (proc.stderr or proc.stdout or "").strip()[-500:])
        print(proc.stdout[-2000:])
        return {"engine": "openshorts", "mode": "cli",
                "command": " ".join(cmd)}
    api_url = os.environ.get("OPENSHORTS_API_URL", "").rstrip("/")
    import urllib.request
    key = os.environ.get("OPENSHORTS_API_KEY", "")
    payload = json.dumps({"url": os.path.abspath(video),
                          "acknowledged": True}).encode("utf-8")
    req = urllib.request.Request(
        api_url + "/api/process", data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer %s" % key} if key else
        {"Content-Type": "application/json"})
    print("Posting to openshorts API: %s/api/process" % api_url)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - report cleanly
        fail("openshorts API call failed: %s" % exc)
    return {"engine": "openshorts", "mode": "api", "job": data}


def run_ffmpeg_clip(video, start, end, out_path, srt=None):
    """Cut + reframe one clip to 1080x1920 with ffmpeg (system's own path)."""
    vf = ("crop=ih*9/16:ih,scale=1080:1920,"
          "setsar=1")
    if srt:
        cap = srt.replace("\\", "/").replace(":", "\\:")
        vf += ",subtitles='%s'" % cap
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-to", str(end),
           "-i", video, "-vf", vf, "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart", out_path]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        fail("ffmpeg clip %s-%s failed: %s"
             % (start, end, (proc.stderr or "").strip()[-500:]))
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--video", required=True, help="Long video file")
    ap.add_argument("--segments", default="",
                    help="Comma-separated START-END ranges, e.g. 12-48,90-130")
    ap.add_argument("--count", type=int, default=0,
                    help="Split the long into N even clips (ffmpeg fallback only)")
    ap.add_argument("--srt", default="",
                    help="Optional .srt to burn into ffmpeg-fallback clips")
    ap.add_argument("--out-dir", default="",
                    help="Output directory (default: <video dir>/clips)")
    ap.add_argument("--engine", default="auto",
                    choices=["auto", "openshorts", "ffmpeg"],
                    help="Engine to use (default: auto — openshorts if "
                         "installed, else ffmpeg fallback)")
    args = ap.parse_args()

    cfg, _slug = load_channel_config(args.channel)
    if not os.path.isfile(args.video):
        fail("Video file not found: %s" % args.video)
    out_dir = args.out_dir or os.path.join(
        os.path.dirname(os.path.abspath(args.video)), "clips")
    os.makedirs(out_dir, exist_ok=True)

    engine, detail = detect_engine()
    if args.engine == "openshorts" and engine != "openshorts":
        clone_dir = os.environ.get("OPENSHORTS_DIR", "")
        print("openshorts engine requested but not installed: %s" % detail)
        if clone_dir:
            print("A clone exists at %s — run it with Docker instead:"
                  % clone_dir)
            print("  cd %s && docker compose up --build" % clone_dir)
            print("  then set OPENSHORTS_API_URL=http://localhost:8000 "
                  "and re-run this adapter.")
        else:
            print("Install it (pip install openshorts, or self-host with "
                  "Docker from github.com/mutonby/openshorts), or drop "
                  "--engine openshorts to use the ffmpeg fallback.")
        print("Falling back to the ffmpeg clip path for this run.")
        engine = "ffmpeg"
    elif args.engine == "ffmpeg":
        engine = "ffmpeg"

    manifest = {"engine": engine, "engine_detail": detail,
                "video": os.path.abspath(args.video), "clips": []}

    if engine == "openshorts":
        result = run_openshorts(args.video, args.count, out_dir)
        manifest.update(result)
        manifest["note"] = ("Moment detection, reframing and captions were "
                            "done by the openshorts engine.")
    else:
        if args.segments:
            segments = parse_segments(args.segments)
        elif args.count and args.count > 0:
            total = ffprobe_duration(args.video)
            step = total / args.count
            segments = [(round(i * step, 2), round((i + 1) * step, 2))
                        for i in range(args.count)]
        else:
            fail("ffmpeg fallback needs --segments START-END,... or --count N")
        print("ENGINE USED: ffmpeg fallback (%s)" % detail)
        print("NOTE: even splits / given ranges only — the fallback cannot "
              "rank viral moments. Use --engine openshorts for that.")
        for i, (start, end) in enumerate(segments, 1):
            out_path = os.path.join(out_dir, "clip%02d.mp4" % i)
            run_ffmpeg_clip(args.video, start, end, out_path,
                            srt=args.srt or None)
            manifest["clips"].append(
                {"index": i, "start": start, "end": end, "file": out_path})
            print("Wrote clip %d: %s (%.1fs-%.1fs)"
                  % (i, out_path, start, end))

    manifest_path = os.path.join(out_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    print("Engine used: %s" % engine)
    print("Wrote: %s" % manifest_path)


if __name__ == "__main__":
    main()
