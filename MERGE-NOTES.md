# MERGE-NOTES — patches for files owned by other builders

> **ALL PATCHES APPLIED 27 Nov 2026 by the coordinator** (final
> verification pass). This file is kept as the record of what was
> applied and where. §1 (SYSTEM.md 1a–1g), §2 (publish-runbook
> rewrite), §3 (jobs/api-publish.md), §4 (README, templates,
> keyword-research, virality-loop), §5 item 1 (calendar rename) —
> all done. §5 items 2–3 are documented hazards, not patches.

**Date:** 27 Nov 2026 · **Merge:** GitHub open-source pieces (see
`docs/github-integrations.md`).

These are EXACT patch instructions for files this merge was forbidden
to edit. Nothing below has been applied — apply each patch in the
owning builder's session, then delete the corresponding item here (or
mark it applied with a date). File + section + old text → new text
where the old text was verified; "check-and-update" items are flagged
where the old text was not re-read in this session.

**Do NOT apply any patch that publishes, schedules, or uploads
anything.** The new `jobs/api-publish.md` (§3) is a DOCUMENTED COMMAND
ONLY, like the other files in `jobs/` — a live schedule needs the
user's explicit approval in the parent agent's session.

---

## 1. SYSTEM.md

### 1a. Standing rule 4 — publish is no longer browser-only

**File:** `SYSTEM.md`, standing rules (near the top, rule 4).

**Old text (verbatim):**
```
4. **Publish is manual, in the browser.** YouTube Studio only, after
   approval, copyright check "No issues found", close the tab when done.
```

**New text:**
```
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
```

### 1b. Config table — `publishing` row + new `youtube_api` row

**File:** `SYSTEM.md`, config table (the `| publishing | … |` row).

**Old text (verbatim):**
```
| `publishing` | approve_before_publish, copyright_check_required, close_tab_after_publish, publish_via: `youtube-studio-browser` |
```

**New text:**
```
| `publishing` | approve_before_publish, copyright_check_required, close_tab_after_publish, publish_via: `api-first` (browser remains the fallback) |
| `youtube_api` | client_secrets_file, token_file, privacy_default: `private`, publish_mode: `api-first`, quota_notes |
```

### 1c. Defaults line — `publish_via` is no longer always browser

**File:** `SYSTEM.md`, defaults paragraph under the config table.

**Old text (verbatim):**
```
Defaults: voice `avocado_v2:MAI_03`, speed 100; brand slate `#1F2937` +
amber `#F59E0B`; `publish_via` is always `youtube-studio-browser`.
Change a value only in that channel's own `channel.yaml`.
```

**New text:**
```
Defaults: voice `avocado_v2:MAI_03`, speed 100; brand slate `#1F2937` +
amber `#F59E0B`; `publish_via` is `api-first` (YouTube Data API v3) with
`youtube-studio-browser` as the fallback; `youtube_api.privacy_default`
is `private`.
Change a value only in that channel's own `channel.yaml`.
```

### 1d. Stage 8 — Publish (API-first)

**File:** `SYSTEM.md`, `### Stage 8 — Publish`.

**Old text (verbatim):**
```
- **Inputs:** `video.mp4`, `thumbnail.jpg`, `upload-sheet.md`, approval.
- **Steps:** Exact steps in [docs/publish-runbook.md](docs/publish-runbook.md).
  YouTube Studio in the browser only. Audience "Not made for kids"
  (or per `upload_defaults`), language, visibility, category, licence
  from `channel.yaml`. Upload, paste the upload sheet, set the
  thumbnail, wait for the copyright check — it must say
  "No issues found" — then publish.
- **Outputs:** live URL, recorded in the video package / calendar.
- **Checks:** user approved this video before publish; copyright check
  passed; title / description / thumbnail on the live video match the
  upload sheet; close the browser tab when done.
- **Not automated:** upload, publish, and the copyright check. No tool
  in this system publishes. vidIQ cannot publish; Postiz has zero
  integrations connected in this session.
```

**New text:**
```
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
```

### 1e. §7.5 Auto-repurposing — openshorts adapter

**File:** `SYSTEM.md`, `### 7.5 Auto-repurposing`.

**Old text (verbatim, relevant lines):**
```
- **Runs:** per Long, after publish.
  `python3 scripts/repurpose.py --channel channels/<slug> --video NNN-<slug> --clips 3`
  (ffmpeg; plus the Postiz clip tool where supported — note Postiz is
```

**New text (append after the existing `repurpose.py` line; keep the
ffmpeg path as the verified default):**
```
- **Runs:** per Long, after publish.
  `python3 scripts/repurpose.py --channel channels/<slug> --video NNN-<slug> --clips 3`
  (ffmpeg; plus the Postiz clip tool where supported — note Postiz is
  …)
  AI-moment alternative: `python3 scripts/repurpose_openshorts.py
  --channel channels/<slug> --video <long.mp4> --count 3` — uses the
  openshorts engine (Gemini moment detection, face-tracked 9:16
  reframing) when it is installed, and falls back to the ffmpeg clip
  path otherwise. The ffmpeg path cuts given ranges / even splits only
  — it cannot rank viral moments. The engine was studied read-only
  (27 Nov 2026) and its end-to-end run is untested here; do not claim
  it works until a supervised run proves it.
```

