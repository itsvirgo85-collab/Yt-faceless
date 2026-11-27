# Long Script — {{title}}

> Channel: {{channel.name}} — niche: {{channel.niche}}
> Video: #{{number}} — long — keyword: {{keyword}}
> Format: 8–10 minutes, 1920x1080, 30fps — or a long-form target
> duration from `longform.target_duration_minutes` (10 / 30 / 60 min
> and beyond; see docs/long-form.md)
> Voice: {{voice.id}} — speed {{voice.speed}} — language {{voice.language}}
> (TTS per segment: `tts speak --voice {{voice.id}} --language {{voice.language}} --speed {{voice.speed}} --output voice/cN.mp3 --text "<text>"`)
> Video package: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/`
> Script file: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/script.md`

## Working title

```text
{{title}}
```

- Keyword-first, max 100 characters. Character count: {{title_char_count}} / 100
- Keyword: {{keyword}}
- Cluster / pillar: {{cluster}} (see keywords.md — this Long anchors its cluster)
- Target duration: {{target_duration_minutes}} minutes ({{target_word_count}} words at ~150 wpm)

## Chapter structure (long-form)

A Long over 10 minutes is split into chapters of about 5 minutes each
(6 chapters for 30 minutes, 12 for 60 minutes). Every chapter is a
self-contained mini-video inside the Long:

- **Chapter hook** — the first scene of each chapter opens with its own
  hook: a question, a surprise, or a promise that names what this
  chapter delivers. Chapter 1's hook is the video hook (see below).
- **Chapter payoff** — the last scene of each chapter delivers the
  promised result for that chapter, in one sentence, before the next
  chapter starts. A chapter that ends without its payoff fails the
  chapter-completeness quality gate.
- **Chapter title** — each chapter has a short on-screen title
  (`chapter_title` in scenes.yaml), shown on its first scene.
- **Recurring hooks** — a hook or re-hook lands at least every ~5
  minutes of narration (i.e. at every chapter boundary). The viewer
  should never go more than one chapter without being told what comes
  next and why it matters. The recurring-hooks quality gate enforces
  this: hook timestamps more than 360 seconds apart FAIL.
- **Chapter map** — list the chapters here with their timestamps
  before writing the body, so the script stays on time:

| Chapter | Title | Starts | Hook (one line) | Payoff (one line) |
|---:|---|---|---|---|
| 1 | {{chapter.1.title}} | 0:00 | {{chapter.1.hook}} | {{chapter.1.payoff}} |
| 2 | {{chapter.2.title}} | {{chapter.2.timestamp}} | {{chapter.2.hook}} | {{chapter.2.payoff}} |
| 3 | {{chapter.3.title}} | {{chapter.3.timestamp}} | {{chapter.3.hook}} | {{chapter.3.payoff}} |
| 4 | {{chapter.4.title}} | {{chapter.4.timestamp}} | {{chapter.4.hook}} | {{chapter.4.payoff}} |
| 5 | {{chapter.5.title}} | {{chapter.5.timestamp}} | {{chapter.5.hook}} | {{chapter.5.payoff}} |
| 6 | {{chapter.6.title}} | {{chapter.6.timestamp}} | {{chapter.6.hook}} | {{chapter.6.payoff}} |

> Add or remove chapter rows to fit the target duration (one row per
> ~5 minutes). Each chapter maps to the scenes in scenes.yaml that
> carry the same `chapter` number, `chapter_title`, `chapter_hook`
> (first scene) and `chapter_payoff` (last scene).

## Hook (0:00–0:30)

State the payoff or the problem in the first 30 seconds. No greeting, no
channel intro before the hook. Tell the viewer exactly what they will be
able to do by the end.

- Hook line (narration): {{hook}}
- On-screen line: {{hook_on_screen}}
- Promise / outcome: {{promise}}

## Intro (0:30–1:00)

- Who this is for: {{intro_audience}}
- What the video covers (roadmap, in order): {{intro_roadmap}}
- What it does NOT cover: {{intro_scope}}

## Segments (with timestamps)

### Segment 1 — {{segment.1.title}} ({{segment.1.timestamp}})

- Narration: {{segment.1.narration}}
- On-screen lines: {{segment.1.on_screen}}
- Visual description (no faces): {{segment.1.visual}}
- Key point: {{segment.1.key_point}}

### Segment 2 — {{segment.2.title}} ({{segment.2.timestamp}})

