#!/usr/bin/env python3
"""Transcribe narration to word-level captions and burn them into a Short.

Built on SYSTRAN/faster-whisper (MIT) — a CTranslate2 reimplementation
of OpenAI Whisper, 4-6x faster with the same accuracy, word-level
timestamps, CPU-friendly, fully local, no API key.

What it does:
  transcribe: audio -> segments + word timestamps -> captions.srt,
    captions.ass (karaoke word-by-word highlight, in the style of the
    opensource-clipping renderer), words.json (per-word timings).
  burn: video + .ass/.srt -> captioned mp4 via ffmpeg (ass filter for
    .ass, subtitles filter for .srt), styled with the channel's brand
    colours from channel.yaml (never hard-coded).

Karaoke .ass: one Dialogue event per segment; each word carries a
{\\kf<centiseconds>} override so the active word is highlighted while
earlier words stay in the highlight colour — the word-by-word pop-up
style standard on viral Shorts. (Pattern donor:
NaufalRizqullah/opensource-clipping, clipping/studio/subtitles.py
`buat_file_ass`; the code here is original.)

Usage:
  python3 scripts/captions.py --channel channels/<slug> transcribe \\
      --audio narration.mp3 [--model tiny] [--language en] [--out-dir out/]
  python3 scripts/captions.py --channel channels/<slug> transcribe \\
      --audio narration.mp3 --chunk-minutes 5
      # long files (30-60 min): split into ~5-min chunks, transcribe
      # each, offset timestamps, merge into one SRT/ASS/words.json.
  python3 scripts/captions.py --channel channels/<slug> burn \\
      --video video.mp4 --captions captions.ass [--out captioned.mp4]
  python3 scripts/captions.py --channel channels/<slug> transcribe --audio a.mp3
      # then burn in a second call; or use --video in transcribe mode to
      # burn in one step (transcribe + burn).
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import fail, hex_to_rgb, load_channel_config, media_duration
except ImportError:
    import yaml as _y

    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))

    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr)
        sys.exit(c)

    def hex_to_rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

    def media_duration(path):
        proc = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
             "-of", "csv=p=0", path], capture_output=True, text=True)
        try:
            return float(proc.stdout.strip())
        except ValueError:
            return None


def fmt_srt_time(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def fmt_ass_time(seconds):
    cs = int(round(seconds * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return "%d:%02d:%02d.%02d" % (h, m, s, cs)


def hex_to_ass(hex_color):
    """#RRGGBB -> ASS colour &HBBGGRR (ASS stores blue-green-red)."""
    r, g, b = hex_to_rgb(hex_color)
    return "&H%02X%02X%02X" % (b, g, r)


def write_srt(segments, path):
    with open(path, "w", encoding="utf-8") as fh:
        for i, seg in enumerate(segments, 1):
            fh.write("%d\n%s --> %s\n%s\n\n" % (
                i, fmt_srt_time(seg["start"]), fmt_srt_time(seg["end"]),
                seg["text"].strip()))


def write_ass(segments, path, brand, font_name="DejaVu Sans"):
    """Karaoke .ass: word-by-word highlight inside each segment."""
    primary = hex_to_ass(brand.get("text", "#FFFFFF"))
    accent = hex_to_ass(brand.get("accent", "#F59E0B"))
    back = hex_to_ass(brand.get("background", "#000000"))
    header = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n"
        "WrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Caption,%s,64,%s,%s,&HFF000000,%s,-1,0,0,0,100,100,0,0,1,3,0,"
        "2,60,60,420,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
        "Effect, Text\n" % (font_name, primary, accent, back))
    lines = [header]
    for seg in segments:
        words = seg.get("words") or []
        if not words:
            text = seg["text"].strip()
            lines.append("Dialogue: 0,%s,%s,Caption,,0,0,0,,%s\n" % (
                fmt_ass_time(seg["start"]), fmt_ass_time(seg["end"]), text))
            continue
        parts = []
        prev_end = seg["start"]
        for w in words:
            dur_cs = max(1, int(round((w["end"] - w["start"]) * 100)))
            gap_cs = max(0, int(round((w["start"] - prev_end) * 100)))
            if gap_cs:
                parts.append("{\\kf%d} " % gap_cs)
            parts.append("{\\kf%d}%s" % (dur_cs, w["word"].strip()))
            prev_end = w["end"]
        lines.append("Dialogue: 0,%s,%s,Caption,,0,0,0,,%s\n" % (
            fmt_ass_time(seg["start"]), fmt_ass_time(seg["end"]),
            " ".join(parts)))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(lines))


