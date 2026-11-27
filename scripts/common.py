"""Shared helpers for the faceless-channel automation scripts.

Channel-agnostic: every channel-specific value comes from
channels/<slug>/channel.yaml. No channel names, niches, voices,
colours or playlists are hard-coded here. Numbers in reports must
come from a vidIQ tool call, a config value, or a local file.

Neutral defaults live ONLY in DEFAULTS below (brand slate #1F2937 +
amber #F59E0B, TTS voice avocado_v2:MAI_03, speed 100). A script run
without a config fails loudly instead of silently using another
channel's values.

scenes.yaml format (loaded by load_scenes):
    # Optional top-level keys: type ("short" | "long"), title, keyword
    scenes:
      - image: "images/scene0.webp"   # path relative to the package dir
        duration: 10                   # seconds; default 60 for longs, 10 for shorts
        narration: "..."               # spoken text for this scene (TTS input)
        lines:                         # on-screen text lines (optional)
          - text: "..."
            size: 56                   # drawtext fontsize
            color: "accent" | "white"  # resolved from config; see resolve_color
            y: 1020                    # y position in target pixels
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

VIDIQ_BIN = "/opt/hatch/bin/vidiq-mcp"
LAST_VIDIQ_ERROR = {"tool": None, "message": None}


def _short_message(text, limit=180):
    """Truncate an error message cleanly at a word boundary."""
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut + " ..."
TTS_BIN = "/opt/hatch/bin/tts"
FORBIDDEN_VIDIQ_TOOLS = ("vidiq_generate_titles", "vidiq_generate_script",
                         "vidiq_generate_thumbnail", "vidiq_refine_thumbnail")

# --- TTS engines ------------------------------------------------------------
# The Muse TTS CLI (/opt/hatch/bin/tts) only exists inside Muse. Outside
# Muse the default engine is edge-tts (free, no API key). Resolution order:
#   1. explicit --engine flag / function argument
#   2. YFA_TTS_ENGINE environment variable
#   3. voice.engine in channel.yaml
#   4. auto-detect: Muse CLI present -> "muse", otherwise "edge-tts"
# Voice ids are engine-specific: muse takes a Muse voice id
# (e.g. "avocado_v2:MAI_03"), edge-tts takes an Edge voice name
# (e.g. "en-US-GuyNeural"), kokoro takes a Kokoro voice id
# (e.g. "af_heart"), piper takes a path to an .onnx voice model file.
TTS_ENGINES = ("muse", "edge-tts", "kokoro", "piper")

# Default Edge voice per language (override with voice.edge_voice in
# channel.yaml). These are standard Microsoft Edge neural voices.
DEFAULT_EDGE_VOICES = {
    "en": "en-US-GuyNeural",
    "es": "es-ES-AlvaroNeural",
    "de": "de-DE-ConradNeural",
    "fr": "fr-FR-HenriNeural",
    "it": "it-IT-DiegoNeural",
    "pt": "pt-BR-AntonioNeural",
    "nl": "nl-NL-MaartenNeural",
    "hi": "hi-IN-MadhurNeural",
    "ja": "ja-JP-KeitaNeural",
    "zh": "zh-CN-YunxiNeural",
}

# Kokoro CLI language letters (kokoro -l): a=American English,
# b=British English, e=Spanish, f=French, h=Hindi, i=Italian,
# p=Brazilian Portuguese, j=Japanese, z=Mandarin.
KOKORO_LANG_LETTERS = {
    "en": "a", "es": "e", "fr": "f", "hi": "h", "it": "i",
    "pt": "p", "ja": "j", "zh": "z",
}


def resolve_tts_engine(config=None, explicit=None):
    """Pick the TTS engine. See the resolution order above.

    Raises ValueError on an unknown engine name. Never silently falls
    back to a different engine than the one requested.
    """
    if explicit:
        engine = str(explicit)
    elif os.environ.get("YFA_TTS_ENGINE"):
        engine = str(os.environ["YFA_TTS_ENGINE"])
    elif isinstance(config, dict) and isinstance(config.get("voice"), dict) \
            and config["voice"].get("engine"):
        engine = str(config["voice"]["engine"])
    elif os.path.isfile(TTS_BIN) or shutil.which("tts"):
        engine = "muse"
    else:
        engine = "edge-tts"
    engine = engine.strip().lower()
    if engine not in TTS_ENGINES:
        raise ValueError(
            "Unknown TTS engine %r (expected one of: %s). "
            "Set voice.engine in channel.yaml, --engine, or YFA_TTS_ENGINE."
            % (engine, ", ".join(TTS_ENGINES)))
    return engine


def _cmd_prefix(binary_names, module=None):
    """Return the command prefix for an installed CLI, or None.

    Tries each console-script name in binary_names: first on PATH,
    then next to the current Python executable (so a venv install is
    found when the scripts run under that venv's python), then
    `python -m <module>` if module is given.
    """
    exe_dir = os.path.dirname(sys.executable)
    for name in binary_names:
        path = shutil.which(name)
        if path:
            return [path]
        sibling = os.path.join(exe_dir, name)
        if os.path.isfile(sibling) and os.access(sibling, os.X_OK):
            return [sibling]
    if module:
        return [sys.executable, "-m", module]
    return None


def tts_engine_available(engine):
    """Return (available: bool, reason: str) for a TTS engine."""
    if engine == "muse":
        if os.path.isfile(TTS_BIN) or shutil.which("tts"):
            return True, "Muse TTS CLI found"
        return False, ("Muse TTS CLI not found at %s — it only exists "
                       "inside Muse; use --engine edge-tts outside Muse." % TTS_BIN)
    if engine == "edge-tts":
        if _cmd_prefix(["edge-tts"], "edge_tts"):
            return True, "edge-tts found"
        return False, ("edge-tts is not installed (pip install edge-tts). "
                       "It is free with no API key.")
    if engine == "kokoro":
        if _cmd_prefix(["kokoro"], "kokoro"):
            return True, "kokoro found"
        return False, ("kokoro is not installed (pip install kokoro — note: "
                       "it pulls torch, several GB).")
    if engine == "piper":
        if _cmd_prefix(["piper"], "piper"):
            return True, "piper found"
        return False, ("piper is not installed (pip install piper-tts). "
                       "A voice model file (.onnx) is also required.")
    return False, "Unknown TTS engine: %s" % engine


def edge_voice_for(config, language):
    """Edge voice name for a language: channel override, else the default map."""
    voice_cfg = (config or {}).get("voice") or {}
    if voice_cfg.get("edge_voice"):
        return str(voice_cfg["edge_voice"])
    return DEFAULT_EDGE_VOICES.get(
        str(language or "en")[:2].lower(), "en-US-GuyNeural")


def synthesize_speech(engine, voice, language, speed, text, out_path):
    """Generate one TTS clip with the given engine. Raises RuntimeError
    with a clear message on failure. Verifies the output file exists
    and is non-empty. `voice` is engine-specific (see TTS_ENGINES
    comment above); `speed` is the channel speed (100 = normal).
    """
    text = (text or "").strip()
    if not text:
        raise RuntimeError("Cannot synthesise empty text.")
    speed = int(speed) if speed is not None else 100

    if engine == "muse":
        run([TTS_BIN, "speak", "--voice", voice, "--language", language,
             "--speed", str(speed), "--output", out_path, "--text", text])
    elif engine == "edge-tts":
        prefix = _cmd_prefix(["edge-tts"], "edge_tts")
        if not prefix:
            raise RuntimeError(
                "edge-tts is not installed (pip install edge-tts). "
                "It is free with no API key.")
        rate = "%+d%%" % (speed - 100)  # speed 100 -> "+0%", 90 -> "-10%"
        run(prefix + ["--voice", voice, "--text", text,
                      "--write-media", out_path, "--rate", rate])
    elif engine == "kokoro":
        prefix = _cmd_prefix(["kokoro"], "kokoro")
        if not prefix:
            raise RuntimeError(
                "kokoro is not installed (pip install kokoro — note: it "
                "pulls torch, several GB).")
        letter = KOKORO_LANG_LETTERS.get(str(language or "en")[:2].lower(), "a")
        run(prefix + ["-m", voice, "-l", letter, "-o", out_path,
                      "-t", text, "-s", "%.2f" % (speed / 100.0)])
    elif engine == "piper":
        prefix = _cmd_prefix(["piper"], "piper")
        if not prefix:
            raise RuntimeError(
                "piper is not installed (pip install piper-tts).")
        if not voice or not os.path.isfile(str(voice)):
            raise RuntimeError(
                "piper needs a voice model file (.onnx) as the voice id "
                "(got %r). Download a Piper voice model and set "
                "voice.piper_model in channel.yaml." % (voice,))
        length_scale = "%.2f" % (100.0 / speed) if speed else "1.00"
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(
                    mode="w", suffix=".txt", delete=False,
                    encoding="utf-8") as fh:
                fh.write(text)
                tmp = fh.name
            run(prefix + ["-m", str(voice), "-i", tmp, "-f", out_path,
                          "--length-scale", length_scale])
        finally:
            if tmp and os.path.isfile(tmp):
                os.unlink(tmp)
    else:
        raise RuntimeError("Unknown TTS engine: %s" % engine)

    if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
        raise RuntimeError("TTS engine %r produced no audio: %s" % (engine, out_path))

# --- Core build tooling (aliases / constants for the build scripts) --------
TTS_CLI = TTS_BIN
FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"

# Neutral defaults (channel-agnostic). No real channel values here.
DEFAULTS = {
    "brand": {
        "primary": "#1F2937",
        "accent": "#F59E0B",
        "background": "#FFFFFF",
        "text": "#111827",
        "font_bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "font_regular": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    },
    "voice": {
        "id": "avocado_v2:MAI_03",
        "speed": 100,
        "language": "en",
    },
}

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

REQUIRED_CHANNEL_FIELDS = ["name", "handle", "niche", "topic", "language"]
REQUIRED_BRAND_FIELDS = ["primary", "accent", "background", "text"]
REQUIRED_VOICE_FIELDS = ["id", "speed", "language"]


def slugify(text):
    text = (text or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "video"


def today_str():
    return date.today().isoformat()


def week_label(d=None):
    d = d or date.today()
    iso = d.isocalendar()
    return "%04d-W%02d" % (iso[0], iso[1])


def resolve_channel_dir(path):
    """Accept a channel dir or a channel.yaml path; return the dir."""
    path = os.path.abspath(os.path.expanduser(path))
    if os.path.isfile(path):
        return os.path.dirname(path)
    return path


def load_channel_config(channel_dir):
    """Load channels/<slug>/channel.yaml. Returns (config dict, slug).

    Validates the required sections and the required non-empty fields
    inside channel/voice/brand, and fills neutral defaults (see
    DEFAULTS) only for optional brand/voice keys that are absent.
    Raises FileNotFoundError / ValueError with a clear message when the
    config is missing or invalid. Never falls back to a real channel's
    values. The returned config also carries _config_path and
    _channel_dir for callers that need them.
    """
    channel_dir = resolve_channel_dir(channel_dir)
    slug = os.path.basename(channel_dir.rstrip("/")) or "channel"
    cfg_path = os.path.join(channel_dir, "channel.yaml")
    if not os.path.isfile(cfg_path):
        raise FileNotFoundError(
            "channel.yaml not found at %s. Create channels/<slug>/channel.yaml "
            "first (see the system README for the required sections)." % cfg_path)
    if yaml is None:
        raise ImportError("PyYAML is required (python3 -m pip install pyyaml)")
    try:
        with open(cfg_path, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
    except yaml.YAMLError as exc:
        raise ValueError("Invalid YAML in channel config %s: %s" % (cfg_path, exc))
    if not isinstance(cfg, dict):
        raise ValueError("channel.yaml must be a mapping at top level: %s" % cfg_path)

    missing_sections = [s for s in REQUIRED_SECTIONS if s not in cfg]
    if missing_sections:
        raise ValueError(
            "Channel config %s is missing required section(s): %s. "
            "Required sections: %s"
            % (cfg_path, ", ".join(missing_sections), ", ".join(REQUIRED_SECTIONS))
        )
    for section, fields in (
        ("channel", REQUIRED_CHANNEL_FIELDS),
        ("voice", REQUIRED_VOICE_FIELDS),
        ("brand", REQUIRED_BRAND_FIELDS),
    ):
        value = cfg.get(section)
        if not isinstance(value, dict):
            raise ValueError(
                "Channel config %s: section '%s' must be a mapping." % (cfg_path, section))
        missing = [f for f in fields if f not in value or value[f] in (None, "")]
        if missing:
            raise ValueError(
                "Channel config %s: section '%s' is missing required field(s): %s"
                % (cfg_path, section, ", ".join(missing))
            )

    # Fill neutral defaults only for optional keys.
    for section, defaults in DEFAULTS.items():
        target = cfg.setdefault(section, {})
        for key, val in defaults.items():
            target.setdefault(key, val)

    cfg["_config_path"] = os.path.abspath(cfg_path)
    cfg["_channel_dir"] = os.path.abspath(channel_dir)
    return cfg, slug


def resolve_channel_config_path(path):
    """Accept a channel dir or a channel.yaml path; return the yaml path."""
    channel_dir = resolve_channel_dir(path)
    candidate = os.path.join(channel_dir, "channel.yaml")
    if not os.path.isfile(candidate):
        raise FileNotFoundError(
            "Channel config not found: %s (no channel.yaml under it)" % path)
    return candidate


def get_niche(cfg):
    ch = cfg.get("channel", {}) or {}
    for key in ("niche", "topic", "seed_keyword"):
        val = ch.get(key)
        if val:
            return str(val)
    seo = cfg.get("seo", {}) or {}
    if seo.get("seed_keyword"):
        return str(seo["seed_keyword"])
    return ""


def get_channel_id(cfg):
    ch = cfg.get("channel", {}) or {}
    for key in ("youtube_channel_id", "channel_id", "id", "youtube_id"):
        val = ch.get(key)
        if val:
            return str(val)
    return ""


def read_keywords(channel_dir):
    """Parse keywords.md into an ordered list of keyword strings."""
    path = os.path.join(channel_dir, "keywords.md")
    out = []
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            line = re.sub(r"^[-*+]\s*", "", line)
            line = re.sub(r"^\d+[.)]\s*", "", line)
            line = line.split("|")[0].strip()
            if line:
                out.append(line)
    return out


def read_json(path, default=None):
    if not os.path.isfile(path):
        return default
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (ValueError, OSError):
        return default


def read_published(channel_dir):
    """Return the published-videos list from published.json (or [])."""
    data = read_json(os.path.join(channel_dir, "published.json"), None)
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("videos", "published", "items"):
            if isinstance(data.get(key), list):
                return data[key]
        return []
    return []


def read_queue(channel_dir):
    data = read_json(os.path.join(channel_dir, "queue.json"), None)
    if isinstance(data, dict):
        return data
    if isinstance(data, list):
        return {"videos": data}
    return {}


def published_titles(channel_dir):
    titles = set()
    for item in read_published(channel_dir):
        if isinstance(item, dict):
            for key in ("title", "keyword"):
                if item.get(key):
                    titles.add(str(item[key]).lower())
        elif isinstance(item, str):
            titles.add(item.lower())
    return titles


def ensure_reports_dir(channel_dir, out=None):
    """Resolve --out (a dir, relative to the channel dir) and create it."""
    if out:
        path = out if os.path.isabs(out) else os.path.join(channel_dir, out)
    else:
        path = os.path.join(channel_dir, "reports")
    os.makedirs(path, exist_ok=True)
    return path


def call_vidiq(tool, args):
    """Call a vidIQ CLI tool. Returns the parsed result dict, or None.

    Never raises on a vidIQ failure: prints the state to stderr and
    returns None so callers can write an honest empty report.
    """
    if tool in FORBIDDEN_VIDIQ_TOOLS:
        raise ValueError("Forbidden vidIQ tool (needs approval + credits): %s" % tool)
    cmd = [VIDIQ_BIN, "call-tool", "--name", tool,
           "--arguments-json", json.dumps(args or {})]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        LAST_VIDIQ_ERROR.update(tool=tool, message=str(exc))
        print("vidIQ call %s failed to run: %s" % (tool, exc), file=sys.stderr)
        return None
    raw = (proc.stdout or "").strip()
    if not raw:
        print("vidIQ call %s returned no output (stderr: %s)"
              % (tool, (proc.stderr or "").strip()[:300]), file=sys.stderr)
        return None
    try:
        envelope = json.loads(raw)
    except ValueError:
        print("vidIQ call %s returned unparsable output: %s"
              % (tool, raw[:300]), file=sys.stderr)
        return None
    if isinstance(envelope, dict) and envelope.get("isError"):
        # vidIQ error envelope (e.g. insufficientCredits, not connected):
        # surface the state and return None so callers write an honest
        # empty report instead of treating the error dict as data.
        detail = ""
        try:
            _meta = envelope.get("_meta", {}).get("widgetData", {}) or {}
            detail = _meta.get("message") or envelope.get("content", [{}])[0].get("text", "")
        except Exception:
            detail = ""
        LAST_VIDIQ_ERROR.update(tool=tool, message=_short_message(detail))
        print("vidIQ call %s failed: %s" % (tool, str(detail)[:300]), file=sys.stderr)
        return None
    if isinstance(envelope, dict) and envelope.get("structuredContent") is not None:
        result = envelope["structuredContent"]
        if isinstance(result, dict):
            if result.get("error"):
                LAST_VIDIQ_ERROR.update(
                    tool=tool,
                    message=_short_message(result.get("message") or result.get("error")))
                print("vidIQ call %s failed: %s"
                      % (tool, str(result.get("message") or result.get("error"))[:300]),
                      file=sys.stderr)
                return None
            return result
    if isinstance(envelope, dict):
        content = envelope.get("content")
        if isinstance(content, list) and content:
            text = content[0].get("text", "")
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
            except ValueError:
                pass
        return envelope
    return None


def find_list(data, *preferred_keys):
    """Find the main list of row dicts inside a vidIQ result, generically."""
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return []
    for key in preferred_keys:
        val = data.get(key)
        if isinstance(val, list) and val:
            return val
    for val in data.values():
        if isinstance(val, list) and val and isinstance(val[0], dict):
            return val
        if isinstance(val, dict):
            found = find_list(val, *preferred_keys)
            if found:
                return found
    return []


def fmt_num(value):
    if value is None:
        return "no data"
    try:
        return "%s" % format(int(round(float(value))), ",")
    except (TypeError, ValueError):
        return str(value)


def fmt_score(value):
    if value is None:
        return "no data"
    try:
        num = float(value)
        return ("%.1f" % num) if num != int(num) else str(int(num))
    except (TypeError, ValueError):
        return str(value)


def parse_args_with_channel(parser):
    """Add the shared --channel argument; returns the parser."""
    parser.add_argument("--channel", required=True,
                        help="Channel directory (channels/<slug>/) or its channel.yaml")
    return parser


def fail(msg, code=2):
    print("ERROR: %s" % msg, file=sys.stderr)
    sys.exit(code)


# --- Build helpers (used by make_voice / build_* / thumbnail / verify) ------

def _fail(message):
    raise ValueError(message)


def load_scenes(package_dir):
    """Load <package_dir>/scenes.yaml -> (scenes list, top-level dict).

    Each scene: {image, duration, narration, lines: [{text, size, color, y}]}.
    Raises ValueError with a clear message if the file is missing or malformed.
    """
    path = os.path.join(package_dir, "scenes.yaml")
    if not os.path.isfile(path):
        _fail("scenes.yaml not found in package dir: %s" % package_dir)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    except yaml.YAMLError as exc:
        _fail("Invalid YAML in %s: %s" % (path, exc))
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        _fail("%s must contain a non-empty 'scenes' list." % path)
    for i, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            _fail("scenes.yaml scene %d is not a mapping." % i)
        if not scene.get("image"):
            _fail("scenes.yaml scene %d is missing required field 'image'." % i)
        if not scene.get("narration"):
            _fail("scenes.yaml scene %d is missing required field 'narration'." % i)
        if "duration" in scene and scene["duration"] is not None:
            try:
                float(scene["duration"])
            except (TypeError, ValueError):
                _fail("scenes.yaml scene %d has a non-numeric 'duration'." % i)
    return scenes, data


def hex_to_rgb(hex_color):
    """'#1F2937' -> (31, 41, 55). Accepts with/without '#', 6 hex digits."""
    text = str(hex_color).strip().lstrip("#")
    if len(text) != 6:
        _fail("Invalid hex color %r: expected 6 hex digits, e.g. #1F2937" % hex_color)
    try:
        return tuple(int(text[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        _fail("Invalid hex color %r: not valid hex digits." % hex_color)


def hex_to_ffmpeg(hex_color):
    """'#1F2937' -> '0x1F2937' (safe for ffmpeg drawtext boxcolor)."""
    r, g, b = hex_to_rgb(hex_color)
    return "0x%02X%02X%02X" % (r, g, b)


def darken_hex(hex_color, factor=0.45):
    """Return a darker shade of a hex color (factor 0..1, lower = darker)."""
    r, g, b = hex_to_rgb(hex_color)
    return "#%02X%02X%02X" % (
        max(0, int(r * factor)),
        max(0, int(g * factor)),
        max(0, int(b * factor)),
    )


def resolve_color(value, config):
    """Resolve a scenes.yaml color name to a hex color.

    'accent' -> brand.accent, 'primary' -> brand.primary,
    'background' -> brand.background, 'text' -> brand.text,
    'white' -> #FFFFFF, 'black' -> #000000; anything else must be a
    valid hex color and is returned unchanged.
    """
    mapping = {
        "accent": config["brand"]["accent"],
        "primary": config["brand"]["primary"],
        "background": config["brand"]["background"],
        "text": config["brand"]["text"],
        "white": "#FFFFFF",
        "black": "#000000",
    }
    if value in mapping:
        return mapping[value]
    hex_to_rgb(value)  # validates hex, raises a clear error otherwise
    return value


def escape_drawtext(text):
    """Escape text for ffmpeg drawtext filter values."""
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace(":", "\\:")
        .replace("%", "\\%")
        .replace("\n", " ")
    )


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def run(cmd, log=None):
    """Run a command list, log it, raise RuntimeError on non-zero exit.

    Returns the CompletedProcess. stdout/stderr are captured and included
    in the error message on failure.
    """
    printable = " ".join(str(c) for c in cmd)
    print("  $ %s" % printable, flush=True)
    if log is not None:
        log.write("$ %s\n" % printable)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(
            "Command failed (exit %d): %s\n%s" % (result.returncode, printable, detail)
        )
    return result


def ffprobe_json(path):
    """Return ffprobe JSON (format + streams) for a media file."""
    if not os.path.isfile(path):
        raise FileNotFoundError("Media file not found for ffprobe: %s" % path)
    result = subprocess.run(
        [FFPROBE, "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "ffprobe failed on %s: %s" % (path, (result.stderr or "").strip())
        )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("ffprobe returned invalid JSON for %s: %s" % (path, exc))


def media_duration(path):
    """Duration in seconds (float) from ffprobe, or None if unknown."""
    info = ffprobe_json(path)
    try:
        return float(info["format"]["duration"])
    except (KeyError, TypeError, ValueError):
        return None


def clip_is_valid(path, min_duration=0.5):
    """True if a media file exists, is non-empty, and ffprobe reads a
    duration >= min_duration seconds. Used by resume logic: a clip or
    segment that passes this check is skipped, not re-rendered."""
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        return False
    try:
        dur = media_duration(path)
    except Exception:  # noqa: BLE001 - unreadable means invalid
        return False
    return dur is not None and dur >= min_duration


# --- Long-form planning -----------------------------------------------------
# Scene pacing: Shorts-style scenes are ~10-20s; Longs use 30-60s scenes
# grouped into ~5-minute chapters. plan_longform() is the single place
# that turns a target duration into a scene/chapter count, so the
# scaffolder, the builder and the quality gates all agree.

LONGFORM_SCENE_SECONDS = 60
LONGFORM_CHAPTER_MINUTES = 5


def plan_longform(duration_minutes, scene_seconds=LONGFORM_SCENE_SECONDS,
                  chapter_minutes=LONGFORM_CHAPTER_MINUTES):
    """Plan a long-form video: scene + chapter counts for a target duration.

    Returns a dict: total_seconds, scene_count, scenes_per_chapter,
    chapter_count, chapter_seconds, scene_seconds. Scene count is
    ceil(total / scene_seconds); chapters are ceil(total / chapter
    length) with scenes spread as evenly as possible (last chapter
    may be shorter). Raises ValueError on non-positive inputs.
    """
    duration_minutes = float(duration_minutes)
    scene_seconds = float(scene_seconds)
    chapter_minutes = float(chapter_minutes)
    if duration_minutes <= 0:
        raise ValueError("duration_minutes must be > 0, got %s" % duration_minutes)
    if scene_seconds <= 0:
        raise ValueError("scene_seconds must be > 0, got %s" % scene_seconds)
    if chapter_minutes <= 0:
        raise ValueError("chapter_minutes must be > 0, got %s" % chapter_minutes)
    import math
    total_seconds = int(round(duration_minutes * 60))
    scene_count = int(math.ceil(total_seconds / scene_seconds))
    chapter_seconds = int(round(chapter_minutes * 60))
    chapter_count = int(math.ceil(total_seconds / chapter_seconds))
    scenes_per_chapter = int(math.ceil(scene_count / chapter_count))
    return {
        "total_seconds": total_seconds,
        "duration_minutes": duration_minutes,
        "scene_seconds": scene_seconds,
        "chapter_minutes": chapter_minutes,
        "chapter_seconds": chapter_seconds,
        "scene_count": scene_count,
        "chapter_count": chapter_count,
        "scenes_per_chapter": scenes_per_chapter,
    }


def chapter_of_scene(scene_index, scenes_per_chapter):
    """1-based chapter number for a 0-based scene index."""
    return int(scene_index // max(1, scenes_per_chapter)) + 1


def die(message, code=1):
    print("ERROR: %s" % message, file=sys.stderr)
    sys.exit(code)
