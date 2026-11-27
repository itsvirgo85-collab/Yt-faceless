# Job: Daily Production — DOCUMENTED COMMAND ONLY

> This file documents a job. It is NOT a live cron job. Do not treat the
> command below as having run. Create a live schedule only with the
> user's explicit approval, in the parent agent's session.

## Purpose

Produce the week's video queue (Stages 2–6) in one batch run on the
production day (Tuesday by default), with a single verification report.
Covers the Shorts + Long due that week from the keyword queue and the
30-day calendar.

## Schedule

- **When:** Tuesday, production day (`cadence.production_day` in
  `channel.yaml`). Once per week per channel.
- **Cadence note:** This is a weekly production run, not a daily run
  despite the filename — the filename follows the contract (`jobs/daily-production.md`).
  It runs on the production day only. Missed production days are
  skipped, never doubled.

## Exact command(s) to schedule

Run from the `youtube-faceless-automation/` directory, one channel at a time:

```bash
# 1. Regenerate the calendar so the batch knows what is due
python3 scripts/calendar_plan.py --channel channels/<slug> --days 30

# 2. Batch-produce the week queue (default: 3 Shorts + 2 Longs)
python3 scripts/batch_produce.py --channel channels/<slug> --week <YYYY-Www>

# 3. Quality gates + verification are part of the batch run; confirm
#    the batch report exists before calling the run done
ls channels/<slug>/batch-report-<YYYY-Www>.md
```

Replace `<slug>` with the channel slug and `<YYYY-Www>` with the ISO
week (e.g. `2026-W48`). One run per channel — never batch two channels
in one command.

## What it produces

- One video package per queued video:
  `channels/<slug>/videos/NNN-<slug>/` with `script.md`, `scenes.yaml`,
  `voice/cN.mp3`, `images/sceneN.webp`, `video.mp4`, `thumbnail.jpg`,
  `upload-sheet.md` (draft), `verify.log`, `frames/`.
- A single verification report:
  `channels/<slug>/batch-report-<YYYY-Www>.md` — every video's ffprobe
  (duration, resolution, audio present) + frame-check result.
- Updated `calendar.md` statuses (queued → in production).

## What it does NOT produce

- No publish. Publishing is manual, in YouTube Studio, after user
  approval (see `docs/publish-runbook.md`).
- No A/B winner decision without scores — `ab_test.py` runs per video
  after the batch, before publish.
- No video ships if its verification failed: a failed video is held
  and named in the batch report; the rest still ship.

## Checks after the run

- [ ] Batch report exists and lists every queued video.
- [ ] Every video in the report passed ffprobe + frame checks.
- [ ] Every failed video is named in the report and held (not published).
- [ ] `quality-gates.md` exists in each video package (including the
      human no-face visual pass).