### 1f. Captions stage — faster-whisper (check-and-update)

**File:** `SYSTEM.md` (build stages) and `docs/virality-loop.md`.
The captions step was not re-read in this session, so no old→new
quote is given. Patch to apply: wherever the build stages say captions
come from an `.srt` in the package (or are absent), add:
`scripts/captions.py --channel channels/<slug> transcribe --audio
narration.mp3` produces word-level SRT + karaoke ASS + `words.json`
(faster-whisper, local, no key), and `... burn --video video.mp4
--captions captions.ass` burns them in with ffmpeg. Brand colours come
from `channel.yaml`. Also record the two verified hazards in the
relevant troubleshooting note: (a) `scripts/calendar.py` shadows
stdlib `calendar` — see §5 below; (b) faster-whisper 1.2.1 + PyAV
19.0.2 are incompatible on file paths (the script works around it
with ffmpeg decode → numpy array).

### 1g. Competitor tracking — transcript gaps (check-and-update)

**File:** `SYSTEM.md` (§7 competitor section, writes
`channels/<slug>/competitors/<YYYY-Www>.md`) and
`scripts/competitor_watch.py` (owned by another builder — do not edit
here). Patch to apply: add a line that transcript gap analysis feeds
this section —
`python3 scripts/transcript_gap.py --channel channels/<slug> --video
<competitor VIDEO_ID>` fetches the transcript (no API key) and writes
`<video-id>-gap.md` + `.json` (topics covered / missed / hook / pace)
into `channels/<slug>/competitors/`. Note the verified quirk: Big Buck
Bunny (`aqz-KE-bpKQ`) has subtitles disabled, so it returns no
transcript; "Me at the zoo" (`jNQXAC9IVRw`) works.

---

## 2. docs/publish-runbook.md — rewrite as API-first runbook

**File:** `docs/publish-runbook.md` (full rewrite; the old file is
browser-only throughout, so section-by-section old→new is given for
the load-bearing lines and a new structure for the rest).

**Old text (verbatim, title + opening):**
```
# Publish Runbook — YouTube Studio, Step by Step

The ONLY publish route is YouTube Studio in the browser. vidIQ CANNOT
upload or publish YouTube videos (verified in its connector doc).
Postiz publishing is NOT available / verified in this session — the
Postiz connector is connected but `groupList` and `integrationList`
both return EMPTY, zero integrations (verified 27 Nov 2026). Do not
plan a publish step on either tool.
```

**New text (title + opening):**
```
# Publish Runbook — API-First, Browser Fallback

The DEFAULT publish route is the YouTube Data API v3
(`scripts/publish_api.py`); YouTube Studio in the browser is the
fallback. vidIQ CANNOT upload or publish YouTube videos (verified in
its connector doc). Postiz publishing is NOT available / verified in
this session — the Postiz connector is connected but `groupList` and
`integrationList` both return EMPTY, zero integrations (verified
27 Nov 2026). Do not plan a publish step on either tool.
```

**New structure (replace the body; keep the existing pre-publish
checklist, copyright-check rule, and "record the live URL" steps, and
keep the settings-reference table, changing only its `Publish route`
row):**

1. **One-time API setup** (per channel, ~10 min + one browser
   consent) — copy §"One-time API setup" from
   `docs/github-integrations.md` verbatim (Cloud project → enable
   YouTube Data API v3 + Analytics API → External consent screen +
   channel owner as test user → Desktop-app OAuth client →
   `client_secret.json` → one consent → `token.json` → set the app
   "In production"). Add the caveats: 0-quota new projects, compliance
   audit for more quota, quota is per project, reset midnight Pacific.
2. **Before you publish (both routes)** — keep the existing checklist
   (verified package, quality gates, A/B log, user approval for THIS
   video) and add: `python3 scripts/publish_api.py --channel
   channels/<slug> --check-setup` must pass (secrets + token present,
   token refreshes).
3. **Publish steps — API route (default):**
   - `--dry-run` first; read the printed request bodies and quota plan.
   - Live: `python3 scripts/publish_api.py --channel channels/<slug>
     --video video.mp4 --title "…" --description "…" [--tags …]
     [--thumbnail thumb.jpg] [--playlist-id …] [--captions caps.srt]
     [--publish-at 2026-12-01T15:00:00Z]` (privacy defaults to
     `private`; `--publish-at` requires private).
   - Quota table (copy from `docs/github-integrations.md`):
     `videos.insert` 1 (own 100/day bucket); `videos.update` /
     `thumbnails.set` / `playlistItems.insert` ~50 each;
     `captions.insert` ~400 (shared 10,000/day pool).
   - Flip to public only after the copyright check passes:
     `python3 scripts/publish_api.py --channel channels/<slug>
     --update-video VIDEO_ID --privacy public`.
   - Verify the live video once (title / description / thumbnail /
     playlist match the upload sheet), record the URL.
