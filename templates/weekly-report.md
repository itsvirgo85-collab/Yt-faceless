# Weekly Review Report — {{channel.name}} — Week of {{week_start}} to {{week_end}}

> Channel: {{channel.name}} ({{channel.handle}}) — niche: {{channel.niche}}
> Review day: {{cadence.review_day}} (from channel.yaml `cadence.review_day`)
> All figures below come from vidIQ analytics only. Never invent a figure.
> If a figure is not available in vidIQ, leave it blank and say so.

## Headline figures (from vidIQ analytics only)

| Metric | This week | Last week | Change |
|---|---:|---:|---|
| Subscribers (total) | {{subs_total}} | {{subs_last_week}} | {{subs_change}} |
| New subscribers | {{subs_new}} | {{subs_new_last_week}} | {{subs_new_change}} |
| Views | {{views}} | {{views_last_week}} | {{views_change}} |
| Watch time (hours) | {{watch_time_hours}} | {{watch_time_last_week}} | {{watch_time_change}} |
| CTR (channel average) | {{ctr}} | {{ctr_last_week}} | {{ctr_change}} |
| Average view duration | {{avg_view_duration}} | {{avg_view_duration_last_week}} | {{avg_view_duration_change}} |
| Retention (average % viewed) | {{retention}} | {{retention_last_week}} | {{retention_change}} |

## Videos published this week

| # | Title | Type | Keyword | Published | Views (7d) | CTR | Retention |
|---:|---|---|---|---|---:|---:|---:|
| {{number.1}} | {{video.1.title}} | {{video.1.type}} | {{video.1.keyword}} | {{video.1.published_at}} | {{video.1.views_7d}} | {{video.1.ctr}} | {{video.1.retention}} |
| {{number.2}} | {{video.2.title}} | {{video.2.type}} | {{video.2.keyword}} | {{video.2.published_at}} | {{video.2.views_7d}} | {{video.2.ctr}} | {{video.2.retention}} |
| {{number.3}} | {{video.3.title}} | {{video.3.type}} | {{video.3.keyword}} | {{video.3.published_at}} | {{video.3.views_7d}} | {{video.3.ctr}} | {{video.3.retention}} |
| {{number.4}} | {{video.4.title}} | {{video.4.type}} | {{video.4.keyword}} | {{video.4.published_at}} | {{video.4.views_7d}} | {{video.4.ctr}} | {{video.4.retention}} |

- Cadence check: {{cadence.shorts_per_week}} Shorts + {{cadence.longs_per_week}} Long planned vs {{published_shorts}} Shorts + {{published_longs}} Long actually published.

## Best video

- Best video: {{best_video.title}} (#{{best_video.number}}, {{best_video.type}})
- Why it was best (figures from vidIQ analytics only): {{best_video.why}}
- Views (7d): {{best_video.views_7d}} — CTR: {{best_video.ctr}} — Retention: {{best_video.retention}}
- What to repeat: {{best_video.repeat}}

## Worst video

- Worst video: {{worst_video.title}} (#{{worst_video.number}}, {{worst_video.type}})
- Why it was worst (figures from vidIQ analytics only): {{worst_video.why}}
- Views (7d): {{worst_video.views_7d}} — CTR: {{worst_video.ctr}} — Retention: {{worst_video.retention}}
- What to fix / avoid: {{worst_video.fix}}

## Trend radar summary

Summary of the trend radar for this week (see scripts/trend_radar.py).
List only trends actually found by the radar, with their source and date.

| Trend / keyword | Source | Date found | Action (queue / watch / ignore) |
|---|---|---|---|
| {{trend.1.keyword}} | {{trend.1.source}} | {{trend.1.date}} | {{trend.1.action}} |
| {{trend.2.keyword}} | {{trend.2.source}} | {{trend.2.date}} | {{trend.2.action}} |
| {{trend.3.keyword}} | {{trend.3.source}} | {{trend.3.date}} | {{trend.3.action}} |

- New keywords added to keywords.md this week: {{new_keywords}}
- Keywords demoted / skipped this week (with reason): {{demoted_keywords}}

## Competitor notes

Notes on the competitors listed in channel.yaml `competitors`
(see scripts/competitor_watch.py). Figures from vidIQ analytics only.

| Competitor | Notable video / move | Views / performance | What it means for {{channel.name}} |
|---|---|---|---|
| {{competitor.1.name}} | {{competitor.1.move}} | {{competitor.1.performance}} | {{competitor.1.implication}} |
| {{competitor.2.name}} | {{competitor.2.move}} | {{competitor.2.performance}} | {{competitor.2.implication}} |
| {{competitor.3.name}} | {{competitor.3.move}} | {{competitor.3.performance}} | {{competitor.3.implication}} |

## Retention lessons

What retention data (from vidIQ analytics only) taught this week:

1. {{retention_lesson.1}}
2. {{retention_lesson.2}}
3. {{retention_lesson.3}}

- Drop-off point most videos share: {{retention_dropoff}}
- Change to test next week: {{retention_test}}

## A/B test outcomes this week

- Titles tested: {{ab_titles_tested}} — winner: {{ab_title_winner}} (see templates/ab-test-log.md)
- Thumbnails tested: {{ab_thumbnails_tested}} — winner: {{ab_thumbnail_winner}}
- Lesson: {{ab_lesson}}

## Alerts

- Velocity alerts triggered (see channel.yaml `alerts`: multiplier {{alerts.velocity_multiplier}} over {{alerts.window_days}} days): {{alerts_triggered}}
- Action taken: {{alerts_action}}

## Next actions

1. {{next_action.1}}
2. {{next_action.2}}
3. {{next_action.3}}
4. {{next_action.4}}
5. {{next_action.5}}

- Next production day: {{cadence.production_day}} — queue: {{next_queue}}
- Queue status: see `queue.json` (next number: {{next_number}})
