# Job: Sunday Review — DOCUMENTED COMMAND ONLY

> This file documents a job. It is NOT a live cron job. Do not treat the
> command below as having run. Create a live schedule only with the
> user's explicit approval, in the parent agent's session.

## Purpose

Run the weekly 15-minute review (Stage 9): health dashboard, retention
lessons, performance alerts, doubling the winner, and the next week's
queue + calendar. The review is the step that closes the virality loop.

## Schedule

- **When:** Sunday, review day (`cadence.review_day` in `channel.yaml`).
- **Duration:** 15 minutes (agenda in `SYSTEM.md` §8).
- **Cadence:** weekly, once per channel.

## Exact command(s) to schedule

Run from the `youtube-faceless-automation/` directory, one channel at a time:

```bash
# 1. Health dashboard (vidIQ analytics only — no invented numbers)
python3 scripts/health_dashboard.py --channel channels/<slug>

# 2. Retention lessons from this week's videos
python3 scripts/retention_loop.py --channel channels/<slug>

# 3. Performance alerts (videos beating the channel average)
python3 scripts/alerts.py --channel channels/<slug>

# 4. Regenerate the 30-day calendar for next week
python3 scripts/calendar_plan.py --channel channels/<slug> --days 30
```

Replace `<slug>` with the channel slug.

## What it produces

- `channels/<slug>/health/<YYYY-Www>-health.md` — subs, views, CTR,
  retention, best and worst video, next actions.
- Updated `channels/<slug>/retention-lessons.md` — dated lessons, one
  per drop point the analytics actually show.
- Alert note(s) for any flagged video — what beat the average and the
  suggested follow-up (part 2 / pinned comment / community post).
- Review note (best / worst video, doubling decision, next actions)
  and updated `keywords.md` + `calendar.md`.

## Decisions the commands do NOT make

The commands produce reports; the operator (with the user where approval
is needed) makes the decisions:

- Which video is the winner to double next week.
- Which follow-up (part 2 / pinned comment / community post) to run
  for an alerted video — the follow-up still goes through Stages 2–8
  and user approval before publish.
- Which trend / competitor items enter the keyword queue (only after
  the keyword check: verified volume, competition).

## Checks after the run

- [ ] Health report exists; every number traces to vidIQ analytics.
- [ ] A doubling decision is recorded (or the note says why there is none).
- [ ] Retention lessons are written down, not just noticed.
- [ ] Next week's queue (Mon + Thu Long, Wed + Fri + Sat Short) is confirmed.
