# SYSTEM.md — Operations Manual

The full operations manual for the YouTube faceless channel automation
system. Read [README.md](README.md) first for the overview and honest
limits. This file is the working reference: pipeline, rules, checklists,
scripts, and where each of the 12 advanced functions plugs in.

## 0. Principles

1. **Channel-agnostic.** No channel name, niche, voice, colour, playlist,
   or URL is hard-coded anywhere in the system. Everything channel-specific
   lives in `channels/<slug>/channel.yaml`. Neutral defaults are slate
   `#1F2937` + amber `#F59E0B`.
   (One labelled brand preset example exists in README.md; it is not a
   default and is not repeated here.)
2. **No invented metrics.** Only cite volume, competition, KD, or CPC that
   a live source actually returned. No verified volume = NO-GO.
3. **Research tools only for vidIQ.** vidIQ CANNOT upload or publish.
   Do NOT use vidIQ generate tools (generate titles / scripts / thumbnails
   need approval + credits — forbidden). Research tools only.
4. **Publish is API-FIRST, browser as fallback.** Default route is the
   YouTube Data API v3 (`scripts/publish_api.py`, `publishing.publish_via:
   api-first` in channel.yaml): upload private-first with `publishAt`,
   then flip to public after the checks pass. Browser publish (YouTube
   Studio, docs/publish-runbook.md) remains the fallback — use it when
   the API route is unavailable or the video needs a manual copyright
   check in Studio. Either route needs the same approval, the same
   copyright check ("No issues found"), and the same close-the-tab rule
   for browser work. Live API upload is untested as of 27 Nov 2026 (no
   OAuth credentials in session); the first live API publish must be a
   supervised, human-approved run. Quota: 100 uploads/day per project
   (Google Quota Calculator, 2026-10-15 page), NOT the old ~6/day rule.
5. **Postiz is promotion only.** Zero integrations connected in this
   session (see README.md). Do not plan a publish step on Postiz.
6. **Verify every output.** ffprobe (duration, resolution, audio present)
   + frame readability checks after every build. A build that was not
   verified is not done.
7. **Missed days are skipped, never doubled.** The cadence protects
   quality; doubling a missed day burns out the queue.
8. **One video per keyword cluster.** A cluster gets one video; the next
   video targets the next cluster, not a rewording of the same one.

## 1. Directory layout

```
youtube-faceless-automation/
  README.md
  SYSTEM.md
  docs/
    launch-checklist.md
    keyword-research.md
    seo-playbook.md
    publish-runbook.md
    virality-loop.md
    advanced-functions.md
    github-integrations.md
  jobs/
    daily-production.md
    sunday-review.md
    weekly-trend-radar.md
    weekly-health-dashboard.md
    api-publish.md
  channels/
    _template/channel.yaml     # copy per channel; never edit in place for a live channel
    <slug>/
      channel.yaml
      videos/
        NNN-<slug>/
          script.md
          scenes.yaml
          voice/c1.mp3 ... cN.mp3
          images/scene1.webp ... sceneN.webp
          video.mp4
          thumbnail.jpg
          upload-sheet.md
          verify.log
          frames/
      keywords.md              # keyword queue: top 10 + 15 long-tails + build order
      calendar.md              # 30-day calendar (generated, see §7.9)
      health/                  # weekly health reports (see §7.10)
      trends/                  # weekly trend reports (see §7.1)
      competitors/             # competitor tracking notes (see §7.2)
  scripts/
    build_short.py  build_long.py  build_thumbnail.py  make_voice.py
    verify_video.py  new_video.py  quality_gates.py  seo_pack.py
    trend_radar.py  competitor_watch.py  ab_test.py  retention_loop.py
    repurpose.py  dub.py  batch_produce.py  alerts.py  calendar_plan.py
    health_dashboard.py
    publish_api.py  captions.py  transcript_gap.py
    repurpose_openshorts.py  trends_google.py  broll_pexels.py
    requirements-github.txt
```

`templates/` has two layers — do not merge them:
- **Human templates (`.md`)**: `upload-sheet.md`, `script-short.md`,
  `script-long.md`, `ab-test-log.md`, `weekly-report.md`,
  `clip-upload-sheet.md`. The operator reads and edits these; they use
  lowercase `{{placeholders}}`.
- **Machine scaffolds (`.tpl`)**: `script.md.tpl`, `scenes.yaml.tpl`,
  `upload-sheet.md.tpl`. `new_video.py` copies these when it creates a
  package; they use UPPERCASE `{{PLACEHOLDERS}}`. Edit a `.tpl` only if
  you also check what `new_video.py` substitutes — a renamed
  placeholder breaks package creation. Keep the two layers in sync
  when the package layout changes.

Video package layout (exact — every video uses it):

