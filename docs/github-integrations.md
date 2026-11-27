# GitHub integrations — merged open-source pieces

**Date:** 27 November 2026. Star counts are the 27 Nov 2026 snapshot from
`~/workspace/research/github-youtube-automation-shortlist-2026-11-27.md`;
stars move daily. Every license below was re-checked against the repo's
own LICENSE file (or installed package metadata) during this merge.
Nothing here publishes, schedules, or uploads anything on its own —
publishing needs a human-approved run with real OAuth credentials.

Install everything with the project venv:

```bash
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements-github.txt
```

System `python3` on this VM is externally managed (PEP 668) and its
Debian `urllib3` cannot be uninstalled, so do not `pip install` these
with `--break-system-packages` — use the venv.

Two pre-existing hazards found while verifying (not introduced here):
- `scripts/calendar.py` shadowed the Python stdlib `calendar` module —
  **FIXED 27 Nov 2026 by the coordinator: renamed to
  `scripts/calendar_plan.py` and all references updated** (docs, jobs,
  SYSTEM.md). The old workaround (pre-import stdlib `calendar`) is no
  longer needed.
- `faster-whisper` 1.2.1 + PyAV 19.0.2 are incompatible on file-path
  input (`av.open(..., metadata_errors="ignore")` raises TypeError).
  `scripts/captions.py` works around it by decoding audio with ffmpeg
  to a numpy array and passing the array (PyAV is bypassed entirely).

---

## Headline finding: the YouTube Data API upload ceiling is 100/day

Google's official Quota Calculator —
<https://developers.google.com/youtube/data/determine_quota_cost>
(last updated **2026-10-15 UTC**) — says verbatim:

> "Projects that enable the YouTube Data API have a default quota
> allocation of 100 search.list calls, 100 videos.insert calls, and
> 10,000 units per day combined for all other endpoints."

And:

> "The search.list and videos.insert methods have their own quota
> buckets. Each of these methods has a default daily limit of 100 per
> day. The quota cost is 1 per call."

Corroborated by independent Nov 2026 write-ups (dev.to, outstand.so).
**So the real ceiling is 100 uploads/day per project, NOT the old
1,600-units-per-upload rule (~6/day).** Older cached copies of the same
page (last updated 2025-08-28) still show the old rule — cite the
current 15 Oct 2026 page. (Re-confirmation of the page was attempted
27 Nov 2026; the fetch failed with a browser-service error, so this
section rests on the coordinator's verified citation, not a fresh
fetch.)

Consequence: the publish module is **API-FIRST** (YouTube Data API v3)
with browser upload as fallback. Quota accounting (printed before/after
every call by `scripts/publish_api.py`):

| Method | Cost | Bucket |
|---|---:|---|
| `videos.insert` | 1 | own bucket, 100/day |
| `search.list` | 1 | own bucket, 100/day |
| `videos.update` | ~50 | shared 10,000 units/day |
| `thumbnails.set` | ~50 | shared 10,000 units/day |
| `playlistItems.insert` | ~50 | shared 10,000 units/day |
| `captions.insert` | ~400 | shared 10,000 units/day |

Quotas reset at midnight Pacific Time and are **per project, not per
channel** — two channels on one project share the 100 uploads/day.

### One-time API setup (per Google Cloud project, ~10 min + one browser consent)

1. Google Cloud project → enable **YouTube Data API v3** (+ **YouTube
   Analytics API** for stats).
2. OAuth consent screen → User type **External** → add the channel
   owner's Google account as a test user.
3. Credentials → Create **OAuth client ID → Desktop app** → download
   `client_secret.json` (**never commit it**; path in
   `channel.yaml` → `youtube_api.client_secrets_file`).
4. One browser consent run → `token.json` saved, auto-refreshes. One
   token file per channel (`youtube_api.token_file`).
5. Set the OAuth app publishing status to **"In production"** — apps
   left in "Testing" get refresh tokens that expire after 7 days
   (`invalid_grant` every week).

