#!/usr/bin/env python3
"""Standardized generator script for Plugin showcase preview grid images."""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
PREVIEWS_DIR = ROOT / "previews"
FONTS_DIR = ROOT / "fonts"

INTER_PATH = str(FONTS_DIR / "inter.ttf")
MONO_PATH = str(FONTS_DIR / "jetbrains-mono.ttf")


def create_gradient_background(width: int, height: int, colors: list) -> Image.Image:
    """Creates a multi-stop vertical gradient background with ambient radial glows."""
    base = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    draw = ImageDraw.Draw(base)

    c0, c1 = colors[0], colors[1]
    for y in range(height):
        t = y / (height - 1)
        r = int(c0[0] + (c1[0] - c0[0]) * t)
        g = int(c0[1] + (c1[1] - c0[1]) * t)
        b = int(c0[2] + (c1[2] - c0[2]) * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    glow_overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_overlay)

    if len(colors) > 2:
        glow1 = colors[2]
        glow_draw.ellipse([width * 0.4, -height * 0.2, width * 1.2, height * 0.7], fill=glow1)
    if len(colors) > 3:
        glow2 = colors[3]
        glow_draw.ellipse([-width * 0.2, height * 0.3, width * 0.6, height * 1.1], fill=glow2)

    glow_overlay = glow_overlay.filter(ImageFilter.GaussianBlur(radius=120))
    return Image.alpha_composite(base, glow_overlay)


def make_badge_pill(
    text: str,
    font: ImageFont.FreeTypeFont,
    text_color: tuple,
    fill_color: tuple,
    border_color: tuple,
    padding: tuple = (16, 8),
    radius: int = 12,
) -> Image.Image:
    """Creates a standalone badge pill image."""
    dummy_draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bbox = dummy_draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    pw, ph = padding
    w = tw + pw * 2
    h = th + ph * 2

    pill = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(pill)
    draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=fill_color, outline=border_color, width=1)
    draw.text((pw - bbox[0], ph - bbox[1]), text, fill=text_color, font=font)
    return pill


