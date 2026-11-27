#!/usr/bin/env python3
"""Dub a video package into the channel's second language.

Translations must be NATIVE PHRASING in the second language, never a
word-for-word machine translation: this script does NOT machine-translate.
It requires a translations.yaml file (per-scene narration in the second
language) and errors clearly if it is missing or malformed.

TTS uses the channel's TTS engine (see common.synthesize_speech) with
second_language.language + the engine-specific voice from channel.yaml
(Muse voice_id, edge-tts edge_voice, kokoro kokoro_voice, or piper
piper_model). Engine: --engine flag, YFA_TTS_ENGINE, second_language.engine,
voice.engine, else auto-detect (Muse CLI if present, otherwise edge-tts).
If no TTS engine is available, the script validates the translations,
writes the dub manifest, and exits non-zero WITHOUT fabricating audio.

Output: <package>/dub-<lang>/video.mp4 + voice/cN.mp3 per scene, built
from the same images at the same resolution as the original build.

Usage:
  python3 scripts/dub.py --channel channels/<slug> --video channels/<slug>/videos/NNN-slug \
      --translations translations.yaml [--engine edge-tts]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import (DEFAULT_EDGE_VOICES, fail, load_channel_config,
                        resolve_tts_engine, slugify, synthesize_speech,
                        tts_engine_available)
except ImportError:
    # Minimal fallback (common.py sits next to this file, so this runs
    # only if the tree is broken): muse + edge-tts only.
    import yaml as _y
    DEFAULT_EDGE_VOICES = {"en": "en-US-GuyNeural", "es": "es-ES-AlvaroNeural",
                           "de": "de-DE-ConradNeural", "fr": "fr-FR-HenriNeural"}
    TTS_BIN = "/opt/hatch/bin/tts"
    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))
    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr); sys.exit(c)
    def slugify(t):
        import re as _r
        return _r.sub(r"[^a-z0-9]+", "-", (t or "").lower()).strip("-") or "clip"
    def resolve_tts_engine(config=None, explicit=None):
        if explicit:
            return str(explicit).lower()
        if os.path.isfile(TTS_BIN) or shutil.which("tts"):
            return "muse"
        return "edge-tts"
    def tts_engine_available(engine):
        if engine == "muse":
            return (os.path.isfile(TTS_BIN) or shutil.which("tts") is not None,
                    "Muse TTS CLI" if (os.path.isfile(TTS_BIN) or shutil.which("tts")) else "Muse TTS CLI not found")
        if engine == "edge-tts":
            return (shutil.which("edge-tts") is not None,
                    "edge-tts found" if shutil.which("edge-tts") else "edge-tts not installed (pip install edge-tts)")
        return False, "engine %r not supported by this fallback" % engine
    def synthesize_speech(engine, voice, language, speed, text, out_path):
        if engine == "muse":
            cmd = [TTS_BIN, "speak", "--voice", voice, "--language", language,
                   "--speed", str(speed), "--output", out_path, "--text", text]
        elif engine == "edge-tts":
            rate = "%+d%%" % (int(speed) - 100)
            cmd = [shutil.which("edge-tts") or "edge-tts", "--voice", voice,
                   "--text", text, "--write-media", out_path, "--rate", rate]
        else:
            raise RuntimeError("engine %r needs common.py" % engine)
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError("TTS failed: %s" % (proc.stderr or proc.stdout or "").strip())
        if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
            raise RuntimeError("TTS produced no audio: %s" % out_path)


def _run(cmd, label):
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        fail("%s failed: %s" % (label, (proc.stderr or proc.stdout or "").strip()[-500:]))
    return proc


def _ffprobe(path):
    proc = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json",
                           "-show_streams", path], capture_output=True, text=True)
    try:
        return json.loads(proc.stdout or "{}")
    except ValueError:
        return {}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--video", required=True,
                    help="Video package directory containing scenes.yaml + images/")
    ap.add_argument("--translations", required=True,
                    help="translations.yaml: per-scene native-phrasing narration in the second language")
    ap.add_argument("--engine", default=None,
                    help="TTS engine: muse | edge-tts | kokoro | piper. "
                         "Default: second_language.engine, voice.engine, "
                         "YFA_TTS_ENGINE, else auto-detect (Muse CLI if "
                         "present, otherwise edge-tts).")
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
    if not os.path.isdir(pkg):
        fail("Video package directory not found: %s" % pkg)
    if not os.path.isfile(args.translations):
        fail("translations.yaml not found: %s — dubbing requires a human-"
             "written translations file (per-scene native phrasing in the "
             "second language). This script never machine-translates." % args.translations)
    with open(args.translations, encoding="utf-8") as fh:
        tdata = yaml.safe_load(fh) or {}
    scenes_t = tdata.get("scenes") if isinstance(tdata, dict) else tdata
    if not isinstance(scenes_t, list) or not scenes_t:
        fail("translations.yaml must contain a non-empty list of scenes "
             "({scene, text} or {id, narration}); got: %r" % (tdata,))
    texts = []
    for i, item in enumerate(scenes_t, 1):
        if isinstance(item, str):
            texts.append((i, item))
        elif isinstance(item, dict):
            text = item.get("text") or item.get("narration") or item.get("line")
            if not text:
                fail("translations.yaml scene %d has no text/narration/line" % i)
            texts.append((item.get("scene", i), str(text)))
        else:
            fail("translations.yaml scene %d is not a string or mapping" % i)

    second = cfg.get("second_language") or {}
    if not second.get("enabled"):
        fail("second_language.enabled is not true in channel.yaml — enable it "
             "and set language + a voice before dubbing.")
    lang = str(second.get("language") or "")
    if not lang:
        fail("second_language.language is required in channel.yaml.")
    try:
        engine = resolve_tts_engine(
            cfg, args.engine or second.get("engine") or None)
    except ValueError as exc:
        fail(str(exc))
    available, reason = tts_engine_available(engine)
    if not available:
        fail("TTS engine %r is not available: %s — cannot synthesise the "
             "dub. Translations validated (%d scenes); no audio was "
             "fabricated." % (engine, reason, len(texts)))
    # Voice ids are engine-specific.
    if engine == "muse":
        voice = str(second.get("voice_id") or "")
        if not voice:
            fail("second_language.voice_id is required when the TTS engine "
                 "is 'muse'.")
    elif engine == "edge-tts":
        voice = str(second.get("edge_voice") or "") or \
            DEFAULT_EDGE_VOICES.get(lang[:2].lower(), "en-US-GuyNeural")
    elif engine == "kokoro":
        voice = str(second.get("kokoro_voice") or "")
        if not voice:
            fail("second_language.kokoro_voice is required when the TTS "
                 "engine is 'kokoro' (e.g. a Spanish Kokoro voice id).")
    else:  # piper
        voice = str(second.get("piper_model") or "")
        if not voice:
            fail("second_language.piper_model is required when the TTS "
                 "engine is 'piper' (path to a .onnx voice model file).")

    scenes_path = os.path.join(pkg, "scenes.yaml")
    if not os.path.isfile(scenes_path):
        fail("scenes.yaml not found in package: %s" % scenes_path)
    with open(scenes_path, encoding="utf-8") as fh:
        scenes = yaml.safe_load(fh) or {}
    scene_list = scenes.get("scenes") if isinstance(scenes, dict) else scenes
    if not isinstance(scene_list, list):
        scene_list = []
    if scene_list and len(texts) != len(scene_list):
        print("WARNING: translations have %d scenes but scenes.yaml has %d — "
              "using the translations as the scene list." % (len(texts), len(scene_list)),
              file=sys.stderr)

    out_dir = os.path.join(pkg, "dub-%s" % slugify(lang))
    voice_dir = os.path.join(out_dir, "voice")
    os.makedirs(voice_dir, exist_ok=True)
    print("Dubbing %d scene(s) into '%s' with engine '%s' voice '%s'"
          % (len(texts), lang, engine, voice))

    voice_files = []
    for scene_no, text in texts:
        out_mp3 = os.path.join(voice_dir, "c%d.mp3" % scene_no)
        try:
            synthesize_speech(engine, voice, lang,
                              int((cfg.get("voice") or {}).get("speed") or 100),
                              text, out_mp3)
        except RuntimeError as exc:
            fail("TTS failed for scene %s: %s" % (scene_no, exc))
        if not os.path.isfile(out_mp3) or os.path.getsize(out_mp3) == 0:
            fail("TTS produced no audio for scene %s" % scene_no)
        voice_files.append(out_mp3)
        print("  scene %s: %s (%d bytes)" % (scene_no, out_mp3, os.path.getsize(out_mp3)))

    # Re-assemble: same images as the original build, same resolution.
    images_dir = os.path.join(pkg, "images")
    orig = os.path.join(pkg, "video.mp4")
    orig_info = _ffprobe(orig) if os.path.isfile(orig) else {}
    vstream = next((s for s in orig_info.get("streams", [])
                    if s.get("codec_type") == "video"), {})
    width, height = vstream.get("width"), vstream.get("height")
    if not (width and height):
        # No original video to take the resolution from: infer it from
        # the first scene image, falling back to the package type
        # (short 1080x1920, long 1920x1080) — never invent another size.
        _img_dir = os.path.join(pkg, "images")
        _first = None
        if os.path.isdir(_img_dir):
            _cands = sorted(f for f in os.listdir(_img_dir)
                            if f.lower().endswith((".webp", ".jpg", ".jpeg", ".png")))
            _first = os.path.join(_img_dir, _cands[0]) if _cands else None
        if _first:
            try:
                from PIL import Image as _Image
                with _Image.open(_first) as _im:
                    width, height = _im.size
            except Exception:
                width, height = None, None
        if not (width and height):
            _ptype = (scenes.get("type") if isinstance(scenes, dict) else None) or "short"
            width, height = (1080, 1920) if str(_ptype).lower() == "short" else (1920, 1080)
        print("Target resolution (from first scene image): %dx%d" % (width, height))
    out_video = os.path.join(out_dir, "video.mp4")
    concat_list = os.path.join(out_dir, "voice-concat.txt")
    with open(concat_list, "w", encoding="utf-8") as fh:
        for vf in voice_files:
            fh.write("file '%s'\n" % vf)
    concat_audio = os.path.join(out_dir, "voice-full.mp3")
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
          "-i", concat_list, "-c", "copy", concat_audio], "ffmpeg concat dub audio")

    image_files = sorted(f for f in os.listdir(images_dir)
                         if f.lower().endswith((".webp", ".jpg", ".jpeg", ".png"))) \
        if os.path.isdir(images_dir) else []
    if image_files and width and height:
        # One image per scene, each shown for its voice clip's duration:
        # build with the same method as the short/long builders — a
        # concat of stills, then mux the dubbed audio over it.
        stills = os.path.join(out_dir, "stills.txt")
        durations = []
        for vf in voice_files:
            p = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries",
                                "format=duration", "-of", "csv=p=0", vf],
                               capture_output=True, text=True)
            try:
                durations.append(float(p.stdout.strip()))
            except ValueError:
                durations.append(3.0)
        with open(stills, "w", encoding="utf-8") as fh:
            for j, img in enumerate(image_files[:len(durations)]):
                fh.write("file '%s'\n" % os.path.join(images_dir, img))
                fh.write("duration %.3f\n" % durations[j])
            fh.write("file '%s'\n" % os.path.join(images_dir, image_files[min(len(durations) - 1, len(image_files) - 1)]))
        silent = os.path.join(out_dir, "video-silent.mp4")
        _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
              "-i", stills, "-vf",
              "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,format=yuv420p"
              % (width, height, width, height),
              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
              silent], "ffmpeg dub stills video")
        _run(["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", concat_audio,
              "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
              "-movflags", "+faststart", out_video], "ffmpeg mux dub audio")
    elif os.path.isfile(orig):
        # No images to rebuild from: keep the original pictures, swap audio.
        _run(["ffmpeg", "-y", "-v", "error", "-i", orig, "-i", concat_audio,
              "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
              "-b:a", "128k", "-shortest", "-movflags", "+faststart", out_video],
             "ffmpeg mux dub audio over original video")
    else:
        fail("Cannot assemble dub video: no images/ and no video.mp4 in package.")

    manifest = os.path.join(out_dir, "dub-manifest.md")
    with open(manifest, "w", encoding="utf-8") as fh:
        fh.write("# Dub — %s\n\n- Language: %s\n- TTS engine: %s\n- Voice: %s\n- Scenes: %d\n"
                 "- Source package: %s\n- Video: video.mp4\n- Voice clips: %s\n\n"
                 "Translations were supplied as native phrasing in translations.yaml; "
                 "this script never machine-translates.\n"
                 % (os.path.basename(pkg), lang, engine, voice, len(texts), pkg,
                    ", ".join("voice/c%d.mp3" % n for n, _ in texts)))
    print("Wrote %s" % out_video)
    print("Wrote %s" % manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