```
channels/<slug>/videos/NNN-<slug>/
  script.md          # full script, scene by scene
  scenes.yaml        # scene list: timing, voice file, image, on-screen text
  voice/c1.mp3 ...   # one TTS clip per scene, never one long file
  images/scene1.webp ...
  video.mp4          # assembled output
  thumbnail.jpg      # 1280x720
  upload-sheet.md    # title, description, tags, playlist, settings — copy into Studio
  verify.log         # ffprobe output + frame-check results for this video
  frames/            # sampled frames for the readability check
```

Numbering: `NNN` is a zero-padded sequence per channel (`001`, `002`, …),
in build order. The slug after the number is the keyword slug.

## 2. Channel config — `channels/<slug>/channel.yaml`

Copy `channels/_template/channel.yaml`. Fill in every section:

| Section | Contents |
| --- | --- |
| `channel` | name, handle, niche, topic, language, country, audience, demo (the template also carries a `slug` field — the filesystem slug used in `channels/<slug>/` paths) |
| `voice` | id, speed, language |
| `brand` | primary, accent, background, text, font_bold, font_regular |
| `cadence` | shorts_per_week, longs_per_week, production_day, review_day |
| `playlists` | list of name + description |
| `upload_defaults` | audience, language, visibility, category, license |
| `publishing` | approve_before_publish, copyright_check_required, close_tab_after_publish, publish_via: `api-first` (browser remains the fallback) |
| `youtube_api` | client_secrets_file, token_file, privacy_default: `private`, publish_mode: `api-first`, quota_notes |
| `seo` | default_hashtags, subscribe_cta, channel_tag |
| `competitors` | list of name / handle_or_id / url |
| `second_language` | enabled, language, voice_id |
| `ab_test` | title_variants: 3, thumbnail_variants: 2 |
| `alerts` | velocity_multiplier: 2.0, window_days: 7 |
| `repurpose` | clips_per_long: 3, caption_style: burned-in |
| `batch` | week_queue shorts: 3, longs: 2 |

Defaults: voice `avocado_v2:MAI_03`, speed 100; brand slate `#1F2937` +
amber `#F59E0B`; `publish_via` is `api-first` (YouTube Data API v3) with
`youtube-studio-browser` as the fallback; `youtube_api.privacy_default`
is `private`.
Change a value only in that channel's own `channel.yaml`.

## 3. Weekly rhythm

| Day | Work |
| --- | --- |
| Monday | Publish Long |
| Tuesday | Production day — build the week's queue (batch mode, §7.7) |
| Wednesday | Publish Short |
| Thursday | Publish Long |
| Friday | Publish Short |
| Saturday | Publish Short |
| Sunday | 15-minute review (§8) |

Default cadence from the template: 3 Shorts + 2 Longs per week.
Batch config (`batch.week_queue`) is 3 Shorts + 2 Longs per production
run; the calendar (§7.9) is the source of truth for which videos are due.
Missed days are skipped, never doubled.

## 4. The 9-stage pipeline

Each stage lists inputs, steps, outputs, and checks. Do not skip a check.

### Stage 1 — Keyword

- **Inputs:** `channels/<slug>/channel.yaml` (niche, topic, language,
  country), `channels/<slug>/keywords.md` (queue).
- **Steps:** See [docs/keyword-research.md](docs/keyword-research.md).
  Seed expansion → live SERP check → vidIQ research (keyword score,
  related keywords, questions mode where useful) → pick the lowest
  competition with verified volume → assign it to the next video slot.
- **Outputs:** one chosen keyword + cluster, recorded in `keywords.md`
  with its verified volume / competition / overall (or marked NO-GO).
- **Checks:** volume was actually returned (no verified volume = NO-GO);
  competition is the lowest available with real volume; one video per
  cluster; no invented numbers anywhere in the record.
- **Advanced plug-in:** §7.1 Trend radar (weekly, feeds new keywords
  into the queue) and §7.2 Competitor tracking (flags gaps).

### Stage 2 — Script

- **Inputs:** chosen keyword + cluster, retention lessons from §7.4,
  title variants from §7.3 (draft titles inform the hook).
- **Steps:** Hook in the first 3 seconds (question, surprise, or promise
  that names the keyword). Then the body: one idea per scene, in order.
  Shorts: 5 scenes × ~10 s, 45–60 s total. Longs: 8–10 min, scenes of
  30–60 s each, with a mid-video re-hook. End with a single call to
  action (subscribe / watch the next video in the playlist).
  Write the script to `script.md` and the scene plan to `scenes.yaml`
  (per-scene: narration text, on-screen text, image brief, duration).
- **Outputs:** `script.md`, `scenes.yaml`.
- **Checks:** hook names the keyword in the first 3 seconds; script
  length fits the format (Short 45–60 s spoken, Long 8–10 min);
  every claim is either a verified fact or cut; no face is required or
  implied on screen. Run quality gates (§7.11) before voice.
