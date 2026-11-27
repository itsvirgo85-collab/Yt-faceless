# Virality Loop — How a Video Earns Its Next Video

The loop: hook → retention → discovery (Shorts) → depth (Longs) →
trend / outlier input → scoring → cadence → weekly review that doubles
the winner. No step is a trick; the loop is compounding small wins.

## 1. Hook-first scripting

- The hook is the first 3 seconds — spoken AND on screen.
- A hook does one of three things: asks the viewer's question back to
  them, states a surprising fact the video will prove, or promises a
  specific outcome ("3 meals, one pan, 15 minutes").
- The hook names the keyword. A viewer who searched the keyword must
  hear it immediately and know they are in the right video.
- The hook's promise is paid off fast: by scene 2 in a Short, and in
  the first 60 seconds of a Long. A promise paid off late is a drop-off
  (see §2).
- Write the hook first, then the body. If the hook does not work on
  paper, the video does not get made — rewrite the hook, not the edit.

## 2. Retention structure

**Shorts (45–60 s, 5 scenes × 10 s):**

- Scene 1 (0–10 s): hook + promise.
- Scenes 2–4: one idea / step each, in order, no detours. Each scene
  ends on a small open loop ("and the part most people skip is next").
- Scene 5: payoff + single call to action (subscribe / watch the next
  video). No new information in the last scene.

**Longs (8–10 min):**

- 0:00–0:03 hook. 0:03–1:00 pay the hook off + preview the structure
  ("three parts — the mistake, the fix, the shortcut").
- One idea per section, 30–60 s per scene, in order.
- Mid-video re-hook (around the halfway mark): restate the biggest
  remaining payoff to re-capture anyone drifting.
- Final 60 seconds: summary + single call to action + end screen.
- Cut ruthlessly: any scene that does not move the promise forward is
  cut, not kept because it was already voiced. The retention loop
  (§7.4 in SYSTEM.md) tells you which scenes to cut next time — a
  drop point in the analytics is a scene to rewrite, shorten, or cut.

## 3. Shorts + Longs mix

- **Shorts are discovery.** They find new viewers cheaply and test
  hooks fast. A Short that outperforms is a Long candidate.
- **Longs are depth and watch time.** They hold the audience the
  Shorts found, and they are the videos that get end screens, cards,
  and repurposing (§7.5).
- **Mix:** default cadence 3 Shorts + 2 Longs per week (Mon + Thu Long,
  Wed + Fri + Sat Short). The calendar, not enthusiasm, decides the mix.
- **Repurposing closes the loop:** each Long becomes 2–3 captioned
  Shorts, each with its own upload sheet. A Long therefore feeds the
  Shorts queue, and a winning Short feeds the next Long.
- **Captions are a viral lever:** word-level karaoke captions, burned in
  (`scripts/captions.py`, faster-whisper, local, no key) — the
  word-by-word pop-up style standard on viral Shorts. Brand colours
  from `channel.yaml`. See SYSTEM.md Stage 5 and
  docs/github-integrations.md §2.

## 4. Trend / outlier research

- Weekly, before Tuesday production: run the trend radar
  (`scripts/trend_radar.py`) — vidIQ outliers + trending videos per
  niche. Surface rising topics before they saturate.
- An outlier is a video from a comparable channel performing far above
  that channel's average. The question is not "copy it" but "what
  angle worked, and what adjacent angle is still open?"
- A trend candidate enters the keyword queue only after the normal
  keyword check (verified volume, competition) — trendiness without
  verified volume is still NO-GO.
- Competitor tracking (`scripts/competitor_watch.py`) runs alongside:
  flag topics competitors covered that this channel has not, and note
  topics to avoid duplicating without a new angle.

## 5. Title scoring

- 3 title variants per video, scored with vidIQ score title, winner
  picked with evidence, losers logged. Full rules:
  [seo-playbook.md](seo-playbook.md) and [SYSTEM.md](../SYSTEM.md) §7.3.
- A title is scored, not guessed. If the highest score fails the
  checklist (misleading, keyword buried), take the next-highest that
  passes and record why.

## 6. Thumbnail CTR principles

- 3–4 words maximum on the thumbnail. One clear subject. High
  contrast (brand colours from `channel.yaml`; text colour must hold
  against the background at small size).
- Readable at small size — check the thumbnail as a small preview,
  not full-screen. If it is not readable small, it will not be read
  in the feed.
- The thumbnail and the title say different things that add up to one
  promise (title = the question, thumbnail = the payoff, or vice versa).
  Repeating the title word-for-word on the thumbnail wastes the space.
- No face required — and where a face would appear, it does not: this
  is a faceless channel. Hands, food, objects, and text carry the image.
- 2 variants per video, scored with vidIQ score thumbnail, winner
  logged with evidence.
- The thumbnail must match what the video delivers. A thumbnail that
  over-promises buys a click and loses the viewer — retention is the
  metric that matters after the click.

## 7. Cadence

- Fixed days, fixed formats (Mon + Thu Long, Wed + Fri + Sat Short,
  Tue production, Sun review). The audience and the operator both
  learn the rhythm.
- Missed days are skipped, never doubled. Doubling a missed day
  produces two rushed videos instead of one good one.
- Batch production (Tuesday) builds the whole week queue in one run
  with a single verification report — so a missed production day is
  visible immediately, not discovered on publish day.

## 8. Weekly review — doubling the winner

Sunday, 15 minutes (agenda in [SYSTEM.md](../SYSTEM.md) §8):

1. Health dashboard — best and worst video (vidIQ numbers only).
2. Retention — drop points, one lesson per video.
3. Alerts — any video beating the channel average (default 2.0× in
   7 days)? Decide its follow-up.
4. **Double the winner:** the best video gets a follow-up in next
   week's queue — same format, adjacent keyword from the same cluster,
   same hook structure, new angle. Doubling means: part 2, same-format
   repeat, or a Long built from a winning Short. It does not mean
   re-uploading the same video.
5. Queue + calendar: mark published / skipped, regenerate 30 days.
6. Trends + competitors: promote only verified-volume items.

Doubling the winner is the whole point of the review. A week with no
doubling decision is a week the loop did not close — say so in the
review note and fix it next week.

## 9. What the loop does NOT do

- It does not manufacture views. No metric is invented, no engagement
  is bought, no title or thumbnail promises what the video does not deliver.
- It does not chase every trend. A trend without verified volume, or
  outside the channel's niche, stays out of the queue.
- It does not override approval or the copyright check. A winner's
  follow-up still goes through Stages 2–8 and user approval.
