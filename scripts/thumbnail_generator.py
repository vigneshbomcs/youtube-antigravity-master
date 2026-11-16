#!/usr/bin/env python3
"""
thumbnail_generator.py
High-CTR dark-mode YouTube thumbnail generator (1280x720) using Pillow.
Enforces the brand visual style guide:
- #121212 Deep Obsidian background with subtle cyber grid
- #00F5D4 Electric Cyan highlights & geometric accents
- #CCFF00 Acid Lime callout badges
- #FF3366 Coral Crimson pain/alert indicator
- Bold Montserrat/Arial typography (3-4 curiosity-gap words max)
"""

import argparse
import json
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFont


WIDTH = 1280
HEIGHT = 720

HEX_BG = "#121212"
HEX_CARD = "#1E1E24"
HEX_CYAN = "#00F5D4"
HEX_LIME = "#CCFF00"
HEX_CRIMSON = "#FF3366"
HEX_WHITE = "#FFFFFF"
HEX_MUTED = "#A0AAB2"


def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def load_bold_font(size: int) -> ImageFont.FreeTypeFont:
    """Loads the best available bold geometric sans-serif font on Windows/Linux/macOS."""
    candidates = [
        "C:/Windows/Fonts/montserrat-bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def render_thumbnail(
    main_text: str,
    sub_text: str,
    badge_text: str,
    psych_label: str,
    tool_label: str,
    output_path: Path,
    card_left_title: str = "MODERN HORMONE TRAP",
    card_left_metric: str = "CHRONIC BURNOUT",
    card_left_desc: str = "High Cortisol & Screen Fatigue",
    card_right_title: str = "NATURAL BIOLOGY RESET",
    card_right_metric: str = "PEAK DRIVE & GRIT",
    card_right_desc: str = "Sunlight + Iron + Deep Sleep",
) -> Path:
    """Renders a high-contrast 1280x720 PNG thumbnail."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGB", (WIDTH, HEIGHT), hex_to_rgb(HEX_BG))
    draw = ImageDraw.Draw(img)

    # 1. Subtle technical grid & radial-style corner accent bars
    grid_color = (26, 28, 35)
    for x in range(0, WIDTH, 64):
        draw.line([(x, 0), (x, HEIGHT)], fill=grid_color, width=1)
    for y in range(0, HEIGHT, 64):
        draw.line([(0, y), (WIDTH, y)], fill=grid_color, width=1)

    # Top and left high-contrast neon border frame
    draw.rectangle([(0, 0), (WIDTH, 12)], fill=hex_to_rgb(HEX_CYAN))
    draw.rectangle([(0, 0), (14, HEIGHT)], fill=hex_to_rgb(HEX_CYAN))
    draw.rectangle([(0, HEIGHT - 10), (WIDTH, HEIGHT)], fill=hex_to_rgb(HEX_LIME))

    # 2. Top-left Pattern-Interrupt Pill Badge
    font_badge = load_bold_font(30)
    badge_str = f"  {badge_text.upper()}  "
    b_box = draw.textbbox((0, 0), badge_str, font=font_badge)
    b_w = (b_box[2] - b_box[0]) + 36
    b_h = 58
    draw.rounded_rectangle(
        [(56, 48), (56 + b_w, 48 + b_h)],
        radius=12,
        fill=hex_to_rgb(HEX_CRIMSON),
    )
    draw.text((74, 59), badge_str.strip(), font=font_badge, fill=hex_to_rgb(HEX_WHITE))

    # Psychological principle tag next to badge
    font_tag = load_bold_font(26)
    psych_str = f"// {psych_label.upper()}"
    draw.text((56 + b_w + 24, 62), psych_str, font=font_tag, fill=hex_to_rgb(HEX_CYAN))

    # 3. Giant 3-4 Word Curiosity-Gap Headline (Center-Left)
    font_hero = load_bold_font(104)
    hero_clean = main_text.upper().strip()
    # Black drop shadow for mobile squint test legibility
    draw.text((62, 152), hero_clean, font=font_hero, fill=(0, 0, 0))
    draw.text((56, 146), hero_clean, font=font_hero, fill=hex_to_rgb(HEX_WHITE))

    # 4. Highlighted Electric Cyan / Acid Lime Sub-Hook Bar
    font_sub = load_bold_font(68)
    sub_clean = sub_text.upper().strip()
    s_box = draw.textbbox((0, 0), sub_clean, font=font_sub)
    s_w = (s_box[2] - s_box[0]) + 48
    s_h = 98
    draw.rounded_rectangle(
        [(56, 286), (min(WIDTH - 60, 56 + s_w), 286 + s_h)],
        radius=14,
        fill=hex_to_rgb(HEX_CYAN),
    )
    draw.text((80, 298), sub_clean, font=font_sub, fill=hex_to_rgb(HEX_BG))

    # 5. Bottom Before -> After Visual Comparison Cards (High Salience Diagram)
    card_y1 = 428
    card_y2 = 656

    # Left Card: "BRAIN BUG / OLD WAY / HORMONE TRAP"
    draw.rounded_rectangle(
        [(56, card_y1), (590, card_y2)],
        radius=18,
        fill=hex_to_rgb(HEX_CARD),
        outline=hex_to_rgb(HEX_CRIMSON),
        width=4,
    )
    font_card_title = load_bold_font(28)
    font_card_metric = load_bold_font(54)
    draw.text((86, card_y1 + 24), card_left_title, font=font_card_title, fill=hex_to_rgb(HEX_CRIMSON))
    draw.text((86, card_y1 + 74), card_left_metric, font=font_card_metric, fill=hex_to_rgb(HEX_WHITE))
    draw.text((86, card_y1 + 154), card_left_desc, font=font_tag, fill=hex_to_rgb(HEX_MUTED))

    # Directional Arrow Pill in Center
    draw.rounded_rectangle(
        [(606, card_y1 + 72), (674, card_y1 + 148)],
        radius=16,
        fill=hex_to_rgb(HEX_LIME),
    )
    font_arrow = load_bold_font(46)
    draw.text((621, card_y1 + 83), "->", font=font_arrow, fill=hex_to_rgb(HEX_BG))

    # Right Card: "PAYOFF / SOLUTION"
    draw.rounded_rectangle(
        [(690, card_y1), (1224, card_y2)],
        radius=18,
        fill=hex_to_rgb(HEX_CARD),
        outline=hex_to_rgb(HEX_LIME),
        width=4,
    )
    draw.text((720, card_y1 + 24), card_right_title, font=font_card_title, fill=hex_to_rgb(HEX_LIME))
    draw.text((720, card_y1 + 74), card_right_metric, font=font_card_metric, fill=hex_to_rgb(HEX_CYAN))
    draw.text((720, card_y1 + 154), card_right_desc, font=font_tag, fill=hex_to_rgb(HEX_WHITE))

    img.save(str(output_path), format="PNG", optimize=True)
    print(f"[OK] High-CTR Thumbnail (1280x720) generated: {output_path}")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a 1280x720 high-CTR dark-mode YouTube thumbnail.")
    parser.add_argument("--script", help="Path to script.json or longform_script.json")
    parser.add_argument("--output", help="Output PNG path")
    parser.add_argument("--text", help="Override 3-4 word primary headline")
    parser.add_argument("--subtext", help="Override secondary cyan bar text")
    parser.add_argument("--badge", help="Override top-left alert badge")
    parser.add_argument("--test", action="store_true", help="Run quick self-test")
    args = parser.parse_args()

    if args.test:
        test_out = Path("output/_self_test_thumbnail.png")
        render_thumbnail(
            main_text="47 OPEN TABS?",
            sub_text="FREE 1-CLICK AI FIX",
            badge_text="BRAIN BUG #01",
            psych_label="The Zeigarnik Effect",
            tool_label="OneTab + Google NotebookLM",
            output_path=test_out,
        )
        test_out.unlink(missing_ok=True)
        print("[OK] Thumbnail generator self-test passed.")
        return

    main_text = "47 OPEN TABS?"
    sub_text = "FREE 1-CLICK AI FIX"
    badge_text = "BRAIN BUG #01"
    psych_label = "Zeigarnik Effect"
    tool_label = "100% Free AI Stack"

    script_path = Path(args.script) if args.script else None
    out_path = Path(args.output) if args.output else None

    if not script_path:
        output_base = Path("output")
        candidates = sorted(
            [d for d in output_base.iterdir() if d.is_dir() and (d / "script.json").exists()],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if candidates:
            script_path = candidates[0] / "script.json"
            if not out_path:
                out_path = candidates[0] / "thumbnail.png"

    card_left_title = "MODERN HORMONE TRAP"
    card_left_metric = "CHRONIC BURNOUT"
    card_left_desc = "High Cortisol & Screen Fatigue"
    card_right_title = "NATURAL BIOLOGY RESET"
    card_right_metric = "PEAK DRIVE & GRIT"
    card_right_desc = "Sunlight + Iron + Deep Sleep"

    if script_path and script_path.exists():
        with open(script_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        main_text = data.get("thumbnail_text", main_text)
        sub_text = data.get("thumbnail_subtext", sub_text)
        badge_text = data.get("thumbnail_badge", badge_text)
        psych_label = data.get("psych_principle", psych_label)
        tool_label = data.get("tool_name", tool_label)
        card_left_title = data.get("card_left_title", card_left_title)
        card_left_metric = data.get("card_left_metric", card_left_metric)
        card_left_desc = data.get("card_left_desc", card_left_desc)
        card_right_title = data.get("card_right_title", card_right_title)
        card_right_metric = data.get("card_right_metric", card_right_metric)
        card_right_desc = data.get("card_right_desc", card_right_desc)

    if args.text:
        main_text = args.text
    if args.subtext:
        sub_text = args.subtext
    if args.badge:
        badge_text = args.badge

    if not out_path:
        out_path = Path("output/thumbnail.png")
    render_thumbnail(
        main_text=main_text,
        sub_text=sub_text,
        badge_text=badge_text,
        psych_label=psych_label,
        tool_label=tool_label,
        output_path=out_path,
        card_left_title=card_left_title,
        card_left_metric=card_left_metric,
        card_left_desc=card_left_desc,
        card_right_title=card_right_title,
        card_right_metric=card_right_metric,
        card_right_desc=card_right_desc,
    )


if __name__ == "__main__":
    main()