### Caveats (honest)

- **OAuth 2.0 only** — no API-key-only path for uploads; uploads act on
  behalf of a channel.
- **Private-first is the safe pattern:** upload with
  `privacyStatus=private` (+ `publishAt` for scheduling) and flip to
  public later (in Studio, or via `videos.update`, 50 units). Always
  set `privacyStatus` explicitly on every call.
- **Some brand-new projects start at 0 quota** — check Cloud Console →
  APIs & Services → YouTube Data API v3 → Quotas before assuming the
  default. Older projects don't have this problem.
- **More than the default needs a YouTube API compliance audit**
  (Audit and Quota Extension Form; community reports say weeks to
  months, approval not guaranteed).

---

## 1. googleapis/google-api-python-client — API publish module ✅ MERGED

- **Repo:** <https://github.com/googleapis/google-api-python-client>
- **Stars (27 Nov 2026):** 8,983 · **License:** Apache-2.0 (LICENSE file)
- **Script:** `scripts/publish_api.py`
- **What it does in the pipeline:** the publish stage. `videos.insert`
  (upload + metadata + `publishAt`) → `thumbnails.set` →
  `playlistItems.insert` → `captions.insert` → `videos.update`
  (title/description/privacy changes). OAuth Desktop flow
  (`client_secret.json` from config, `token.json` per channel,
  auto-refresh). Quota accounting printed before/after every call.
- **How to run it:**
  ```bash
  python3 scripts/publish_api.py --channel channels/<slug> --check-setup
  python3 scripts/publish_api.py --channel channels/<slug> --dry-run \
      --video video.mp4 --title "Title" --description "Desc" \
      --tags a,b [--playlist-id PLID] [--thumbnail thumb.jpg] \
      [--captions caps.srt] [--privacy private] \
      [--publish-at 2026-12-01T15:00:00Z]
  python3 scripts/publish_api.py --channel channels/<slug> --video video.mp4 \
      --title "Title" --description "Desc"   # LIVE upload (needs credentials)
  python3 scripts/publish_api.py --channel channels/<slug> \
      --update-video VIDEO_ID [--title ...] [--description ...] [--privacy ...]
  ```
  `--dry-run` builds and prints the exact request bodies without calling
  the API (no credentials needed). `--check-setup` verifies the secrets
  and token files exist and the token refreshes, without uploading.
  The script never opens a browser: with no token file it fails with
  setup instructions instead.
- **Verification status: VERIFIED (dry-run + check-setup) / UNTESTED (live).**
  - `pip install google-api-python-client google-auth-oauthlib
    google-auth-httplib2` → installed 2.202.0 / 1.5.0 / 0.4.4; imports OK.
  - `--check-setup` against a fixture channel (no credentials): exit 1,
    clean "MISSING client secrets / MISSING token" report, privacy
    default `private`, publish mode `api-first`.
  - `--dry-run` against a 4 s fixture video: printed the exact
    `videos.insert` body (`categoryId 26`, `privacyStatus private`,
    `publishAt 2026-12-01T15:00:00Z`) and the `thumbnails.set` body,
    plus the quota plan (1 upload-bucket unit + 50 shared-pool units).
  - **Live upload UNTESTED:** no OAuth credentials exist in this
    session and publishing is forbidden for this build. A live run
    needs a real `client_secret.json` + `token.json` and a
    human-approved run.

## 2. SYSTRAN/faster-whisper — word-level captions ✅ MERGED

- **Repo:** <https://github.com/SYSTRAN/faster-whisper>
- **Stars (27 Nov 2026):** 27,063 · **License:** MIT (© 2023 SYSTRAN)
- **Script:** `scripts/captions.py`
- **What it does in the pipeline:** transcribe narration audio to
  word-level SRT + karaoke ASS + `words.json`, then burn styled
  captions into a Short with ffmpeg (ass/subtitles filter, brand
  colours from `channel.yaml`). The karaoke ASS uses per-word
  `{\kf<centiseconds>}` overrides — the word-by-word pop-up style
  standard on viral Shorts. This is the biggest missing viral lever
  the pipeline had.