- **Advanced plug-ins:** §7.4 Retention loop (lessons in), §7.11 Quality
  gates (pre-flight before assembly), §7.6 Multi-language (dub only
  from a passed script — never translate a failed script).

### Stage 3 — Voice

- **Inputs:** `scenes.yaml`, `channel.yaml` voice section.
- **Steps:** One TTS call per scene — never one long file:
  `python3 scripts/make_voice.py --channel channels/<slug> --video NNN-<slug>`
  which calls, per scene, the channel's TTS engine (see below).
  Inside Muse the default engine is the Muse TTS CLI:
  `/opt/hatch/bin/tts speak --voice <id> --language <lang> --speed <n> --output voice/cN.mp3 --text "<scene text>"`
  Defaults: voice `avocado_v2:MAI_03`, speed 100. Voice id / speed /
  language come from `channel.yaml`, not from memory.
  **Outside Muse** the engine defaults to edge-tts (free, no key):
  set `voice.engine` in `channel.yaml`, or `--engine edge-tts`, or
  `YFA_TTS_ENGINE=edge-tts`. Engines: muse | edge-tts | kokoro |
  piper — see `scripts/common.py` (`resolve_tts_engine`,
  `synthesize_speech`) and `standalone/SETUP.md`. Voice ids are
  engine-specific (Muse id, Edge voice name, Kokoro voice id, or a
  Piper .onnx model path).
- **Outputs:** `voice/c1.mp3` … `voice/cN.mp3`.
- **Checks:** every scene has a clip; each clip's duration fits its
  scene (±2 s tolerance — re-record or re-time the scene if not);
  audio is present and audible (ffprobe + listen to the first seconds
  of at least one clip per video).
- **Advanced plug-in:** §7.6 Dubbing reuses this stage with the second
  language + voice from config.

### Stage 4 — Visuals

- **Inputs:** `scenes.yaml` image briefs, `channel.yaml` brand section.
- **Steps:** One still image per scene (`images/sceneN.webp`), sized for
  the format (Shorts 1080×1920, Longs 1920×1080). No face on screen —
  hands, food, objects, rooms, text cards, motion backgrounds only.
  On-screen text is burned in at assembly (Stage 5), not baked into
  the source image, so text can be fixed without re-sourcing the image.
- **Outputs:** `images/sceneN.webp` for every scene.
- **Checks:** every scene has an image; dimensions match the format;
  human visual pass: no face visible, text (if any in the image) is
  readable, image matches the scene's narration. Automated face
  detection is NOT available — the human pass is mandatory (§7.11).

### Stage 5 — Assembly

- **Inputs:** `scenes.yaml`, `voice/cN.mp3`, `images/sceneN.webp`,
  `channel.yaml` brand section.
- **Steps:**
  - Shorts: `python3 scripts/build_short.py --channel channels/<slug> --video NNN-<slug>`
  - Longs: `python3 scripts/build_long.py --channel channels/<slug> --video NNN-<slug>`
  - ffmpeg zoompan assembly, drawtext boxes (brand colours + fonts from
    config), fade in/out, audio mixed with adelay+amix, faststart.
  - Optional captions (word-level, karaoke style — the Shorts standard):
    `python3 scripts/captions.py --channel channels/<slug> transcribe --audio narration.mp3`
    produces word-level SRT + karaoke ASS + `words.json` (faster-whisper,
    local, no key), and `... burn --video video.mp4 --captions captions.ass`
    burns them in with ffmpeg. Brand colours come from `channel.yaml`.
    Verified hazard: faster-whisper 1.2.1 + PyAV 19.0.2 are incompatible
    on file paths — `scripts/captions.py` works around it with ffmpeg
    decode → numpy array. See docs/github-integrations.md §2.
- **Outputs:** `video.mp4`.
- **Checks (mandatory):** `python3 scripts/verify_video.py --channel channels/<slug> --video NNN-<slug>`
  writes `verify.log` and samples `frames/`. ffprobe must confirm:
  duration in range (Short 45–60 s; Long 8–10 min), resolution
  (Short 1080×1920; Long 1920×1080), 30 fps, audio stream present.
  Frame readability check: sampled frames are legible at a glance
  (text not cut off, not too small, contrast holds). If any check
  fails, fix and re-run — do not publish an unverified build.

### Stage 6 — Thumbnail

- **Inputs:** `video.mp4` (or a chosen frame), `channel.yaml` brand
  section, title variants from §7.3.
- **Steps:** `python3 scripts/build_thumbnail.py --channel channels/<slug> --video NNN-<slug> --variant A`
  (and `--variant B` for the second A/B variant). Pillow 1280×720,
  brand colours from config, at most 3–4 words, high contrast, one
  clear subject. The thumbnail must be readable at small size.
