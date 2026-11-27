# Advanced Functions — The 12, One Section Each

Each function: what it does, when it runs, inputs / outputs, how to run
it, and what is verified vs untested. Wiring summary (where each plugs
into the pipeline): [SYSTEM.md](../SYSTEM.md) §7.

Status key: **Verified** = measured or confirmed in this session
(27 Nov 2026) or a direct consequence of a verified tool. **Untested** =
documented with exact inputs / outputs / commands, but no end-to-end run
has been verified in this session. Do not report an untested function as
a result.

---

## 1. Trend and outlier radar

- **What it does:** Finds rising topics before they saturate, using
  vidIQ outliers + trending videos per niche. An outlier is a video
  performing far above its own channel's average; a trending video is
  one gaining fast in the niche right now. The report lists candidates
  with the evidence (channel, video, why it is an outlier) — not just
  a topic name.
- **When it runs:** Weekly, before Tuesday production, so new topics
  can enter the keyword queue in time for the batch run.
- **Inputs:** `channel.yaml` (niche, topic, language, country,
  competitors); vidIQ outliers + trending per niche.
- **Outputs:** `channels/<slug>/trends/<YYYY-Www>-trend-report.md`;
  candidate keywords appended to `keywords.md`, each marked
  "trend — verify volume before use".
- **How to run it:**
  `python3 scripts/trend_radar.py --channel channels/<slug>`
  (example in the contract: `python3 scripts/trend_radar.py --channel channels/demo-cooking`).
  Then run the normal keyword check on every candidate before it
  enters the build order — trendiness without verified volume is NO-GO.
- **Verified vs untested:** The vidIQ research tools it uses (outliers,
  trending) are research tools and are available; the *end-to-end*
  radar run and the quality of its candidates for a given niche are
  **untested** in this session. The demo keyword figures in the README
  came from direct vidIQ keyword research, not from a radar run.
- **Plugs into:** Stage 1 (Keyword). Job doc: `jobs/weekly-trend-radar.md`.

## 2. Competitor tracking

- **What it does:** Monitors the competitor channels listed in
  `channel.yaml` (name / handle_or_id / url): new uploads, titles,
  topics. Flags topics competitors covered that this channel has not
  (gap list) and topics to avoid duplicating without a new angle.
- **When it runs:** Weekly, alongside the trend radar.
- **Inputs:** `channel.yaml` competitors list; competitor channels'
  public upload lists / titles.
- **Outputs:** `channels/<slug>/competitors/<YYYY-Www>.md` — new uploads
  that week, gap list, do-not-duplicate notes.
- **How to run it:**
  `python3 scripts/competitor_watch.py --channel channels/<slug>`
- **Verified vs untested:** Competitor lists and public upload data are
  observable; the *automated weekly watch run* is **untested** in this
  session. Gap flags are suggestions — a gap only enters the queue
  after the keyword check (verified volume, competition).
- **Plugs into:** Stage 1 (Keyword) and Stage 9 (Review).

## 3. A/B title and thumbnail testing

- **What it does:** Tests, per video, 3 title variants (scored with
  vidIQ score title) and 2 thumbnail variants (scored with vidIQ score
  thumbnail). Picks the winner with evidence and logs the losers —
  the log is what makes the next video's choice better.
- **When it runs:** Per video, before publish — after the SEO pack
  draft (Stage 7) and thumbnail build (Stage 6), before the upload sheet
  is finalised.
- **Inputs:** draft title + 2 alternates; 2 thumbnail variants;
  vidIQ score title / score thumbnail results.
- **Outputs:** `ab-test.md` in the video package: 3 titles + scores,
  2 thumbnails + scores, winner + reason, losers kept on record.
- **How to run it:**
  `python3 scripts/ab_test.py --channel channels/<slug> --video NNN-<slug>`
  Variant counts come from `channel.yaml` `ab_test`
  (title_variants: 3, thumbnail_variants: 2).
- **Verified vs untested:** Scoring titles / thumbnails you wrote is a
  vidIQ *research* use and is allowed; vidIQ *generate* tools are
  forbidden (approval + credits). The *scoring outcomes for any
  specific video* are **untested** — no title has been scored in this
  session. If the highest score fails the SEO checklist (misleading,
  keyword buried), pick the next-highest that passes and record why.
- **Plugs into:** Stages 2, 6, 7. Rules: [seo-playbook.md](seo-playbook.md).

## 4. Retention feedback loop

- **What it does:** Reads vidIQ channel + video analytics, finds
  retention drop points (where viewers leave), and feeds the lesson
  into the next script — hook rewrite, pacing change, or cutting a
  weak scene. The loop is closed only when the lesson is written down
  and the next script shows the change.
- **When it runs:** Weekly, as part of the Sunday review.
- **Inputs:** vidIQ channel + video analytics — retention curves,
  drop points, average view duration.
