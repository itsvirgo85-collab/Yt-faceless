# A/B Test Log — {{title}}

> Channel: {{channel.name}} — niche: {{channel.niche}}
> Video: #{{number}} — {{type}} (short | long) — keyword: {{keyword}}
> Video package: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/`
> Published URL: {{youtube_url}} — published at: {{published_at}}
> Variants from channel.yaml: {{ab_test.title_variants}} title variants, {{ab_test.thumbnail_variants}} thumbnail variants
> Scores below are vidIQ scores only. Never invent a score.

## Title variants ({{ab_test.title_variants}} variants)

Score each title variant with vidIQ before choosing. Record the score,
the date scored, and the result. The published title is the winner unless
noted otherwise, with the evidence stated.

| # | Title variant | vidIQ score | Scored (date) | Result |
|---:|---|---|---:|---|
| 1 | {{title_variant.1}} | {{title_variant.1.score}} | {{title_variant.1.scored_date}} | {{title_variant.1.result}} |
| 2 | {{title_variant.2}} | {{title_variant.2.score}} | {{title_variant.2.scored_date}} | {{title_variant.2.result}} |
| 3 | {{title_variant.3}} | {{title_variant.3.score}} | {{title_variant.3.scored_date}} | {{title_variant.3.result}} |

- Published title: {{title}}
- Why this title won: {{title_winner_reason}}

## Thumbnail variants ({{ab_test.thumbnail_variants}} variants)

Score each thumbnail variant with vidIQ before choosing. Record the score,
the date scored, and the result.

| # | Thumbnail variant | File | vidIQ score | Scored (date) | Result |
|---:|---|---|---:|---|---|
| 1 | {{thumbnail_variant.1.description}} | {{thumbnail_variant.1.file}} | {{thumbnail_variant.1.score}} | {{thumbnail_variant.1.scored_date}} | {{thumbnail_variant.1.result}} |
| 2 | {{thumbnail_variant.2.description}} | {{thumbnail_variant.2.file}} | {{thumbnail_variant.2.score}} | {{thumbnail_variant.2.scored_date}} | {{thumbnail_variant.2.result}} |

- Published thumbnail: {{thumbnail}} (`thumbnail.jpg`, 1280x720, brand colours primary {{brand.primary}}, accent {{brand.accent}})
- Why this thumbnail won: {{thumbnail_winner_reason}}

## Winner + evidence

- Winning title: {{winner.title}} — vidIQ score: {{winner.title_score}} — evidence: {{winner.title_evidence}}
- Winning thumbnail: {{winner.thumbnail}} — vidIQ score: {{winner.thumbnail_score}} — evidence: {{winner.thumbnail_evidence}}
- Decision date: {{winner.decision_date}} — decided by: {{winner.decided_by}}

## Losers logged

Log every losing variant so it is not re-tested blindly later.
A loser is not deleted — it is recorded here with why it lost.

| Variant | Type (title / thumbnail) | vidIQ score | Why it lost |
|---|---|---:|---|
| {{loser.1.variant}} | {{loser.1.type}} | {{loser.1.score}} | {{loser.1.reason}} |
| {{loser.2.variant}} | {{loser.2.type}} | {{loser.2.score}} | {{loser.2.reason}} |
| {{loser.3.variant}} | {{loser.3.type}} | {{loser.3.score}} | {{loser.3.reason}} |

## Post-publish check (from vidIQ analytics only)

Fill in after the video has been live long enough to judge — never invent.

- CTR (7 days): {{ctr_7d}} — source: vidIQ analytics
- Views (7 days): {{views_7d}} — source: vidIQ analytics
- Verdict: {{verdict}} (winner confirmed / winner underperformed / inconclusive — with evidence)
- Follow-up action: {{follow_up}}
