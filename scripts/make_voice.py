#!/usr/bin/env python3
"""Generate one TTS voice clip per scene from scenes.yaml.

Usage:
    python3 scripts/make_voice.py --channel <channel-dir> --video <package-dir>
        [--voice ID] [--speed N] [--language LANG] [--force]
        [--max-retries N]

Reads the narration of every scene in <package-dir>/scenes.yaml and calls
the TTS CLI once per scene, writing voice/c<N>.mp3 into the package dir.
Batch behaviour for long-form (30-60 min = dozens of clips):
  - Resume: an existing clip that is non-empty with a readable ffprobe
    duration is SKIPPED (not re-recorded), unless --force is given.
  - Retry: a failed clip is retried up to --max-retries times (default 2,
    i.e. up to 3 attempts). One failed clip never kills the run: failures
    are recorded in voice/voice-manifest.json and the script exits
    non-zero listing exactly which clips failed, so the run can be
    resumed with the same command.
Voice/speed/language default to the channel config (voice.id /
voice.speed / voice.language); explicit flags override the config for
this run only.
"""

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import (clip_is_valid, die, edge_voice_for, ensure_dir,
                    load_channel_config, load_scenes, media_duration,
                    resolve_tts_engine, synthesize_speech,
                    tts_engine_available)

DEFAULT_MAX_RETRIES = 2


