# Demo dry-run report — 001-cooking-for-one-short (Demo Cooking)

- Date: 2026-11-27 (build run ~21:15–21:25 PKT)
- Channel: Demo Cooking (`channels/demo-cooking/`, handle `democooking`)
- Package: `channels/demo-cooking/videos/001-cooking-for-one-short/`
- Status: **COMPLETE — video built and verified locally. Nothing published.**
- No live cron jobs were created. No HolyClicks files, channel, or chats were touched.
- No vidIQ generate tools were called in this run (credits exhausted — see §5).

## 1. What was built

One 15-minute-dinner Short for one person: one-pan garlic butter
chicken + rice. 5 scenes x 10 s = 50 s total. Hook ("Do you only cook
for one?") in the first 3 seconds.

### File list (sizes measured 2026-11-27, after the build)

| File | Size | Notes |
|---|---|---|
| `video.mp4` | 9,355,548 bytes | 1080x1920, 30 fps, h264 + aac, 50.00 s |
| `001-cooking-for-one-short-voiced.mp4` | 9,355,548 bytes | hardlink of video.mp4 (created by build_short.py) |
| `thumbnail.jpg` | 88,244 bytes | 1280x720, brand gradient, "15-MINUTE DINNER / Cooking for One" |
| `thumbnail-a.jpg` | 22,473 bytes | pre-existing A/B variant (kept, untouched) |
| `thumbnail-b.jpg` | 16,559 bytes | pre-existing A/B variant (kept, untouched) |
| `script.md` | 1,766 bytes | narration + recipe + Fact-check: line |
| `scenes.yaml` | 1,862 bytes | 5 scenes, durations, narration, overlay lines |
| `images/scene0.webp` | 468,598 bytes | 1152x2048, plated dinner overhead |
| `images/scene1.webp` | 372,290 bytes | 1152x2048, 6 ingredients flat-lay |
| `images/scene2.webp` | 438,310 bytes | 1152x2048, chicken searing in pan |
| `images/scene3.webp` | 482,394 bytes | 1152x2048, garlic-butter basting + rice |
| `images/scene4.webp` | 525,286 bytes | 1152x2048, finished plated serving |
| `voice/c0.mp3` | 77,886 bytes | 7.37 s |
| `voice/c1.mp3` | 82,878 bytes | 7.99 s |
| `voice/c2.mp3` | 58,597 bytes | 7.32 s |
| `voice/c3.mp3` | 76,542 bytes | 7.20 s |
| `voice/c4.mp3` | 87,486 bytes | 8.57 s |
| `upload-sheet.md` | 1,782 bytes | title / description / 10 tags / playlist / end screen / card |
| `ab-test-log.md` | 1,158 bytes | pre-existing, kept untouched |
| `quality-gates.log` | 741 bytes | PASS (see §3) |
| `build.log` | 6,689 bytes | ffmpeg build log |
| `verify.log` | 1,292 bytes | verify_video.py report |
| `frames/frame_5_0.jpg` | 116,043 bytes | extracted verification frame, 5 s |
| `frames/frame_25_0.jpg` | 115,819 bytes | extracted verification frame, 25 s |
| `frames/frame_45_0.jpg` | 131,016 bytes | extracted verification frame, 45 s |
| `translations-es.yaml` | 984 bytes | native Spanish narration for the dub |
| `dub-es/video.mp4` | 2,073,859 bytes | Spanish dub, 1080x1920, 46.99 s |
| `dub-es/voice/c0..c4.mp3` | 63,397–90,661 bytes | Spanish voice clips (see §4) |
| `dub-es/dub-manifest.md` | 424 bytes | dub manifest written by dub.py |
| `.build_tmp/` | 18,321,506 bytes | intermediate segments (kept by build_short.py; safe to delete) |

Total narration (English): 38.45 s across 5 clips, each shorter than its
10 s scene. Total package (excluding `.build_tmp/`): 16,844,910 bytes.

### Config actually used (read from `channel.yaml`, NOT from the brief)

The brief's brand values **did not match the file**, so the file won:

- Channel name: **"Demo Cooking"** (brief said "Solo Plate" — the file
  says "Demo Cooking"; used the file value everywhere, incl. thumbnail chip)
- Voice: `avocado_v2:MAI_03`, speed 100, language `en` (matches brief)
- Brand primary: `#1F2937` (brief said `#9A3412` — file differs)
- Brand accent: `#F59E0B` (matches brief)
- Brand background: `#FFFFFF` (brief said `#FFF7ED` — file differs)
- Brand text: `#111827` (brief said `#1C1917` — file differs)
- Second language: enabled, `es`, voice `avocado_v2:MAI_03` (matches brief)
- No HolyClicks values (emerald `#0B4F3A`, gold `#C9A227`, voice
  `vd3_qvd_00494`, "Namaz Seekhein") appear anywhere in this package.

## 2. Exact commands run (from `~/workspace/youtube-faceless-automation/`)

```
python3 scripts/make_voice.py --channel channels/demo-cooking --video channels/demo-cooking/videos/001-cooking-for-one-short
python3 scripts/quality_gates.py --channel channels/demo-cooking --video channels/demo-cooking/videos/001-cooking-for-one-short
python3 scripts/build_short.py --channel channels/demo-cooking --video channels/demo-cooking/videos/001-cooking-for-one-short
python3 scripts/build_thumbnail.py --channel channels/demo-cooking --video channels/demo-cooking/videos/001-cooking-for-one-short --headline "15-MINUTE DINNER" --subline "Cooking for One"
python3 scripts/seo_pack.py --channel channels/demo-cooking --video channels/demo-cooking/videos/001-cooking-for-one-short --keyword "cooking for one" --cluster-file /tmp/demo-001-cluster.txt
python3 scripts/verify_video.py --package channels/demo-cooking/videos/001-cooking-for-one-short --expect-duration 50 --expect-width 1080 --expect-height 1920 --frames 5,25,45
python3 scripts/dub.py --channel channels/demo-cooking --video channels/demo-cooking/videos/001-cooking-for-one-short --translations channels/demo-cooking/videos/001-cooking-for-one-short/translations-es.yaml
```

Images: 5 calls to the media image-generation tool, one per scene,
prompts specified photorealistic food/cooking scenes, no faces, no
people, no text. All 5 succeeded; no image was reused. The 5 source
images were renamed to `images/scene0.webp` … `images/scene4.webp`.

## 3. Verification evidence

### Voice clips (ffprobe, after make_voice.py)

```
voice/c0.mp3: 7.368000 s
voice/c1.mp3: 7.992000 s
voice/c2.mp3: 7.320000 s
voice/c3.mp3: 7.200000 s
voice/c4.mp3: 8.568000 s
```

Total 38.45 s; every clip fits its 10 s scene; total video 50 s is
inside the 45–60 s Short target. make_voice.py reported
"5 generated, 0 skipped, 0 warning(s)".

### Quality gates (quality_gates.py, exit 0)

```
[PASS] hook — scene 0 opens with hook in first ~10 words: "Do you only cook for one? Here's a real dinner"; duration 10.0s <= 10s
[PASS] fact-check — 42 numeric claim(s) found and a Sources/Fact-check line is present
[PASS] readability — average 9.8 words/sentence across 12 sentence(s) (range 8-22)
[PASS] duration-fit — 5 voice clip(s) fit their scenes; total narration 38.4s <= total video 50.0s
[PASS] visual — 5 scene image(s) exist, readable by PIL, correct aspect for short
[WARN] visual-no-face — manual no-face check required: automated face detection is not available — a human must confirm no faces appear in any scene image
RESULT: PASS
```

No-face check: done manually by this run — all 5 scene images were
viewed and confirmed to contain **no faces, no people, no text**.
(Scene 3 shows a spoon over the pan; no hand is visible.) The WARN is
by design in the script (no automated face detection exists).

### verify_video.py (exit 0, RESULT: PASS, 0 failures)

```
INFO: duration=50.00s
PASS: duration 50.00s (matches expected 50.00s)
INFO: resolution=1080x1920 codec=h264 fps=30.00
PASS: width 1080 matches expected
PASS: height 1920 matches expected
PASS: video codec h264 present
PASS: fps 30.00
PASS: audio stream(s) present: 1 (aac)
PASS: frame at 5.0s readable by PIL (116043 bytes)
PASS: frame at 25.0s readable by PIL (115819 bytes)
PASS: frame at 45.0s readable by PIL (131016 bytes)
PASS: thumbnail.jpg readable by PIL, 1280x720, 88244 bytes
PASS: scenes.yaml parses (5 scene(s))
PASS: voice clip c0.mp3 exists (77886 bytes)
PASS: voice clip c1.mp3 exists (82878 bytes)
PASS: voice clip c2.mp3 exists (58597 bytes)
PASS: voice clip c3.mp3 exists (76542 bytes)
PASS: voice clip c4.mp3 exists (87486 bytes)
```

### Independent ffprobe on video.mp4

```
codec_name=h264, codec_type=video, width=1080, height=1920, r_frame_rate=30/1, duration=50.000000
codec_name=aac, codec_type=audio, duration=48.597000
format duration=50.000000, size=9355548
```

### Frame readability checks (viewed, not just PIL-readable)

- 5 s frame (scene 0): "COOKING FOR ONE?" (white) + "15-MINUTE DINNER"
  (amber) — both crisp and readable on the dark overlay box.
- 25 s frame (scene 2): "SLICE IT THIN" + "3-4 MINUTES A SIDE" — readable.
- 45 s frame (scene 4): "DINNER IS DONE" + "15 MINUTES. ONE PAN." — readable.
- Thumbnail: "15-MINUTE DINNER" headline (2 lines), "Cooking for One"
  subline, "Demo Cooking" chip, "EN" tag, amber border — all readable.

### Recipe accuracy (checked by hand while writing script.md)

One chicken breast (~150–180 g) sliced thin sears 3–4 min per side
over medium-high heat; microwave rice pouch ~90 s per pack
instructions; safe internal temperature 74 °C / 165 °F is stated in
script.md's Fact-check section. Total active time ~15 min is realistic
for this method.

## 4. Spanish dub (bonus — worked)

`dub.py` ran cleanly (exit 0) with the native-Spanish narration in
`translations-es.yaml` (written for this video, not a word-for-word
machine translation) and the config second-language settings
(`es`, voice `avocado_v2:MAI_03`).

```
dub-es/voice/c0.mp3: 9.672000 s (77,413 bytes)
dub-es/voice/c1.mp3: 8.448000 s (67,621 bytes)
dub-es/voice/c2.mp3: 9.648000 s (77,221 bytes)
dub-es/voice/c3.mp3: 7.920000 s (63,397 bytes)
dub-es/voice/c4.mp3: 11.328000 s (90,661 bytes)
dub-es/video.mp4: 1080x1920, h264 + aac, duration 46.994000 s, 2,073,859 bytes
```

Caveats: the dub video is 46.99 s (scene lengths follow the Spanish
clip durations, not the fixed 10 s scenes), and — unlike the English
build — **the dub has no on-screen text overlays** (dub.py assembles
stills without drawtext). The dub was NOT re-verified with
verify_video.py or frame checks; only ffprobe was run on it.

## 5. vidIQ evidence reused (NOT re-run in this session)

All vidIQ figures below were verified on 27 Nov 2026 in earlier work
and are reused here as given in the task brief. **No vidIQ tool was
called in this run** — credits are exhausted (0 credits, refresh
2026-12-04), so any paid vidIQ call would fail with
insufficientCredits. No score was faked or re-derived.

- Keyword "cooking for one": 32,868 estimated monthly searches,
  competition 30.4, overall 68 (vidIQ, verified 27 Nov 2026).
- Title A/B (vidIQ `score_title`, 27 Nov 2026; full log in
  `ab-test-log.md`):
  - WINNER: "I Only Cook for One — Here's My 15-Minute Dinner" — **96.0**
  - Runner-up: "Cooking for One: 5 Easy Meals in 15 Minutes" — 88.0
  - "5 Cheap Meals for One Person (No Leftovers!)" — no data
- The upload sheet uses the 96.0 winner as its title.

## 6. Fallbacks and manual overrides (nothing hidden)

1. **Upload-sheet title override.** `seo_pack.py` applies a
   keyword-first rule and generated "cooking for one: I Only Cook for
   One — Here's My 15-Minute Dinner". The sheet was edited to the
   A/B-winning title instead, with an override note recorded in the
   sheet itself. The script was not modified.
2. **Hashtags added manually.** `channel.yaml` has empty
   `default_hashtags`, so seo_pack.py emitted no hashtags. Five
   hashtags (#CookingForOne #MealsForOne #EasyDinner #OnePanDinner
   #CookingForBeginners) were appended to the description in the sheet.
3. **Playlist placeholder.** `channel.yaml`'s playlist entry is the
   literal placeholder "{{channel.name}} — Getting Started" (never
   substituted). The sheet shows the intended resolved name "Demo
   Cooking — Getting Started" with a note. `channel.yaml` itself was
   NOT edited — flag for the system owner.
4. **No images were reused.** All 5 scene images are new AI generations
   made for this package (5/5 allowed).
5. **No-face check is manual** (see §3) — no automated detector exists.

## 7. Still untested / not done

- **Nothing was published.** No upload to YouTube, no YouTube Studio
  copyright check, no publish approval flow was exercised.
- Thumbnail A/B scoring was NOT re-run: `vidiq_score_thumbnail`
  needs a videoId plus a public image URL or vidIQ image-library
  imageId, and local files cannot be scored (see ab-test-log.md).
  The new `thumbnail.jpg` is therefore unscored.
- The Spanish dub was only ffprobe-checked (see §4 caveats) — no
  verify_video.py run, no frame readability check, no listening check
  of the Spanish audio beyond file/duration presence.
- No captions/subtitles were generated for either version.
- No end-screen/card behaviour was tested on YouTube (only the
  upload-sheet text was produced).
- No retention/engagement data exists — this is a dry run on a demo
  channel; the video has never been watched by an audience.
- `queue.json` / `published.json` / `calendar.md` were not updated
  (deliberately — nothing was published).
- Packages 002–005 were left untouched as instructed.
- Config discrepancies in §1 (brand colours, channel name vs brief)
  and the playlist placeholder in §6.3 are open items for the system
  owner, not fixed here.