- **Outputs:** `channels/<slug>/retention-lessons.md` — dated lessons,
  one per drop point, e.g. "drop at 0:12 — hook promise not paid off;
  next script pays it off by scene 2".
- **How to run it:**
  `python3 scripts/retention_loop.py --channel channels/<slug>`
- **Verified vs untested:** vidIQ analytics are the source; the
  *loop run* and any specific drop-point lesson are **untested** in this
  session (no channel analytics have been read for a live channel
  here). A lesson is only recorded if the analytics actually show it —
  no guessed drop points, no invented retention figures.
- **Plugs into:** Stage 2 (lessons in) and Stage 9 (lessons out).

## 5. Auto-repurposing

- **What it does:** Cuts each published Long into 2–3 captioned Shorts
  (default `clips_per_long: 3`, `caption_style: burned-in` from
  `channel.yaml` repurpose). Each clip is a self-contained Short — hook,
  one idea, payoff — not a raw trim of the Long.
- **When it runs:** Per Long, after that Long is published.
- **Inputs:** the published Long's `video.mp4` + `script.md` /
  `scenes.yaml`; `channel.yaml` repurpose settings.
- **Outputs:** New video packages `NNN-<slug>-clip1/` … each with its
  own cut-down `script.md`, `video.mp4`, `thumbnail.jpg`, and its own
  `upload-sheet.md`. Each clip then goes through Stages 5–8 (verify,
  thumbnail, SEO, approval, publish) as a Short.
- **How to run it:**
  `python3 scripts/repurpose.py --channel channels/<slug> --video NNN-<slug> --clips 3`
  (ffmpeg for the cuts + captions; plus the Postiz clip tool where
  supported.)
- **Verified vs untested:** The ffmpeg cut path follows the verified
  assembly method. The Postiz clip tool is **unverified** in this
  session — Postiz has zero integrations connected (see README.md), so
  the ffmpeg path is the reliable one; do not plan a clip on Postiz
  until an account is connected and the tool is tested. End-to-end
  repurposing of a real Long is **untested**.
- **Plugs into:** after Stage 8 (Publish) of a Long.

## 6. Multi-language expansion

- **What it does:** Takes a script that already passed quality gates
  and dubs it into a second language via TTS (language + voice from
  `channel.yaml` `second_language`). The dubbed version is a separate
  video package, not a re-upload of the same file.
- **When it runs:** Only when `second_language.enabled: true`, per
  video chosen for dubbing — not every video by default.
- **Inputs:** passed `script.md` / `scenes.yaml`; `second_language`
  (language, voice_id); a separate keyword check for the second language.
- **Outputs:** separate video package for the dubbed version, with its
  own keyword record, native phrasing, and upload sheet.
- **How to run it:**
  `python3 scripts/dub.py --channel channels/<slug> --video NNN-<slug> --language <code>`
- **Verified vs untested:** TTS CLI with `--language` / `--voice` is
  verified as a tool; dubbing output quality and the second-language
  keyword check for any specific language are **untested**. Rules:
  separate keyword check per language (never assume the English
  keyword works in the second language); native phrasing, never
  word-for-word translation; dub only from a script that passed
  quality gates — never translate a failed script.
- **Plugs into:** after Stage 2 passes quality gates.

## 7. Batch production mode

- **What it does:** Produces a full week queue (default 3 Shorts +
  2 Longs from `channel.yaml` batch `week_queue`) from
  the keyword list in one command, with a single verification report.
- **When it runs:** Weekly, Tuesday (production day).
- **Inputs:** `keywords.md` queue, `calendar.md` (which videos are due),
  `channel.yaml` batch settings.
- **Outputs:** one video package per queued video (Stages 2–6) + a
  single verification report `batch-report-<YYYY-Www>.md` listing
  every video's ffprobe / frame-check result.
- **How to run it:**
  `python3 scripts/batch_produce.py --channel channels/<slug> --week <YYYY-Www>`
  Job doc: `jobs/daily-production.md` (the documented command for the
  production run).
- **Verified vs untested:** Individual stages (script, voice, visuals,
  assembly, verify) follow the verified pipeline; the *one-command
  full-week batch run* is **untested** in this session. If any video
  in the batch fails verification, that video is held — the batch
  report says so, and the rest still ship.
- **Plugs into:** Tuesday production day — Stages 2–6 for the whole queue.

## 8. Performance alerts

- **What it does:** Flags any video beating the channel average on
  views velocity or CTR, and auto-suggests the follow-up: part 2,
  pinned comment, or community post.
- **When it runs:** Daily check; acted on at the Sunday review at the latest.
- **Inputs:** vidIQ video analytics; `channel.yaml` alerts
  (`velocity_multiplier: 2.0`, `window_days: 7`).
- **Outputs:** alert note per flagged video — what beat the average,
  by how much, and the suggested follow-up.