4. **Publish steps — browser route (fallback):** keep the existing
   14 steps unchanged, except step 10 already says leave Private until
   the checks pass — keep that.
5. **After publish** — keep the existing list unchanged.
6. **Settings reference table** — change only this row:

   **Old text (verbatim):**
   ```
   | Publish route | `publishing.publish_via` | `youtube-studio-browser` |
   ```
   **New text:**
   ```
   | Publish route | `publishing.publish_via` | `api-first` (browser fallback) |
   ```
   and add a row:
   ```
   | API privacy default | `youtube_api.privacy_default` | `private` |
   ```
7. **"What is NOT automated" section** — replace with:

   **Old text (verbatim):**
   ```
   ## What is NOT automated

   - Uploading the video file.
   - Setting the title, description, thumbnail, playlist, or audience.
   - The copyright check, and the decision to publish after it.
   - The approval itself.
   - Closing the tab (a human does it).

   No script in this system performs any of the above. Any doc, message,
   or tool output that suggests a script published a video is wrong —
   flag it and do the publish by hand from this runbook.
   ```
   **New text:**
   ```
   ## What is NOT automated

   - The copyright check, and the decision to publish after it.
   - The approval itself (approval for one video never covers another).
   - Closing the tab (a human does it, browser route).

   The API module (`scripts/publish_api.py`) performs the upload, title,
   description, thumbnail, playlist and caption steps ONLY on an
   approved, human-run command, private-first. It never self-schedules
   and never publishes without approval. Live API upload is untested as
   of 27 Nov 2026 — the first live API publish must be a supervised run.
   ```

---

## 3. jobs/ — add a documented api-publish job

**File (NEW):** `jobs/api-publish.md` — follow the contract of the
existing files in `jobs/` (DOCUMENTED COMMAND ONLY header, purpose,
schedule, exact commands; NOT a live cron job).

**Content to create:**

```markdown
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
```

---

## 4. Other files the merge implies (check-and-update, not yet patched)

- **`README.md`** — wherever it says publishing is browser-only /
  manual, add the API-first route with the same one-line summary as
  SYSTEM.md §1a. (Old text not re-read here; quote it when patching.)
- **`templates/upload-sheet.md` and `templates/clip-upload-sheet.md`**
  — the `Publish via` row currently reads
  `{{publish_via}} (from channel.yaml publishing.publish_via:
  youtube-studio-browser)`. Change `youtube-studio-browser` to
  `api-first` (the `{{publish_via}}` placeholder itself is unchanged
  — it now renders the new default). Templates were not edited by this
  merge; patch them in the owning session.
- **`docs/keyword-research.md` / `docs/seo-playbook.md`** — no change
  needed, except: trendspyg is now a documented second signal for the
  trend-radar function (vidIQ stays primary). Add one line pointing at
  `scripts/trends_google.py` if those docs list the trend tools.
- **`docs/virality-loop.md`** — captions: add the faster-whisper
  karaoke-captions step (see §1f). **No change to the loop itself.**
- **`scripts/trend_radar.py`** (owned by another builder — do NOT
  edit here): note the wiring — `scripts/trends_google.py` is a thin
  trendspyg wrapper for the same function. If `trend_radar.py` is ever
  revised, it can call `trends_google.py --mode trending|interest`
  for the Google Trends leg instead of adding its own client. Do not
  wire it in without the owning builder.
- **`scripts/repurpose.py`** (owned by another builder): no change.
  `scripts/repurpose_openshorts.py` is a separate adapter; the two
  coexist (ffmpeg path vs openshorts-engine path).

---

## 5. Pre-existing hazards found during verification (not from this merge)

1. **`scripts/calendar.py` shadows stdlib `calendar`.** — **FIXED
   27 Nov 2026:** renamed to `scripts/calendar_plan.py`; all references
   updated (SYSTEM.md, docs/launch-checklist.md,
   docs/advanced-functions.md, jobs/daily-production.md,
   jobs/sunday-review.md, docs/github-integrations.md). The old
   workaround (pre-import stdlib `calendar`) is no longer needed.
   The renamed script was also given the recipe publish slots
   (Long Mon+Thu, Short Wed+Fri/Sat) so it matches the documented
   cadence; see the verification notes in the final report.
2. **`faster-whisper` 1.2.1 + PyAV 19.0.2 incompatible on file paths**
   (`av.open(..., metadata_errors="ignore")` → TypeError).
   `scripts/captions.py` works around it (ffmpeg decode → numpy
   array). If PyAV is ever pinned below 19, re-test the direct path.
3. **`/tmp` is a 512 MB tmpfs.** The three study clones
   (MoneyPrinterTurbo ~314 MB, openshorts ~175 MB, opensource-clipping)
   filled it to 100% and broke another builder's test run. Clones were
   moved to `~/workspace/.merge-clones/` during this merge and must be
   **deleted once their study notes are written** (this doc +
   `docs/github-integrations.md` are those notes). Do not re-clone
   them into `/tmp`.