# -----------------------------------------------------------------------------
# 1. CIPHER TOOL PREVIEW
# -----------------------------------------------------------------------------
def generate_cipher_tool_preview():
    w, h = 1080, 900
    bg_colors = [
        (10, 15, 30),       # Deep slate navy
        (16, 37, 66),       # Cyan navy
        (56, 189, 248, 45), # Sky cyan top-right glow
        (16, 185, 129, 35), # Emerald bottom-left glow
    ]
    canvas = create_gradient_background(w, h, bg_colors)
    draw = ImageDraw.Draw(canvas)

    font_title = ImageFont.truetype(INTER_PATH, 42)
    font_sub = ImageFont.truetype(INTER_PATH, 19)
    font_badge = ImageFont.truetype(INTER_PATH, 14)
    font_label = ImageFont.truetype(INTER_PATH, 17)
    font_body = ImageFont.truetype(INTER_PATH, 18)
    font_mono = ImageFont.truetype(MONO_PATH, 22)
    font_mono_small = ImageFont.truetype(MONO_PATH, 16)

    # Header
    badge = make_badge_pill(
        "PYTHON PLUGIN  •  ENCRYPTION DEMO",
        font_badge,
        (56, 189, 248),
        (15, 23, 42, 230),
        (56, 189, 248, 120),
    )
    canvas.paste(badge, (60, 45), badge)

    draw.text((60, 95), "Cipher Tool", fill=(248, 250, 252), font=font_title)
    draw.text((60, 150), "Caesar & Vigenère ciphers — real-time text encryption right inside your keyboard", fill=(148, 163, 184), font=font_sub)

    # Main UI Card Container
    card_x, card_y, card_w, card_h = 60, 195, 960, 455
    draw.rounded_rectangle(
        [card_x, card_y, card_x + card_w, card_y + card_h],
        radius=20,
        fill=(15, 23, 42, 235),
        outline=(51, 65, 85),
        width=2,
    )

    # Tabs
    tab_y = card_y + 20
    draw.rounded_rectangle([card_x + 20, tab_y, card_x + 180, tab_y + 40], radius=10, fill=(16, 185, 129, 230), outline=None)
    draw.text((card_x + 65, tab_y + 9), "Caesar", fill=(255, 255, 255), font=font_label)

    draw.rounded_rectangle([card_x + 195, tab_y, card_x + 365, tab_y + 40], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 242, tab_y + 9), "Vigenère", fill=(148, 163, 184), font=font_label)

    # Input Fields
    in1_y = tab_y + 55
    draw.text((card_x + 25, in1_y), "Message", fill=(148, 163, 184), font=font_badge)
    draw.rounded_rectangle([card_x + 20, in1_y + 24, card_x + card_w - 20, in1_y + 70], radius=12, fill=(30, 41, 59), outline=(56, 189, 248, 180), width=2)
    draw.text((card_x + 36, in1_y + 35), "SECRET MEETING AT 9PM", fill=(248, 250, 252), font=font_body)

    in2_y = in1_y + 80
    draw.text((card_x + 25, in2_y), "Shift Amount", fill=(148, 163, 184), font=font_badge)
    draw.rounded_rectangle([card_x + 20, in2_y + 24, card_x + 220, in2_y + 68], radius=12, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 36, in2_y + 34), "7", fill=(56, 189, 248), font=font_mono)

    # Buttons
    btn_y = in2_y + 24
    draw.rounded_rectangle([card_x + 240, btn_y, card_x + 440, btn_y + 44], radius=10, fill=(16, 185, 129), outline=None)
    draw.text((card_x + 305, btn_y + 10), "Encode", fill=(255, 255, 255), font=font_label)

    draw.rounded_rectangle([card_x + 455, btn_y, card_x + 635, btn_y + 44], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 512, btn_y + 10), "Decode", fill=(226, 232, 240), font=font_label)

    # Transformation Result Box
    res_y = in2_y + 85
    draw.rounded_rectangle(
        [card_x + 20, res_y, card_x + card_w - 20, res_y + 115],
        radius=14,
        fill=(10, 18, 34),
        outline=(16, 185, 129, 140),
        width=1,
    )
    draw.text((card_x + 36, res_y + 14), "RESULT (CAESAR SHIFT +7)", fill=(16, 185, 129), font=font_badge)
    draw.text((card_x + 36, res_y + 44), "ZLJYLA TLLAPUN HA 9WT", fill=(52, 211, 153), font=font_mono)

    # Insert Button in result
    draw.rounded_rectangle([card_x + card_w - 150, res_y + 40, card_x + card_w - 36, res_y + 85], radius=8, fill=(16, 185, 129), outline=None)
    draw.text((card_x + card_w - 116, res_y + 51), "Insert", fill=(255, 255, 255), font=font_label)

    # Bottom Cards (2-column showcase)
    b_y = card_y + card_h + 20
    b_w = 468
    b_h = 180

    # Column 1: Vigenere Card
    draw.rounded_rectangle([card_x, b_y, card_x + b_w, b_y + b_h], radius=16, fill=(15, 23, 42, 220), outline=(51, 65, 85))
    badge_v = make_badge_pill("VIGENÈRE CIPHER", font_badge, (192, 132, 252), (30, 41, 59), (192, 132, 252, 100))
    canvas.paste(badge_v, (card_x + 20, b_y + 20), badge_v)
    draw.text((card_x + 20, b_y + 65), "Keyword: LEMON", fill=(148, 163, 184), font=font_sub)
    draw.text((card_x + 20, b_y + 98), "ATTACK AT DAWN", fill=(226, 232, 240), font=font_mono_small)
    draw.text((card_x + 20, b_y + 128), "→ LXFOPV EF RNHR", fill=(192, 132, 252), font=font_mono_small)

    # Column 2: Architecture Card
    draw.rounded_rectangle([card_x + b_w + 24, b_y, card_x + card_w, b_y + b_h], radius=16, fill=(15, 23, 42, 220), outline=(51, 65, 85))
    badge_a = make_badge_pill("ARCHITECTURE", font_badge, (56, 189, 248), (30, 41, 59), (56, 189, 248, 100))
    canvas.paste(badge_a, (card_x + b_w + 44, b_y + 20), badge_a)
    draw.text((card_x + b_w + 44, b_y + 65), "Python Sandbox", fill=(248, 250, 252), font=font_body)
    draw.text((card_x + b_w + 44, b_y + 98), "• Zero network permissions required", fill=(148, 163, 184), font=font_sub)
    draw.text((card_x + b_w + 44, b_y + 128), "• Direct 1-tap insert into any app", fill=(148, 163, 184), font=font_sub)

    out_file = PREVIEWS_DIR / "cipher-tool-grid.jpg"
    canvas.convert("RGB").save(out_file, "JPEG", quality=95)
    print(f"Generated {out_file.relative_to(ROOT)}")


