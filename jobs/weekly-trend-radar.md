# Job: Weekly Trend Radar — DOCUMENTED COMMAND ONLY

> This file documents a job. It is NOT a live cron job. Do not treat the
> command below as having run. Create a live schedule only with the
> user's explicit approval, in the parent agent's session.

## Purpose

Surface rising topics before they saturate (trend + outlier radar,
§7.1 in SYSTEM.md) and flag competitor gaps (§7.2), in time for
Tuesday production. The radar feeds the keyword queue — it does not
bypass the keyword check.

## Schedule

- **When:** Weekly, before Tuesday production. Recommended: Monday,
  so candidates can be keyword-checked on Monday and enter the Tuesday
  batch.
- **Cadence:** weekly, once per channel.

## Exact command(s) to schedule

Run from the `youtube-faceless-automation/` directory, one channel at a time:

```bash
# 1. Trend + outlier radar (vidIQ outliers + trending per niche)
python3 scripts/trend_radar.py --channel channels/<slug>

# 2. Competitor tracking (new uploads, titles, gaps)
python3 scripts/competitor_watch.py --channel channels/<slug>
```

Replace `<slug>` with the channel slug. Example from the contract:
`python3 scripts/trend_radar.py --channel channels/demo-cooking`.

## What it produces

- `channels/<slug>/trends/<YYYY-Www>-trend-report.md` — rising topics
  with evidence (channel, video, why it is an outlier / trending).
- `channels/<slug>/competitors/<YYYY-Www>.md` — competitor uploads
  that week, gap list, do-not-duplicate notes.
- Candidate keywords appended to `keywords.md`, each marked
  "trend — verify volume before use".

## What it does NOT produce

- No keyword enters the build order from this job alone. Every
  candidate goes through the normal keyword check (live SERP + vidIQ
  volume / competition) before it is queued. Trendiness without
  verified volume is NO-GO.
- No video, no publish, no title decision.

## Checks after the run

- [ ] Trend report exists with evidence per candidate (not just topic names).
- [ ] Competitor report exists with a gap list.
- [ ] Every candidate in `keywords.md` is marked as trend-sourced and
      un-verified until the keyword check runs.
- [ ] No candidate was promoted to the build order without verified volume.
