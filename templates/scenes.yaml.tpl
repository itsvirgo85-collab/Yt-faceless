# scenes.yaml — {{TITLE}}
# Format: scenes is a list of {image, duration, narration, lines}.
# - image: path relative to the package dir, e.g. images/scene0.webp
# - duration: seconds for this scene (default 60 for longs, 10 for shorts)
# - narration: spoken text for this scene (TTS input)
# - lines: on-screen text, each {text, size, color, y}
#   color is "accent" | "white" | "primary" | "text" | "background"
#   or a hex color; it resolves from channel.yaml brand colors.
# - type: "short" | "long"; keyword: the primary keyword for this video.
# - Long-form fields (see docs/long-form.md; new_video.py fills these
#   in when scaffolding with --duration-minutes):
#   - target_duration_minutes: total target length (10 / 30 / 60, ...).
#   - scene_seconds / chapter_minutes: the pacing this package was
#     scaffolded with (Long scenes are 30-60s, chapters ~5 min).
#   - chapter: 1-based chapter number for this scene.
#   - chapter_title: short on-screen title of the chapter.
#   - chapter_hook: one-sentence hook opening the chapter — set on the
#     FIRST scene of each chapter only.
#   - chapter_payoff: one-sentence payoff closing the chapter — set on
#     the LAST scene of each chapter only.
#   Quality gates enforce: every chapter has a hook + a payoff
#   (chapter-completeness), and hooks recur at least every ~5 min
#   (recurring-hooks, max 360s gap).
type: {{TYPE}}
keyword: "{{KEYWORD}}"
title: "{{TITLE}}"
scenes:
  - image: "images/scene0.webp"
    duration: 10
    chapter: 1
    chapter_title: "Chapter 1"
    chapter_hook: "TODO: one-sentence hook opening chapter 1."
    narration: "{{HOOK}}"
    lines:
      - text: "{{TITLE_SHORT}}"
        size: 56
        color: "accent"
        y: 1020
  - image: "images/scene1.webp"
    duration: 10
    chapter: 1
    chapter_title: "Chapter 1"
    chapter_payoff: "TODO: one-sentence payoff closing chapter 1."
    narration: "TODO: write the narration for scene 1."
    lines:
      - text: "TODO"
        size: 48
        color: "white"
        y: 1020
