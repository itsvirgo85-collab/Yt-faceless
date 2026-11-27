# Upload Sheet — {{title}}

> Channel: {{channel.name}} ({{channel.handle}}) — niche: {{channel.niche}}
> Video: #{{number}} — {{type}} (short | long) — keyword: {{keyword}}
> Video package: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/`
> File: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/video.mp4`
> Thumbnail: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/thumbnail.jpg`
> Script: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/script.md`
> Verification log: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/verify.log`

## Verification block

Complete this block BEFORE uploading. Do not publish until every line is checked.

- [ ] Video file: {{file}} — duration {{duration}} (Short 45–60s / Long 8–10 min)
- [ ] Resolution: {{resolution}} (Short 1080x1920 / Long 1920x1080), 30fps
- [ ] Audio: narration present in every scene, no silence / clipping / overlap
- [ ] Thumbnail: 1280x720, brand colours from config (primary {{brand.primary}}, accent {{brand.accent}}), title text readable at small size
- [ ] Title is exact — see below (keyword-first, max 100 characters)
- [ ] Description copied exactly — see below
- [ ] Tags: exactly 10 — see below
- [ ] Playlist: {{playlist}}
- [ ] Upload settings match the settings block below
- [ ] Copyright check: {{copyright_check}} (required before publish — see channel.yaml `publishing.copyright_check_required`)
- [ ] Approval: {{approved_by}} on {{approved_date}} (required — `publishing.approve_before_publish: true`)
- [ ] Frame checks passed — see "Frame checks" below
- [ ] verify.log reviewed: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/verify.log`

## Exact title (copy exactly — keyword-first, max 100 characters)

```text
{{title}}
```

- Character count: {{title_char_count}} / 100
- Keyword: {{keyword}} — appears at the start of the title: {{keyword_first}}
- Title variants tested (see templates/ab-test-log.md): {{ab_test_log}}

## Description (copy-paste exactly)

```text
{{description_hook}}

{{description_steps}}

{{subscribe_cta}}

{{description_hashtags}}
```

- Hook (first 1–2 lines, visible before "more"): {{description_hook}}
- Steps / what the video covers: {{description_steps}}
- Subscribe CTA: {{subscribe_cta}} (from channel.yaml `seo.subscribe_cta`)
- Hashtags: {{description_hashtags}} (from channel.yaml `seo.default_hashtags` + video tags; max 3–5 total in the description)

## Tags (exactly 10)

Copy these 10 tags in this order:

1. {{tag.1}}
2. {{tag.2}}
3. {{tag.3}}
4. {{tag.4}}
5. {{tag.5}}
6. {{tag.6}}
7. {{tag.7}}
8. {{tag.8}}
9. {{tag.9}}
10. {{tag.10}}

- Channel tag (from channel.yaml `seo.channel_tag`): {{channel_tag}}
- Keyword tag: {{keyword}}

## Playlist

- Playlist: {{playlist}}
- Playlist description (from channel.yaml): {{playlist_description}}

## Upload settings

| Setting | Value |
|---|---|
| Audience | {{audience}} (default: "Not made for kids" — from channel.yaml `upload_defaults.audience`) |
| Language | {{language}} (default: {{channel.language}}) |
| Visibility | {{visibility}} (default: Public — only after approval) |
| Category | {{category}} (default: "Howto & Style" — from channel.yaml `upload_defaults.category`) |
| Licence | {{license}} (default: Standard — from channel.yaml `upload_defaults.license`) |
| Playlist | {{playlist}} |
| Thumbnail | `thumbnail.jpg` (1280x720) |
| Publish via | {{publish_via}} (from channel.yaml `publishing.publish_via`: api-first) |
| Close tab after publish | {{close_tab_after_publish}} (from channel.yaml `publishing.close_tab_after_publish`) |

## Narration per scene

Voice: {{voice.id}} — speed {{voice.speed}} — language {{voice.language}}
(TTS: `tts speak --voice {{voice.id}} --language {{voice.language}} --speed {{voice.speed}} --output voice/cN.mp3 --text "<text>"` — one clip per scene.)

### Scene 1 (0:00–0:10)

- Narration: {{scene.1.narration}}
- Audio file: `voice/c1.mp3`

### Scene 2 (0:10–0:20)

- Narration: {{scene.2.narration}}
- Audio file: `voice/c2.mp3`

### Scene 3 (0:20–0:30)

- Narration: {{scene.3.narration}}
- Audio file: `voice/c3.mp3`

### Scene 4 (0:30–0:40)

- Narration: {{scene.4.narration}}
- Audio file: `voice/c4.mp3`

### Scene 5 (0:40–0:50 / 0:60)

- Narration: {{scene.5.narration}}
- Audio file: `voice/c5.mp3`

> For Longs, add one subsection per segment instead of per 10-second scene,
> matching the segments in templates/script-long.md. Keep the same fields:
> narration + audio file per segment.

## Scenes

| # | Time | On-screen text | Visual (no faces) | Image |
|---:|---|---|---|---|
| 1 | {{scene.1.time}} | {{scene.1.on_screen}} | {{scene.1.visual}} | `images/scene1.webp` |
| 2 | {{scene.2.time}} | {{scene.2.on_screen}} | {{scene.2.visual}} | `images/scene2.webp` |
| 3 | {{scene.3.time}} | {{scene.3.on_screen}} | {{scene.3.visual}} | `images/scene3.webp` |
| 4 | {{scene.4.time}} | {{scene.4.on_screen}} | {{scene.4.visual}} | `images/scene4.webp` |
| 5 | {{scene.5.time}} | {{scene.5.on_screen}} | {{scene.5.visual}} | `images/scene5.webp` |

## Notes

- {{notes}}
- Fact-check status: {{fact_check_status}} (see "Fact-check notes" in the script)
- Known issues / re-takes: {{known_issues}}

## Frame checks

Check frames in `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/frames/`:

- [ ] Scene 1 frame: {{frame_check.1}}
- [ ] Scene 2 frame: {{frame_check.2}}
- [ ] Scene 3 frame: {{frame_check.3}}
- [ ] Scene 4 frame: {{frame_check.4}}
- [ ] Scene 5 frame: {{frame_check.5}}
- [ ] No black frames, no frozen frames, no text cut off at the edges
- [ ] On-screen text matches narration in every scene
- [ ] Brand colours (primary {{brand.primary}}, accent {{brand.accent}}) consistent across scenes

## A/B test log

- A/B test log: {{ab_test_log}} (see templates/ab-test-log.md)
- Title variants tested: {{ab_test.title_variants}} (from channel.yaml `ab_test.title_variants`: 3)
- Thumbnail variants tested: {{ab_test.thumbnail_variants}} (from channel.yaml `ab_test.thumbnail_variants`: 2)
- Winner: {{ab_test.winner}} — evidence: {{ab_test.evidence}}

## After publishing

- [ ] Published URL: {{youtube_url}}
- [ ] Added to `published.json` (number {{number}}, type {{type}}, keyword {{keyword}}, playlist {{playlist}}, published_at {{published_at}})
- [ ] Queue status updated to `published` in `queue.json`
- [ ] Browser tab closed after publish (per channel.yaml `publishing.close_tab_after_publish`)
- [ ] 7-day views / CTR to be filled from vidIQ analytics only — never invent (see `published.json` notes)