- **How to run it:**
  ```bash
  python3 scripts/captions.py --channel channels/<slug> transcribe \
      --audio narration.mp3 [--model tiny|base|small|medium|large-v3] \
      [--language en] [--out-dir out/] [--video video.mp4]
  python3 scripts/captions.py --channel channels/<slug> burn \
      --video video.mp4 --captions captions.ass [--out captioned.mp4]
  ```
- **Verification status: VERIFIED end-to-end (transcribe + burn).**
  - `pip install faster-whisper` → 1.2.1 (ctranslate2 4.9.1, av 19.0.2).
  - TTS clip generated with `/opt/hatch/bin/tts speak` (2 sentences,
    voice `avocado_v2:MAI_03`): 5.9 s mp3, 66 KB.
  - Transcribed with model `tiny`, CPU, int8: 1 segment, 18 words,
    e.g. `0.00-0.38s Hello,` / `1.44-1.58s short` / `5.34-5.74s up.`
    SRT: `00:00:00,000 --> 00:00:05,740` with the full sentence.
    (Tiny misheard "pot" as "pod" — expected for `tiny`; use `small`/
    `base` for production captions.)
  - Burned the ASS onto a 4 s 1080×1920 fixture video: `captioned.mp4`
    verified with ffprobe (1080×1920, 4.0 s, 2 streams); a frame
    extracted at 2 s and visually inspected shows the caption text
    rendered with the active word highlighted in the accent colour.
  - Two real bugs found and fixed during verification (see the hazard
    notes at the top): the `scripts/calendar.py` stdlib shadowing, and
    the faster-whisper 1.2.1 + PyAV 19 file-path incompatibility
    (worked around with ffmpeg decode → numpy array).

## 3. jdepoix/youtube-transcript-api — competitor transcript gaps ✅ MERGED

- **Repo:** <https://github.com/jdepoix/youtube-transcript-api>
- **Stars (27 Nov 2026):** 8,668 · **License:** MIT (© 2018 Jonas Depoix)
- **Script:** `scripts/transcript_gap.py`
- **What it does in the pipeline:** fetch a competitor video's
  transcript (no API key, no headless browser), compare covered topics
  against the channel's `keywords.md`, output a gap list (topics
  covered / topics missed / hook structure / length + pace). Feeds the
  competitor-tracking function. Read-only research use; never re-upload
  another creator's video or audio.
- **How to run it:**
  ```bash
  python3 scripts/transcript_gap.py --channel channels/<slug> \
      --video VIDEO_ID_OR_URL [--lang en] [--out report.md]
  ```
- **Verification status: VERIFIED (real fetch).**
  - `pip install youtube-transcript-api` → 1.2.5; import OK.
  - First attempt: Blender Foundation's Big Buck Bunny
    (`aqz-KE-bpKQ`) — the library reached YouTube and returned a clean
    error: **"Subtitles are disabled for this video"**. No transcript
    exists for that video, so it cannot be used.
  - Second attempt: "Me at the zoo" (`jNQXAC9IVRw`, the first YouTube
    video): fetched **6 snippets, 18.9 s, 39 words, 123.9 wpm**,
    manual (not auto-generated) English captions. Gap output against a
    3-keyword fixture file: covered **elephants (1 mention)**; missed
    **cooking for one, one pot meals**. Report + JSON written.
  - One parsing fix made during verification: `common.read_keywords()`
    returns template boilerplate verbatim for an unfilled
    `keywords.md`, so the script now prefers the Top 10 table and
    sanitises `read_keywords()` output (drops `{{…}}`, `>`-quotes,
    rubric lines, >60-char lines).

## 4. mutonby/openshorts — Long-to-Shorts repurposing engine ✅ MERGED (adapter)

