# YouTube Faceless Channel Automation — Documentation

A standalone, channel-agnostic system for running a faceless YouTube channel
with a repeatable 9-stage pipeline, from keyword research to publish and
weekly review. It is documentation for a system, not a promise of views:
every number in it is either a verified measurement or is explicitly marked
as untested.

## Who this is for

- A fresh faceless channel: no face on camera, voiceover + visuals + text.
- One operator (or one operator + agents) producing Shorts and Longs on a
  fixed weekly cadence.
- Any niche. Nothing in this system is tied to a single topic, language,
  voice, colour scheme, or channel. Copy `channels/_template`, fill in
  `channel.yaml`, and the pipeline adapts.

## What the system is

Nine stages, in order:

1. Keyword — find a keyword with verified volume and the lowest competition.
2. Script — hook-first script, one scene at a time.
3. Voice — per-scene TTS clips, never one long file.
4. Visuals — still images / motion backgrounds, no face on screen.
5. Assembly — ffmpeg build to the Short or Long spec.
6. Thumbnail — Pillow 1280×720, brand colours from `channel.yaml`.
7. SEO — title, description, tags, playlist, end screens / cards.
8. Publish — API-first (YouTube Data API v3, private-first), browser
   fallback, after approval.
9. Review — weekly review; double the winner, cut what did not work.

Full detail: [SYSTEM.md](SYSTEM.md).

The 12 advanced functions (trend radar, competitor tracking, A/B testing,
retention loop, repurposing, multi-language dubbing, batch production,
performance alerts, content calendar, health dashboard, script quality
gates, SEO auto-pack) are wired into that pipeline as first-class stages,
not bolt-ons. See [SYSTEM.md](SYSTEM.md) and
[docs/advanced-functions.md](docs/advanced-functions.md).

## Quickstart — first Short

1. Copy the template:
   `cp -r channels/_template channels/<your-slug>/`
2. Fill in `channels/<your-slug>/channel.yaml` — every section. Neutral
   defaults are slate `#1F2937` + amber `#F59E0B`. Do not copy another
   channel's brand, voice, playlist, or niche into a new channel.
   > Brand preset example (labelled example only, NOT a default):
   > emerald `#0B4F3A` + gold `#C9A227`.
3. Run keyword research for your niche. See
   [docs/keyword-research.md](docs/keyword-research.md). Rule: no verified
   volume = NO-GO. Do not invent volume, KD, or CPC.
4. Create the video package:
   `python3 scripts/new_video.py --channel channels/<your-slug> --type short --keyword "<keyword>"`
   This creates `channels/<your-slug>/videos/NNN-<slug>/` with `script.md`,
   `scenes.yaml`, `voice/`, `images/`, `upload-sheet.md`, and `frames/`.
5. Produce it stage by stage (script → voice → visuals → assembly →
   thumbnail → SEO pack → quality gates), verifying each output. See
   [SYSTEM.md](SYSTEM.md).
6. Approve the finished video yourself, then publish via the API
   (YouTube Studio as fallback). See [docs/publish-runbook.md](docs/publish-runbook.md).
7. Review on Sunday. See [docs/virality-loop.md](docs/virality-loop.md).

## Launch a fresh channel in 7 days

Day-by-day checklist: [docs/launch-checklist.md](docs/launch-checklist.md).

- Days 1–2: channel setup + keyword research (top 10 + 15 long-tails).
- Days 3–4: produce the first 3 Shorts + 1 Long (batch mode).
  Week 1 is a ramp (1 Long); from week 2 the full cadence is
  3 Shorts + 2 Longs per week.
- Day 5: publish Short 1 after approval + copyright check.
- Day 6: publish Short 2 + Long 1.
- Day 7: Sunday review — keep what worked, plan week 2.

Weekly rhythm after launch: Mon + Thu Long, Wed + Fri + Sat Short,
Tue production, Sun 15-minute review. Missed days are skipped, never doubled.

## Verified facts you can rely on

Verified 27 Nov 2026, vidIQ US, demo niche simple meal prep / cooking for one:

- Winner keyword **"cooking for one"**: 32,868 estimated monthly searches,
  competition 30.4, overall 68 — lowest competition with real volume of
  the 3 niches tested.
