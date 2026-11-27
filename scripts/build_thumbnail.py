#!/usr/bin/env python3
"""Build a 1280x720 thumbnail with Pillow (no faces, no copied images).

Usage:
    python3 scripts/build_thumbnail.py --channel <channel-dir>
        --video <package-dir> --headline "..." --subline "..."
        [--output NAME]

Design: vertical gradient from brand.primary to a darker shade, a subtle
concentric-circle motif, headline auto-fit (shrunk until it fits in at
most 3 lines within the width), an accent divider, a subline, a brand
label chip with the channel name (bottom-left), a language tag
(bottom-right), and an accent border. Writes <package>/thumbnail.jpg
(quality 92) by default.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

from common import (darken_hex, die, hex_to_rgb, load_channel_config)

W, H = 1280, 720


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except (OSError, IOError):
        return ImageFont.load_default()


def wrap_text(draw, text, font, max_width):
    """Greedy word wrap of text to fit max_width; returns list of lines."""
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def fit_headline(draw, headline, font_bold, max_width, max_lines=3):
    """Shrink the headline font until it fits in <= max_lines lines."""
    size = 110
    while size > 28:
        font = load_font(font_bold, size)
        lines = wrap_text(draw, headline, font, max_width)
        if len(lines) <= max_lines:
            return font, lines, size
        size -= 6
    font = load_font(font_bold, size)
    return font, wrap_text(draw, headline, font, max_width)[:max_lines], size


def main():
    parser = argparse.ArgumentParser(
        description="Build a 1280x720 thumbnail (brand gradient, no faces)."
    )
    parser.add_argument("--channel", required=True,
                        help="Channel dir containing channel.yaml (or the yaml path).")
    parser.add_argument("--video", required=True,
                        help="Video package dir the thumbnail belongs to.")
    parser.add_argument("--headline", required=True, help="Main headline text.")
    parser.add_argument("--subline", required=True, help="Subline text.")
    parser.add_argument("--output", default="thumbnail.jpg",
                        help="Output file name inside the package dir (default: thumbnail.jpg).")
    args = parser.parse_args()

    try:
        config, _slug = load_channel_config(args.channel)
    except (ValueError, FileNotFoundError) as exc:
        die(str(exc))
    if not os.path.isdir(args.video):
        die("Video package dir not found: %s" % args.video)
    if not args.headline.strip():
        die("--headline must not be empty.")
    if not args.subline.strip():
        die("--subline must not be empty.")

    brand = config["brand"]
    primary = brand["primary"]
    accent = brand["accent"]
    language = config["channel"].get("language", "")
    channel_name = config["channel"]["name"]
    font_bold = brand.get("font_bold") or \
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_regular = brand.get("font_regular") or \
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    top = hex_to_rgb(primary)
    bottom = hex_to_rgb(darken_hex(primary, 0.35))
    img = Image.new("RGB", (W, H), top)
    px = img.load()
    for y in range(H):
        t = y / max(1, H - 1)
        row = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
        for x in range(W):
            px[x, y] = row
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle concentric-circle motif, top-right, low opacity.
    cx, cy = W - 90, 130
    for r in range(420, 60, -60):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r],
                     outline=(255, 255, 255, 18), width=3)

    margin = 72
    max_text_w = W - 2 * margin

    headline_font, lines, size = fit_headline(draw, args.headline, font_bold,
                                              max_text_w, max_lines=3)
    line_h = int(size * 1.18)
    block_h = line_h * len(lines)
    y = (H - block_h) // 2 - 40
    for line in lines:
        draw.text(((W - draw.textlength(line, font=headline_font)) / 2, y),
                  line, font=headline_font, fill=(255, 255, 255))
        y += line_h

    # Accent divider under the headline.
    div_y = y + 18
    draw.rectangle([margin, div_y, W - margin, div_y + 8], fill=hex_to_rgb(accent))

    # Subline.
    sub_font = load_font(font_regular, 40)
    sub_lines = wrap_text(draw, args.subline, sub_font, max_text_w)
    sy = div_y + 28
    for line in sub_lines[:2]:
        draw.text(((W - draw.textlength(line, font=sub_font)) / 2, sy),
                  line, font=sub_font, fill=(255, 255, 255))
        sy += 52

    # Brand label chip (channel name), bottom-left.
    chip_font = load_font(font_bold, 32)
    chip_text = channel_name
    tw = draw.textlength(chip_text, font=chip_font)
    chip = [36, H - 92, 36 + int(tw) + 48, H - 36]
    draw.rounded_rectangle(chip, radius=18, fill=hex_to_rgb(accent))
    draw.text((chip[0] + 24, chip[1] + 10), chip_text,
              font=chip_font, fill=(255, 255, 255))

    # Language tag, bottom-right.
    if language:
        tag_font = load_font(font_regular, 30)
        tag_text = str(language).upper()
        tw = draw.textlength(tag_text, font=tag_font)
        tag = [W - 36 - int(tw) - 40, H - 88, W - 36, H - 40]
        draw.rounded_rectangle(tag, radius=16, outline=(255, 255, 255), width=3)
        draw.text((tag[0] + 20, tag[1] + 8), tag_text,
                  font=tag_font, fill=(255, 255, 255))

    # Accent border.
    draw.rectangle([0, 0, W - 1, H - 1], outline=hex_to_rgb(accent), width=10)

    out_path = os.path.join(args.video, args.output)
    img.save(out_path, "JPEG", quality=92)
    print("Done: %s (%d bytes, %dx%d, headline font size %d, %d line(s))"
          % (out_path, os.path.getsize(out_path), W, H, size, len(lines)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