- **Outputs:** `thumbnail.jpg` (winner) + variant file(s) for the A/B log.
- **Checks:** 1280×720 exactly; text readable in a small preview;
  no face; matches the video's promise (no clickbait the video does
  not deliver). Score both variants with vidIQ score thumbnail (§7.3)
  and log the scores.
- **Advanced plug-in:** §7.3 A/B testing (2 variants, scored, winner logged).

### Stage 7 — SEO

- **Inputs:** keyword + cluster, `channel.yaml` seo section,
  related questions from keyword research.
- **Steps:** See [docs/seo-playbook.md](docs/seo-playbook.md).
  Title keyword-first, max 100 chars. Description: hook + steps +
  subscribe CTA + hashtags. 10 tags. Playlist assignment. End screens
  / cards pointing to the next video in the cluster or playlist.
  `python3 scripts/seo_pack.py --channel channels/<slug> --video NNN-<slug>`
  generates the draft pack; a human reviews it before it is written
  to the upload sheet.
- **Outputs:** `upload-sheet.md` (title, description, tags, playlist,
  settings — the exact text to paste into YouTube Studio).
- **Checks:** title ≤100 chars and keyword-first; description follows
  the structure; tags are 10, relevant, no invented terms; playlist
  exists in `channel.yaml`; end-screen target exists.
- **Advanced plug-ins:** §7.3 A/B titles (3 variants scored),
  §7.12 SEO auto-pack (generates the draft).

### Stage 8 — Publish

- **Inputs:** `video.mp4`, `thumbnail.jpg`, `upload-sheet.md`, approval.
- **Steps:** Exact steps in [docs/publish-runbook.md](docs/publish-runbook.md).
  API-FIRST: `python3 scripts/publish_api.py --channel channels/<slug>
  --video video.mp4 --title ... --description ... [--thumbnail ...]
  [--playlist-id ...] [--captions ...] [--publish-at ...]` uploads
  private-first (privacyStatus=private + publishAt for scheduling),
  then `videos.update` flips it to public after the checks pass.
  Audience "Not made for kids" (or per `upload_defaults`), language,
  visibility, category, licence from `channel.yaml`. Always `--dry-run`
  first on a new channel, and `--check-setup` before any live run.
  Browser fallback: YouTube Studio, per the runbook, when the API
  route is unavailable. The copyright check must say "No issues found"
  before any video goes public.
- **Outputs:** live URL, recorded in the video package / calendar.
- **Checks:** user approved this video before publish; copyright check
  passed; title / description / thumbnail on the live video match the
  upload sheet; close the browser tab when done (browser route).
- **Automation boundary:** the API module performs the upload only on
  an approved, human-run command; it never self-schedules and never
  publishes without approval. vidIQ cannot publish; Postiz has zero
  integrations connected in this session.

### Stage 9 — Review

- **Inputs:** vidIQ channel + video analytics, `calendar.md`, the
  week's publish log.
- **Steps:** Sunday 15-minute review (agenda in §8 and
  [docs/virality-loop.md](docs/virality-loop.md)). Compare each video
  against the channel average. Double the winner: follow-up video,
  part 2, or same-format repeat in the next queue. Cut or fix what
  underperformed, using retention lessons (§7.4). Update the keyword
  queue and the next 30-day calendar.
- **Outputs:** review note (best / worst video, next actions), updated
  `keywords.md` + `calendar.md`.
- **Checks:** numbers come from vidIQ analytics only — no invented
  figures; every next action names an owner (the operator) and a date.
- **Advanced plug-ins:** §7.4 Retention loop, §7.8 Performance alerts,
  §7.10 Health dashboard (the weekly report that feeds this review).

## 5. Video specs (reference)

| | Short | Long |
| --- | --- | --- |
| Resolution | 1080×1920 | 1920×1080 |
| Frame rate | 30 fps | 30 fps |
| Length | 45–60 s | 8–10 min |
| Scenes | 5 × ~10 s | 30–60 s each |
| Thumbnail | 1280×720 Pillow | 1280×720 Pillow |
| Assembly | ffmpeg zoompan, drawtext, fade in/out, adelay+amix, faststart | same |
| Verify | ffprobe + frames | ffprobe + frames |

Tooling verified: ffmpeg 8.1.2, PIL 10.2.0, python3 + yaml.
TTS: `/opt/hatch/bin/tts speak --voice <id> --language <lang> --speed <n> --output <file> --text "<text>"`.

## 6. Scripts

Reference by these exact names and CLI-style usage. The names are the
contract the script implementations in `scripts/` are built against.