def decode_audio_ffmpeg(audio, sample_rate=16000):
    """Decode audio to a float32 numpy array via ffmpeg.

    faster-whisper 1.2.1 decodes file paths with PyAV
    (``av.open(..., metadata_errors="ignore")``), which PyAV 19.0.2
    no longer accepts — so file-path input raises TypeError. Decoding
    here and passing an array bypasses PyAV entirely and works with
    any installed av version.
    """
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-i", audio, "-ac", "1",
           "-ar", str(sample_rate), "-f", "s16le", "-"]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        fail("ffmpeg could not decode %s: %s"
             % (audio, proc.stderr.decode("utf-8", "replace").strip()[-300:]))
    pcm = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32)
    return pcm / 32768.0


def transcribe(audio, model_size, language, out_dir):
    """Run faster-whisper; return (segments, srt_path, ass_path, words_path)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        fail("faster-whisper is not installed. Run: "
             "pip install -r scripts/requirements-github.txt "
             "(or use the project venv).")
    if not os.path.isfile(audio):
        fail("Audio file not found: %s" % audio)
    print("Loading faster-whisper model %r (device=cpu, compute_type=int8)..."
          % model_size)
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    print("Transcribing %s (language=%s, word_timestamps=True)..."
          % (audio, language))
    pcm = decode_audio_ffmpeg(audio)
    segments_iter, info = model.transcribe(
        pcm, language=language or None, word_timestamps=True)
    print("Detected language: %s (probability %.2f)"
          % (info.language, info.language_probability))
    segments = []
    for seg in segments_iter:
        words = [{"word": w.word, "start": round(w.start, 3),
                  "end": round(w.end, 3), "probability": round(w.probability, 3)}
                 for w in (seg.words or [])]
        segments.append({"start": round(seg.start, 3),
                         "end": round(seg.end, 3),
                         "text": seg.text.strip(), "words": words})
    print("Transcribed %d segment(s), %d word(s)."
          % (len(segments), sum(len(s["words"]) for s in segments)))
    os.makedirs(out_dir, exist_ok=True)
    srt_path = os.path.join(out_dir, "captions.srt")
    ass_path = os.path.join(out_dir, "captions.ass")
    words_path = os.path.join(out_dir, "words.json")
    write_srt(segments, srt_path)
    return segments, srt_path, ass_path, words_path


def transcribe_chunked(audio, model_size, language, out_dir,
                       chunk_minutes=5):
    """Transcribe a long file in ~chunk_minutes chunks and merge.

    faster-whisper holds the whole decoded waveform in memory and its
    timestamps drift on very long files, so long narration is split
    with ffmpeg into consecutive chunks (default 5 min), each chunk is
    transcribed separately, and every segment/word timestamp is offset
    by its chunk start before merging into one SRT/ASS/words.json.
    Returns (segments, srt_path, ass_path, words_path, chunk_count).
    A chunk boundary can split a word or sentence in two; the merge
    keeps both halves with their own timestamps, so no words are lost,
    but a boundary word may appear twice (once per chunk) or be cut.
    Chunking is therefore the documented trade-off for 30-60 min
    files, not a bit-exact split.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        fail("faster-whisper is not installed. Run: "
             "pip install -r scripts/requirements-github.txt "
             "(or use the project venv).")
    if not os.path.isfile(audio):
        fail("Audio file not found: %s" % audio)
    total = media_duration(audio)
    if total is None:
        fail("Could not read duration of %s (ffprobe failed)." % audio)
    chunk_seconds = int(round(float(chunk_minutes) * 60))
    if chunk_seconds <= 0:
        fail("--chunk-minutes must be > 0, got %s" % chunk_minutes)
    print("Loading faster-whisper model %r (device=cpu, compute_type=int8)..."
          % model_size)
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    tmpdir = tempfile.mkdtemp(prefix="yfa-captions-chunks-")
    all_segments = []
    chunk_count = 0
    start = 0.0
    while start < total:
        length = min(chunk_seconds, total - start)
        chunk_path = os.path.join(tmpdir, "chunk%03d.wav" % chunk_count)
        print("Chunk %d: %.1fs-%.1fs (%.1fs) -> %s"
              % (chunk_count, start, start + length, length, chunk_path))
        proc = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", str(start),
             "-i", audio, "-t", str(length), "-ac", "1", "-ar", "16000",
             chunk_path], capture_output=True, text=True)
        if proc.returncode != 0:
            fail("ffmpeg could not split chunk %d of %s: %s"
                 % (chunk_count, audio, (proc.stderr or "").strip()[-300:]))
        pcm = decode_audio_ffmpeg(chunk_path)
        segments_iter, info = model.transcribe(
            pcm, language=language or None, word_timestamps=True)
        n_seg = 0
        for seg in segments_iter:
            words = [{"word": w.word,
                      "start": round(w.start + start, 3),
                      "end": round(w.end + start, 3),
                      "probability": round(w.probability, 3)}
                     for w in (seg.words or [])]
            all_segments.append({
                "start": round(seg.start + start, 3),
                "end": round(seg.end + start, 3),
                "text": seg.text.strip(), "words": words})
            n_seg += 1
        print("  chunk %d: %d segment(s) (detected language %s)"
              % (chunk_count, n_seg, info.language))
        chunk_count += 1
        start += length
    all_segments.sort(key=lambda s: s["start"])
    print("Transcribed %d chunk(s), %d segment(s), %d word(s)."
          % (chunk_count, len(all_segments),
             sum(len(s["words"]) for s in all_segments)))
    os.makedirs(out_dir, exist_ok=True)
    srt_path = os.path.join(out_dir, "captions.srt")
    ass_path = os.path.join(out_dir, "captions.ass")
    words_path = os.path.join(out_dir, "words.json")
    write_srt(all_segments, srt_path)
    return all_segments, srt_path, ass_path, words_path, chunk_count