- **Repo:** <https://github.com/mutonby/openshorts>
- **Stars (27 Nov 2026):** 9,981 · **License:** MIT (© 2024 OpenShorts).
  Note: the `cloud/` directory (billing, managed keys, hosted-service
  infrastructure) is under a separate OpenShorts Commercial License —
  read/modify/self-host for personal or internal use only, do not offer
  it to third parties as a paid/hosted service. The core app is MIT.
  Last commit 26 Nov 2026.
- **Script:** `scripts/repurpose_openshorts.py`
- **What it does in the pipeline:** the repurposing stage. The engine
  itself (studied read-only from a clone): ingest via yt-dlp or upload
  → faster-whisper (or Parakeet on GPU) with word-level timestamps →
  PySceneDetect scene boundaries → Gemini ranks the transcript into
  3–15 viral moments of 15–60 s with virality scores
  (`clip_selection.py`: ~90 s scoring windows, global top-N shortlist,
  clip floor enforced in code, not just in the prompt; silent footage
  falls back to a vision pass) → ffmpeg precise cutting → 9:16
  reframing per scene (TRACK via MediaPipe + YOLOv8 face tracking,
  GENERAL blurred background, SPLIT two-speaker stack, SCREENCAST) →
  captions (faster-whisper, several styles), hook overlays, AI voice
  dubbing (ElevenLabs) → publish via Upload-Post. MCP server + REST API
  + CLI (`pip install openshorts`). Self-hosted needs Docker, 8 GB+ RAM,
  a Gemini key (or a local LLM via `LLM_BASE_URL` for the moment
  picker); ElevenLabs/fal.ai keys only for dubbing/AI-actor features.
  Our system keeps its own ffmpeg clip path as the fallback.
- **How to run it:**
  ```bash
  python3 scripts/repurpose_openshorts.py --channel channels/<slug> \
      --video long.mp4 --segments 12-48,90-130 [--srt captions.srt] \
      [--engine auto|openshorts|ffmpeg]
  python3 scripts/repurpose_openshorts.py --channel channels/<slug> \
      --video long.mp4 --count 3
  ```
  The adapter reports exactly which path ran. The openshorts path is
  used only when a PATH-installed `openshorts` CLI or an
  `OPENSHORTS_API_URL` endpoint exists. It NEVER runs code from a study
  clone; if only a clone exists, it prints the Docker command to run
  instead and falls back to ffmpeg.
- **Verification status: VERIFIED (static study + ffmpeg fallback) /
  UNTESTED (engine end-to-end).**
  - Clone read (README, `clip_selection.py`,
    `docs/architecture/clip-selection.md`, `burned_subtitles.py`,
    `subtitles.py`, LICENSE): engine structure confirmed as above.
  - **The engine CLI `--help` / import was NOT run.** A system
    execution-risk check on the cloned content forbids running, importing
    or installing code from the study clone; the adapter therefore only
    ever invokes a separately PATH-installed `openshorts` CLI or a remote
    API. No end-to-end engine run is claimed.
  - ffmpeg fallback VERIFIED: 4 s fixture video → `--segments 0-2,2-4`
    produced `clip01.mp4` + `clip02.mp4`, each 1080×1920, 2.0 s, plus a
    `manifest.json` recording `engine: ffmpeg`.

## 5. harry0703/MoneyPrinterTurbo — reference architecture (STUDY ONLY)

- **Repo:** <https://github.com/harry0703/MoneyPrinterTurbo>
- **Stars (27 Nov 2026):** 145,960 · **License:** MIT (© 2024 Harry,
  LICENSE file read from the clone)