| Script | Used by | Example |
| --- | --- | --- |
| `scripts/new_video.py` | Stage 1→2 setup | `python3 scripts/new_video.py --channel channels/<slug> --type short --keyword "<keyword>"` |
| `scripts/make_voice.py` | Stage 3 | `python3 scripts/make_voice.py --channel channels/<slug> --video NNN-<slug>` |
| `scripts/build_short.py` | Stage 5 (Short) | `python3 scripts/build_short.py --channel channels/<slug> --video NNN-<slug>` |
| `scripts/build_long.py` | Stage 5 (Long) | `python3 scripts/build_long.py --channel channels/<slug> --video NNN-<slug>` |
| `scripts/build_thumbnail.py` | Stage 6 | `python3 scripts/build_thumbnail.py --channel channels/<slug> --video NNN-<slug> --variant A` |
| `scripts/verify_video.py` | Stage 5 checks | `python3 scripts/verify_video.py --channel channels/<slug> --video NNN-<slug>` |
| `scripts/quality_gates.py` | §7.11 | `python3 scripts/quality_gates.py --channel channels/<slug> --video NNN-<slug>` |
| `scripts/seo_pack.py` | §7.12 / Stage 7 | `python3 scripts/seo_pack.py --channel channels/<slug> --video NNN-<slug>` |
| `scripts/trend_radar.py` | §7.1 | `python3 scripts/trend_radar.py --channel channels/demo-cooking` |
| `scripts/competitor_watch.py` | §7.2 | `python3 scripts/competitor_watch.py --channel channels/<slug>` |
| `scripts/ab_test.py` | §7.3 | `python3 scripts/ab_test.py --channel channels/<slug> --video NNN-<slug>` |
| `scripts/retention_loop.py` | §7.4 | `python3 scripts/retention_loop.py --channel channels/<slug>` |
| `scripts/repurpose.py` | §7.5 | `python3 scripts/repurpose.py --channel channels/<slug> --video NNN-<slug> --clips 3` |
| `scripts/dub.py` | §7.6 | `python3 scripts/dub.py --channel channels/<slug> --video NNN-<slug> --language <code>` |
| `scripts/batch_produce.py` | §7.7 | `python3 scripts/batch_produce.py --channel channels/<slug> --week <YYYY-Www>` |
| `scripts/alerts.py` | §7.8 | `python3 scripts/alerts.py --channel channels/<slug>` |
| `scripts/calendar_plan.py` | §7.9 | `python3 scripts/calendar_plan.py --channel channels/<slug> --days 30` |
| `scripts/health_dashboard.py` | §7.10 | `python3 scripts/health_dashboard.py --channel channels/<slug>` |
| `scripts/publish_api.py` | Stage 8 | `python3 scripts/publish_api.py --channel channels/<slug> --check-setup` (then `--dry-run`, then live — see docs/publish-runbook.md) |
| `scripts/captions.py` | Stage 5 | `python3 scripts/captions.py --channel channels/<slug> transcribe --audio narration.mp3` |
| `scripts/transcript_gap.py` | §7.2 | `python3 scripts/transcript_gap.py --channel channels/<slug> --video <competitor VIDEO_ID>` |
| `scripts/repurpose_openshorts.py` | §7.5 | `python3 scripts/repurpose_openshorts.py --channel channels/<slug> --video <long.mp4> --count 3` |
| `scripts/trends_google.py` | §7.1 | `python3 scripts/trends_google.py --mode trending --geo US` |
| `scripts/broll_pexels.py` | Stage 4 | `PEXELS_API_KEY=<key> python3 scripts/broll_pexels.py --query "<scene>"` |

Every script reads `channel.yaml` for its channel-specific values and
writes its outputs into that channel's directory. No script hard-codes a
channel name, niche, voice, or brand.

## 7. The 12 advanced functions — where each plugs in

Full detail per function: [docs/advanced-functions.md](docs/advanced-functions.md).
Summary of the wiring — stage, inputs/outputs, cadence:

### 7.1 Trend and outlier radar

- **Plugs into:** Stage 1 (Keyword) — feeds rising topics into the queue.
- **Reads:** `channel.yaml` (niche, topic, competitors); vidIQ outliers +
  trending videos per niche.
