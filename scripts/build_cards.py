#!/usr/bin/env python3
"""
InkSprout E-Ink Card & Fullscreen UI Builder
Reads curriculum/*.csv and family config, renders storybook-style 600x800 grayscale PNGs
(fullscreen home, subject category grids, mode pickers, overlay feedback banners, and
illustrated CN/EN/Math/Safety/Science cards) for Kindle / KOReader, and emits
deck_data.lua + family_config.lua.
"""

import argparse
import csv
import hashlib
import json
import os
import random
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from illustrations import draw_shape_token, render_illustration

ROOT = Path(__file__).resolve().parent.parent
CURRICULUM_DIR = ROOT / "curriculum"
PLUGIN_DIR = ROOT / "koreader_plugin" / "inksprout.koplugin"
ART_DIR = PLUGIN_DIR / "art"

W, H = 600, 800

# Storybook serif / Kai fonts for Chinese titles & large characters
CN_SERIF_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/System/Library/Fonts/Supplemental/STSong.ttf",
    "/System/Library/Fonts/Songti.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]

# Clean sans fonts for subtitles / hints / UI controls
CN_SANS_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]

LATIN_FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

_FONT_CACHE = {}


def load_font(candidates, size):
    key = (tuple(candidates), size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for path in candidates:
        if os.path.exists(path):
            try:
                f = ImageFont.truetype(path, size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                continue
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def load_family_config(use_public=False):
    local_cfg = ROOT / "config" / "family.local.json"
    example_cfg = ROOT / "config" / "family.example.json"
    cfg_path = example_cfg if (use_public or not local_cfg.exists()) else local_cfg
    with cfg_path.open("r", encoding="utf-8") as f:
        return json.load(f), cfg_path.name


def draw_centered_text(draw, text, y, font, fill=0, x_center=W // 2):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((x_center - tw // 2, y - bbox[1]), text, font=font, fill=fill)
    return th


def draw_text_in_box(draw, text, x, y, w, h, font_candidates, max_size, min_size=18, fill=0):
    size = max_size
    font = load_font(font_candidates, size)
    while size > min_size:
        bbox = draw.textbbox((0, 0), text, font=font)
        if (bbox[2] - bbox[0]) <= w - 32 and (bbox[3] - bbox[1]) <= h - 18:
            break
        size -= 3
        font = load_font(font_candidates, size)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x + (w - tw) // 2, y + (h - th) // 2 - bbox[1]), text, font=font, fill=fill)


def draw_wrapped_text(draw, text, y, font, max_width, line_gap=10, fill=0, x_center=W // 2):
    lines = []
    cur = ""
    for ch in text:
        test = cur + ch
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] > max_width and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = test
    if cur:
        lines.append(cur)
    curr_y = y
    for line in lines:
        th = draw_centered_text(draw, line, curr_y, font, fill=fill, x_center=x_center)
        curr_y += th + line_gap
    return curr_y


def draw_pill_button(draw, x, y, w, h, label, font_candidates=CN_SERIF_CANDIDATES, font_size=26, inverted=False, radius=14, width=3):
    fill = 0 if inverted else 255
    text_fill = 255 if inverted else 0
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=0, width=width)
    draw_text_in_box(draw, label, x, y, w, h, font_candidates, font_size, min_size=16, fill=text_fill)


def draw_topbar(draw, left_label="返回", center_title="", right_label="回家"):
    """Storybook minimalist top navigation bar (white canvas, clean pill buttons)."""
    if left_label:
        draw_pill_button(draw, 18, 18, 108, 52, left_label, CN_SERIF_CANDIDATES, 24, radius=14, width=3)
    if right_label:
        draw_pill_button(draw, 474, 18, 108, 52, right_label, CN_SERIF_CANDIDATES, 24, radius=14, width=3)
    if center_title:
        draw_text_in_box(draw, center_title, 134, 18, 332, 52, CN_SERIF_CANDIDATES, 28, min_size=20, fill=0)


def draw_bottom_dual_buttons(draw, left_label="上一张", right_label="下一张"):
    """Matches browse/learn dual-button hitboxes:
    left: (20, 686, 266, 80), right: (314, 686, 266, 80)
    """
    draw_pill_button(draw, 20, 686, 266, 80, left_label, CN_SERIF_CANDIDATES, 30, inverted=False, radius=18, width=3)
    draw_pill_button(draw, 314, 686, 266, 80, right_label, CN_SERIF_CANDIDATES, 30, inverted=True, radius=18, width=3)


SYMBOL_TO_KIND = {
    "★": "star",
    "●": "gear",
    "■": "square",
    "▲": "plane",
}


def paste_token(img, kind, cx, cy, size):
    scale = 2
    s = size * scale
    tmp = Image.new("L", (s, s), 255)
    td = ImageDraw.Draw(tmp)
    draw_shape_token(td, kind, s // 2, s // 2, s * 0.90)
    tok = tmp.resize((size, size), Image.Resampling.LANCZOS)
    img.paste(tok, (int(cx - size // 2), int(cy - size // 2)))


def draw_three_options(img, draw, options, font_candidates=CN_SERIF_CANDIDATES, font_size=52, token_mode=False):
    """Matches quiz hitboxes in main.lua:
    x = 18 + 190 * (j - 1), y = 588, w = 184, h = 166
    """
    for idx, opt in enumerate(options):
        bx = 18 + 190 * idx
        by = 588
        bw, bh = 184, 166
        draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=18, fill=255, outline=0, width=3)
        if token_mode and opt.strip() in SYMBOL_TO_KIND:
            paste_token(img, SYMBOL_TO_KIND[opt.strip()], bx + bw // 2, by + bh // 2, 96)
        else:
            draw_text_in_box(draw, opt, bx, by, bw, bh, font_candidates, font_size, min_size=20, fill=0)


def stable_shuffle(seed_str, items):
    rng = random.Random(int(hashlib.md5(seed_str.encode("utf-8")).hexdigest()[:8], 16))
    arr = list(items)
    rng.shuffle(arr)
    return arr


# ---------------------------------------------------------------------------
# Subject Card Renderers (Storybook E-Ink Style)
# ---------------------------------------------------------------------------

def render_cn_cards(row):
    cid = row["id"]
    theme = row["theme"]
    char = row["front"]
    pinyin = row["pinyin"]
    hint = row["hint"]
    example = row["word_example"]

    # 1) Learn / Browse Card
    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)
    draw_topbar(draw, "返回", f"语文 · {theme}", "回家")

    # Central illustration
    illust = render_illustration(cid, 230, 195)
    img.paste(illust, ((W - 230) // 2, 92))

    # Pinyin
    draw_centered_text(draw, pinyin, 304, load_font(LATIN_FONT_CANDIDATES, 36), fill=40)

    # Subtle Tianzige + large storybook character
    box_s = 186
    box_x, box_y = (W - box_s) // 2, 356
    draw.rounded_rectangle([box_x, box_y, box_x + box_s, box_y + box_s], radius=14, outline=130, width=2)
    for i in range(box_x + 10, box_x + box_s - 10, 14):
        draw.line([i, box_y + box_s // 2, i + 7, box_y + box_s // 2], fill=200, width=2)
    for j in range(box_y + 10, box_y + box_s - 10, 14):
        draw.line([box_x + box_s // 2, j, box_x + box_s // 2, j + 7], fill=200, width=2)
    draw_text_in_box(draw, char, box_x, box_y, box_s, box_s, CN_SERIF_CANDIDATES, 132, min_size=80, fill=0)

    # Word example & gentle hint
    draw_centered_text(draw, example, 566, load_font(CN_SERIF_CANDIDATES, 32), fill=0)
    draw_centered_text(draw, hint, 616, load_font(CN_SANS_CANDIDATES, 22), fill=95)

    draw_bottom_dual_buttons(draw, "上一张", "下一张")

    learn_name = f"{cid}_learn"
    img.save(ART_DIR / f"{learn_name}.png", optimize=True)

    # 2) Quiz Card (Storybook picture-to-character)
    qimg = Image.new("L", (W, H), 255)
    qdraw = ImageDraw.Draw(qimg)
    draw_topbar(qdraw, "返回", f"看图选字 · {theme}", "回家")

    qillust = render_illustration(cid, 270, 235)
    qimg.paste(qillust, ((W - 270) // 2, 118))

    draw_centered_text(qdraw, pinyin, 382, load_font(LATIN_FONT_CANDIDATES, 48), fill=0)
    draw_centered_text(qdraw, f"「{hint}」", 454, load_font(CN_SANS_CANDIDATES, 26), fill=75)
    draw_centered_text(qdraw, "找一找这个字", 514, load_font(CN_SERIF_CANDIDATES, 30), fill=20)

    opts = stable_shuffle(cid, [char, row["distractor1"], row["distractor2"]])
    ans_idx = opts.index(char) + 1
    draw_three_options(qimg, qdraw, opts, CN_SERIF_CANDIDATES, 82)

    quiz_name = f"{cid}_quiz"
    qimg.save(ART_DIR / f"{quiz_name}.png", optimize=True)

    return {
        "id": cid,
        "subject": "cn",
        "stage": int(row["stage"]),
        "theme": theme,
        "title": char,
        "learn_img": learn_name,
        "quiz_img": quiz_name,
        "answer": ans_idx,
    }


def render_en_cards(row):
    cid = row["id"]
    theme = row["theme"]
    word = row["word"]
    cn_meaning = row["cn_meaning"]
    phrase = row["phrase"]
    cue = row["cue"]

    # 1) Learn / Browse Card
    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)
    draw_topbar(draw, "返回", f"英语 · {theme}", "回家")

    illust = render_illustration(cid, 270, 230)
    img.paste(illust, ((W - 270) // 2, 102))

    # Big English word + Chinese meaning + phrase
    draw_text_in_box(draw, word, 36, 356, 528, 92, LATIN_FONT_CANDIDATES, 74, min_size=40, fill=0)
    draw_centered_text(draw, cn_meaning, 464, load_font(CN_SERIF_CANDIDATES, 38), fill=45)
    draw_wrapped_text(draw, phrase, 526, load_font(LATIN_FONT_CANDIDATES, 28), max_width=520, fill=20)
    draw_centered_text(draw, cue, 598, load_font(CN_SANS_CANDIDATES, 22), fill=95)

    draw_bottom_dual_buttons(draw, "上一张", "下一张")

    learn_name = f"{cid}_learn"
    img.save(ART_DIR / f"{learn_name}.png", optimize=True)

    # 2) Quiz Card (Storybook picture-to-English)
    qimg = Image.new("L", (W, H), 255)
    qdraw = ImageDraw.Draw(qimg)
    draw_topbar(qdraw, "返回", f"看图选英文 · {theme}", "回家")

    qillust = render_illustration(cid, 270, 235)
    qimg.paste(qillust, ((W - 270) // 2, 118))

    draw_centered_text(qdraw, cn_meaning, 386, load_font(CN_SERIF_CANDIDATES, 48), fill=0)
    draw_centered_text(qdraw, "英文怎么说？", 506, load_font(CN_SERIF_CANDIDATES, 30), fill=20)

    opts = stable_shuffle(cid, [word, row["distractor1"], row["distractor2"]])
    ans_idx = opts.index(word) + 1
    draw_three_options(qimg, qdraw, opts, LATIN_FONT_CANDIDATES, 42)

    quiz_name = f"{cid}_quiz"
    qimg.save(ART_DIR / f"{quiz_name}.png", optimize=True)

    return {
        "id": cid,
        "subject": "en",
        "stage": int(row["stage"]),
        "theme": theme,
        "title": f"{word} ({cn_meaning})",
        "learn_img": learn_name,
        "quiz_img": quiz_name,
        "answer": ans_idx,
    }


def _draw_token_grid(img, kind, count, cx, cy, max_w, token_size=72, gap=14):
    """Draw `count` tokens neatly centered in 1 or 2 rows."""
    if count <= 4:
        rows = [count]
    else:
        top = (count + 1) // 2
        rows = [top, count - top]
    # Shrink token_size if needed
    max_cols = max(rows)
    if max_cols * token_size + (max_cols - 1) * gap > max_w:
        token_size = max(36, (max_w - (max_cols - 1) * gap) // max_cols)
    total_h = len(rows) * token_size + (len(rows) - 1) * gap
    start_y = cy - total_h // 2 + token_size // 2
    for r_idx, n in enumerate(rows):
        row_w = n * token_size + (n - 1) * gap
        start_x = cx - row_w // 2 + token_size // 2
        y = start_y + r_idx * (token_size + gap)
        for c_idx in range(n):
            paste_token(img, kind, start_x + c_idx * (token_size + gap), y, token_size)


def _detect_symbol_kind(text):
    for sym, kind in SYMBOL_TO_KIND.items():
        if sym in text:
            return sym, kind
    return "★", "star"


def render_math_card(row):
    cid = row["id"]
    theme = row["theme"]
    question = row["question"]
    visual_expr = row["visual_expr"]
    answer = row["answer"]
    opts = [row["opt1"], row["opt2"], row["opt3"]]
    tip = row["tip"]

    qimg = Image.new("L", (W, H), 255)
    qdraw = ImageDraw.Draw(qimg)
    draw_topbar(qdraw, "返回", f"数学启蒙 · {theme}", "回家")

    sym, kind = _detect_symbol_kind(visual_expr)
    token_opts = all(o.strip() in SYMBOL_TO_KIND for o in opts)

    if theme == "点数认数":
        count = visual_expr.count(sym)
        draw_wrapped_text(qdraw, question, 118, load_font(CN_SERIF_CANDIDATES, 32), max_width=520, fill=0)
        _draw_token_grid(qimg, kind, max(1, count), W // 2, 338, 480, token_size=88, gap=18)
        draw_centered_text(qdraw, "数一数，选出正确的数字", 514, load_font(CN_SERIF_CANDIDATES, 28), fill=40)

    elif theme == "比大小":
        draw_wrapped_text(qdraw, question, 112, load_font(CN_SERIF_CANDIDATES, 32), max_width=520, fill=0)
        parts = visual_expr.split("右:")
        left_cnt = parts[0].count(sym) if parts else 3
        right_cnt = parts[1].count(sym) if len(parts) > 1 else 3
        # Left & Right comparison boxes
        qdraw.rounded_rectangle([28, 198, 282, 466], radius=20, fill=252, outline=0, width=3)
        qdraw.rounded_rectangle([318, 198, 572, 466], radius=20, fill=252, outline=0, width=3)
        draw_centered_text(qdraw, "左边", 214, load_font(CN_SERIF_CANDIDATES, 26), fill=60, x_center=155)
        draw_centered_text(qdraw, "右边", 214, load_font(CN_SERIF_CANDIDATES, 26), fill=60, x_center=445)
        _draw_token_grid(qimg, kind, max(1, left_cnt), 155, 355, 224, token_size=62, gap=10)
        _draw_token_grid(qimg, kind, max(1, right_cnt), 445, 355, 224, token_size=62, gap=10)
        # Center VS badge
        qdraw.ellipse([274, 306, 326, 358], fill=0)
        draw_text_in_box(qdraw, "VS", 274, 306, 52, 52, LATIN_FONT_CANDIDATES, 22, min_size=14, fill=255)
        draw_centered_text(qdraw, "比一比，选出正确答案", 514, load_font(CN_SERIF_CANDIDATES, 28), fill=40)

    elif "加法" in theme or "减法" in theme:
        op = "+" if "+" in visual_expr else "-"
        halves = visual_expr.split("=")[0].split(op)
        a = halves[0].count(sym) if len(halves) > 0 else 1
        b = halves[1].count(sym) if len(halves) > 1 else 1
        draw_wrapped_text(qdraw, question, 108, load_font(CN_SERIF_CANDIDATES, 28), max_width=520, fill=30)
        # Visual tokens equation row
        _draw_token_grid(qimg, kind, max(1, a), 165, 290, 210, token_size=64, gap=10)
        draw_centered_text(qdraw, op, 262, load_font(LATIN_FONT_CANDIDATES, 56), fill=0, x_center=300)
        _draw_token_grid(qimg, kind, max(1, b), 435, 290, 210, token_size=64, gap=10)
        # Clean large numeric equation
        draw_centered_text(qdraw, f"{a}  {op}  {b}  =  ?", 398, load_font(LATIN_FONT_CANDIDATES, 54), fill=0)
        draw_centered_text(qdraw, "算一算，等于几？", 514, load_font(CN_SERIF_CANDIDATES, 28), fill=40)

    elif theme == "找规律":
        draw_wrapped_text(qdraw, question, 118, load_font(CN_SERIF_CANDIDATES, 32), max_width=520, fill=0)
        items = [tok for tok in visual_expr.split() if tok]
        n_items = len(items)
        box_w = min(82, (536 - (n_items - 1) * 10) // max(1, n_items))
        total_w = n_items * box_w + (n_items - 1) * 10
        sx = (W - total_w) // 2
        by = 290
        for idx, tok in enumerate(items):
            x0 = sx + idx * (box_w + 10)
            if tok == "__":
                qdraw.rounded_rectangle([x0, by, x0 + box_w, by + box_w], radius=14, fill=244, outline=0, width=3)
                draw_text_in_box(qdraw, "?", x0, by, box_w, box_w, LATIN_FONT_CANDIDATES, 46, min_size=24, fill=0)
            elif tok in SYMBOL_TO_KIND:
                qdraw.rounded_rectangle([x0, by, x0 + box_w, by + box_w], radius=14, fill=255, outline=160, width=2)
                paste_token(qimg, SYMBOL_TO_KIND[tok], x0 + box_w // 2, by + box_w // 2, int(box_w * 0.78))
            else:
                qdraw.rounded_rectangle([x0, by, x0 + box_w, by + box_w], radius=14, fill=255, outline=160, width=2)
                draw_text_in_box(qdraw, tok, x0, by, box_w, box_w, LATIN_FONT_CANDIDATES, 42, min_size=22, fill=0)
        draw_centered_text(qdraw, tip, 434, load_font(CN_SANS_CANDIDATES, 24), fill=85)
        draw_centered_text(qdraw, "找一找规律，选出下一个", 514, load_font(CN_SERIF_CANDIDATES, 28), fill=40)

    else:
        draw_wrapped_text(qdraw, question, 140, load_font(CN_SERIF_CANDIDATES, 32), max_width=520, fill=0)
        draw_wrapped_text(qdraw, visual_expr, 280, load_font(LATIN_FONT_CANDIDATES, 50), max_width=520, fill=0)
        draw_centered_text(qdraw, tip, 440, load_font(CN_SANS_CANDIDATES, 24), fill=85)

    ans_idx = opts.index(answer) + 1
    draw_three_options(qimg, qdraw, opts, CN_SERIF_CANDIDATES, 54, token_mode=token_opts)

    quiz_name = f"{cid}_quiz"
    qimg.save(ART_DIR / f"{quiz_name}.png", optimize=True)

    return {
        "id": cid,
        "subject": "math",
        "stage": int(row["stage"]),
        "theme": theme,
        "title": f"{theme}: {visual_expr}",
        "learn_img": "",
        "quiz_img": quiz_name,
        "answer": ans_idx,
    }


def render_safety_card(row):
    cid = row["id"]
    theme = row["theme"]
    question = row["question"]
    scenario = row["scenario"]
    answer = row["answer"]
    opts = stable_shuffle(cid, [row["opt1"], row["opt2"], row["opt3"]])
    tip = row["tip"]

    qimg = Image.new("L", (W, H), 255)
    qdraw = ImageDraw.Draw(qimg)
    draw_topbar(qdraw, "返回", f"安全警长 · {theme}", "回家")

    qdraw.rounded_rectangle([32, 112, 568, 520], radius=22, fill=252, outline=0, width=3)
    draw_centered_text(qdraw, f"【场景】{scenario}", 148, load_font(CN_SANS_CANDIDATES, 24), fill=70)
    qdraw.line([86, 198, 514, 198], fill=190, width=2)
    draw_wrapped_text(qdraw, question, 234, load_font(CN_SERIF_CANDIDATES, 34), max_width=470, line_gap=14, fill=0)
    draw_wrapped_text(qdraw, f"小提示：{tip}", 434, load_font(CN_SANS_CANDIDATES, 22), max_width=470, fill=85)

    ans_idx = opts.index(answer) + 1
    draw_three_options(qimg, qdraw, opts, CN_SERIF_CANDIDATES, 28)

    quiz_name = f"{cid}_quiz"
    qimg.save(ART_DIR / f"{quiz_name}.png", optimize=True)

    return {
        "id": cid,
        "subject": "safety",
        "stage": int(row["stage"]),
        "theme": theme,
        "title": f"{theme}: {answer}",
        "learn_img": "",
        "quiz_img": quiz_name,
        "answer": ans_idx,
    }


def render_science_cards(row):
    cid = row["id"]
    theme = row["theme"]
    title = row["title"]
    fact = row["fact"]
    detail = row["detail"]
    question = row["question"]
    answer = row["answer"]

    # 1) Learn card
    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)
    draw_topbar(draw, "返回", f"趣味科普 · {theme}", "回家")

    draw.rounded_rectangle([32, 112, 568, 616], radius=22, fill=252, outline=0, width=3)
    draw_centered_text(draw, title, 156, load_font(CN_SERIF_CANDIDATES, 50 if len(title) <= 6 else 40), fill=0)
    draw_centered_text(draw, f"★ {fact} ★", 252, load_font(CN_SANS_CANDIDATES, 28), fill=50)
    draw.line([86, 316, 514, 316], fill=190, width=2)
    draw_wrapped_text(draw, detail, 358, load_font(CN_SERIF_CANDIDATES, 30), max_width=460, line_gap=16, fill=15)

    draw_bottom_dual_buttons(draw, "上一张", "下一张")

    learn_name = f"{cid}_learn"
    img.save(ART_DIR / f"{learn_name}.png", optimize=True)

    # 2) Quiz card
    qimg = Image.new("L", (W, H), 255)
    qdraw = ImageDraw.Draw(qimg)
    draw_topbar(qdraw, "返回", f"科普问答 · {theme}", "回家")

    qdraw.rounded_rectangle([32, 118, 568, 510], radius=22, fill=252, outline=0, width=3)
    draw_centered_text(qdraw, f"关于「{title}」的小问题", 160, load_font(CN_SANS_CANDIDATES, 26), fill=70)
    draw_wrapped_text(qdraw, question, 246, load_font(CN_SERIF_CANDIDATES, 36), max_width=470, line_gap=16, fill=0)

    opts = stable_shuffle(cid, [row["opt1"], row["opt2"], row["opt3"]])
    ans_idx = opts.index(answer) + 1
    draw_three_options(qimg, qdraw, opts, CN_SERIF_CANDIDATES, 28)

    quiz_name = f"{cid}_quiz"
    qimg.save(ART_DIR / f"{quiz_name}.png", optimize=True)

    return {
        "id": cid,
        "subject": "science",
        "stage": int(row["stage"]),
        "theme": theme,
        "title": title,
        "learn_img": learn_name,
        "quiz_img": quiz_name,
        "answer": ans_idx,
    }


# ---------------------------------------------------------------------------
# Fullscreen UI Navigation Screens & Overlay Banners
# ---------------------------------------------------------------------------

def render_home_ui(family_cfg):
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)

    # Top brand header
    logo = render_illustration("icon_sprout", 66, 66)
    img.paste(logo, (24, 14))
    draw_text_in_box(d, "墨芽亲子启蒙", 96, 16, 360, 62, CN_SERIF_CANDIDATES, 40, min_size=28, fill=0)
    draw_pill_button(d, 474, 20, 108, 52, "退出", CN_SERIF_CANDIDATES, 24, radius=14, width=3)

    # Top banner button: Daily SRS Mission
    d.rounded_rectangle([18, 98, 582, 204], radius=20, fill=255, outline=0, width=4)
    star_ic = render_illustration("star", 70, 70)
    img.paste(star_ic, (36, 116))
    draw_text_in_box(d, "今日课表任务", 118, 110, 310, 48, CN_SERIF_CANDIDATES, 36, min_size=24, fill=0)
    draw_text_in_box(d, "按记忆曲线智能复习与新学", 118, 158, 320, 34, CN_SANS_CANDIDATES, 22, min_size=16, fill=70)
    draw_pill_button(d, 456, 126, 106, 50, "开始", CN_SERIF_CANDIDATES, 24, inverted=True, radius=14, width=2)

    # 3x2 Main Grid: 3 Core Subjects + Explore Hub + Stats + Family Settings
    grid_items = [
        ("语文启蒙", "icon_cn", "menu_cn"),
        ("英语启蒙", "icon_en", "menu_en"),
        ("数学启蒙", "icon_math", "menu_math"),
        ("拓展乐园", "icon_explore", "menu_explore"),
        ("成长看板", "icon_stats", "show_stats"),
        ("家庭设置", "icon_settings", "show_settings"),
    ]
    hotspots = [
        [474, 20, 108, 52, "exit", ""],
        [18, 98, 564, 106, "start_daily", ""],
    ]

    bw, bh = 178, 184
    gap_x, gap_y = 15, 16
    start_x, start_y = 18, 224
    for idx, (label, icon_key, action) in enumerate(grid_items):
        r, c = divmod(idx, 3)
        x = start_x + c * (bw + gap_x)
        y = start_y + r * (bh + gap_y)
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=20, fill=255, outline=0, width=3)
        ic = render_illustration(icon_key, 92, 92)
        img.paste(ic, (x + (bw - 92) // 2, y + 20))
        draw_text_in_box(d, label, x + 6, y + 122, bw - 12, 48, CN_SERIF_CANDIDATES, 28, min_size=20, fill=0)
        hotspots.append([x, y, bw, bh, action, ""])

    # Bottom companion bar (companion pill overlaid dynamically by Lua at x=316, y=644, w=250, h=68)
    d.rounded_rectangle([18, 632, 582, 724], radius=18, fill=252, outline=0, width=3)
    draw_text_in_box(d, "点击切换陪伴角色 →", 32, 646, 268, 64, CN_SANS_CANDIDATES, 24, min_size=18, fill=40)
    hotspots.append([18, 632, 564, 92, "toggle_companion", ""])

    # Generic clean footer (no hardcoded child name or fixed minutes; customizable on Kindle in Family Settings)
    draw_centered_text(d, "离线护眼墨水屏 · 护眼时长与昵称可在「家庭设置」随时调整", 746, load_font(CN_SANS_CANDIDATES, 19), fill=95)

    img.save(ART_DIR / "ui_home.png", optimize=True)

    # Render companion overlay badges (250 x 68) for configured + standard family roles
    builtin_roles = [
        {"id": "dad", "label": "爸爸"},
        {"id": "mom", "label": "妈妈"},
        {"id": "grandma", "label": "奶奶"},
        {"id": "grandpa", "label": "爷爷"},
        {"id": "waigong", "label": "外公"},
        {"id": "waipo", "label": "外婆"},
        {"id": "custom", "label": "自定义陪伴"},
    ]
    seen_ids = set()
    all_comps = []
    for comp in (family_cfg.get("companions") or []) + builtin_roles:
        cid = comp.get("id", "")
        if cid and cid not in seen_ids:
            seen_ids.add(cid)
            all_comps.append(comp)
    for comp in all_comps:
        cid = comp.get("id", "dad")
        clabel = comp.get("label", "爸爸")
        cimg = Image.new("L", (250, 68), 252)
        cd = ImageDraw.Draw(cimg)
        draw_pill_button(cd, 2, 2, 246, 64, f"陪伴：{clabel}", CN_SERIF_CANDIDATES, 26, inverted=True, radius=14, width=2)
        cimg.save(ART_DIR / f"ui_comp_{cid}.png", optimize=True)

    return hotspots


def render_explore_menu():
    """Render the Explore Hub (Safety + Science + Hot-loadable packs/)."""
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    draw_topbar(d, "回家", "拓展乐园", "")

    draw_centered_text(d, "内置专题与外挂分龄课程包总入口", 104, load_font(CN_SANS_CANDIDATES, 22), fill=85)

    # Two built-in specialty modules side by side
    items = [
        ("安全小课堂", "icon_safety", "start_safety", 24, 160, 266, 220),
        ("趣味科普", "icon_science", "start_science", 310, 160, 266, 220),
    ]
    hotspots = [
        [18, 18, 108, 52, "go_home", ""],
    ]
    for label, icon_key, action, x, y, bw, bh in items:
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=22, fill=255, outline=0, width=3)
        ic = render_illustration(icon_key, 104, 104)
        img.paste(ic, (x + (bw - 104) // 2, y + 26))
        draw_text_in_box(d, label, x + 12, y + 146, bw - 24, 54, CN_SERIF_CANDIDATES, 32, min_size=22, fill=0)
        hotspots.append([x, y, bw, bh, action, ""])

    # Large extensible packs entry card
    d.rounded_rectangle([24, 412, 576, 608], radius=22, fill=252, outline=0, width=3)
    draw_text_in_box(d, "★  已安装扩展课程包（packs/）", 40, 444, 520, 56, CN_SERIF_CANDIDATES, 32, min_size=22, fill=0)
    draw_text_in_box(d, "查看并进入所有外挂分龄进阶包与主题新模块", 40, 506, 520, 40, CN_SANS_CANDIDATES, 22, min_size=16, fill=75)
    draw_pill_button(d, 196, 550, 208, 44, "打开扩展包列表", CN_SERIF_CANDIDATES, 22, inverted=True, radius=12, width=2)
    hotspots.append([24, 412, 552, 196, "open_packs_list", ""])

    draw_centered_text(d, "新扩展包放入 inksprout.koplugin/packs/ 即可自动识别", 666, load_font(CN_SANS_CANDIDATES, 20), fill=95)

    img.save(ART_DIR / "ui_menu_explore.png", optimize=True)
    return hotspots


def render_subject_menu(subject, title, themes):
    """Render a Sprout-style 2-column category menu for CN / EN / Math."""
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    draw_topbar(d, "回家", title, "")

    hotspots = [
        [18, 18, 108, 52, "go_home", ""],
    ]

    # Top banner: SRS smart session for this subject
    draw_pill_button(d, 24, 98, 552, 86, f"★ {title} · 今日记忆曲线任务", CN_SERIF_CANDIDATES, 30, inverted=True, radius=18, width=3)
    hotspots.append([24, 98, 552, 86, f"srs_{subject}", ""])

    # Theme cards in 2-column grid + "全部主题"
    entries = [(t, t) for t in themes] + [("全部主题", "__ALL__")]
    cols = 2
    gap_x, gap_y = 18, 16
    bw = (552 - gap_x) // cols
    rows = (len(entries) + cols - 1) // cols
    avail_h = 768 - 208
    bh = min(116, (avail_h - (rows - 1) * gap_y) // max(1, rows))
    sx, sy = 24, 208

    for idx, (label, theme_key) in enumerate(entries):
        r, c = divmod(idx, cols)
        x = sx + c * (bw + gap_x)
        y = sy + r * (bh + gap_y)
        draw_pill_button(d, x, y, bw, bh, label, CN_SERIF_CANDIDATES, 30, inverted=False, radius=18, width=3)
        action = f"pick_theme_{subject}" if subject in ("cn", "en") else f"play_math_theme"
        hotspots.append([x, y, bw, bh, action, theme_key])

    img.save(ART_DIR / f"ui_menu_{subject}.png", optimize=True)
    return hotspots


def render_mode_picker(subject, title, browse_label, quiz_label):
    """Render a Sprout-style mode selection screen (Browse vs Quiz) for CN/EN themes."""
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    draw_topbar(d, "返回", title, "回家")

    draw_centered_text(d, "想怎么玩这一组图卡？", 128, load_font(CN_SANS_CANDIDATES, 26), fill=75)

    draw_pill_button(d, 34, 198, 532, 164, browse_label, CN_SERIF_CANDIDATES, 34, inverted=False, radius=22, width=3)
    draw_pill_button(d, 34, 404, 532, 164, quiz_label, CN_SERIF_CANDIDATES, 34, inverted=True, radius=22, width=3)

    draw_centered_text(d, "提示：闯关结果会自动计入记忆曲线与成长看板", 626, load_font(CN_SANS_CANDIDATES, 22), fill=95)

    img.save(ART_DIR / f"ui_mode_{subject}.png", optimize=True)
    return [
        [18, 18, 108, 52, f"menu_{subject}", ""],
        [474, 18, 108, 52, "go_home", ""],
        [34, 198, 532, 164, f"start_browse_{subject}", ""],
        [34, 404, 532, 164, f"start_quiz_{subject}", ""],
    ]


def render_feedback_assets(family_cfg):
    # Overlay Win Banner (536 x 82)
    win_img = Image.new("L", (536, 82), 255)
    wd = ImageDraw.Draw(win_img)
    wd.rounded_rectangle([2, 2, 533, 79], radius=18, fill=0, outline=0, width=3)
    draw_text_in_box(wd, "★  太棒了！答对啦！  ★", 10, 6, 516, 70, CN_SERIF_CANDIDATES, 32, min_size=22, fill=255)
    win_img.save(ART_DIR / "ui_banner_win.png", optimize=True)

    # Overlay Retry Banner (536 x 82)
    rt_img = Image.new("L", (536, 82), 255)
    rd = ImageDraw.Draw(rt_img)
    rd.rounded_rectangle([2, 2, 533, 79], radius=18, fill=255, outline=0, width=4)
    draw_text_in_box(rd, "再想一想，试试别的吧", 10, 6, 516, 70, CN_SERIF_CANDIDATES, 30, min_size=20, fill=0)
    rt_img.save(ART_DIR / "ui_banner_retry.png", optimize=True)

    # Completion Screen (600 x 800)
    end_img = Image.new("L", (W, H), 255)
    ed = ImageDraw.Draw(end_img)
    trophy = render_illustration("icon_trophy", 240, 240)
    end_img.paste(trophy, ((W - 240) // 2, 136))
    draw_centered_text(ed, "太棒啦！", 410, load_font(CN_SERIF_CANDIDATES, 54), fill=0)
    win_msg = (family_cfg.get("messages") or {}).get("win", "本次启蒙任务全部完成啦！")
    draw_wrapped_text(ed, win_msg, 492, load_font(CN_SANS_CANDIDATES, 28), max_width=500, fill=60)
    draw_pill_button(ed, 80, 646, 440, 88, "回到墨芽首页", CN_SERIF_CANDIDATES, 34, inverted=True, radius=20, width=3)
    end_img.save(ART_DIR / "ui_end.png", optimize=True)

    # Eye-Care Rest Screen (600 x 800) - generic text without hardcoded fixed minutes
    rest_img = Image.new("L", (W, H), 255)
    rsd = ImageDraw.Draw(rest_img)
    moon = render_illustration("moon", 220, 220)
    rest_img.paste(moon, ((W - 220) // 2, 140))
    draw_centered_text(rsd, "休息一下吧", 398, load_font(CN_SERIF_CANDIDATES, 50), fill=0)
    rest_msg = "本次护眼定时已到，让小眼睛远眺放松一下吧！"
    draw_wrapped_text(rsd, rest_msg, 480, load_font(CN_SANS_CANDIDATES, 26), max_width=500, fill=60)
    draw_pill_button(rsd, 80, 646, 440, 88, "回到墨芽首页", CN_SERIF_CANDIDATES, 34, inverted=True, radius=20, width=3)
    rest_img.save(ART_DIR / "ui_rest.png", optimize=True)


def lua_escape(s):
    return (
        str(s)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
    )


def to_lua(obj, indent=0):
    sp = "  " * indent
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if isinstance(obj, (int, float)):
        return str(obj)
    if isinstance(obj, str):
        return f'"{lua_escape(obj)}"'
    if isinstance(obj, list):
        if not obj:
            return "{}"
        items = [f"{sp}  {to_lua(v, indent + 1)}" for v in obj]
        return "{\n" + ",\n".join(items) + f"\n{sp}}}"
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        items = [f'{sp}  ["{lua_escape(k)}"] = {to_lua(v, indent + 1)}' for k, v in obj.items()]
        return "{\n" + ",\n".join(items) + f"\n{sp}}}"
    return "nil"


def collect_themes(cards, subject):
    seen = []
    for c in cards:
        if c["subject"] == subject and c["theme"] not in seen:
            seen.append(c["theme"])
    return seen


def main():
    global PLUGIN_DIR, ART_DIR
    parser = argparse.ArgumentParser(description="InkSprout E-Ink Card & Fullscreen UI Builder")
    parser.add_argument("--public", action="store_true", help="Force using config/family.example.json (privacy-safe public release)")
    parser.add_argument("--plugin-dir", type=str, default="", help="Override output plugin directory")
    args = parser.parse_args()

    if args.plugin_dir:
        PLUGIN_DIR = Path(args.plugin_dir).resolve()
        ART_DIR = PLUGIN_DIR / "art"

    ART_DIR.mkdir(parents=True, exist_ok=True)
    family_cfg, cfg_name = load_family_config(use_public=args.public)
    cards = []

    for csv_file in sorted(CURRICULUM_DIR.glob("cn_*.csv")):
        with csv_file.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cards.append(render_cn_cards(row))

    for csv_file in sorted(CURRICULUM_DIR.glob("en_*.csv")):
        with csv_file.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cards.append(render_en_cards(row))

    for csv_file in sorted(CURRICULUM_DIR.glob("math_*.csv")):
        with csv_file.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cards.append(render_math_card(row))

    for csv_file in sorted(CURRICULUM_DIR.glob("safety_*.csv")):
        with csv_file.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cards.append(render_safety_card(row))

    for csv_file in sorted(CURRICULUM_DIR.glob("science_*.csv")):
        with csv_file.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cards.append(render_science_cards(row))

    # Render fullscreen UI menus & overlay banners
    menus = {
        "home": render_home_ui(family_cfg),
        "menu_cn": render_subject_menu("cn", "语文启蒙", collect_themes(cards, "cn")),
        "menu_en": render_subject_menu("en", "英语启蒙", collect_themes(cards, "en")),
        "menu_math": render_subject_menu("math", "数学启蒙", collect_themes(cards, "math")),
        "menu_explore": render_explore_menu(),
        "mode_cn": render_mode_picker("cn", "语文启蒙", "图卡自由翻看（上一张 / 下一张）", "看图选字闯关（记忆曲线）"),
        "mode_en": render_mode_picker("en", "英语启蒙", "双语图卡翻看（上一张 / 下一张）", "看图选英文闯关（记忆曲线）"),
    }
    render_feedback_assets(family_cfg)

    deck_payload = {
        "cards": cards,
        "menus": menus,
    }
    deck_lua = PLUGIN_DIR / "deck_data.lua"
    deck_lua.write_text("-- Auto-generated by scripts/build_cards.py\nreturn " + to_lua(deck_payload) + "\n", encoding="utf-8")

    family_lua = PLUGIN_DIR / "family_config.lua"
    family_lua.write_text("-- Auto-generated by scripts/build_cards.py\nreturn " + to_lua(family_cfg) + "\n", encoding="utf-8")

    print(f"[InkSprout] Built {len(cards)} cards + fullscreen UI screens using {cfg_name} -> {ART_DIR}")


if __name__ == "__main__":
    main()
