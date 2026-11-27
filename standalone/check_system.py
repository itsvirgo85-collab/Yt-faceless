#!/usr/bin/env python3
"""Standalone health check for the YouTube faceless channel automation system.

Cross-platform (Windows-first). Stdlib only — no third-party imports — so
it runs BEFORE any dependencies are installed.

Usage (from the repo root):
    python standalone/check_system.py [--channel <channel-dir>] [--json]

    --channel   Channel directory to check (default: channels/demo-cooking
                if it exists, else channels/_template). Accepts an absolute
                path or a path relative to the repo root.
    --json      Print a JSON object instead of human-readable lines:
                {"overall": "PASS"|"FAIL",
                 "checks": [{"name": ..., "status": "PASS"|"FAIL"|"SKIP",
                             "detail": ..., "fix": ...}, ...]}

Exit code: 0 when every required check passes, non-zero otherwise.
SKIP checks (optional items) never fail the run.

Checks:
  a. Python >= 3.11
  b. ffmpeg on PATH (+ version)
  c. Required pip packages importable (yaml, PIL, googleapiclient,
     edge_tts, youtube_transcript_api, trendspyg); faster-whisper is
     OPTIONAL — missing is SKIP, not FAIL (it enables captions).
  d. TTS engines: Muse CLI (/opt/hatch/bin/tts) if present; edge-tts CLI
     importable/runnable; kokoro/piper only if installed (info, never FAIL).
  e. Live edge-tts synthesis test (~5 s of speech -> temp mp3, verified
     with ffprobe). FAILs honestly where the network/proxy blocks
     speech.platform.bing.com — that is an environment limitation,
     not an edge-tts defect.
  f. YouTube API credentials per channel: client_secret.json and
     token.json reported separately. Missing token is FAIL with the fix
     "run the one-time API setup in docs/publish-runbook.md".
  g. PEXELS_API_KEY env var — OPTIONAL, SKIP (not FAIL) if missing.
  h. Channel config valid (scripts/common.py load_channel_config when
     importable, else a minimal required-sections check).
  i. Render smoke test: ffmpeg builds a 2 s 1080x1920 test video in a
     temp dir, verified with ffprobe (1080x1920, ~2 s, video+audio).

All subprocess calls use argument lists (no shell) so this works on Windows.
"""

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

MIN_PYTHON = (3, 11)

# Required sections of channels/<slug>/channel.yaml (mirrors
# scripts/common.py REQUIRED_SECTIONS).
REQUIRED_SECTIONS = [
    "channel",
    "voice",
    "brand",
    "cadence",
    "playlists",
    "upload_defaults",
    "publishing",
    "seo",
]

# (module name, pip package, what it is used for)
REQUIRED_PACKAGES = [
    ("yaml", "PyYAML", "channel.yaml / scenes.yaml loading"),
    ("PIL", "Pillow", "thumbnails (1280x720) and image checks"),
    ("googleapiclient", "google-api-python-client", "YouTube Data API publish"),
    ("edge_tts", "edge-tts", "backup voice engine (outside Muse)"),
    ("youtube_transcript_api", "youtube-transcript-api", "transcript analysis"),
    ("trendspyg", "trendspyg", "Google Trends radar"),
]

FIX_INSTALL = "pip install -r standalone/requirements-standalone.txt"


def repo_root():
    """Repo root = parent of the standalone/ dir this script lives in."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd, timeout=60):
    """Run a command (list, no shell). Returns (returncode, stdout, stderr)."""
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout or "", proc.stderr or ""
    except FileNotFoundError as exc:
        return 127, "", str(exc)
    except subprocess.TimeoutExpired:
        return 124, "", "timed out after %ss" % timeout


def last_line(text):
    """Last non-empty line of an error blob, for a one-line reason."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return lines[-1] if lines else "(no error output)"


