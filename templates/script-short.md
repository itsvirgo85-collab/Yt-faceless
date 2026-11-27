# Short Script — {{title}}

> Channel: {{channel.name}} — niche: {{channel.niche}}
> Video: #{{number}} — short — keyword: {{keyword}}
> Format: 45–60 seconds, 5 scenes x 10 seconds, 1080x1920, 30fps
> Voice: {{voice.id}} — speed {{voice.speed}} — language {{voice.language}}
> (TTS per scene: `tts speak --voice {{voice.id}} --language {{voice.language}} --speed {{voice.speed}} --output voice/cN.mp3 --text "<text>"`)
> Video package: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/`
> Script file: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/script.md`

## Working title

```text
{{title}}
```

- Keyword-first, max 100 characters. Character count: {{title_char_count}} / 100
- Keyword: {{keyword}}

## Hook — first 3 seconds (Scene 1)

The hook must land in the first 3 seconds: state the payoff or the problem
before anything else. No greeting, no channel intro, no throat-clearing.

- Hook line (narration): {{hook}}
- On-screen line: {{hook_on_screen}}

## The one question

Every Short answers exactly ONE question. State it here so the script cannot drift.

- Question: {{question}}
- Answer in one sentence: {{answer}}

## Scenes (5 x 10 seconds)

### Scene 1 — Hook (0:00–0:10)

- Narration: {{scene.1.narration}}
- On-screen lines: {{scene.1.on_screen}}
- Visual description (no faces): {{scene.1.visual}}
- Image: `images/scene1.webp` — Audio: `voice/c1.mp3`

### Scene 2 — Step 1 (0:10–0:20)

- Narration: {{scene.2.narration}}
- On-screen lines: {{scene.2.on_screen}}
- Visual description (no faces): {{scene.2.visual}}
- Image: `images/scene2.webp` — Audio: `voice/c2.mp3`

### Scene 3 — Step 2 (0:20–0:30)

- Narration: {{scene.3.narration}}
- On-screen lines: {{scene.3.on_screen}}
- Visual description (no faces): {{scene.3.visual}}
- Image: `images/scene3.webp` — Audio: `voice/c3.mp3`

### Scene 4 — Step 3 (0:30–0:40)

- Narration: {{scene.4.narration}}
- On-screen lines: {{scene.4.on_screen}}
- Visual description (no faces): {{scene.4.visual}}
- Image: `images/scene4.webp` — Audio: `voice/c4.mp3`

### Scene 5 — Close + subscribe (0:40–0:50 / 0:60)

- Narration: {{scene.5.narration}}
- On-screen lines: {{scene.5.on_screen}}
- Visual description (no faces): {{scene.5.visual}}
- Image: `images/scene5.webp` — Audio: `voice/c5.mp3`

## Numbered steps (summary)

1. {{step.1}}
2. {{step.2}}
3. {{step.3}}

## Close + subscribe

- Close line: {{close}}
- Subscribe CTA: {{subscribe_cta}} (from channel.yaml `seo.subscribe_cta`)
- End screen / next video: {{next_video}}

## Full narration (read-through, in order)

```text
{{full_narration}}
```

- Total narration length: {{narration_word_count}} words — target pace fits 45–60 seconds at speed {{voice.speed}}.
- Check: read it aloud against the 5 x 10s scene plan; no scene may run over its 10 seconds.

## Fact-check notes

Every factual claim in this script must be checked before production.
Do not invent figures, dates, prices, or rules. If a claim cannot be
verified from a named source, cut it.

| # | Claim in the script | Source | Checked (date / by) | Result |
|---:|---------------------|--------|---------------------|--------|
| 1 | {{fact.1.claim}} | {{fact.1.source}} | {{fact.1.checked}} | {{fact.1.result}} |
| 2 | {{fact.2.claim}} | {{fact.2.source}} | {{fact.2.checked}} | {{fact.2.result}} |
| 3 | {{fact.3.claim}} | {{fact.3.source}} | {{fact.3.checked}} | {{fact.3.result}} |

- Unverified claims removed: {{unverified_removed}}
- Fact-check status: {{fact_check_status}}

## Production notes

- Brand colours: primary {{brand.primary}}, accent {{brand.accent}}, background {{brand.background}}, text {{brand.text}}
- Thumbnail: 1280x720 (see `thumbnail.jpg`, built from channel.yaml brand colours)
- Upload sheet: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/upload-sheet.md` (see templates/upload-sheet.md)
- A/B test log: {{ab_test_log}} (see templates/ab-test-log.md)
