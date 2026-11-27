# Publish Runbook — API-First, Browser Fallback

The DEFAULT publish route is the YouTube Data API v3
(`scripts/publish_api.py`); YouTube Studio in the browser is the
fallback. vidIQ CANNOT upload or publish YouTube videos (verified in
its connector doc). Postiz publishing is NOT available / verified in
this session — the Postiz connector is connected but `groupList` and
`integrationList` both return EMPTY, zero integrations (verified
27 Nov 2026). Do not plan a publish step on either tool.

Live API upload is UNTESTED as of 27 Nov 2026 (no OAuth credentials
in session). The first live API publish must be a supervised,
human-approved run.

## 1. One-time API setup (per channel, ~10 min + one browser consent)

Copied from `docs/github-integrations.md` ("One-time API setup"):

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

Caveats: 0-quota new projects (check Cloud Console → APIs & Services →
YouTube Data API v3 → Quotas first — some brand-new projects start at
0 quota); quota is per project, not per channel; more quota needs a
YouTube API compliance audit (weeks to months, approval not
guaranteed); quotas reset at midnight Pacific Time.

## 2. Before you publish (both routes)

- [ ] The video package is complete and verified: `video.mp4` passed
      ffprobe + frame checks (`verify.log` saved), `thumbnail.jpg` is
      1280×720, `upload-sheet.md` is final and human-reviewed.
- [ ] Quality gates passed (`quality-gates.md` — including the human
      no-face visual pass).
- [ ] A/B log exists: 3 titles scored, 2 thumbnails scored, winner chosen.
- [ ] **User approval:** the user has approved THIS video (title,
      thumbnail, video) before publish. No approval = no publish.
      Approval for one video never covers another video.
- [ ] API route only: `python3 scripts/publish_api.py --channel
      channels/<slug> --check-setup` must pass (secrets + token
      present, token refreshes). If it fails, do NOT run the live
      command — fix the secrets/token first (one-time setup above).

## 3. Publish steps — API route (default)

1. **Dry run first; read the printed request bodies and quota plan:**
   ```bash
   python3 scripts/publish_api.py --channel channels/<slug> --dry-run \
       --video channels/<slug>/videos/NNN-<slug>/video.mp4 \
       --title "<winning title>" \
       --description "<description from upload-sheet.md>" \
       --tags "<comma-separated tags>" \
       --thumbnail channels/<slug>/videos/NNN-<slug>/thumbnail.jpg \
       --playlist-id "<playlist id>" \
       --captions channels/<slug>/videos/NNN-<slug>/captions.srt \
       --privacy private --publish-at "<RFC 3339 time, optional>"
   ```
   Quota plan (Google Quota Calculator, 2026-10-15 page):
   `videos.insert` 1 (own 100/day bucket); `videos.update` /
   `thumbnails.set` / `playlistItems.insert` ~50 each;
   `captions.insert` ~400 (shared 10,000/day pool).
2. **Live upload (approved video only)** — same command without
   `--dry-run`. Privacy defaults to `private`; `--publish-at`
   requires private. The upload is private-first: nothing goes
   public from this step.