- **Doc:** this section. **No code was copied into the tree.**
- **What it does:** topic/keyword in → LLM writes script + search terms
  → pulls matching stock clips from Pexels/Pixabay (or uploaded media)
  → TTS voiceover (Edge TTS by default, no key; Azure, ElevenLabs,
  Gemini TTS, Fish Audio, MiniMax, Chatterbox optional) → auto
  subtitles incl. word-by-word pop-up (v1.3.7) → background music →
  ffmpeg/MoviePy render at 1080×1920 / 1920×1080 / 1080×1080.
  Streamlit web UI + FastAPI server (`app/asgi.py`, `app/router.py`) +
  Docker. v1.3.8 (Oct 2026) added configurable concurrency.
- **Parts worth taking (pattern donors, described not copied):**
  - **Subtitle engine** — `app/services/subtitle.py`: lazy-loads
    faster-whisper `large-v3` (CPU, int8) once under a lock, word-level
    mode, `app/utils/subtitle_writer.py` writes the subtitle file.
    Our `scripts/captions.py` follows the same shape (lazy model,
    word timestamps, SRT + karaoke ASS).
  - **Pexels matching** — `app/services/material.py`
    `search_videos_pexels()`: `GET
    https://api.pexels.com/v1/videos/search?...` with the API key from
    config, normalises Pexels/Pixabay/Coverr response fields. Our
    `scripts/broll_pexels.py` follows the same request shape.
  - **API-server pattern** — FastAPI app + router + task queue
    (`app/services/task.py`, `generation_progress.py`) for long-running
    generation jobs; worth copying if this system ever grows a server.
- **Do NOT adopt:** the bundled `resource/songs` background music.
  The repo's own README warns verbatim: "The current project includes
  some default music from YouTube videos. If there are copyright
  issues, please delete them." Our system keeps original AI-image
  visuals and no bundled music. Stock footage is a style choice, not a
  requirement — our default stays original AI images.
- **Needs if ever run:** a free Pexels key + an LLM key for scripting
  (or local Ollama).
- **Verification status: STUDIED (read-only clone).** README-en,
  `app/services/subtitle.py`, `app/services/material.py`,
  `app/services/bgm.py` and the `resource/songs` warning were read.
  Nothing was installed or executed.

## 6. Zulko/moviepy — optional assembly layer (pip library only)

- **Repo:** <https://github.com/Zulko/moviepy>
- **Stars (27 Nov 2026):** 15,222 (confirmed on the repo page, which
  also shows default branch `master`, 1,532 commits)
- **License finding (verified 27 Nov 2026):** there is **no file named
  `LICENSE` at the repo root** — a raw fetch of
  `raw.githubusercontent.com/Zulko/moviepy/master/LICENSE` returns
  **HTTP 404**. The license file at the root is **`LICENCE.txt`**
  (British spelling), and its full text IS the MIT License
  ("The MIT License (MIT)", "Copyright (c) 2015 Zulko"), corroborated
  by the repo page's "License: MIT License (MIT)" badge and the README
  ("released under the MIT licence"). So: **MIT confirmed, but not
  under the filename `LICENSE`. Per the merge rule, do NOT vendor
  moviepy code; pip-install only.**
- **What it does in the pipeline:** optional higher-level assembly
  layer (cuts, compositing, text, effects) for places where raw ffmpeg
  commands get unwieldy. Our system uses ffmpeg directly; MoviePy is
  the optional layer, pip library only, no vendored code. MoneyPrinter
  Turbo already renders through it.
- **Verification status: LICENSE CHECKED (see above).** No code
  vendored, nothing installed for this merge.

## 7. Backup voices (config options only — default voice unchanged)

The default voice stays the TTS CLI default (`avocado_v2:MAI_03`).
These are fallbacks, selectable per channel in `channel.yaml`
(`voice.backup`, commented block in the template). None of them is the
default, and none was wired into the build scripts.

### Kokoro TTS — Apache-2.0

- **Repo:** <https://github.com/hexgrad/Kokoro> · **Stars:** 10,407 ·
  **License:** Apache-2.0, code + weights.
