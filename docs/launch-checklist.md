# Launch Checklist — 7 Days to a Live Fresh Channel

Day-by-day checklist for launching a fresh faceless channel. Each day
ends with a concrete output. Missed days are skipped, never doubled.

## Before Day 1

- [ ] Pick the niche and topic (one sentence, in `channel.yaml`).
- [ ] Copy the template: `cp -r channels/_template channels/<slug>/`
- [ ] Fill in `channels/<slug>/channel.yaml` completely — name, handle,
      niche, topic, language, country, audience, voice, brand
      (neutral defaults slate `#1F2937` + amber `#F59E0B` — see README.md
      for the one labelled preset example, which is not a default), cadence,
      playlists, upload defaults, publishing, SEO, competitors,
      second language, A/B, alerts, repurpose, batch.
- [ ] Create the YouTube channel itself (in the browser) with that name
      and handle; set the About text and the first playlist shells.

## Day 1 — Setup + keyword seeds

- [ ] Confirm `channel.yaml` is complete and saved.
- [ ] Write 5–10 seed phrases for the niche (what the audience would
      type). Example seed style only — write your own for your niche.
- [ ] Check the channel's About, profile image, and banner are in place.
- [ ] Create the playlist(s) from `channel.yaml` on the channel.
- [ ] Output: `channel.yaml` complete; seed list written down.

## Day 2 — Keyword research (the decision day)

Follow [keyword-research.md](keyword-research.md) exactly.

- [ ] Expand seeds into topics; run live SERP checks.
- [ ] Run vidIQ research (research tools only — no generate tools)
      on each candidate: volume, competition, overall, related keywords.
- [ ] Reject any candidate with no verified volume — NO-GO, no exceptions.
- [ ] Pick the top 10 keywords + 15 long-tails, lowest competition with
      real volume first. One video per cluster.
- [ ] Write the build order into `channels/<slug>/keywords.md`.
- [ ] Generate the 30-day calendar:
      `python3 scripts/calendar_plan.py --channel channels/<slug> --days 30`
- [ ] Output: `keywords.md` (top 10 + 15 long-tails + build order);
      `calendar.md` (30 days).

> Verified example of what a finished Day 2 looks like (demo niche,
> simple meal prep / cooking for one, vidIQ US, 27 Nov 2026):
> winner "cooking for one" — 32,868/mo, competition 30.4, overall 68.
> "beginner workout at home" 37,783/mo, 39.5; "best indoor plants"
> 9,011/mo, 38.6. Seeds all <750/mo = NO-GO. Do not copy these numbers
> to another niche — re-run the research for yours.

## Day 3 — Production: batch the first Shorts

- [ ] Create video packages for the first 3 Shorts (in build order):
      `python3 scripts/new_video.py --channel channels/<slug> --type short --keyword "<keyword>"`
- [ ] Write hook-first scripts (Stage 2, [SYSTEM.md](../SYSTEM.md) §4).
- [ ] Run quality gates on each:
      `python3 scripts/quality_gates.py --channel channels/<slug> --video NNN-<slug>`
      Fix every fail before moving on.
- [ ] Generate per-scene voice clips (Stage 3) and source one image
      per scene (Stage 4). Human no-face pass on every image.
- [ ] Assemble (Stage 5) + verify with ffprobe + frames; save `verify.log`.
- [ ] Build thumbnails (Stage 6), 2 variants each for A/B.
- [ ] Output: 3 Short packages verified, thumbnails ready, upload
      sheets drafted (Stage 7 / SEO pack, human-reviewed).

## Day 4 — Production: first Long + SEO

- [ ] Create the first Long package:
      `python3 scripts/new_video.py --channel channels/<slug> --type long --keyword "<keyword>"`
- [ ] Script (8–10 min, mid-video re-hook), quality gates, voice,
      visuals, assembly, verification — same stages as Day 3.
- [ ] Thumbnail (2 variants) + SEO pack + upload sheet.
- [ ] Run A/B scoring (3 titles, 2 thumbnails) for all 4 videos:
      `python3 scripts/ab_test.py --channel channels/<slug> --video NNN-<slug>`
      Log winners and losers.
- [ ] Output: 1 Long package verified; all 4 videos have a final title,
      thumbnail, and upload sheet.
      Week 1 is a ramp (1 Long); from week 2 the full cadence is
      3 Shorts + 2 Longs per week.

## Day 5 — Publish Short 1

Follow [publish-runbook.md](publish-runbook.md) exactly.

- [ ] User approves Short 1 (title, thumbnail, video).
- [ ] Publish via YouTube Studio in the browser; audience, language,
      visibility, category from `channel.yaml`.
- [ ] Copyright check must say "No issues found" before the video goes
      Public. If it does not, stop and resolve it — do not publish.
- [ ] Record the live URL in the video package and the calendar.
- [ ] Close the browser tab when done.
- [ ] Output: Short 1 live.

## Day 6 — Publish Short 2 + Long 1

- [ ] User approves Short 2 and Long 1.
- [ ] Publish both via YouTube Studio, same checks as Day 5
      (copyright "No issues found", close tab after each).
- [ ] Add both to their playlists; set end screens / cards on the Long
      pointing to Short 1 / the next video.
- [ ] Output: 3 videos live (2 Shorts + 1 Long).

## Day 7 — Sunday review (15 minutes)

Follow [SYSTEM.md](../SYSTEM.md) §8 and [virality-loop.md](virality-loop.md).

- [ ] Run the health dashboard:
      `python3 scripts/health_dashboard.py --channel channels/<slug>`
- [ ] Read vidIQ analytics for the 3 live videos (views, CTR, retention).
      Numbers from vidIQ only — no invented figures.
- [ ] Note one retention lesson per video, if the data shows one.
- [ ] Decide the winner to double next week; queue its follow-up.
- [ ] Regenerate the 30-day calendar; confirm next week's queue
      (Mon + Thu Long, Wed + Fri + Sat Short; Tue production).
- [ ] Output: review note (best / worst, next actions), updated
      `keywords.md` + `calendar.md`.

## After launch — weekly rhythm

Mon Long · Tue production · Wed Short · Thu Long · Fri Short ·
Sat Short · Sun 15-min review. Short 3 from the Day 3 batch ships on
the first Wednesday after launch week if it has not shipped yet; do not
publish two Shorts on one day to catch up.

## Launch blockers — stop and fix, do not work around

- No verified keyword volume → do not pick a keyword; re-run research.
- Quality gate failed → do not assemble; fix the script / scenes.
- ffprobe / frame check failed → do not publish; rebuild.
- No user approval → do not publish.
- Copyright check is not "No issues found" → do not set Public.