3. **Copyright check:** wait for the checks to finish in YouTube
   Studio (or the API's processing status). The copyright result
   must say **"No issues found"**.
   - If it says anything else, STOP. Do not set Public. Read the
     claim, resolve it (replace the audio / visual, or dispute only
     with the user's explicit instruction), and re-run the check.
   - A video with a copyright issue is never published to work around it.
4. **Flip to public only after the copyright check passes:**
   ```bash
   python3 scripts/publish_api.py --channel channels/<slug> \
       --update-video <VIDEO_ID> --privacy public
   ```
5. Open the live video once: confirm title, description, thumbnail,
   and playlist are correct on the live page.

## 4. Publish steps — browser route (fallback)

Use this route when the API route is unavailable, or when the video
needs a manual copyright check in Studio. Same approval and
copyright rules as the API route.

1. Open YouTube Studio in the browser, on the correct channel.
   Confirm the channel name / handle matches `channel.yaml` before
   uploading — uploading to the wrong channel is the most expensive
   mistake in this runbook.
2. Click **Create → Upload videos**. Select the video package's
   `video.mp4` (the verified file — check the filename and duration
   shown on upload match `verify.log`).
3. **Title:** paste the winning title from `upload-sheet.md` exactly.
   Confirm it is ≤100 characters and keyword-first.
4. **Description:** paste the description from `upload-sheet.md`
   exactly (hook + steps + subscribe CTA + hashtags).
5. **Thumbnail:** upload `thumbnail.jpg` (the A/B winner). Confirm the
   preview shows it correctly.
6. **Playlist:** add the video to its playlist from `channel.yaml`.
7. **Audience:** set per `upload_defaults` — default "Not made for kids".
   Do not change this per video unless `channel.yaml` says so, and
   never mark a video "Made for kids" to get Shorts distribution —
   that is a policy decision, not a growth hack.
8. **Language:** set the video language from `upload_defaults` /
   `channel.yaml` (e.g. `en`). Set captions language the same way if
   captions are uploaded.
9. **Category:** set from `upload_defaults` (e.g. "Howto & Style" —
   pick from the Studio list; the value in `channel.yaml` is the
   channel's choice).
10. **Visibility:** leave as **Private** (or Unlisted for a final
    pre-publish check) until the checks below pass. Only switch to
    **Public** after step 11.
11. **Copyright check:** wait for the checks to finish. The copyright
    result must say **"No issues found"**.
    - If it says anything else, STOP. Do not set Public. Read the
      claim, resolve it (replace the audio / visual, or dispute only
      with the user's explicit instruction), and re-run the check.
    - A video with a copyright issue is never published to work around it.
12. **End screens / cards (Longs):** add the end screen (subscribe +
    next video) and cards from the upload sheet. Confirm each target
    video exists.
13. Set visibility to **Public** (or Scheduled, if the calendar says
    so — scheduled counts as published for the calendar; record the
    scheduled date).
14. Open the live video once: confirm title, description, thumbnail,
    and playlist are correct on the live page.

## 5. After publish

- [ ] Record the live URL in the video package and in `calendar.md`
      (status: published, with the date).
- [ ] Mark the keyword's status as published in `keywords.md`.
- [ ] **Close the browser tab when done** (browser route). Standing rule:
      never leave a completed publish tab open.
- [ ] If this was a Long, queue repurposing (§7.5 in SYSTEM.md):
      cut it into 2–3 captioned Shorts, each with its own upload sheet.
      Repurposed clips go through Stages 5–8 and approval themselves.

## Settings reference (from `channel.yaml`)

| Setting | Source | Default |
| --- | --- | --- |
| Audience | `upload_defaults.audience` | Not made for kids |
| Language | `upload_defaults.language` | en |
| Visibility | `upload_defaults.visibility` | Public (only after checks) |
| Category | `upload_defaults.category` | Channel's choice (Studio list) |
| Licence | `upload_defaults.license` | Standard |
| Publish route | `publishing.publish_via` | `api-first` (browser fallback) |
| API privacy default | `youtube_api.privacy_default` | `private` |
| Approval | `publishing.approve_before_publish` | true |
| Copyright check | `publishing.copyright_check_required` | true |
| Close tab | `publishing.close_tab_after_publish` | true |

## What is NOT automated

- The copyright check, and the decision to publish after it.
- The approval itself (approval for one video never covers another).
- Closing the tab (a human does it, browser route).

The API module (`scripts/publish_api.py`) performs the upload, title,
description, thumbnail, playlist and caption steps ONLY on an
approved, human-run command, private-first. It never self-schedules
and never publishes without approval. Live API upload is untested as
of 27 Nov 2026 — the first live API publish must be a supervised run.