- "beginner workout at home": 37,783/mo, competition 39.5.
- "best indoor plants": 9,011/mo, competition 38.6.
- Seed phrases ("indoor plant care for beginners",
  "home workout for beginners no equipment", "meal prep for one person")
  all <750/mo = NO-GO as seeds.
- vidIQ questions mode for "cooking for one" returned only 2 junk
  questions, both <750/mo — no verified question keyword exists; the demo
  Short targets "cooking for one" with a question hook.

Tooling verified: ffmpeg 8.1.2, PIL 10.2.0, python3 + yaml.
TTS: `/opt/hatch/bin/tts speak --voice <id> --language <lang> --speed <n> --output <file> --text "<text>"`
(default voice `avocado_v2:MAI_03`, default speed 100). Per-scene clips only.

Video specs: Shorts 1080×1920, 30 fps, 45–60 s, 5 scenes × 10 s.
Longs 1920×1080, 8–10 min. ffmpeg zoompan assembly, drawtext boxes,
fade in/out, audio mixed with adelay+amix, faststart. Thumbnails:
Pillow 1280×720, brand colours from channel config. Verify every output
with ffprobe (duration, resolution, audio present) + frame readability checks.

## Honest limits — read before you start

- **No auto-publish.** vidIQ CANNOT upload or publish YouTube videos
  (verified in its connector doc). The DEFAULT publish route is the
  YouTube Data API v3 (`scripts/publish_api.py`, private-first), with
  YouTube Studio in the browser as the fallback — either way only on
  an approved, human-run command. Live API upload is UNTESTED as of
  27 Nov 2026 (no OAuth credentials in session); the first live run
  must be supervised. Do not use vidIQ generate tools (generate
  titles / scripts / thumbnails need approval + credits — forbidden).
  vidIQ research tools only. Quota: 100 uploads/day per project
  (Google Quota Calculator, 2026-10-15 page), NOT the old ~6/day rule.
  See [docs/publish-runbook.md](docs/publish-runbook.md) and
  [docs/github-integrations.md](docs/github-integrations.md).
- **Postiz is not a publish route in this session.** Postiz connector is
  connected, but `groupList` and `integrationList` both return EMPTY —
  zero integrations connected (verified by coordinator 27 Nov 2026).
  So YouTube publishing via Postiz is NOT available / verified. Postiz
  stays a promotion tool only, and only after the user connects accounts.
  The repurposing function notes the Postiz clip tool as "where supported"
  for the same reason — it is untested here.
- **No invented metrics.** Never invent volume, KD, or CPC. If vidIQ (or
  another live source) did not return a number, the keyword is NO-GO or
  the figure is marked untested. The only volumes in this system are the
  verified ones listed above.
- **No automated face detection.** Script quality gate 11 checks files,
  dimensions, hook timing, and duration fit, and requires a human visual
  pass for the no-face check. See
  [docs/advanced-functions.md](docs/advanced-functions.md).
- **Approval before publish, every time.** The user approves each video
  before publish; the copyright check must say "No issues found"; close
  the browser tab when done.
- **Verified vs untested — read SYSTEM.md §11.** The 12 advanced
  functions, batch production, dubbing, A/B title scoring, and the
  demo Short were all verified by real runs on 27 Nov 2026 (see
  channels/demo-cooking/DEMO-REPORT.md). Still untested: a full
  8–10 min Long render, live API publish, live retention / health /
  alerts data for a real channel, thumbnail A/B scoring of local
  files, Postiz YouTube publish, trendspyg interest mode, Kokoro
  voice synthesis, and the openshorts engine end-to-end. Do not
  present an untested run as a result.

## Use outside Muse

The system also runs on your own Windows, Mac, or Linux computer — no
Muse needed. Follow the plain-language setup guide in
[standalone/SETUP.md](standalone/SETUP.md), then run the health check
(`python standalone/check_system.py`, or double-click
`standalone/check.bat` on Windows) to confirm everything works.
Outside Muse, voice, images, and keyword research use the standalone
swaps instead of Muse-only tools: edge-tts for voice, Pexels /
Pollinations for images, and YouTube Data API search plus trendspyg
for keyword research. Postiz is not needed for the core pipeline.

## Use it on the web