- Narration: {{segment.2.narration}}
- On-screen lines: {{segment.2.on_screen}}
- Visual description (no faces): {{segment.2.visual}}
- Key point: {{segment.2.key_point}}

### Segment 3 — {{segment.3.title}} ({{segment.3.timestamp}})

- Narration: {{segment.3.narration}}
- On-screen lines: {{segment.3.on_screen}}
- Visual description (no faces): {{segment.3.visual}}
- Key point: {{segment.3.key_point}}

### Segment 4 — {{segment.4.title}} ({{segment.4.timestamp}})

- Narration: {{segment.4.narration}}
- On-screen lines: {{segment.4.on_screen}}
- Visual description (no faces): {{segment.4.visual}}
- Key point: {{segment.4.key_point}}

### Segment 5 — {{segment.5.title}} ({{segment.5.timestamp}})

- Narration: {{segment.5.narration}}
- On-screen lines: {{segment.5.on_screen}}
- Visual description (no faces): {{segment.5.visual}}
- Key point: {{segment.5.key_point}}

> Add or remove segments to fit the target duration. Keep the same per-segment
> fields (title, timestamp, narration, on-screen lines, visual, key point)
> for every segment. One segment = one scene block in scenes.yaml.
> For long-form (30/60 min), segments are grouped into ~5-minute chapters:
> each chapter's first segment carries the chapter hook and its last
> segment carries the chapter payoff (see "Chapter structure" above).

## Mistakes / pitfalls

The mistakes section is what makes the video worth watching to the end.
List the common mistakes viewers make on this topic, and the fix for each.

| # | Mistake | Why it hurts | Fix |
|---:|---|---|---|
| 1 | {{mistake.1.name}} | {{mistake.1.why}} | {{mistake.1.fix}} |
| 2 | {{mistake.2.name}} | {{mistake.2.why}} | {{mistake.2.fix}} |
| 3 | {{mistake.3.name}} | {{mistake.3.why}} | {{mistake.3.fix}} |

## Checklist (recap for the viewer)

1. {{checklist.1}}
2. {{checklist.2}}
3. {{checklist.3}}
4. {{checklist.4}}
5. {{checklist.5}}

## Close + subscribe

- Recap (one sentence): {{close_recap}}
- Close line: {{close}}
- Subscribe CTA: {{subscribe_cta}} (from channel.yaml `seo.subscribe_cta`)
- Next video / playlist: {{next_video}} — playlist: {{playlist}}

## Full narration (read-through, in order)

```text
{{full_narration}}
```

- Total narration length: {{narration_word_count}} words — target pace fits 8–10 minutes at speed {{voice.speed}}.
- Long-form pace: ~150 words per minute, so a 30-minute Long needs ~4,500 words and a 60-minute Long ~9,000 words. Check the word count against the target duration before recording voice.
- Check: read it aloud against the segment timestamps; no segment may run materially over its planned length.

## Fact-check notes

Every factual claim in this script must be checked before production.
Do not invent figures, dates, prices, or rules. If a claim cannot be
verified from a named source, cut it.

| # | Claim in the script | Source | Checked (date / by) | Result |
|---:|---------------------|--------|---------------------|--------|
| 1 | {{fact.1.claim}} | {{fact.1.source}} | {{fact.1.checked}} | {{fact.1.result}} |
| 2 | {{fact.2.claim}} | {{fact.2.source}} | {{fact.2.checked}} | {{fact.2.result}} |
| 3 | {{fact.3.claim}} | {{fact.3.source}} | {{fact.3.checked}} | {{fact.3.result}} |
| 4 | {{fact.4.claim}} | {{fact.4.source}} | {{fact.4.checked}} | {{fact.4.result}} |
| 5 | {{fact.5.claim}} | {{fact.5.source}} | {{fact.5.checked}} | {{fact.5.result}} |

- Unverified claims removed: {{unverified_removed}}
- Fact-check status: {{fact_check_status}}

## Production notes

- Brand colours: primary {{brand.primary}}, accent {{brand.accent}}, background {{brand.background}}, text {{brand.text}}
- Thumbnail: 1280x720 (see `thumbnail.jpg`, built from channel.yaml brand colours)
- Repurpose: {{repurpose.clips_per_long}} Shorts clips from this Long (see channel.yaml `repurpose.clips_per_long` and templates/clip-upload-sheet.md)
- Upload sheet: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/upload-sheet.md` (see templates/upload-sheet.md)
- A/B test log: {{ab_test_log}} (see templates/ab-test-log.md)
