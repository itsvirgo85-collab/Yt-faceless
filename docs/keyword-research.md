# Keyword Research — The Method

Method: `keyword_research_pro` + `micro_niche_research`, adapted for a
faceless channel. Live SERP first, lowest competition with real volume,
never invented numbers.

## Rules (non-negotiable)

1. **No verified volume = NO-GO.** If vidIQ (or another live source you
   actually checked) did not return a monthly search figure, the keyword
   is rejected. Do not estimate, extrapolate, or borrow a number from
   another niche.
2. **Never invent volume, KD, or CPC.** The only numbers that may appear
   in `keywords.md` are numbers a tool returned in that session, with
   the source and date noted.
3. **Lowest competition wins — among keywords with real volume.**
   A high-volume keyword with high competition loses to a lower-volume
   keyword with low competition when you are a fresh channel.
4. **One video per cluster.** A cluster is a keyword + its close
   variants. One video covers the cluster; the next video targets the
   next cluster.
5. **vidIQ research tools only.** Do NOT use vidIQ generate tools
   (generate titles / scripts / thumbnails need approval + credits —
   forbidden). Research: keyword score, related keywords, questions,
   outliers, trending. vidIQ cannot publish.
6. **Questions are checked, not assumed.** Run questions mode; if it
   returns only junk / sub-threshold questions, record that honestly —
   there is no verified question keyword — and target the head keyword
   with a question hook instead.

## Step-by-step

### 1. Seeds (10–20 phrases)

Write seed phrases the audience would actually type, in the channel's
language, for the channel's topic in `channel.yaml`. Keep English and
non-English seeds separate — never mix languages in one research pass.

Verified example of seeds that failed (demo niche, 27 Nov 2026):
"indoor plant care for beginners", "home workout for beginners no
equipment", "meal prep for one person" — all <750/mo = NO-GO as seeds.
Seeds failing is normal; it is the research working, not a reason to
lower the bar.

### 2. Seed expansion (30 topics)

Expand each surviving seed into topics: sub-topics, formats ("how to",
"mistakes", "for beginners", "in 60 seconds"), and adjacent problems
the same audience has. Aim for ~30 candidate topics before scoring.
This is the `keyword_research_pro` seed-expansion step.

### 3. Live SERP verification

For each candidate, check the live search results: who ranks, what
format wins (Short, Long, listicle video), and whether a faceless
video can plausibly compete. Note the top results, not a guess about
them. If the top 5 are all large channels with the same angle and no
gap, deprioritise the candidate — record why.

### 4. vidIQ scoring

For each remaining candidate, record from vidIQ (research tools only):

- Estimated monthly searches
- Competition score
- Overall score
- Related keywords (for the cluster and the 15 long-tails)
- Questions mode results (if any pass the volume bar)

Pick the **top 5** by the rule in § Rules 3: lowest competition among
those with verified volume. Then build the full list:

- **Top 10 keywords** (head / cluster keywords, in build order)
- **15 long-tail keywords** (from related keywords + questions that
  passed the bar), each assigned to a cluster
- **Build order** — the sequence videos will be made in. The winner
  goes first.

### 5. Clusters

Group the top 10 + 15 long-tails into clusters (one head keyword +
its long-tails). One video per cluster. Write the cluster, its
keyword, its long-tails, and the video it maps to in `keywords.md`.
A long-tail that belongs to no cluster is either its own cluster
(if it has verified volume) or dropped.

### 6. Record it

`channels/<slug>/keywords.md` — one entry per keyword:

```
- keyword: "cooking for one"
  volume: 32868/mo (vidIQ, 27 Nov 2026)
  competition: 30.4
  overall: 68
  cluster: cooking-for-one
  status: queued | in production | published | NO-GO
  notes: winner — lowest competition with real volume of 3 niches tested
```

A NO-GO entry stays in the file with its reason — do not delete it,
or the same dead keyword will be researched again next week.

## Verified reference data (do not copy to another niche)

Verified 27 Nov 2026, vidIQ US, demo niche simple meal prep /
cooking for one:

| Keyword | Monthly searches | Competition | Overall |
| --- | --- | --- | --- |
| cooking for one | 32,868 | 30.4 | 68 |
| beginner workout at home | 37,783 | 39.5 | — |
| best indoor plants | 9,011 | 38.6 | — |

- "cooking for one" was the winner: lowest competition with real volume
  of the 3 niches tested.
- vidIQ questions mode for "cooking for one" returned only 2 junk
  questions, both <750/mo — no verified question keyword exists; the
  demo Short targets "cooking for one" with a question hook.
- Seed phrases listed in Step 1 all <750/mo = NO-GO as seeds.

These figures are evidence for the demo niche only. Your niche needs
its own run. If your run returns different numbers, yours govern.

## Cadence

- Full research pass: at launch (Day 2) and whenever the queue drops
  below 2 weeks of videos.
- Light refresh: weekly, from the trend radar (§7.1 in SYSTEM.md) and
  competitor tracking (§7.2) — new candidates go through Steps 3–4
  before entering the queue.
- Second signal for trends: `scripts/trends_google.py` (trendspyg,
  Google Trends) — vidIQ stays primary. See
  docs/github-integrations.md §8.
- Review gate: after the first 4 videos, check whether any reached
  the channel's own baseline (vidIQ analytics). If none did, revisit
  the keyword picks before producing more — do not keep producing
  into a keyword set that is not working.

## What "good" looks like

- Every keyword in the queue has a source + date next to its volume.
- The top 5 are the lowest-competition keywords with real volume you found.
- Clusters are clean: no two queued videos target the same cluster.
- NO-GO keywords are recorded with reasons, not silently dropped.