- **How to run it:**
  `python3 scripts/alerts.py --channel channels/<slug>`
- **Verified vs untested:** The threshold rule is defined, not measured:
  a video counts only when it exceeds the channel average by the
  configured multiplier (default 2.0×) inside the window (default
  7 days). Do not lower the threshold to manufacture wins. The *alert
  run* for a live channel is **untested**. A flag is a suggestion, not
  an auto-publish — the follow-up still goes through Stages 2–8 and approval.
- **Plugs into:** Stage 9 (Review).

## 9. Content calendar

- **What it does:** Auto-generates a 30-day calendar from the keyword
  queue + cadence, with a status per video (queued / in production /
  published / skipped).
- **When it runs:** On queue change and at the Sunday review.
- **Inputs:** `keywords.md` queue + `channel.yaml` cadence.
- **Outputs:** `channels/<slug>/calendar.md` — 30 days, one row per slot
  (date, format, keyword, status).
- **How to run it:**
  `python3 scripts/calendar_plan.py --channel channels/<slug> --days 30`
- **Verified vs untested:** Calendar generation from a queue + cadence
  is a deterministic transform of data the operator already has; the
  *generated calendar for a live channel* is **untested** in this
  session. The calendar is the source of truth for which videos are
  due — if the calendar and the queue disagree, fix the queue and
  regenerate; do not publish from memory.
- **Plugs into:** Stage 1 (queue → calendar) and Stage 9 (review → next calendar).

## 10. Channel health dashboard

- **What it does:** One weekly report: subs, views, CTR, retention,
  best and worst video, next actions. The report the Sunday review reads.
- **When it runs:** Weekly, Sunday, before the review.
- **Inputs:** vidIQ analytics only (subs, views, CTR, retention,
  per-video performance).
- **Outputs:** `channels/<slug>/health/<YYYY-Www>-health.md`.
- **How to run it:**
  `python3 scripts/health_dashboard.py --channel channels/<slug>`
  Job doc: `jobs/weekly-health-dashboard.md`.
- **Verified vs untested:** **Untested** as a run in this session. Every
  number in the report must come from vidIQ analytics — no invented
  numbers, no estimated CTR or retention. If vidIQ does not return a
  figure, the report says "not available", not a guess.
- **Plugs into:** Stage 9 (Review).

## 11. Script quality gates

- **What it does:** Automated pre-flight checks before assembly, so a
  weak script never costs a voice / visual / assembly run.
- **When it runs:** Per video — before voice (Stage 2 → 3 boundary)
  and again before assembly (Stage 5).
- **Inputs:** `script.md`, `scenes.yaml`, `voice/cN.mp3` durations,
  `images/sceneN.webp` files + dimensions.
- **Outputs:** `quality-gates.md` in the video package: pass / fail per
  gate, with the failing item named. A failed gate blocks assembly
  until fixed.
- **Checks:**
  1. Hook in the first 3 seconds (hook text present in scene 1, keyword named).
  2. Fact-check flags — every factual claim is verified or flagged for removal.
  3. Readability — short sentences, one idea per scene.
  4. Scene and voice duration fit — voice fits its scene, total fits
     45–60 s (Short) / 8–10 min (Long).
  5. No-face visual check — **honest limit: automated face detection
     is not available. This gate checks that the image files exist
     and dimensions match, and requires a human visual pass.** A package
     cannot pass this gate on files alone.
- **How to run it:**
  `python3 scripts/quality_gates.py --channel channels/<slug> --video NNN-<slug>`
- **Verified vs untested:** Gates 1–4 are checkable from files the
  pipeline already produces; gate 5's automated half is checkable and
  its human half is mandatory. The *gate script run* is **untested**
  in this session.
- **Plugs into:** Stage 2 → Stage 3 boundary and before Stage 5.

## 12. SEO auto-pack

- **What it does:** Generates the draft SEO pack for a video —
  description + tags from the keyword cluster + related questions,
  plus end-screen and card suggestions — so Stage 7 starts from a
  complete draft instead of a blank page.
- **When it runs:** Per video, at Stage 7 (SEO).
- **Inputs:** keyword cluster + related questions from keyword research;
  `channel.yaml` seo section.
- **Outputs:** draft title / description / tags / end-screen and card
  suggestions, written to the upload sheet as a draft.
- **How to run it:**
  `python3 scripts/seo_pack.py --channel channels/<slug> --video NNN-<slug>`
- **Verified vs untested:** The pack is a draft generator over data the
  operator already verified (keyword, cluster, related questions); the
  *pack run* is **untested** in this session. The pack is a draft: a
  human reviews it against [seo-playbook.md](seo-playbook.md) before
  publish. Generated text is never published unreviewed. An end-screen
  or card suggestion pointing to a video that does not exist is dropped.
- **Plugs into:** Stage 7 (SEO).
