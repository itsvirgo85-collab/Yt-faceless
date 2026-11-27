# Job: Weekly Health Dashboard — DOCUMENTED COMMAND ONLY

> This file documents a job. It is NOT a live cron job. Do not treat the
> command below as having run. Create a live schedule only with the
> user's explicit approval, in the parent agent's session.

## Purpose

Produce the one weekly channel health report (§7.10 in SYSTEM.md):
subs, views, CTR, retention, best and worst video, next actions —
from vidIQ analytics only. The Sunday review reads this report.

## Schedule

- **When:** Weekly, Sunday, before the Sunday review.
- **Cadence:** weekly, once per channel.

## Exact command(s) to schedule

Run from the `youtube-faceless-automation/` directory, one channel at a time:

```bash
python3 scripts/health_dashboard.py --channel channels/<slug>
```

Replace `<slug>` with the channel slug.

## What it produces

- `channels/<slug>/health/<YYYY-Www>-health.md` — subs, views, CTR,
  retention, best and worst video, next actions.

## Rules for the report

- Every number comes from vidIQ analytics. No invented numbers.
- If vidIQ does not return a figure, the report says "not available"
  — it does not guess.
- Best / worst video are named by the analytics, not by opinion.
- Next actions name an owner (the operator) and a date.

## Checks after the run

- [ ] Health report exists for this week.
- [ ] Every figure traces to vidIQ analytics (source + date noted).
- [ ] Best and worst video are named.
- [ ] Next actions are written with owner + date, and carried into the
      Sunday review note.