def burn(video, captions, out_path, font_dir=None):
    """Burn .ass (karaoke) or .srt captions into a video with ffmpeg."""
    if not os.path.isfile(video):
        fail("Video file not found: %s" % video)
    if not os.path.isfile(captions):
        fail("Captions file not found: %s" % captions)
    ext = os.path.splitext(captions)[1].lower()
    cap = captions.replace("\\", "/").replace(":", "\\:")
    if ext == ".ass":
        filt = "ass='%s'" % cap
    elif ext == ".srt":
        filt = "subtitles='%s'" % cap
    else:
        fail("Captions must be .ass or .srt, got %r" % ext)
    if font_dir:
        filt += ":fontsdir='%s'" % font_dir.replace("\\", "/")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", video,
           "-vf", filt, "-c:a", "copy", out_path]
    print("Running: %s" % " ".join(cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        fail("ffmpeg burn failed: %s" % (proc.stderr or "").strip()[-500:])
    print("Wrote captioned video: %s" % out_path)


def verify_video(path):
    proc = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True)
    try:
        info = json.loads(proc.stdout or "{}")
        fmt = info.get("format", {})
        streams = info.get("streams", [])
        print("Verified %s: %s, duration %ss, %d stream(s)"
              % (path, fmt.get("format_name"), fmt.get("duration"),
                 len(streams)))
        return info
    except ValueError:
        fail("ffprobe could not read %s" % path)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    sub = ap.add_subparsers(dest="command", required=True)
    ap_t = sub.add_parser("transcribe", help="Audio -> SRT + karaoke ASS + words.json")
    ap_t.add_argument("--channel", default=argparse.SUPPRESS,
                      help="Same as the top-level --channel (either position works)")
    ap_t.add_argument("--audio", required=True, help="Narration audio file")
    ap_t.add_argument("--model", default="tiny",
                      choices=["tiny", "base", "small", "medium",
                               "large-v3", "large-v3-turbo"],
                      help="Whisper model size (default: tiny — fastest; "
                           "use small/base for production captions)")
    ap_t.add_argument("--language", default="",
                      help="Language code, e.g. en (default: auto-detect, "
                           "or channel.language if set)")
    ap_t.add_argument("--out-dir", default="",
                      help="Output directory (default: <audio dir>/captions)")
    ap_t.add_argument("--video", default="",
                      help="Optional: also burn the captions into this video "
                           "in the same run")
    ap_t.add_argument("--burn-out", default="",
                      help="Output path for the burned video "
                           "(default: <video dir>/captioned.mp4)")
    ap_t.add_argument("--chunk-minutes", type=float, default=0,
                      help="Split narration into chunks of this many minutes "
                           "before transcribing (default: 0 = one pass, as "
                           "before). For 30-60 min files use 5: each chunk "
                           "is transcribed separately and timestamps are "
                           "offset and merged into one SRT/ASS. See "
                           "docs/long-form.md.")
    ap_b = sub.add_parser("burn", help="Burn existing .ass/.srt into a video")
    ap_b.add_argument("--channel", default=argparse.SUPPRESS,
                      help="Same as the top-level --channel (either position works)")
    ap_b.add_argument("--video", required=True, help="Input video file")
    ap_b.add_argument("--captions", required=True,
                      help="Captions file (.ass karaoke or .srt)")
    ap_b.add_argument("--out", default="",
                      help="Output video path (default: <video dir>/captioned.mp4)")
    args = ap.parse_args()

    cfg, _slug = load_channel_config(args.channel)
    brand = cfg.get("brand") or {}

    if args.command == "transcribe":
        language = args.language or cfg.get("channel", {}).get("language") or ""
        out_dir = args.out_dir or os.path.join(
            os.path.dirname(os.path.abspath(args.audio)), "captions")
        if args.chunk_minutes:
            segments, srt_path, ass_path, words_path, chunk_count = \
                transcribe_chunked(args.audio, args.model, language or None,
                                   out_dir, chunk_minutes=args.chunk_minutes)
            print("Chunked transcribe: %d chunk(s) of %.1f min."
                  % (chunk_count, args.chunk_minutes))
        else:
            segments, srt_path, ass_path, words_path = transcribe(
                args.audio, args.model, language or None, out_dir)
        write_ass(segments, ass_path, brand)
        with open(words_path, "w", encoding="utf-8") as fh:
            json.dump(segments, fh, indent=2, ensure_ascii=False)
        print("Wrote: %s" % srt_path)
        print("Wrote: %s" % ass_path)
        print("Wrote: %s" % words_path)
        print("\nWord timestamps (first segment):")
        if segments and segments[0].get("words"):
            for w in segments[0]["words"]:
                print("  %.2f-%.2fs  %s" % (w["start"], w["end"], w["word"]))
        elif segments:
            print("  (no word timestamps in first segment: %r)"
                  % segments[0]["text"][:80])
        if args.video:
            burn_out = args.burn_out or os.path.join(
                os.path.dirname(os.path.abspath(args.video)), "captioned.mp4")
            burn(args.video, ass_path, burn_out)
            verify_video(burn_out)
        return

    out_path = args.out or os.path.join(
        os.path.dirname(os.path.abspath(args.video)), "captioned.mp4")
    burn(args.video, args.captions, out_path)
    verify_video(out_path)


if __name__ == "__main__":
    main()