- **GitHub:** https://github.com/itsvirgo85-collab/Yt-faceless — the full system (README, SYSTEM.md, scripts, templates, docs, demo channel, dashboard, standalone setup).
- **Landing page:** a public Vercel site (static, free Hobby tier) with the demo Short embedded — link added here once the Vercel project is live (see the note below).
- **Dashboard (local):** `python web/app.py`, then open http://localhost:10000 — Status, Channels, Queue, Build a video, Library, Settings. Set `YFA_DASHBOARD_PASSWORD` before exposing it; without a password it is local-use only.
- **Dashboard (hosted, free):** deploy the full system to Render's free tier — the repo has a `Dockerfile` and `render.yaml` plus a Deploy to Render button below. That click needs your own free Render account; it runs the dashboard and the video pipeline (ffmpeg + long jobs).

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/itsvirgo85-collab/Yt-faceless)

> **Hosting, honestly:** Vercel's serverless functions time out quickly and have no ffmpeg, so Vercel can only host this static landing page — never the video rendering. The full system (dashboard + pipeline worker) belongs on a host that runs long jobs with ffmpeg, which is what the Render option above is for. The landing page is deployed from `web/landing/` (static HTML + the demo Short).

## File map

| File | What it is |
| --- | --- |
| `README.md` | This file — overview, quickstart, limits |
| `SYSTEM.md` | Full operations manual — pipeline, rules, checklists, virality loop |
| `channels/_template/channel.yaml` | Channel config template (copy per channel) |
| `docs/launch-checklist.md` | Day-by-day 7-day launch checklist |
| `docs/keyword-research.md` | Keyword method |
| `docs/seo-playbook.md` | Titles, descriptions, tags, playlists, scoring |
| `docs/publish-runbook.md` | Exact YouTube Studio publish steps |
| `docs/virality-loop.md` | Hook, retention, mix, trends, doubling the winner |
| `docs/advanced-functions.md` | The 12 advanced functions, one section each |
| `docs/github-integrations.md` | Merged GitHub pieces: API publish, captions, transcripts, repurposing, voices, trends — licences + verification status |
| `jobs/daily-production.md` | Documented daily-production job (command only — not live) |
| `jobs/sunday-review.md` | Documented Sunday-review job (command only — not live) |
| `jobs/weekly-trend-radar.md` | Documented weekly trend-radar job (command only — not live) |
| `jobs/weekly-health-dashboard.md` | Documented weekly health-dashboard job (command only — not live) |
| `jobs/api-publish.md` | Documented API-publish job (command only — not live) |
| `channels/demo-cooking/` | Demo channel (fictional "Demo Cooking", cooking-for-one niche) + verified demo Short package + DEMO-REPORT.md |
| `scripts/` | Script names referenced by the docs (see SYSTEM.md § Scripts) — core + advanced + GitHub-merge scripts; `.venv/` holds the merge Python deps (see below) |

Scripts are referenced by exact name and CLI-style usage in the docs
(e.g. `python3 scripts/trend_radar.py --channel channels/demo-cooking`).
Script implementations live in `scripts/` (built against these names as
the contract). This documentation package creates no live cron jobs.
`jobs/` files are documented commands only.

## Python environment for the GitHub-merge scripts

The merge scripts (`publish_api.py`, `captions.py`, `transcript_gap.py`,
`repurpose_openshorts.py`, `trends_google.py`, `broll_pexels.py`) need
third-party packages that the system Python does not have (it is
externally managed, PEP 668). They live in the project venv,
`.venv/` (6.4 GB — mostly torch, pulled in by Kokoro), created with:

```bash
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements-github.txt
```

Run those scripts with `.venv/bin/python` (e.g.
`.venv/bin/python scripts/publish_api.py --check-setup`). The core and
advanced scripts use the system `python3` (stdlib + PIL + yaml only).
If you delete `.venv/`, recreate it with the two commands above —
`scripts/requirements-github.txt` pins every version that was verified
on 27 Nov 2026.

## Conventions used everywhere in this system

- Channel config: `channels/<slug>/channel.yaml` (see template).
- Video package: `channels/<slug>/videos/NNN-<slug>/` containing
  `script.md`, `scenes.yaml`, `voice/cN.mp3`, `images/sceneN.webp`,
  `video.mp4`, `thumbnail.jpg`, `upload-sheet.md`, `verify.log`, `frames/`.
- Neutral brand defaults: slate `#1F2937` + amber `#F59E0B`.
- Per-scene TTS, never one long file. Verify with ffprobe after every build.