def ffprobe_ok(path):
    """Verify a media file with ffprobe. Returns (ok, detail)."""
    rc, out, err = run([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height", "-show_entries",
        "format=duration", "-of", "json", path,
    ], timeout=30)
    if rc != 0:
        return False, "ffprobe failed: %s" % last_line(err or out)
    try:
        info = json.loads(out)
    except ValueError:
        return False, "ffprobe output was not JSON"
    streams = info.get("streams", [])
    kinds = {s.get("codec_type") for s in streams}
    duration = None
    try:
        duration = float(info.get("format", {}).get("duration") or 0)
    except (TypeError, ValueError):
        duration = 0
    if duration <= 0:
        return False, "ffprobe: duration is 0 (empty file?)"
    return True, "duration %.1fs, streams: %s" % (
        duration, ", ".join(sorted(k for k in kinds if k)))


class Checker:
    def __init__(self):
        self.checks = []

    def add(self, name, status, detail="", fix=""):
        self.checks.append({
            "name": name,
            "status": status,
            "detail": detail or "",
            "fix": fix or "",
        })

    def failed_count(self):
        return sum(1 for c in self.checks if c["status"] == "FAIL")

    # -- a. Python version ------------------------------------------------
    def check_python(self):
        ver = sys.version_info
        if ver >= MIN_PYTHON:
            self.add("python-version", "PASS",
                     "Python %d.%d.%d" % (ver.major, ver.minor, ver.micro))
        else:
            self.add("python-version", "FAIL",
                     "Python %d.%d.%d (need >= %d.%d)"
                     % (ver.major, ver.minor, ver.micro,
                        MIN_PYTHON[0], MIN_PYTHON[1]),
                     "Install Python %d.%d or newer from python.org"
                     % MIN_PYTHON)

    # -- b. ffmpeg ---------------------------------------------------------
    def check_ffmpeg(self):
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            self.add("ffmpeg", "FAIL", "ffmpeg not found on PATH",
                     "Install ffmpeg and add it to PATH "
                     "(Windows: winget install Gyan.FFmpeg)")
            return
        rc, out, _err = run(["ffmpeg", "-version"], timeout=15)
        first = (out.splitlines() or [""])[0].strip()
        if rc == 0 and first:
            self.add("ffmpeg", "PASS", first)
        else:
            self.add("ffmpeg", "FAIL", "ffmpeg found but -version failed",
                     "Reinstall ffmpeg and make sure it runs from a terminal")

    # -- c. Required pip packages ------------------------------------------
    def check_packages(self):
        for module, package, use in REQUIRED_PACKAGES:
            spec = importlib.util.find_spec(module)
            if spec is not None:
                version = ""
                try:
                    from importlib.metadata import version as pkg_version
                    version = pkg_version(package)
                except Exception:
                    version = ""
                detail = "%s importable%s (%s)" % (
                    module, (" " + version) if version else "", use)
                self.add("package:%s" % module, "PASS", detail)
            else:
                self.add("package:%s" % module, "FAIL",
                         "%s NOT importable (%s)" % (module, use),
                         FIX_INSTALL)
        # faster-whisper is OPTIONAL: enables captions, never a FAIL.
        if importlib.util.find_spec("faster_whisper") is not None:
            self.add("package:faster-whisper", "PASS",
                     "faster_whisper importable (captions enabled)")
        else:
            self.add("package:faster-whisper", "SKIP",
                     "faster-whisper not installed (optional: enables "
                     "captions via scripts/captions.py)",
                     "Optional: uncomment the faster-whisper section in "
                     "standalone/requirements-standalone.txt and install "
                     "(heavy: ctranslate2 + av + numpy)")

    # -- d. TTS engines ------------------------------------------------------
    def check_tts(self):
        # Muse CLI — Muse-only, so absence is SKIP, never FAIL.
        muse_tts = "/opt/hatch/bin/tts"
        if os.path.isfile(muse_tts) and os.access(muse_tts, os.X_OK):
            self.add("tts:muse-cli", "PASS",
                     "Muse TTS CLI present at %s" % muse_tts)
        elif shutil.which("tts"):
            self.add("tts:muse-cli", "PASS",
                     "tts found on PATH: %s" % shutil.which("tts"))
        else:
            self.add("tts:muse-cli", "SKIP",
                     "Muse TTS CLI not present (Muse-only; "
                     "use edge-tts outside Muse)")
        # edge-tts — the outside-Muse engine, so absence is FAIL.
        edge_cli = shutil.which("edge-tts")
        if importlib.util.find_spec("edge_tts") is not None:
            detail = "edge_tts importable"
            if edge_cli:
                detail += " (CLI at %s)" % edge_cli
            self.add("tts:edge-tts", "PASS", detail)
        elif edge_cli:
            self.add("tts:edge-tts", "PASS",
                     "edge-tts CLI on PATH: %s" % edge_cli)
        else:
            self.add("tts:edge-tts", "FAIL",
                     "edge-tts not installed (no import, no CLI)",
                     FIX_INSTALL)
        # kokoro / piper — optional, info only, never FAIL.
        for module, label, hint in [
            ("kokoro", "kokoro", "pip install kokoro (needs torch)"),
            ("piper", "piper-tts", "pip install piper-tts"),
        ]:
            if (importlib.util.find_spec(module) is not None
                    or shutil.which(label) is not None
                    or shutil.which("piper") is not None):
                self.add("tts:%s" % label, "PASS",
                         "%s installed (optional backup voice)" % label)
            else:
                self.add("tts:%s" % label, "SKIP",
                         "%s not installed (optional backup voice; "
                         "not required)" % label)

    # -- e. Live edge-tts synthesis test -------------------------------------
    def check_edge_tts_live(self):
        if importlib.util.find_spec("edge_tts") is None \
                and shutil.which("edge-tts") is None:
            self.add("edge-tts:live-synthesis", "FAIL",
                     "edge-tts not installed, cannot run live test",
                     FIX_INSTALL)
            return
        text = ("Health check. This is a short test of the edge text to "
                "speech voice engine.")
        with tempfile.TemporaryDirectory(prefix="edge-tts-check-") as tmp:
            out_path = os.path.join(tmp, "test.mp3")
            cmd = [sys.executable, "-m", "edge_tts",
                   "--voice", "en-US-GuyNeural",
                   "--text", text,
                   "--write-media", out_path,
                   "--rate", "+0%"]
            rc, _out, err = run(cmd, timeout=90)
            if rc != 0:
                self.add("edge-tts:live-synthesis", "FAIL",
                         "edge-tts synthesis failed: %s" % last_line(err),
                         "Check network access to speech.platform.bing.com; "
                         "on a sandboxed VM the egress proxy can block it "
                         "(TLS/self-signed-cert error) — that is an "
                         "environment limitation, not an edge-tts defect. "
                         "Re-run on a normal machine.")
                return
            if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
                self.add("edge-tts:live-synthesis", "FAIL",
                         "edge-tts exited 0 but wrote no audio file",
                         "Re-run the check; if it persists, reinstall "
                         "edge-tts: pip install -U edge-tts==7.3.1")
                return
            ok, detail = ffprobe_ok(out_path)
            if ok:
                self.add("edge-tts:live-synthesis", "PASS",
                         "synthesized test speech, mp3 verified (%s)" % detail)
            else:
                self.add("edge-tts:live-synthesis", "FAIL",
                         "synthesized mp3 failed verification: %s" % detail,
                         "Check ffmpeg/ffprobe install; re-run the check")

    # -- f. YouTube API credentials ------------------------------------------
    def check_youtube_creds(self, channel_dir):
        names = {
            "client_secret.json": "OAuth client secrets (Desktop app)",
            "token.json": "OAuth token (created by one-time browser consent)",
        }
        for fname, label in names.items():
            path = os.path.join(channel_dir, fname)
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                self.add("youtube-api:%s" % fname, "PASS",
                         "%s present (%s)" % (fname, label))
            elif os.path.isfile(path):
                self.add("youtube-api:%s" % fname, "FAIL",
                         "%s exists but is empty" % fname,
                         "Delete it and run the one-time API setup in "
                         "docs/publish-runbook.md")
            else:
                self.add("youtube-api:%s" % fname, "FAIL",
                         "%s missing in %s (%s)" % (fname, channel_dir, label),
                         "Run the one-time API setup in "
                         "docs/publish-runbook.md")

    # -- g. Pexels key (optional) ---------------------------------------------
    def check_pexels(self):
        if os.environ.get("PEXELS_API_KEY"):
            self.add("pexels-api-key", "PASS",
                     "PEXELS_API_KEY is set (B-roll downloads enabled)")
        else:
            self.add("pexels-api-key", "SKIP",
                     "PEXELS_API_KEY not set (optional: only needed for "
                     "scripts/broll_pexels.py B-roll downloads)")

    # -- h. Channel config ------------------------------------------------------
    def check_channel_config(self, channel_dir):
        cfg_path = os.path.join(channel_dir, "channel.yaml")
        if not os.path.isfile(cfg_path):
            self.add("channel-config", "FAIL",
                     "channel.yaml not found at %s" % cfg_path,
                     "Copy channels/_template/channel.yaml to "
                     "channels/<slug>/channel.yaml and fill it in")
            return
        slug = os.path.basename(os.path.normpath(channel_dir))
        # Preferred path: the system's own loader (validates sections +
        # required fields). It needs PyYAML; if the import fails, fall back
        # to a minimal required-sections check.
        scripts_dir = os.path.join(repo_root(), "scripts")
        cfg = None
        loader_error = None
        if os.path.isdir(scripts_dir) and scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        try:
            from common import load_channel_config
            cfg, _slug = load_channel_config(channel_dir)
        except ImportError as exc:
            loader_error = "common.py not importable: %s" % exc
        except Exception as exc:  # FileNotFoundError / ValueError from loader
            self.add("channel-config", "FAIL",
                     "channel.yaml invalid: %s" % exc,
                     "Fix channel.yaml (required sections: %s)"
                     % ", ".join(REQUIRED_SECTIONS))
            return
        if cfg is not None:
            channel = cfg.get("channel") or {}
            name = channel.get("name") or "(unnamed)"
            self.add("channel-config", "PASS",
                     "channel '%s' (slug '%s') valid via "
                     "scripts/common.py" % (name, channel.get("slug") or slug))
            return
        # Fallback: minimal check that the required sections exist.
        if importlib.util.find_spec("yaml") is not None:
            import yaml
            try:
                with open(cfg_path, encoding="utf-8") as fh:
                    data = yaml.safe_load(fh) or {}
            except Exception as exc:
                self.add("channel-config", "FAIL",
                         "channel.yaml is not valid YAML: %s" % exc,
                         "Fix the YAML syntax in %s" % cfg_path)
                return
            missing = [s for s in REQUIRED_SECTIONS if s not in data]
            name = ((data.get("channel") or {}).get("name")
                    or "(unnamed)") if isinstance(data, dict) else "(unnamed)"
        else:
            # No PyYAML at all: scan top-level keys as plain text.
            with open(cfg_path, encoding="utf-8") as fh:
                text = fh.read()
            missing = [s for s in REQUIRED_SECTIONS
                       if ("\n%s:" % s) not in text
                       and not text.startswith("%s:" % s)]
            name = "(unknown — PyYAML missing, name unreadable)"
        if missing:
            self.add("channel-config", "FAIL",
                     "channel.yaml missing section(s): %s (%s)"
                     % (", ".join(missing), loader_error or "fallback check"),
                     "Add the missing section(s) to channel.yaml "
                     "(see channels/_template/channel.yaml)")
        else:
            self.add("channel-config", "PASS",
                     "channel '%s' (slug '%s'): all %d required sections "
                     "present (%s)" % (name, slug, len(REQUIRED_SECTIONS),
                                       loader_error or "fallback check"))

    # -- i. Render smoke test ---------------------------------------------------
    def check_render_smoke(self):
        if shutil.which("ffmpeg") is None:
            self.add("render-smoke-test", "FAIL",
                     "ffmpeg missing, cannot run render smoke test",
                     "Install ffmpeg and add it to PATH "
                     "(Windows: winget install Gyan.FFmpeg)")
            return
        if shutil.which("ffprobe") is None:
            self.add("render-smoke-test", "FAIL",
                     "ffprobe missing, cannot verify the smoke-test video",
                     "Install ffmpeg (ffprobe ships with it) and add it "
                     "to PATH")
            return
        with tempfile.TemporaryDirectory(prefix="render-check-") as tmp:
            out_path = os.path.join(tmp, "smoke.mp4")
            cmd = ["ffmpeg", "-y", "-v", "error",
                   "-f", "lavfi", "-i", "color=c=0x1F2937:s=1080x1920:d=2",
                   "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                   "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", out_path]
            rc, _out, err = run(cmd, timeout=60)
            if rc != 0:
                self.add("render-smoke-test", "FAIL",
                         "ffmpeg render failed: %s" % last_line(err),
                         "Run ffmpeg manually from a terminal to see the "
                         "full error")
                return
            rc, out, err = run([
                "ffprobe", "-v", "error", "-show_entries",
                "stream=codec_type,width,height", "-show_entries",
                "format=duration", "-of", "json", out_path,
            ], timeout=30)
            if rc != 0:
                self.add("render-smoke-test", "FAIL",
                         "ffprobe failed on smoke video: %s"
                         % last_line(err or out),
                         "Check the ffmpeg install (ffprobe ships with it)")
                return
            try:
                info = json.loads(out)
            except ValueError:
                self.add("render-smoke-test", "FAIL",
                         "ffprobe output was not JSON",
                         "Check the ffmpeg install")
                return
            video = [s for s in info.get("streams", [])
                     if s.get("codec_type") == "video"]
            audio = [s for s in info.get("streams", [])
                     if s.get("codec_type") == "audio"]
            try:
                duration = float(info.get("format", {}).get("duration") or 0)
            except (TypeError, ValueError):
                duration = 0
            if not video or not audio:
                missing = "video" if not video else "audio"
                self.add("render-smoke-test", "FAIL",
                         "smoke video missing %s stream(s)" % missing,
                         "Check the ffmpeg build (libx264 + aac encoders)")
                return
            width = video[0].get("width")
            height = video[0].get("height")
            if (width, height) != (1080, 1920) or not (1.5 <= duration <= 2.5):
                self.add("render-smoke-test", "FAIL",
                         "smoke video is %sx%s, %.1fs (expected 1080x1920, "
                         "~2s)" % (width, height, duration),
                         "Check the ffmpeg build")
                return
            self.add("render-smoke-test", "PASS",
                     "2s 1080x1920 video+audio rendered and verified "
                     "(%.1fs)" % duration)


def resolve_channel_dir(root, requested):
    """Resolve --channel to a directory. Default: demo-cooking, else _template."""
    if requested:
        path = requested
        if not os.path.isabs(path):
            path = os.path.join(root, path)
        return os.path.normpath(path)
    demo = os.path.join(root, "channels", "demo-cooking")
    if os.path.isdir(demo):
        return demo
    return os.path.join(root, "channels", "_template")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Standalone health check for the YouTube faceless "
                    "automation system (stdlib only).")
    parser.add_argument("--channel", default=None,
                        help="Channel directory to check (default: "
                             "channels/demo-cooking if it exists, else "
                             "channels/_template).")
    parser.add_argument("--json", action="store_true",
                        help="Print results as JSON for the dashboard.")
    args = parser.parse_args(argv)

    root = repo_root()
    channel_dir = resolve_channel_dir(root, args.channel)

    checker = Checker()
    checker.check_python()
    checker.check_ffmpeg()
    checker.check_packages()
    checker.check_tts()
    checker.check_edge_tts_live()
    checker.check_youtube_creds(channel_dir)
    checker.check_pexels()
    checker.check_channel_config(channel_dir)
    checker.check_render_smoke()

    failed = checker.failed_count()
    overall = "PASS" if failed == 0 else "FAIL"

    if args.json:
        print(json.dumps({
            "overall": overall,
            "checks": checker.checks,
        }, indent=2))
    else:
        print("YouTube faceless automation — system health check")
        print("Repo root: %s" % root)
        print("Channel dir: %s" % channel_dir)
        print("-" * 70)
        for check in checker.checks:
            line = "[%s] %s — %s" % (
                check["status"], check["name"], check["detail"])
            print(line)
            if check["status"] == "FAIL" and check["fix"]:
                print("       FIX: %s" % check["fix"])
        print("-" * 70)
        if failed == 0:
            print("ALL CHECKS PASSED")
        else:
            print("%d CHECK(S) FAILED" % failed)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