- **Writes:** `channels/<slug>/trends/<YYYY-Www>-trend-report.md`; new
  candidate keywords appended to `keywords.md` (marked "trend — verify
  volume before use").
- **Runs:** weekly. `python3 scripts/trend_radar.py --channel channels/<slug>`
- **Cadence:** weekly, before Tuesday production. See `jobs/weekly-trend-radar.md`.

### 7.2 Competitor tracking

- **Plugs into:** Stage 1 (Keyword) — flags gaps; Stage 9 (Review) —
  explains what competitors did that week.
- **Reads:** `channel.yaml` competitors list; competitor channels' new
  uploads, titles, topics.
- **Writes:** `channels/<slug>/competitors/<YYYY-Www>.md` — new uploads,
  topics the channel has not covered (gap list), topics to avoid
  duplicating without a new angle.
- **Transcript gaps feed this section:**
  `python3 scripts/transcript_gap.py --channel channels/<slug> --video
  <competitor VIDEO_ID>` fetches the transcript (no API key) and writes
  `<video-id>-gap.md` + `.json` (topics covered / missed / hook / pace)
  into `channels/<slug>/competitors/`. Verified quirk: Big Buck Bunny
  (`aqz-KE-bpKQ`) has subtitles disabled, so it returns no transcript;
  "Me at the zoo" (`jNQXAC9IVRw`) works.
- **Runs:** weekly. `python3 scripts/competitor_watch.py --channel channels/<slug>`
- **Cadence:** weekly, alongside the trend radar.

### 7.3 A/B title and thumbnail testing

- **Plugs into:** Stage 2 (draft titles inform the hook), Stage 6
  (thumbnail variants), Stage 7 (title choice).
- **Reads:** `upload-sheet.md` draft title, thumbnail variants, vidIQ
  score title / score thumbnail results.
- **Writes:** A/B log in the video package (`ab-test.md`): 3 title
  variants + scores, 2 thumbnail variants + scores, winner with
  evidence, losers kept on record.
- **Runs:** per video, before publish. `python3 scripts/ab_test.py --channel channels/<slug> --video NNN-<slug>`
- **Cadence:** every video. Title variants: 3. Thumbnail variants: 2
  (from `channel.yaml` `ab_test`).

### 7.4 Retention feedback loop

- **Plugs into:** Stage 2 (Script — lessons in), Stage 9 (Review —
  lessons out).
- **Reads:** vidIQ channel + video analytics — retention curves,
  drop points, average view duration.
- **Writes:** `channels/<slug>/retention-lessons.md` — dated lessons
  ("drop at 0:12 — hook promise not paid off; next script pays it off
  by scene 2"), applied to the next script.
- **Runs:** weekly, as part of the Sunday review.
  `python3 scripts/retention_loop.py --channel channels/<slug>`
- **Cadence:** weekly. A lesson is only recorded if the analytics
  actually show it — no guessed drop points.

### 7.5 Auto-repurposing

- **Plugs into:** after Stage 8 (Publish) of a Long — cut the Long
  into 2–3 captioned Shorts.
- **Reads:** the published Long's `video.mp4` + `script.md` /
  `scenes.yaml`; `channel.yaml` repurpose (`clips_per_long: 3`,
  `caption_style: burned-in`).
- **Writes:** new video packages `NNN-<slug>-clip1/` … with their own
  `script.md` (cut-down), `video.mp4`, `thumbnail.jpg`, and their own
  `upload-sheet.md` each. Each clip is a full Stage 5–8 pass at Short
  spec; it is not a raw trim.
- **Runs:** per Long, after publish.
  `python3 scripts/repurpose.py --channel channels/<slug> --video NNN-<slug> --clips 3`
  (ffmpeg; plus the Postiz clip tool where supported — note Postiz is
  unverified in this session, so the ffmpeg path is the reliable one).
  AI-moment alternative: `python3 scripts/repurpose_openshorts.py
  --channel channels/<slug> --video <long.mp4> --count 3` — uses the
  openshorts engine (Gemini moment detection, face-tracked 9:16
  reframing) when it is installed, and falls back to the ffmpeg clip
  path otherwise. The ffmpeg path cuts given ranges / even splits only
  — it cannot rank viral moments. The engine was studied read-only
  (27 Nov 2026) and its end-to-end run is untested here; do not claim
  it works until a supervised run proves it.
- **Cadence:** per Long (up to 2 Longs/week → up to 6 clips/week max;
  the calendar decides which clips actually ship).

### 7.6 Multi-language expansion

- **Plugs into:** after Stage 2 passes quality gates — same proven
  script dubbed into a second language.
- **Reads:** passed `script.md` / `scenes.yaml`; `channel.yaml`
  `second_language` (enabled, language, voice_id).
- **Writes:** a separate video package for the dubbed version, with its
  own keyword check per language (separate vidIQ check — never assume
  the English keyword works in the second language), native phrasing
  (never word-for-word translation), and its own upload sheet.
- **Runs:** only when `second_language.enabled: true`, per video chosen
  for dubbing. `python3 scripts/dub.py --channel channels/<slug> --video NNN-<slug> --language <code>`
- **Cadence:** per selected video, not every video by default.

### 7.7 Batch production mode

- **Plugs into:** Tuesday production day — runs Stages 2–6 for the
  whole week queue in one run.
- **Reads:** `keywords.md` queue, `calendar.md` (which videos are due),
  `channel.yaml` batch (`week_queue` shorts: 3, longs: 2).
- **Writes:** one video package per queued video + a single
  verification report (`batch-report-<YYYY-Www>.md`) listing every
  video's ffprobe / frame-check result.
- **Runs:** weekly, Tuesday.
  `python3 scripts/batch_produce.py --channel channels/<slug> --week <YYYY-Www>`
- **Cadence:** weekly. If any video in the batch fails verification,
  that video is held — the batch report says so, and the rest still ship.

### 7.8 Performance alerts

- **Plugs into:** Stage 9 (Review) — flags winners early, between reviews.
- **Reads:** vidIQ video analytics; `channel.yaml` alerts
  (`velocity_multiplier: 2.0`, `window_days: 7`).
- **Writes:** alert note (per flagged video): what beat the channel
  average (views velocity, CTR), and the suggested follow-up — part 2,
  pinned comment, or community post.
- **Runs:** daily check, reported at the Sunday review at the latest.
  `python3 scripts/alerts.py --channel channels/<slug>`
- **Cadence:** daily check / weekly action. A flag is a suggestion,
  not an auto-publish — the follow-up still goes through Stages 2–8
  and approval.
- **Threshold:** a video counts as beating the average only when it
  exceeds it by the configured multiplier (default 2.0×) inside the
  window (default 7 days). Do not lower the threshold to manufacture wins.

### 7.9 Content calendar

- **Plugs into:** Stage 1 (queue → calendar) and Stage 9 (review →
  next calendar).
- **Reads:** `keywords.md` queue + `channel.yaml` cadence.
- **Writes:** `channels/<slug>/calendar.md` — auto-generated 30-day
  calendar, one row per slot (date, format, keyword, status:
  queued / in production / published / skipped). Publish slots follow
  the recipe rhythm: Long Mon + Thu, Short Wed + Fri + Sat (the first
  `longs_per_week` Long slots and the first `shorts_per_week` Short
  slots are used; the rest stay blank).
- **Runs:** on queue change and at the Sunday review.
  `python3 scripts/calendar_plan.py --channel channels/<slug> --days 30`
- **Cadence:** regenerated weekly; statuses updated on publish.

### 7.10 Channel health dashboard

- **Plugs into:** Stage 9 (Review) — the weekly report the review reads.
- **Reads:** vidIQ analytics only (subs, views, CTR, retention, per-video
  performance). No invented numbers.
- **Writes:** `channels/<slug>/health/<YYYY-Www>-health.md` — subs,
  views, CTR, retention, best and worst video, next actions.
- **Runs:** weekly, Sunday before the review.
  `python3 scripts/health_dashboard.py --channel channels/<slug>`
- **Cadence:** weekly. See `jobs/weekly-health-dashboard.md`.

### 7.11 Script quality gates

- **Plugs into:** Stage 2 → Stage 3 boundary (pre-flight before
  assembly) and again before Stage 5 (assembly).
- **Reads:** `script.md`, `scenes.yaml`, `voice/cN.mp3` durations,
  `images/sceneN.webp` files + dimensions.
- **Writes:** gate report in the video package (`quality-gates.md`):
  pass / fail per gate, with the failing item named.
- **Checks:** (a) hook in first 3 seconds; (b) fact-check flags —
  every factual claim is verified or flagged for removal; (c)
  readability (short sentences, one idea per scene); (d) scene and
  voice duration fit (voice fits the scene, total fits 45–60 s Short
  / 8–10 min Long); (e) no-face visual check — **honest limit:
  automated face detection is not available; this gate checks files /
  dimensions exist and requires a human visual pass** — a package
  cannot pass this gate on files alone.
- **Runs:** per video, before voice and before assembly.
  `python3 scripts/quality_gates.py --channel channels/<slug> --video NNN-<slug>`
- **Cadence:** every video. A failed gate blocks assembly until fixed.

### 7.12 SEO auto-pack

- **Plugs into:** Stage 7 (SEO) — generates the draft pack a human reviews.
- **Reads:** keyword cluster + related questions from keyword research,
  `channel.yaml` seo section.
- **Writes:** draft title / description / tags / end-screen and card
  suggestions, written to the upload sheet as a draft.
- **Runs:** per video, at Stage 7.
  `python3 scripts/seo_pack.py --channel channels/<slug> --video NNN-<slug>`
- **Cadence:** every video. The pack is a draft: a human reviews it
  against [docs/seo-playbook.md](docs/seo-playbook.md) before publish.
  Generated text is never published unreviewed.

## 8. Sunday review — 15-minute agenda

1. (2 min) Health dashboard: subs, views, CTR, retention — vidIQ
   numbers only. Best and worst video this week.
2. (3 min) Retention: drop points from §7.4 — one lesson per video,
   written to `retention-lessons.md`.
3. (3 min) Alerts: any video beating the average (§7.8)? Decide the
   follow-up (part 2 / pinned comment / community post) and queue it.
4. (3 min) Winner doubling: the best video gets a follow-up in next
   week's queue — same format, adjacent keyword, same hook structure.
   See [docs/virality-loop.md](docs/virality-loop.md).
5. (2 min) Queue + calendar: mark published / skipped, regenerate the
   30-day calendar (§7.9), confirm next week's 3 Shorts + 2 Longs.
6. (2 min) Trends + competitors: any trend-report or gap-list item
   worth promoting into the queue? Only with verified volume.

## 9. Rules checklist (operator, every week)

- [ ] No metric cited without a live source. No invented volume / KD / CPC.
- [ ] Every video passed quality gates before assembly.
- [ ] Every build verified with ffprobe + frames; `verify.log` saved.
- [ ] Every publish approved by the user; copyright "No issues found";
      tab closed after publish.
- [ ] vidIQ used for research only — no generate tools, no publish attempt.
- [ ] Postiz not used for publishing (zero integrations connected).
- [ ] Missed days skipped, never doubled. One video per keyword cluster.
- [ ] No-face check done by a human on every video, not assumed.
- [ ] Review done Sunday; winner doubled; lessons written down.

## 10. Virality loop (summary)

Hook-first scripts, retention structure (pay the hook off early, re-hook
mid-Long), Shorts + Longs mix (Shorts for discovery, Longs for depth and
watch time), outlier / trend research, title scoring, thumbnail CTR
principles (3–4 words, high contrast, readable small), fixed cadence,
and a weekly review that doubles the winner. Full detail:
[docs/virality-loop.md](docs/virality-loop.md).

## 11. What is verified vs untested

- **Verified 27 Nov 2026:** keyword figures for the demo niche
  ("cooking for one" 32,868/mo, competition 30.4, overall 68;
  "beginner workout at home" 37,783/mo, 39.5; "best indoor plants"
  9,011/mo, 38.6; seeds <750/mo = NO-GO); tooling (ffmpeg 8.1.2,
  PIL 10.2.0, python3 + yaml; TTS CLI + defaults); video specs and
  assembly method; vidIQ cannot publish; Postiz zero integrations;
  the 9-stage pipeline shape (generalised from a hand-run channel).
- **Verified 27 Nov 2026 — the 12 advanced functions as implemented
  scripts** (real runs, not claims; per-function detail in
  docs/advanced-functions.md): trend radar (11 real rising rows),
  A/B title scoring (96.0 winner vs 88.0 runner-up, real vidIQ calls),
  repurposing (ffmpeg clips ffprobe-verified), Spanish dub (46.99 s
  video ffprobe-verified), batch production (4 packages scaffolded,
  SEO pack pass on all 4), calendar (30 rows, correct weekdays),
  retention / alerts / health (honest empty-state reports, exit 0),
  competitor watch (empty + bad-handle paths), quality gates + SEO
  auto-pack (demo Short PASS). Caveats: vidIQ credits ran out
  mid-verification (0 credits, refresh 2026-12-04), so the third A/B
  title and the live-data retention/health/competitor runs are
  "no data" reports, not live-data results; re-run them after the
  refresh. Thumbnail A/B scoring cannot score local files —
  `vidiq_score_thumbnail` needs a videoId + public URL / imageId.
- **Verified 27 Nov 2026 — demo dry run** (channels/demo-cooking):
  one complete Short (50.00 s, 1080×1920, h264 + aac, 9.36 MB),
  thumbnail 1280×720, 5 per-scene voice clips, 5 original AI images,
  quality gates PASS, verify_video.py PASS. See
  channels/demo-cooking/DEMO-REPORT.md. Nothing was published.
- **Verified 27 Nov 2026 — GitHub merges** (docs/github-integrations.md):
  publish_api dry-run + check-setup, faster-whisper transcribe + burn,
  transcript-api real fetch, openshorts ffmpeg fallback, trendspyg
  trending RSS, broll_pexels no-key error path, Kokoro/edge-tts/Piper
  install + import, moviepy MIT licence confirmed via `LICENCE.txt`.
- **Still untested:** a full 8–10 min Long render (build_long.py only
  smoke-tested at 10 s); live API publish (no OAuth credentials in
  session — first live run must be supervised); live retention /
  health / alerts data for a real channel (demo channel does not
  exist on YouTube yet); thumbnail A/B scoring of local files;
  Postiz YouTube publish (zero integrations); trendspyg interest mode
  (sandbox proxy + no Chrome); Kokoro voice synthesis (weights not
  downloaded); openshorts engine end-to-end. Do not report an
  untested run as a result.