- **What it is:** 82M parameters, CPU-friendly (~2.5× realtime on plain
  CPU), 54 voices across 8 languages (EN, ES, FR, DE, IT, PT, JA, ZH,
  HI), no revenue caps. Best backup voice if the TTS CLI is ever
  unavailable. Also available as Kokoro-FastAPI (OpenAI-compatible API,
  voice blending).
- **Verification status: VERIFIED (install + import).**
  `pip install kokoro` → 0.9.4 (torch 2.15.0, transformers 5.24.1,
  misaki 0.9.4, phonemizer-fork 3.3.2, spacy 3.8.18);
  `import kokoro` OK and `KPipeline` importable. The install took
  ~21 minutes (large torch/CUDA dependency tree, flaky network).
  No voice synthesis was run — that downloads the voice/model weights
  on first use, which was not attempted in this session.

### edge-tts — LGPLv3 (record the license correctly)

- **Repo:** <https://github.com/rany2/edge-tts> · **Stars:** 12,660 ·
  **License: LGPLv3.** The installed package's LICENSE file states
  verbatim: "The MIT license is used for
  `src/edge_tts/srt_composer.py` only. All remaining files are licensed
  under the LGPLv3." (Also confirmed in the installed
  `edge-tts-7.3.1.dist-info/METADATA`: `License :: OSI Approved ::
  GNU Lesser General Public License v3 (LGPLv3)`.) Commonly mislabelled
  "MIT" — it is not. LGPLv3 is fine for our use: use unmodified as a
  library/CLI, no obligation to open our code.
- **What it is:** drives Microsoft Edge's online TTS from Python with
  **no API key** and dozens of voices. Also MoneyPrinterTurbo's default
  voice engine.
- **Verification status: VERIFIED (install + import).**
  `pip install edge-tts` → 7.3.1; `import edge_tts` OK; the venv
  `edge-tts` CLI binary is present.

### Piper — GPL-3.0 (separate process / CLI only)

- **Repo:** <https://github.com/OHF-Voice/piper1-gpl> · **Stars:** 6,424 ·
  **License:** GPL-3.0. **Constraint: use as a separate process/CLI
  only; never link its code into this codebase.**
- **What it is:** fast local neural TTS, tiny per-voice ONNX models
  (runs on a Raspberry Pi), dozens of languages. Good for fully offline
  narration. Voices are separate ONNX model downloads (`piper` needs a
  `-m MODEL` voice file; none was downloaded here).
- **Verification status: VERIFIED (install + import + CLI).**
  `pip install piper-tts` → 1.8.0; `import piper` OK; the venv `piper`
  binary runs (`piper --help` shows the model/speaker CLI). No voice
  synthesis was run (no voice model file in session).

## 8. flack0x/trendspyg — Google Trends wrapper ✅ MERGED

- **Repo:** <https://github.com/flack0x/trendspyg>
- **Stars (27 Nov 2026):** 70 · **License:** MIT (PyPI)
- **Script:** `scripts/trends_google.py`
- **What it does in the pipeline:** the trend-radar function's second
  signal (vidIQ stays primary): trending now, interest over time,
  related queries, interest by region, YouTube search interest
  (`gprop=youtube`). v1.9.0 (Oct 2026). Opt-in local SQLite history
  archive available.
- **How to run it:**
  ```bash
  python3 scripts/trends_google.py --mode interest --keywords "cooking for one" --geo US
  python3 scripts/trends_google.py --mode youtube --keywords "how to pray" --geo US
  python3 scripts/trends_google.py --mode compare --keywords "a,b" --geo US
  python3 scripts/trends_google.py --mode related --keywords "cooking for one" --geo US
  python3 scripts/trends_google.py --mode trending --geo US
  ```
