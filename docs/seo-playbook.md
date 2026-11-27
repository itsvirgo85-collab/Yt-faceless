# SEO Playbook — Titles, Descriptions, Tags, Playlists

## Title

- **Keyword first.** The target keyword (or its closest natural form)
  goes at the start of the title.
- **Max 100 characters.** Count before publishing; YouTube truncates
  past ~60–70 characters in most surfaces, so the keyword and the hook
  must survive truncation.
- **One promise, kept by the video.** The title promises what the first
  30 seconds deliver. No clickbait the video does not pay off —
  retention punishes it (see [virality-loop.md](virality-loop.md)).
- **Shorts:** add `#Shorts` at the end of the title when the channel
  uses it (check `channel.yaml` seo defaults — do not add it if the
  channel does not use it).
- **3 variants per video.** Draft 3 titles, score each with vidIQ
  score title (research tool — scoring a title you wrote is research;
  vidIQ *generate* titles is forbidden), pick the winner with the
  scores as evidence, log the losers. See
  [advanced-functions.md](advanced-functions.md) §3 and
  [SYSTEM.md](../SYSTEM.md) §7.3.

Title scoring checklist (apply to each variant):

- [ ] Keyword in the first ~30 characters
- [ ] ≤100 characters total
- [ ] Readable out loud in one breath
- [ ] Promise matches the hook in the first 3 seconds
- [ ] No misleading claim, no invented figure

## Description

Structure, in order:

1. **Hook (1–2 lines).** Restate the promise + the keyword, in the
   viewer's words. This is what shows in search — it must work alone.
2. **Steps / what the video covers (3–5 lines).** One line per scene
   group or step, in order. No extra claims beyond the video.
3. **Subscribe CTA.** The line from `channel.yaml` seo `subscribe_cta`,
   verbatim (same line on every video, so subscribers learn it).
4. **Hashtags (3–5 max).** From `channel.yaml` seo `default_hashtags`
   plus the keyword hashtag where natural. Never more than 5, never a
   hashtag the video is not about.
5. **Links (optional, only if real).** Playlist link and/or the next
   video in the cluster. Only link to videos that exist.

The SEO auto-pack (`scripts/seo_pack.py`, see
[advanced-functions.md](advanced-functions.md) §12) generates this as a
draft from the keyword cluster + related questions. A human reviews
the draft against this playbook before it goes on the upload sheet.
Generated text is never published unreviewed.

## Tags — 10 per video

- Exactly 10 tags (or as close as the video supports — never pad with
  irrelevant tags to reach 10).
- Tag 1: the exact target keyword.
- Tags 2–4: cluster long-tails from `keywords.md`.
- Tags 5–7: related keywords from vidIQ related-keywords research.
- Tag 8: the `channel_tag` from `channel.yaml` seo.
- Tags 9–10: format / audience tags (e.g. the niche term, "for
  beginners" where true).
- No tag that the video is not about. No invented terms. No tag-stuffing
  with a competitor's channel name.

## Playlist

- Every video belongs to exactly one playlist (from `channel.yaml`
  playlists). The playlist is named for the series / cluster, not for
  a single video.
- Add the video to the playlist at publish time (YouTube Studio).
- The Long's end screen points to the next video in the same playlist;
  the Short's description links the playlist where the channel uses
  description links.

## End screens and cards (Longs)

- **End screen (last 20 seconds):** subscribe element + next video in
  the playlist / cluster. Set it in YouTube Studio after upload.
- **Cards (1–2 per Long):** at the point in the video where the related
  topic is mentioned, linking the video that covers it. Only link
  videos that exist.
- **Shorts:** no end screens (not supported on Shorts). The pinned
  comment / description carries the next-video link instead, where the
  channel uses it.
- End-screen and card suggestions come from the SEO auto-pack
  (§12) — review them; a suggestion pointing to a video that does not
  exist is dropped, not published.

## Title scoring — how the winner is picked

1. Draft 3 title variants (keyword-first, ≤100 chars each).
2. Score each with vidIQ score title; record all 3 scores.
3. Pick the highest-scoring title that also passes the checklist above.
   If the highest score fails the checklist (e.g. misleading), pick the
   next-highest that passes — and record why.
4. Log all of it in the video package (`ab-test.md`): variants, scores,
   winner, losers, reason. The log is the evidence; a title chosen
   without a log is a guess.

Same discipline for thumbnails: 2 variants, vidIQ score thumbnail,
winner logged with evidence.

## Pre-publish SEO check (per video)

- [ ] Title keyword-first, ≤100 chars, 3 variants scored, winner logged
- [ ] Description follows hook → steps → subscribe CTA → hashtags
- [ ] 10 tags, tag 1 = exact keyword, no irrelevant tags
- [ ] Playlist assigned and exists
- [ ] End screen / cards set (Longs) or next-video link in description (Shorts)
- [ ] Upload sheet matches what will be pasted into Studio, word for word