# -----------------------------------------------------------------------------
# 2. UI KITCHEN SINK PREVIEW
# -----------------------------------------------------------------------------
def generate_ui_kitchen_sink_preview():
    w, h = 1080, 900
    bg_colors = [
        (15, 23, 42),       # Deep slate
        (49, 16, 74),       # Deep purple
        (192, 132, 252, 45),# Purple top-right glow
        (236, 72, 153, 35), # Pink bottom-left glow
    ]
    canvas = create_gradient_background(w, h, bg_colors)
    draw = ImageDraw.Draw(canvas)

    font_title = ImageFont.truetype(INTER_PATH, 42)
    font_sub = ImageFont.truetype(INTER_PATH, 19)
    font_badge = ImageFont.truetype(INTER_PATH, 14)
    font_label = ImageFont.truetype(INTER_PATH, 17)
    font_body = ImageFont.truetype(INTER_PATH, 18)
    font_mono = ImageFont.truetype(MONO_PATH, 16)

    # Header
    badge = make_badge_pill(
        "PYTHON PLUGIN  •  WIDGET GALLERY & REFERENCE",
        font_badge,
        (192, 132, 252),
        (15, 23, 42, 230),
        (192, 132, 252, 120),
    )
    canvas.paste(badge, (60, 45), badge)

    draw.text((60, 95), "UI Kitchen Sink", fill=(248, 250, 252), font=font_title)
    draw.text((60, 150), "Every plugin widget, layout row/column, and event listener in one reference", fill=(148, 163, 184), font=font_sub)

    card_x, card_y, card_w, card_h = 60, 195, 960, 655
    draw.rounded_rectangle(
        [card_x, card_y, card_x + card_w, card_y + card_h],
        radius=20,
        fill=(15, 23, 42, 235),
        outline=(51, 65, 85),
        width=2,
    )

    # Main Tab Bar Mockup
    tab_y = card_y + 20
    tabs = [
        ("Text", False),
        ("Controls", True),
        ("Input", False),
        ("Layout", False),
        ("Events", False),
    ]
    tx = card_x + 20
    for name, is_active in tabs:
        tw = 160
        if is_active:
            draw.rounded_rectangle([tx, tab_y, tx + tw, tab_y + 40], radius=10, fill=(147, 51, 234), outline=None)
            draw.text((tx + 45, tab_y + 9), name, fill=(255, 255, 255), font=font_label)
        else:
            draw.rounded_rectangle([tx, tab_y, tx + tw, tab_y + 40], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
            draw.text((tx + 55, tab_y + 9), name, fill=(148, 163, 184), font=font_label)
        tx += tw + 15

    # 4 Inner Component Panels Grid
    grid_y = tab_y + 60
    col_w = 445
    col_h = 250

    # Panel 1: Buttons & Toggles
    draw.rounded_rectangle([card_x + 20, grid_y, card_x + 20 + col_w, grid_y + col_h], radius=14, fill=(24, 33, 52), outline=(51, 65, 85))
    draw.text((card_x + 40, grid_y + 16), "BUTTONS & TOGGLES", fill=(192, 132, 252), font=font_badge)

    draw.rounded_rectangle([card_x + 40, grid_y + 48, card_x + 230, grid_y + 92], radius=10, fill=(147, 51, 234), outline=None)
    draw.text((card_x + 62, grid_y + 59), "Primary Button", fill=(255, 255, 255), font=font_label)

    draw.rounded_rectangle([card_x + 245, grid_y + 48, card_x + 430, grid_y + 92], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 262, grid_y + 59), "Secondary Button", fill=(226, 232, 240), font=font_label)

    # Toggle Row
    draw.rounded_rectangle([card_x + 40, grid_y + 110, card_x + 430, grid_y + 158], radius=10, fill=(15, 23, 42), outline=(51, 65, 85))
    draw.text((card_x + 60, grid_y + 124), "Demo Toggle State", fill=(226, 232, 240), font=font_body)

    # Toggle Switch Pill (ON)
    draw.rounded_rectangle([card_x + 350, grid_y + 120, card_x + 410, grid_y + 148], radius=14, fill=(147, 51, 234), outline=None)
    draw.ellipse([card_x + 382, grid_y + 122, card_x + 408, grid_y + 146], fill=(255, 255, 255))

    draw.text((card_x + 40, grid_y + 175), "Status: The toggle is ON", fill=(192, 132, 252), font=font_sub)

    # Panel 2: Inputs & Rows
    draw.rounded_rectangle([card_x + 495, grid_y, card_x + 495 + col_w, grid_y + col_h], radius=14, fill=(24, 33, 52), outline=(51, 65, 85))
    draw.text((card_x + 515, grid_y + 16), "TEXT INPUTS & FLEX ROWS", fill=(56, 189, 248), font=font_badge)

    draw.rounded_rectangle([card_x + 515, grid_y + 48, card_x + 915, grid_y + 92], radius=10, fill=(15, 23, 42), outline=(56, 189, 248, 150))
    draw.text((card_x + 530, grid_y + 59), "Type or paste here...", fill=(100, 116, 139), font=font_body)

    # Row with 3 buttons
    rw = 124
    rx = card_x + 515
    for lbl in ["One", "Two", "Three"]:
        draw.rounded_rectangle([rx, grid_y + 110, rx + rw, grid_y + 154], radius=8, fill=(30, 41, 59), outline=(51, 65, 85))
        draw.text((rx + 42, grid_y + 122), lbl, fill=(226, 232, 240), font=font_label)
        rx += rw + 13

    draw.text((card_x + 515, grid_y + 175), "ui.row splits width evenly across children", fill=(148, 163, 184), font=font_sub)

    # Lower Panel: Live Event Stream Terminal
    term_y = grid_y + col_h + 20
    draw.rounded_rectangle([card_x + 20, term_y, card_x + card_w - 20, term_y + 245], radius=14, fill=(10, 15, 28), outline=(147, 51, 234, 150), width=2)

    draw.text((card_x + 40, term_y + 16), "REAL-TIME EVENT LOG (on_event)", fill=(192, 132, 252), font=font_badge)

    events = [
        "input box = \"WM Keyboard plugin sandbox\"",
        "toggle demo_toggle = true",
        "click primary",
        "tab sink #2",
        "click toggle_enabled",
    ]
    ey = term_y + 48
    for ev in events:
        draw.text((card_x + 40, ey), f"• {ev}", fill=(226, 232, 240), font=font_mono)
        ey += 32

    out_file = PREVIEWS_DIR / "ui-kitchen-sink-grid.jpg"
    canvas.convert("RGB").save(out_file, "JPEG", quality=95)
    print(f"Generated {out_file.relative_to(ROOT)}")


