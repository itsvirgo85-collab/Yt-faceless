# Job: API Publish — DOCUMENTED COMMAND ONLY

> This file documents a job. It is NOT a live cron job. Do not treat the
> command below as having run. Create a live schedule only with the
> user's explicit approval, in the parent agent's session.

## Purpose

Publish an approved, verified video via the YouTube Data API v3
(private-first, then flip to public after the checks pass), instead of
the browser. One video per run; approval for one video never covers
another.

## Schedule

- **When:** on the publish days in `calendar.md` (per channel), after
  Stage 7 verification and human approval. Never self-scheduled, never
  batched without per-video approval.
- **Quota guard:** 100 `videos.insert` calls/day per Google Cloud
  project (shared across channels on that project); other calls draw
  from the shared 10,000-units/day pool. Check the day's usage before
  a batch.

## Exact command(s) to schedule

Run from the `youtube-faceless-automation/` directory, one channel at a time:

```bash
# 1. Verify the API setup (secrets + token) — must pass before any live run
python3 scripts/publish_api.py --channel channels/<slug> --check-setup

# 2. Dry run first — read the request bodies and quota plan
python3 scripts/publish_api.py --channel channels/<slug> --dry-run \
    --video channels/<slug>/videos/NNN-<slug>/video.mp4 \
    --title "<winning title>" \
    --description "<description from upload-sheet.md>" \
    --tags "<tags>" \
    --thumbnail channels/<slug>/videos/NNN-<slug>/thumbnail.jpg \
    --playlist-id "<playlist id>" \
    --captions channels/<slug>/videos/NNN-<slug>/captions.srt \
    --privacy private --publish-at "<RFC 3339 time, optional>"

# 3. Live upload (approved video only)
python3 scripts/publish_api.py --channel channels/<slug> \
    --video channels/<slug>/videos/NNN-<slug>/video.mp4 \
    --title "<winning title>" \
    --description "<description from upload-sheet.md>" \
    --tags "<tags>" \
    --thumbnail channels/<slug>/videos/NNN-<slug>/thumbnail.jpg \
    --playlist-id "<playlist id>" \
    --captions channels/<slug>/videos/NNN-<slug>/captions.srt \
    --privacy private --publish-at "<RFC 3339 time, optional>"

# 4. After the copyright check says "No issues found", flip to public
python3 scripts/publish_api.py --channel channels/<slug> \
    --update-video <VIDEO_ID> --privacy public
```

## Notes

- Live API upload is UNTESTED as of 27 Nov 2026 (no OAuth credentials
  in session). The first live run must be supervised.
- Browser publish (docs/publish-runbook.md) remains the fallback.
- If `--check-setup` fails, do NOT run the live command — fix the
  secrets/token first (one-time setup in docs/github-integrations.md).