- **Verification status: VERIFIED (trending RSS) / UNTESTED (Explore
  interest) — with a real API correction found during verification.**
  - `pip install trendspyg` → 1.9.0; import OK.
  - **Correction:** the shortlist's "pytrends-compatible `TrendReq`"
    does NOT exist at the top level of 1.9.0
    (`ImportError: cannot import name 'TrendReq' from 'trendspyg'`).
    The native API is `download_google_trends_interest_over_time`,
    `download_google_trends_explore`, `download_google_trends_comparison`
    and `download_google_trends_rss`; a pytrends-compatible `TrendReq`
    exists only at `trendspyg.compat.TrendReq` (needs pandas). The
    script was rewritten to the native API.
  - **Trending VERIFIED:** `--mode trending --geo US` returned 10 real
    topics, e.g. "gta vi pc port" (traffic 1000+), "parker washington",
    "canelo álvarez", "nasdaq composite", published 27 Nov 2026.
    (One fix made: RSS trend dicts use the key `trend`, not `title`.)
  - **Interest over time UNTESTED in this session:** with
    `engine="http"` (direct requests, never starts Chrome) the call
    fails deterministically with
    `DownloadError: Direct Google Trends request failed (ProxyError)`
    — the sandbox proxy refuses the direct Explore request. The
    `browser`/`auto` engines drive Chrome, and no Chrome is installed
    in this VM, so they cannot run here either. On a normal machine,
    `--engine auto` should work. No interest numbers are claimed.

## 9. NaufalRizqullah/opensource-clipping — karaoke renderer (parts donor)

- **Repo:** <https://github.com/NaufalRizqullah/opensource-clipping>
- **Stars (27 Nov 2026):** 549 · **License:** MIT (© 2026 Muhammad
  Naufal Rizqullah, LICENSE file read from the clone)
- **What it does:** long-form → cinematic short clips with AI
  highlights, karaoke subtitles, auto-thumbnails. Faster-Whisper
  (large-v3) word-level transcription; Gemini / NVIDIA NIM / self-hosted
  vLLM content curation; MediaPipe BlazeFace face tracking with smooth
  pan / deadzone / anti-jitter; 3 s cinematic teaser hook; **karaoke
  `.ASS` subtitles (word-by-word highlighted, Alex Hormozi / Veed
  style)**; kinetic typography with bounce/stagger animations and a
  dual-font system; contextual Pexels B-roll with crossfade + Ken Burns
  (Hybrid / Split-Screen / Camera-Switch); Pyannote speaker diarization
  with podcast split-screen and camera-switch; auto YouTube uploader
  with scheduling; AI voice-over via Gemini script + edge-tts.
- **Parts donor for:** `scripts/captions.py` (the karaoke ASS pattern:
  `clipping/studio/subtitles.py` `buat_file_ass` builds per-word
  `{\kf}`-timed Dialogue events — our ASS writer follows the same
  shape with original code) and `scripts/repurpose_openshorts.py`
  (clip-selection logic: AI shortlist → hook → segment trimming).
  Do not vendor blindly: small community (549 stars), treat as a parts
  donor, not a dependency.
- **Needs if ever run:** Python 3.10+, ffmpeg, a Gemini key (or vLLM),
  optional Pexels key and HuggingFace token (Pyannote).
- **Verification status: STUDIED (read-only clone).** README,
  `clipping/studio/subtitles.py`, `clipping/studio/typography.py`,
  `clipping/engine.py` and the LICENSE were read. Nothing was installed
  or executed.

## 10. Pexels API — optional B-roll source ✅ MERGED (client only)

- **API:** <https://www.pexels.com/api> (free key) · **Reference
  implementation:** `anaskld/pexels-video-downloader` (7 stars, MIT) —
  reference only, not a dependency.
- **Script:** `scripts/broll_pexels.py`
- **What it does in the pipeline:** minimal REST client that fetches
  stock video URLs for a scene query. Optional B-roll only — the system
  default stays original AI images. Free tier ~200 requests/hour,
  20,000/month.
- **How to run it:**
  ```bash
  PEXELS_API_KEY=<key> python3 scripts/broll_pexels.py \
      --query "mountain lake" [--per-page 5] [--out broll.json]
  ```
  The key comes from the `PEXELS_API_KEY` environment variable only and
  is never hard-coded or written to any file.