def main():
    parser = argparse.ArgumentParser(
        description="Generate one TTS voice clip per scene into voice/c<N>.mp3."
    )
    parser.add_argument("--channel", required=True,
                        help="Channel dir containing channel.yaml (or the yaml path).")
    parser.add_argument("--video", required=True,
                        help="Video package dir containing scenes.yaml.")
    parser.add_argument("--voice", default=None,
                        help="TTS voice id (default: voice.id from channel config).")
    parser.add_argument("--speed", type=int, default=None,
                        help="TTS speed (default: voice.speed from channel config).")
    parser.add_argument("--language", default=None,
                        help="TTS language (default: voice.language from channel config).")
    parser.add_argument("--engine", default=None,
                        help="TTS engine: muse | edge-tts | kokoro | piper. "
                             "Default: voice.engine from channel.yaml, "
                             "YFA_TTS_ENGINE, else auto-detect (Muse CLI "
                             "if present, otherwise edge-tts).")
    parser.add_argument("--force", action="store_true",
                        help="Regenerate clips even if they already exist.")
    parser.add_argument("--max-retries", type=int, default=DEFAULT_MAX_RETRIES,
                        help="Retries per failed clip (default: %d, i.e. up to "
                             "%d attempts). A clip that still fails is "
                             "recorded in voice-manifest.json and the run "
                             "exits non-zero; re-run the same command to "
                             "resume the failed clips only."
                        % (DEFAULT_MAX_RETRIES, DEFAULT_MAX_RETRIES + 1))
    args = parser.parse_args()

    try:
        config, _slug = load_channel_config(args.channel)
    except (ValueError, FileNotFoundError) as exc:
        die(str(exc))

    if not os.path.isdir(args.video):
        die("Video package dir not found: %s" % args.video)

    voice_cfg = config.get("voice") or {}
    speed = args.speed if args.speed is not None else config["voice"]["speed"]
    language = args.language or config["voice"]["language"]

    try:
        engine = resolve_tts_engine(config, args.engine)
    except ValueError as exc:
        die(str(exc))
    available, reason = tts_engine_available(engine)
    if not available:
        die("TTS engine %r is not available: %s" % (engine, reason))
    # Voice ids are engine-specific: muse takes the Muse voice id,
    # edge-tts an Edge voice name, kokoro a Kokoro voice id, piper a
    # .onnx model file path.
    if engine == "muse":
        voice = args.voice or config["voice"]["id"]
    elif engine == "edge-tts":
        voice = args.voice or edge_voice_for(config, language)
    elif engine == "kokoro":
        voice = args.voice or voice_cfg.get("kokoro_voice") or "af_heart"
    else:  # piper
        voice = args.voice or voice_cfg.get("piper_model") or ""
        if not voice:
            die("piper needs a voice model file: pass --voice <model.onnx> "
                "or set voice.piper_model in channel.yaml.")
    print("TTS engine: %s (voice=%s speed=%s lang=%s) — %s"
          % (engine, voice, speed, language, reason))

    try:
        scenes, _meta = load_scenes(args.video)
    except ValueError as exc:
        die(str(exc))

    voice_dir = ensure_dir(os.path.join(args.video, "voice"))
    manifest_path = os.path.join(voice_dir, "voice-manifest.json")
    generated, skipped, warnings, failed = [], [], [], []
    manifest = {"engine": engine, "voice": voice, "speed": speed,
                "language": language, "max_retries": args.max_retries,
                "clips": [], "failed": []}
    run_started = time.time()

    for i, scene in enumerate(scenes):
        narration = (scene.get("narration") or "").strip()
        if not narration:
            die("Scene %d has empty narration; cannot generate voice clip." % i)
        out_path = os.path.join(voice_dir, "c%d.mp3" % i)
        entry = {"scene": i, "file": "voice/c%d.mp3" % i,
                 "words": len(narration.split())}
        if os.path.isfile(out_path) and not args.force:
            if clip_is_valid(out_path):
                print("SKIP scene %d: already exists and is valid: %s"
                      % (i, out_path))
                skipped.append(out_path)
                entry["status"] = "skipped-valid"
                manifest["clips"].append(entry)
                continue
            print("RETRY scene %d: existing clip is invalid "
                  "(empty/unreadable), regenerating: %s" % (i, out_path))
        # Batch TTS with per-clip retry: one failure must not kill a
        # 30-60 min render. Failed clips are collected, not fatal here.
        last_error = None
        for attempt in range(args.max_retries + 1):
            print("Scene %d: generating %s (engine=%s voice=%s speed=%s "
                  "lang=%s, attempt %d/%d)"
                  % (i, out_path, engine, voice, speed, language,
                     attempt + 1, args.max_retries + 1))
            try:
                synthesize_speech(engine, voice, language, speed,
                                  narration, out_path)
            except RuntimeError as exc:
                last_error = str(exc)
                print("  attempt %d failed for scene %d: %s"
                      % (attempt + 1, i, last_error))
                if attempt < args.max_retries:
                    time.sleep(2)
                continue
            if not clip_is_valid(out_path):
                last_error = "TTS produced no usable output"
                print("  attempt %d produced no usable output for scene %d"
                      % (attempt + 1, i))
                if attempt < args.max_retries:
                    time.sleep(2)
                continue
            last_error = None
            break
        if last_error is not None:
            entry["status"] = "failed"
            entry["error"] = last_error
            entry["attempts"] = args.max_retries + 1
            manifest["clips"].append(entry)
            failed.append((i, out_path, last_error))
            print("FAILED scene %d after %d attempt(s): %s — continuing "
                  "with the remaining scenes; see voice-manifest.json"
                  % (i, args.max_retries + 1, last_error))
            continue
        entry["status"] = "generated"
        entry["attempts"] = 1
        manifest["clips"].append(entry)
        generated.append(out_path)

    manifest["failed"] = [{"scene": i, "file": p, "error": e}
                          for i, p, e in failed]
    manifest["generated"] = len(generated)
    manifest["skipped"] = len(skipped)
    manifest["failed_count"] = len(failed)
    manifest["elapsed_seconds"] = round(time.time() - run_started, 1)
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("Voice manifest: %s" % manifest_path)

    print("\nVoice clips in %s:" % voice_dir)
    for i, scene in enumerate(scenes):
        clip = os.path.join(voice_dir, "c%d.mp3" % i)
        if not os.path.isfile(clip):
            print("  c%d.mp3: MISSING" % i)
            continue
        try:
            dur = media_duration(clip)
        except Exception as exc:  # noqa: BLE001 - report and continue
            print("  c%d.mp3: %d bytes (duration unreadable: %s)"
                  % (i, os.path.getsize(clip), exc))
            continue
        scene_dur = float(scene.get("duration") or 0)
        status = ""
        if scene_dur and dur is not None and dur > scene_dur:
            status = "  WARNING: clip %.1fs is longer than scene duration %.1fs" % (dur, scene_dur)
            warnings.append((i, dur, scene_dur))
        print("  c%d.mp3: %d bytes, %.2fs%s"
              % (i, os.path.getsize(clip), dur if dur is not None else -1, status))

    print("\nDone: %d generated, %d skipped, %d warning(s), %d failed, "
          "in %.1fs."
          % (len(generated), len(skipped), len(warnings), len(failed),
             time.time() - run_started))
    if warnings:
        print("WARNING: %d clip(s) longer than their scene duration — "
              "lengthen the scene, shorten the narration, or raise TTS speed."
              % len(warnings))
    if failed:
        print("ERROR: %d clip(s) failed after %d attempt(s) each:"
              % (len(failed), args.max_retries + 1))
        for i, path, err in failed:
            print("  - scene %d: %s (%s)" % (i, path, err))
        print("Resume with the same command: valid clips are skipped and "
              "only the failed clips are retried. Manifest: %s"
              % manifest_path)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
