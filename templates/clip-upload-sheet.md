# Repurposed Clip Upload Sheet — {{title}}

> Channel: {{channel.name}} ({{channel.handle}}) — niche: {{channel.niche}}
> Clip: #{{clip_number}} of {{repurpose.clips_per_long}} clips from Long #{{source_number}}
> Source Long: {{source_title}} (#{{source_number}}, keyword {{source_keyword}})
> Source Long URL: {{source_youtube_url}}
> Source Long package: `channels/{{channel.slug}}/videos/{{source_number}}-{{source_slug}}/`
> Clip package: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/`
> File: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/video.mp4`
> Caption style: {{repurpose.caption_style}} (from channel.yaml `repurpose.caption_style`: burned-in)

## Verification block

Complete this block BEFORE uploading. Do not publish until every line is checked.

- [ ] Clip file: {{file}} — duration {{duration}} (45–60s), 1080x1920, 30fps
- [ ] Clip is cut from the source Long at the timestamps below — no new narration recorded
- [ ] Captions: {{repurpose.caption_style}} — readable, in sync, no text cut off
- [ ] Audio: source audio intact, no silence / clipping at the cut points
- [ ] Thumbnail: 1280x720, brand colours from config (primary {{brand.primary}}, accent {{brand.accent}})
- [ ] Title is exact — see below (keyword-first, max 100 characters)
- [ ] Description copied exactly — see below
- [ ] Tags: exactly 10 — see below
- [ ] Playlist: {{playlist}}
- [ ] Upload settings match the settings block below
- [ ] Copyright check: {{copyright_check}} (required before publish)
- [ ] Approval: {{approved_by}} on {{approved_date}} (required — `publishing.approve_before_publish: true`)
- [ ] Frame checks passed — see "Frame checks" below
- [ ] verify.log reviewed: `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/verify.log`

## Source Long

- Source Long: {{source_title}} — #{{source_number}} — {{source_youtube_url}}
- Source keyword: {{source_keyword}} — source playlist: {{source_playlist}}
- Clip timestamps in the source Long: {{clip_start}} – {{clip_end}} ({{clip_duration}})
- Clip hook (first 3 seconds, must work standalone): {{clip_hook}}
- Why this moment works as a Short: {{clip_reason}}

## Clip timestamps

| Clip | Source start | Source end | Duration | Hook |
|---:|---|---|---|---|
| {{clip_number}} | {{clip_start}} | {{clip_end}} | {{clip_duration}} | {{clip_hook}} |

- Cut points checked for clean audio in/out: {{cut_check}}
- Captions re-timed for the clip (not the Long's timings): {{captions_retimed}}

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

Full video: {{source_youtube_url}}

{{subscribe_cta}}

{{description_hashtags}}
```

- Hook (first 1–2 lines): {{description_hook}}
- Link back to the source Long: {{source_youtube_url}}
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

## Narration / audio (from the source Long — no new recording)

- Source segment narration (for reference only — do not re-record): {{source_narration}}
- Audio file: cut from the source Long at {{clip_start}} – {{clip_end}}
- Caption style: {{repurpose.caption_style}}

## Scenes (clip frames)

| # | Time in clip | On-screen text | Visual (no faces) |
|---:|---|---|---|
| 1 | {{scene.1.time}} | {{scene.1.on_screen}} | {{scene.1.visual}} |
| 2 | {{scene.2.time}} | {{scene.2.on_screen}} | {{scene.2.visual}} |
| 3 | {{scene.3.time}} | {{scene.3.on_screen}} | {{scene.3.visual}} |

## Notes

- {{notes}}
- Fact-check status: {{fact_check_status}} (inherited from the source Long's script — re-check if the clip adds any new claim)

## Frame checks

Check frames in `channels/{{channel.slug}}/videos/{{number}}-{{slug}}/frames/`:

- [ ] Opening frame (hook visible in first 3 seconds): {{frame_check.1}}
- [ ] Mid-clip frame: {{frame_check.2}}
- [ ] Closing frame: {{frame_check.3}}
- [ ] No black frames, no frozen frames, no text cut off at the edges
- [ ] Captions ({{repurpose.caption_style}}) readable on every checked frame

## A/B test log

- A/B test log: {{ab_test_log}} (see templates/ab-test-log.md)
- Title variants tested: {{ab_test.title_variants}} (from channel.yaml `ab_test.title_variants`: 3)
- Thumbnail variants tested: {{ab_test.thumbnail_variants}} (from channel.yaml `ab_test.thumbnail_variants`: 2)
- Winner: {{ab_test.winner}} — evidence: {{ab_test.evidence}}

## After publishing

- [ ] Published URL: {{youtube_url}}
- [ ] Added to `published.json` (number {{number}}, type short, keyword {{keyword}}, playlist {{playlist}}, published_at {{published_at}}, source Long #{{source_number}})
- [ ] Queue status updated to `published` in `queue.json`
- [ ] Browser tab closed after publish (per channel.yaml `publishing.close_tab_after_publish`)
- [ ] 7-day views / CTR to be filled from vidIQ analytics only — never invent (see `published.json` notes)