# -----------------------------------------------------------------------------
# 4. TEXT TOOLS PREVIEW
# -----------------------------------------------------------------------------
def generate_text_tools_preview():
    w, h = 1080, 900
    bg_colors = [
        (15, 23, 42),       # Dark slate
        (30, 58, 138),      # Deep blue
        (56, 189, 248, 45), # Sky blue top-right glow
        (249, 115, 22, 30), # Coral bottom-left glow
    ]
    canvas = create_gradient_background(w, h, bg_colors)
    draw = ImageDraw.Draw(canvas)

    font_title = ImageFont.truetype(INTER_PATH, 42)
    font_sub = ImageFont.truetype(INTER_PATH, 19)
    font_badge = ImageFont.truetype(INTER_PATH, 14)
    font_label = ImageFont.truetype(INTER_PATH, 17)
    font_body = ImageFont.truetype(INTER_PATH, 18)
    font_mono = ImageFont.truetype(MONO_PATH, 18)

    # Header
    badge = make_badge_pill(
        "PYTHON PLUGIN  •  MULTI-FUNCTION TEXT UTILITY",
        font_badge,
        (56, 189, 248),
        (15, 23, 42, 230),
        (56, 189, 248, 120),
    )
    canvas.paste(badge, (60, 45), badge)

    draw.text((60, 95), "Text Tools", fill=(248, 250, 252), font=font_title)
    draw.text((60, 150), "Change case, encode Base64/Hex/URL, and count words directly on keyboard", fill=(148, 163, 184), font=font_sub)

    card_x, card_y, card_w, card_h = 60, 195, 960, 655
    draw.rounded_rectangle(
        [card_x, card_y, card_x + card_w, card_y + card_h],
        radius=20,
        fill=(15, 23, 42, 235),
        outline=(51, 65, 85),
        width=2,
    )

    # Input Box
    in_y = card_y + 20
    draw.text((card_x + 25, in_y), "Text Input", fill=(148, 163, 184), font=font_badge)
    draw.rounded_rectangle([card_x + 20, in_y + 24, card_x + card_w - 20, in_y + 70], radius=12, fill=(30, 41, 59), outline=(56, 189, 248, 180), width=2)
    draw.text((card_x + 36, in_y + 35), "WM Keyboard 2026 Release", fill=(248, 250, 252), font=font_body)

    # Tabs
    tab_y = in_y + 85
    tabs = [("Case", False), ("Encode", True), ("Count", False)]
    tx = card_x + 20
    for name, is_active in tabs:
        tw = 160
        if is_active:
            draw.rounded_rectangle([tx, tab_y, tx + tw, tab_y + 40], radius=10, fill=(2, 132, 199), outline=None)
            draw.text((tx + 50, tab_y + 9), name, fill=(255, 255, 255), font=font_label)
        else:
            draw.rounded_rectangle([tx, tab_y, tx + tw, tab_y + 40], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
            draw.text((tx + 55, tab_y + 9), name, fill=(148, 163, 184), font=font_label)
        tx += tw + 15

    # Encode Actions Grid
    act_y = tab_y + 55
    btn_w = 445
    btn_h = 44

    # Row 1: Base64
    draw.rounded_rectangle([card_x + 20, act_y, card_x + 20 + btn_w, act_y + btn_h], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 205, act_y + 11), "Base64", fill=(248, 250, 252), font=font_label)

    draw.rounded_rectangle([card_x + 495, act_y, card_x + 495 + btn_w, act_y + btn_h], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 670, act_y + 11), "un-Base64", fill=(248, 250, 252), font=font_label)

    # Row 2: Hex
    act_y2 = act_y + 56
    draw.rounded_rectangle([card_x + 20, act_y2, card_x + 20 + btn_w, act_y2 + btn_h], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 215, act_y2 + 11), "Hex", fill=(248, 250, 252), font=font_label)

    draw.rounded_rectangle([card_x + 495, act_y2, card_x + 495 + btn_w, act_y2 + btn_h], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 680, act_y2 + 11), "un-Hex", fill=(248, 250, 252), font=font_label)

    # Row 3: URL
    act_y3 = act_y2 + 56
    draw.rounded_rectangle([card_x + 20, act_y3, card_x + 20 + btn_w, act_y3 + btn_h], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 215, act_y3 + 11), "URL", fill=(248, 250, 252), font=font_label)

    draw.rounded_rectangle([card_x + 495, act_y3, card_x + 495 + btn_w, act_y3 + btn_h], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
    draw.text((card_x + 680, act_y3 + 11), "un-URL", fill=(248, 250, 252), font=font_label)

    # Result Block
    res_y = act_y3 + 68
    draw.rounded_rectangle([card_x + 20, res_y, card_x + card_w - 20, res_y + 110], radius=14, fill=(10, 18, 34), outline=(56, 189, 248, 150), width=2)
    draw.text((card_x + 36, res_y + 14), "RESULT (BASE64 ENCODED)", fill=(56, 189, 248), font=font_badge)
    draw.text((card_x + 36, res_y + 44), "V00gS2V5Ym9hcmQgMjAyNiBSZWxlYXNl", fill=(56, 189, 248), font=font_mono)

    draw.rounded_rectangle([card_x + card_w - 150, res_y + 38, card_x + card_w - 36, res_y + 82], radius=8, fill=(2, 132, 199), outline=None)
    draw.text((card_x + card_w - 116, res_y + 49), "Insert", fill=(255, 255, 255), font=font_label)

    # Case & Stats Showcase Cards
    b_y = res_y + 125
    b_w = 445
    b_h = 100

    draw.rounded_rectangle([card_x + 20, b_y, card_x + 20 + b_w, b_y + b_h], radius=14, fill=(24, 33, 52), outline=(51, 65, 85))
    draw.text((card_x + 36, b_y + 14), "CASE CONVERSION", fill=(148, 163, 184), font=font_badge)
    draw.text((card_x + 36, b_y + 42), "UPPER  •  lower  •  Title Case  •  esreveR", fill=(248, 250, 252), font=font_body)

    draw.rounded_rectangle([card_x + 495, b_y, card_x + 495 + b_w, b_y + b_h], radius=14, fill=(24, 33, 52), outline=(51, 65, 85))
    draw.text((card_x + 511, b_y + 14), "TEXT STATISTICS", fill=(148, 163, 184), font=font_badge)
    draw.text((card_x + 511, b_y + 42), "24 chars  •  21 letters  •  4 words  •  1 line", fill=(248, 250, 252), font=font_body)

    out_file = PREVIEWS_DIR / "text-tools-grid.jpg"
    canvas.convert("RGB").save(out_file, "JPEG", quality=95)
    print(f"Generated {out_file.relative_to(ROOT)}")


# Math glyphs the preview fonts lack. Inter and JetBrains Mono stop short of
# ∈ ∀ ∃ ∇ ℝ, so the Math Mode preview draws character by character and takes
# each glyph from the first font that has it. fontTools is optional: without
# it, non-ASCII runs simply go to the first math font that exists.
MATH_FONT_CANDIDATES = [
    FONTS_DIR / "noto-sans-math.ttf",
    Path("/System/Library/Fonts/Supplemental/STIXTwoMath.otf"),
    Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
    Path("/usr/share/fonts/truetype/noto/NotoSansMath-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
]

_CMAPS: dict = {}


def _cmap(path):
    if path in _CMAPS:
        return _CMAPS[path]
    try:
        from fontTools.ttLib import TTFont  # type: ignore

        _CMAPS[path] = set((TTFont(str(path), lazy=True).getBestCmap() or {}).keys())
    except Exception:  # noqa: BLE001 - fontTools missing or font unreadable
        _CMAPS[path] = None
    return _CMAPS[path]


def math_fonts(size):
    """Font objects, in preference order, for glyphs Inter cannot draw."""
    fonts = []
    for path in MATH_FONT_CANDIDATES:
        if path.exists():
            fonts.append((path, ImageFont.truetype(str(path), size)))
    return fonts


def draw_math_text(draw, xy, text, primary, primary_path, size, fill):
    """Draws text with per-glyph font fallback; returns the width drawn."""
    x, y = xy
    fallbacks = math_fonts(size)
    for ch in text:
        font = primary
        if ord(ch) > 0x7F:
            have = _cmap(primary_path)
            if have is None or ord(ch) not in have:
                for path, candidate in fallbacks:
                    cmap = _cmap(path)
                    if cmap is None or ord(ch) in cmap:
                        font = candidate
                        break
        draw.text((x, y), ch, fill=fill, font=font)
        x += draw.textlength(ch, font=font)
    return x - xy[0]


def math_text_width(draw, text, primary, primary_path, size):
    x = 0
    fallbacks = math_fonts(size)
    for ch in text:
        font = primary
        if ord(ch) > 0x7F:
            have = _cmap(primary_path)
            if have is None or ord(ch) not in have:
                for path, candidate in fallbacks:
                    cmap = _cmap(path)
                    if cmap is None or ord(ch) in cmap:
                        font = candidate
                        break
        x += draw.textlength(ch, font=font)
    return x


def generate_math_mode_preview():
    w, h = 1080, 900
    bg_colors = [
        (15, 23, 42),       # Dark slate
        (49, 46, 129),      # Indigo
        (129, 140, 248, 45),  # Periwinkle top-right glow
        (250, 204, 21, 30),   # Amber bottom-left glow
    ]
    canvas = create_gradient_background(w, h, bg_colors)
    draw = ImageDraw.Draw(canvas)

    font_title = ImageFont.truetype(INTER_PATH, 42)
    font_sub = ImageFont.truetype(INTER_PATH, 19)
    font_badge = ImageFont.truetype(INTER_PATH, 14)
    font_label = ImageFont.truetype(INTER_PATH, 17)
    font_body = ImageFont.truetype(INTER_PATH, 18)
    font_mono = ImageFont.truetype(MONO_PATH, 18)
    font_result = ImageFont.truetype(INTER_PATH, 30)
    font_glyph = ImageFont.truetype(INTER_PATH, 22)

    accent = (129, 140, 248)

    # Header
    badge = make_badge_pill(
        "PYTHON PLUGIN  •  MATH INPUT",
        font_badge,
        accent,
        (15, 23, 42, 230),
        (129, 140, 248, 120),
    )
    canvas.paste(badge, (60, 45), badge)

    draw.text((60, 95), "Math Mode", fill=(248, 250, 252), font=font_title)
    draw.text((60, 150), "Type math the way you say it. Get real Unicode, ready to insert.", fill=(148, 163, 184), font=font_sub)

    # Main card
    card_x, card_y, card_w, card_h = 60, 195, 960, 655
    draw.rounded_rectangle(
        [card_x, card_y, card_x + card_w, card_y + card_h],
        radius=20,
        fill=(15, 23, 42, 235),
        outline=(51, 65, 85),
        width=2,
    )

    # Input box
    in_y = card_y + 20
    draw.text((card_x + 25, in_y), "Math", fill=(148, 163, 184), font=font_badge)
    draw.rounded_rectangle([card_x + 20, in_y + 24, card_x + card_w - 20, in_y + 70], radius=12, fill=(30, 41, 59), outline=(129, 140, 248, 180), width=2)
    draw.text((card_x + 36, in_y + 35), "x^2 + sqrt(2) = pi/4", fill=(248, 250, 252), font=font_mono)

    # Result block with Insert
    res_y = in_y + 90
    draw.rounded_rectangle([card_x + 20, res_y, card_x + card_w - 20, res_y + 96], radius=14, fill=(10, 18, 34), outline=(129, 140, 248, 150), width=2)
    draw.text((card_x + 36, res_y + 14), "RESULT", fill=accent, font=font_badge)
    draw_math_text(draw, (card_x + 36, res_y + 40), "x² + √2 = π⁄4", font_result, INTER_PATH, 30, (248, 250, 252))
    draw.rounded_rectangle([card_x + card_w - 150, res_y + 30, card_x + card_w - 36, res_y + 74], radius=8, fill=(79, 70, 229), outline=None)
    draw.text((card_x + card_w - 116, res_y + 41), "Insert", fill=(255, 255, 255), font=font_label)

    # Tabs
    tab_y = res_y + 112
    tabs = [("Symbols", True), ("Options", False), ("Help", False)]
    tx = card_x + 20
    for name, is_active in tabs:
        tw = 160
        if is_active:
            draw.rounded_rectangle([tx, tab_y, tx + tw, tab_y + 40], radius=10, fill=(79, 70, 229), outline=None)
            draw.text((tx + 42, tab_y + 9), name, fill=(255, 255, 255), font=font_label)
        else:
            draw.rounded_rectangle([tx, tab_y, tx + tw, tab_y + 40], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
            draw.text((tx + 46, tab_y + 9), name, fill=(148, 163, 184), font=font_label)
        tx += tw + 15

    # Symbol palette
    pal_y = tab_y + 56
    rows = [
        ["α", "β", "γ", "δ", "θ", "π", "λ", "μ", "σ", "ω", "Δ", "Σ"],
        ["±", "×", "÷", "√", "∞", "≤", "≥", "≠", "≈", "→", "⇒", "∴"],
        ["∫", "∑", "∏", "∂", "∇", "∈", "∉", "⊂", "∪", "∩", "∀", "∃"],
    ]
    cell = 74
    gap = 6
    for r, row in enumerate(rows):
        for c, glyph in enumerate(row):
            gx = card_x + 20 + c * (cell + gap)
            gy = pal_y + r * (46 + gap)
            draw.rounded_rectangle([gx, gy, gx + cell, gy + 46], radius=10, fill=(30, 41, 59), outline=(51, 65, 85))
            gw = math_text_width(draw, glyph, font_glyph, INTER_PATH, 22)
            draw_math_text(draw, (gx + (cell - gw) / 2, gy + 9), glyph, font_glyph, INTER_PATH, 22, (248, 250, 252))

    # Examples
    ex_y = pal_y + 3 * 52 + 14
    examples = [
        ("sum_(i=1)^n", "∑ᵢ₌₁ⁿ"),
        ("int_0^1 x^2 dx", "∫₀¹ x² dx"),
        ("x in RR", "x ∈ ℝ"),
        ("1/2 + 1/3", "½ + ⅓"),
        ("f'(x) = 2x", "f′(x) = 2x"),
        ("H_2O", "H₂O"),
    ]
    col_w = 302
    for n, (src, out) in enumerate(examples):
        col = n % 3
        row = n // 3
        ex = card_x + 20 + col * (col_w + 12)
        ey = ex_y + row * 78
        draw.rounded_rectangle([ex, ey, ex + col_w, ey + 68], radius=12, fill=(24, 33, 52), outline=(51, 65, 85))
        draw.text((ex + 14, ey + 10), src, fill=(148, 163, 184), font=font_mono)
        draw_math_text(draw, (ex + 14, ey + 36), out, font_body, INTER_PATH, 18, (248, 250, 252))

    out_file = PREVIEWS_DIR / "math-mode-grid.jpg"
    canvas.convert("RGB").save(out_file, "JPEG", quality=95)
    print(f"Generated {out_file.relative_to(ROOT)}")


# -----------------------------------------------------------------------------
# REGEX PREVIEW
# -----------------------------------------------------------------------------
def generate_regex_tool_preview():
    w, h = 1080, 900
    canvas = create_gradient_background(w, h, [(9, 20, 24), (12, 46, 52), (45, 212, 191, 40), (56, 189, 248, 30)])
    draw = ImageDraw.Draw(canvas)

    title = ImageFont.truetype(INTER_PATH, 42)
    sub = ImageFont.truetype(INTER_PATH, 19)
    small = ImageFont.truetype(INTER_PATH, 14)
    label = ImageFont.truetype(INTER_PATH, 17)
    bold = ImageFont.truetype(INTER_PATH, 17)
    bold.set_variation_by_axes([14, 700])
    mono = ImageFont.truetype(MONO_PATH, 20)
    white, grey, teal = (248, 250, 252), (148, 163, 184), (94, 234, 212)
    field, line = (24, 40, 48), (51, 75, 85)

    badge = make_badge_pill("PYTHON PLUGIN  •  REGULAR EXPRESSIONS", small, teal, (9, 20, 24, 230), (45, 212, 191, 120))
    canvas.paste(badge, (60, 45), badge)
    draw.text((60, 95), "Regex", fill=white, font=title)
    draw.text((60, 150), "Write a pattern, see what it matches, and replace it", fill=grey, font=sub)
    draw.rounded_rectangle([60, 195, 1020, 850], radius=20, fill=(9, 20, 26, 235), outline=line, width=2)

    left, right = 80, 1000
    draw.text((left + 5, 212), "Pattern", fill=grey, font=small)
    draw.rounded_rectangle([left, 236, right, 284], radius=12, fill=field, outline=(45, 212, 191), width=2)
    draw.text((left + 16, 246), r"(?P<user>[\w.]+)@([\w-]+\.\w+)", fill=white, font=mono)

    x = left
    for name, on in (("Ignore case", True), ("Multiline", False), ("Dot takes line ends", False), ("Verbose", False)):
        wide = int(draw.textlength(name, font=label)) + 36
        draw.rounded_rectangle([x, 298, x + wide, 334], radius=18, fill=(15, 118, 110) if on else field, outline=line)
        draw.text((x + 18, 305), name, fill=white if on else grey, font=label)
        x += wide + 12
    draw.text((left + 5, 346), "2 matches", fill=(74, 222, 128), font=label)

    pages = ("Test", "Replace", "Explain", "Build", "Patterns", "Syntax")
    share = (right - left) // len(pages)
    draw.rounded_rectangle([left, 378, right, 422], radius=22, fill=field, outline=line)
    for i, name in enumerate(pages):
        if i == 0:
            draw.rounded_rectangle([left + 3, 381, left + share, 419], radius=19, fill=(15, 118, 110))
        wide = draw.textlength(name, font=label)
        draw.text((left + share * i + (share - wide) / 2, 389), name, fill=white if i == 0 else grey, font=label)

    draw.rounded_rectangle([left, 440, right, 560], radius=14, fill=field, outline=line)
    draw.text((left + 20, 454), "MATCHES IN THE TEXT", fill=grey, font=small)

    def marked(x, y, pieces):
        for text, hit in pieces:
            wide = draw.textlength(text, font=bold if hit else label)
            if hit:
                # The panel's own marks, ⟦ and ⟧, which the font doesn't have.
                x += 2
                for bar, tip in ((x, 7), (x + 3, 4), (x + wide + 14, -4), (x + wide + 17, -7)):
                    draw.line([bar, y + 2, bar, y + 22], fill=white)
                    draw.line([bar, y + 2, bar + tip, y + 2], fill=white)
                    draw.line([bar, y + 22, bar + tip, y + 22], fill=white)
                draw.text((x + 9, y), text, fill=white, font=bold)
                x += wide + 20
            else:
                draw.text((x, y), text, fill=(203, 213, 225), font=label)
                x += wide

    marked(left + 20, 484, [("Write to ", False), ("sam.lee@example.com", True), (" or see example.com/help.", False)])
    marked(left + 20, 518, [("For orders: ", False), ("Shop@example.org", True), (", from 9:30.", False)])

    y = 576
    for whole, groups, place in (("sam.lee@example.com", "1 user: sam.lee  ·  2: example.com", "9 to 28"),
                                 ("Shop@example.org", "1 user: Shop  ·  2: example.org", "66 to 82")):
        draw.rounded_rectangle([left, y, right, y + 64], radius=12, fill=(14, 28, 35), outline=line)
        draw.text((left + 20, y + 9), whole, fill=white, font=label)
        draw.text((left + 20, y + 36), groups, fill=grey, font=small)
        draw.text((right - 20 - draw.textlength(place, font=small), y + 24), place, fill=grey, font=small)
        y += 74

    half = (right - left - 20) // 2
    for x, head, first, second in (
        (left, "REPLACE WITH", "$2: ${user}", "example.com: sam.lee"),
        (left + half + 20, "EXPLAIN", r"[\w.]+", "One of a letter, digit or _, “.”, once or more"),
    ):
        draw.rounded_rectangle([x, y + 4, x + half, y + 112], radius=14, fill=field, outline=line)
        draw.text((x + 20, y + 16), head, fill=grey, font=small)
        draw.text((x + 20, y + 42), first, fill=teal, font=mono)
        draw.text((x + 20, y + 76), second, fill=white, font=label)

    out_file = PREVIEWS_DIR / "regex-tool-grid.jpg"
    canvas.convert("RGB").save(out_file, "JPEG", quality=95)
    print(f"Generated {out_file.relative_to(ROOT)}")


def main():
    PREVIEWS_DIR.mkdir(exist_ok=True)
    generate_cipher_tool_preview()
    generate_ui_kitchen_sink_preview()
    generate_text_tools_preview()
    generate_math_mode_preview()
    generate_regex_tool_preview()


if __name__ == "__main__":
    main()