- **Verification status: VERIFIED (no-key error path) / UNTESTED (live).**
  - No-key run: exit 2 with a clean error naming the missing env var,
    the key URL, and the exact command to run.
  - **Live fetching UNTESTED:** no Pexels key exists in this session.

## 11. yt-dlp — research use only (DOCUMENTED, no module built)

- **Repo:** <https://github.com/yt-dlp/yt-dlp> · **Stars (27 Nov 2026):**
  211,150 · **License:** The Unlicense (public domain).
- **What it is for here, and the hard line:** subtitles/metadata for
  research, and clipping the channel's **OWN** long videos for
  repurposing. **Never download and re-upload other creators' videos
  or audio.** No download module was built on purpose.
- **Verification status: DOCUMENTED ONLY.** Not installed, not run.

---

## Skipped pieces (and why)

| Piece | Why skipped |
|---|---|
| `RayVentura/ShortGPT` (8,214★, MIT) | Dormant ~21 months (last commit 10 Feb 2025). MoneyPrinterTurbo superseded it. Read-only reference at most. |
| `SamurAIGPT/AI-Youtube-Shorts-Generator` | Repo not found via the GitHub API on 27 Nov 2026 (renamed, deleted, or private). Do not rely on it. |
| Original Coqui TTS | Dead since Feb 2024. The maintained fork (`idiap/coqui-ai-TTS`, MPL-2.0) uses XTTS v2 weights under the non-commercial Coqui Public Model License — not recommended for a monetized channel. |
| `FujiwaraChoki/MoneyPrinterV2` (32,600★) | **AGPL-3.0 — reference only, NEVER merge its code.** Merging into a hosted/closed system triggers copyleft (source of the network service must be shared). Upload-flow reference only. |
| `GeneralMills/pytrends` (3,730★) | **Confirmed archived.** Replaced by trendspyg (§8). Alternatives if trendspyg ever fails: `pytrends-next`, `trendscale`, `pytrends-reliable` (all Oct–Nov 2026 releases). |
| Remotion / `short-video-maker` | TypeScript programmatic video; the community wrapper is dormant since June 2025; a Python-first system doesn't need it. |
| Thumbnail generation libraries | Not added. The system already has a proven Pillow design system; the missing piece is scoring, and vidIQ's `score_thumbnail` (already connected) covers it. |

Also noted, not picked: Kinocut (ffmpeg-wrapper MCP/CLI) and
OpenMontage (agent video studio) — promising but young/small; revisit
if the ffmpeg layer ever needs guardrails. Noted, not picked as a
dependency: `SaarD00/AI-Youtube-Shorts-Generator` (283★, MIT, Gemini
script + Edge-TTS + dynamic ffmpeg editing) — good codebase to study
for the Short builder; needs a Gemini key.

---

## License hygiene summary

- **Free to merge:** MIT, Apache-2.0, The Unlicense
  (MoneyPrinterTurbo, faster-whisper, youtube-transcript-api,
  openshorts core, opensource-clipping, google-api-python-client,
  Kokoro, trendspyg, yt-dlp). Attribution where required.
- **LGPLv3 (`edge-tts`):** use unmodified as a library/CLI — no
  obligation to open our code. Record the license correctly (MIT only
  for `src/edge_tts/srt_composer.py`).
- **GPL-3.0 (`Piper`):** separate process/CLI only; don't link its code
  into a closed codebase.
- **AGPL-3.0 (`MoneyPrinterV2`):** reference only — do not merge code.
- **Never vendor code whose license you could not confirm**
  (moviepy: MIT confirmed via `LICENCE.txt`, still pip-only, no
  vendored code).
- **Never:** bots, re-upload tools, or anything against YouTube ToS.
  yt-dlp is research + own-content only; MoneyPrinterTurbo's bundled
  `resource/songs` music is never adopted (copyright risk, repo's own
  warning).
