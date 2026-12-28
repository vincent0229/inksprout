#!/usr/bin/env python3
"""
InkSprout E-Ink Card Builder
Reads curriculum/*.csv and family config, renders crisp 600x800 grayscale PNG cards
for Kindle / KOReader, and emits deck_data.lua + family_config.lua.
"""

import csv
import hashlib
import json
import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CURRICULUM_DIR = ROOT / "curriculum"
PLUGIN_DIR = ROOT / "koreader_plugin" / "inksprout.koplugin"
ART_DIR = PLUGIN_DIR / "art"

W, H = 600, 800

CN_FONT_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]

LATIN_FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def load_family_config():
    local_cfg = ROOT / "config" / "family.local.json"
    example_cfg = ROOT / "config" / "family.example.json"
    cfg_path = local_cfg if local_cfg.exists() else example_cfg
    with cfg_path.open("r", encoding="utf-8") as f:
        return json.load(f), cfg_path.name


def draw_centered_text(draw, text, y, font, fill=0, x_center=W // 2):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((x_center - tw // 2, y - bbox[1]), text, font=font, fill=fill)
    return th


def draw_wrapped_text(draw, text, y, font, max_width, line_gap=10, fill=0):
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
        th = draw_centered_text(draw, line, curr_y, font, fill=fill)
        curr_y += th + line_gap
    return curr_y


def draw_header(draw, left_label, right_label):
    f_small = load_font(CN_FONT_CANDIDATES, 22)
    draw.rectangle([0, 0, W, 76], fill=245)
    draw.line([0, 76, W, 76], fill=0, width=3)
    draw.text((24, 24), left_label, font=f_small, fill=0)
    bbox = draw.textbbox((0, 0), right_label, font=f_small)
    draw.text((W - 24 - (bbox[2] - bbox[0]), 24), right_label, font=f_small, fill=40)


def draw_three_buttons(draw, options, font_candidates=CN_FONT_CANDIDATES, font_size=44):
    # Matches main.lua quiz hitbox: x = 18 + 190*(j-1), y = 580, w = 178, h = 150
    for idx, opt in enumerate(options):
        bx = 18 + 190 * idx
        by = 580
        bw, bh = 178, 150
        draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=18, fill=255, outline=0, width=4)
        # Shrink font if text is wide
        size = font_size
        font = load_font(font_candidates, size)
        while size > 22:
            bbox = draw.textbbox((0, 0), opt, font=font)
            if (bbox[2] - bbox[0]) <= bw - 20:
                break
            size -= 4
            font = load_font(font_candidates, size)
        bbox = draw.textbbox((0, 0), opt, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text((bx + (bw - tw) // 2, by + (bh - th) // 2 - bbox[1]), opt, font=font, fill=0)


def stable_shuffle(seed_str, items):
    rng = random.Random(int(hashlib.md5(seed_str.encode("utf-8")).hexdigest()[:8], 16))
    arr = list(items)
    rng.shuffle(arr)
    return arr


def render_cn_cards(row):
    cid = row["id"]
    theme = row["theme"]
    char = row["front"]
    pinyin = row["pinyin"]
    hint = row["hint"]
    example = row["word_example"]

    # 1) Learn card
    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)
    draw_header(draw, "← 返回", f"语文识字 · {theme}")

    # Pinyin
    f_py = load_font(LATIN_FONT_CANDIDATES, 44)
    draw_centered_text(draw, pinyin, 110, f_py, fill=40)

    # Tianzige box
    box_x, box_y, box_s = 160, 175, 280
    draw.rectangle([box_x, box_y, box_x + box_s, box_y + box_s], outline=0, width=4)
    # Dashed cross inside box
    for i in range(box_x + 8, box_x + box_s - 8, 16):
        draw.line([i, box_y + box_s // 2, i + 8, box_y + box_s // 2], fill=160, width=2)
    for j in range(box_y + 8, box_y + box_s - 8, 16):
        draw.line([box_x + box_s // 2, j, box_x + box_s // 2, j + 8], fill=160, width=2)

    f_char = load_font(CN_FONT_CANDIDATES, 190)
    bbox = draw.textbbox((0, 0), char, font=f_char)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((box_x + (box_s - tw) // 2, box_y + (box_s - th) // 2 - bbox[1]), char, font=f_char, fill=0)

    # Example & hint
    f_ex = load_font(CN_FONT_CANDIDATES, 36)
    f_hint = load_font(CN_FONT_CANDIDATES, 26)
    draw_centered_text(draw, example, 490, f_ex, fill=0)
    draw_wrapped_text(draw, f"小提示：{hint}", 550, f_hint, max_width=520, fill=70)

    # Bottom action button
    draw.rounded_rectangle([110, 650, 490, 742], radius=22, fill=0, outline=0, width=3)
    f_btn = load_font(CN_FONT_CANDIDATES, 32)
    draw_centered_text(draw, "我记住啦 · 去挑战 →", 678, f_btn, fill=255)

    learn_name = f"{cid}_learn"
    img.save(ART_DIR / f"{learn_name}.png", optimize=True)

    # 2) Quiz card
    qimg = Image.new("L", (W, H), 255)
    qdraw = ImageDraw.Draw(qimg)
    draw_header(qdraw, "← 返回", f"识字挑战 · {theme}")

    f_qtitle = load_font(CN_FONT_CANDIDATES, 34)
    qdraw.rounded_rectangle([40, 120, 560, 470], radius=24, fill=248, outline=0, width=3)
    draw_centered_text(qdraw, "找一找，哪一个是：", 155, f_qtitle, fill=60)
    draw_centered_text(qdraw, pinyin, 220, load_font(LATIN_FONT_CANDIDATES, 56), fill=0)
    draw_wrapped_text(qdraw, f"「{hint}」", 315, load_font(CN_FONT_CANDIDATES, 32), max_width=460, fill=20)
    draw_centered_text(qdraw, f"词卡线索：{example.replace(char, '□')}", 395, load_font(CN_FONT_CANDIDATES, 26), fill=80)

    opts = stable_shuffle(cid, [char, row["distractor1"], row["distractor2"]])
    ans_idx = opts.index(char) + 1
    draw_three_buttons(qdraw, opts, CN_FONT_CANDIDATES, 76)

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

    # 1) Learn card
    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)
    draw_header(draw, "← 返回", f"英语包裹 · {theme}")

    draw.rounded_rectangle([36, 115, 564, 585], radius=24, fill=252, outline=0, width=3)
    f_word = load_font(LATIN_FONT_CANDIDATES, 78 if len(word) <= 7 else 62)
    draw_centered_text(draw, word, 165, f_word, fill=0)

    draw.line([110, 285, 490, 285], fill=180, width=2)
    draw_centered_text(draw, cn_meaning, 315, load_font(CN_FONT_CANDIDATES, 42), fill=40)
    draw_wrapped_text(draw, phrase, 395, load_font(LATIN_FONT_CANDIDATES, 32), max_width=480, fill=0)
    draw_wrapped_text(draw, f"亲子互动：{cue}", 485, load_font(CN_FONT_CANDIDATES, 24), max_width=480, fill=80)

    draw.rounded_rectangle([110, 650, 490, 742], radius=22, fill=0, outline=0, width=3)
    draw_centered_text(draw, "听爸爸读完啦 · 去闯关 →", 678, load_font(CN_FONT_CANDIDATES, 30), fill=255)

    learn_name = f"{cid}_learn"
    img.save(ART_DIR / f"{learn_name}.png", optimize=True)

    # 2) Quiz card
    qimg = Image.new("L", (W, H), 255)
    qdraw = ImageDraw.Draw(qimg)
    draw_header(qdraw, "← 返回", f"英语挑战 · {theme}")

    qdraw.rounded_rectangle([40, 120, 560, 470], radius=24, fill=248, outline=0, width=3)
    draw_centered_text(qdraw, "爸爸读一读，宝宝点出对应单词：", 155, load_font(CN_FONT_CANDIDATES, 28), fill=60)
    draw_centered_text(qdraw, cn_meaning, 230, load_font(CN_FONT_CANDIDATES, 60), fill=0)
    draw_wrapped_text(qdraw, f"动作提示：{cue}", 345, load_font(CN_FONT_CANDIDATES, 28), max_width=460, fill=50)

    opts = stable_shuffle(cid, [word, row["distractor1"], row["distractor2"]])
    ans_idx = opts.index(word) + 1
    draw_three_buttons(qdraw, opts, LATIN_FONT_CANDIDATES, 40)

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
    draw_header(qdraw, "← 返回", f"数学工程 · {theme}")

    qdraw.rounded_rectangle([36, 115, 564, 515], radius=24, fill=248, outline=0, width=3)
    draw_wrapped_text(qdraw, question, 145, load_font(CN_FONT_CANDIDATES, 30), max_width=480, fill=20)
    draw_wrapped_text(qdraw, visual_expr, 265, load_font(CN_FONT_CANDIDATES, 44), max_width=490, fill=0)
    draw_wrapped_text(qdraw, f"小提示：{tip}", 430, load_font(CN_FONT_CANDIDATES, 23), max_width=480, fill=80)

    ans_idx = opts.index(answer) + 1
    draw_three_buttons(qdraw, opts, CN_FONT_CANDIDATES, 42)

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
    draw_header(qdraw, "← 返回", f"安全警长 · {theme}")

    qdraw.rounded_rectangle([36, 112, 564, 520], radius=24, fill=248, outline=0, width=3)
    draw_centered_text(qdraw, f"【场景】{scenario}", 145, load_font(CN_FONT_CANDIDATES, 26), fill=60)
    qdraw.line([90, 195, 510, 195], fill=180, width=2)
    draw_wrapped_text(qdraw, question, 225, load_font(CN_FONT_CANDIDATES, 34), max_width=470, line_gap=14, fill=0)
    draw_wrapped_text(qdraw, f"警长小提示：{tip}", 425, load_font(CN_FONT_CANDIDATES, 23), max_width=480, fill=80)

    ans_idx = opts.index(answer) + 1
    draw_three_buttons(qdraw, opts, CN_FONT_CANDIDATES, 28)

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
    draw_header(draw, "← 返回", f"趣味科普 · {theme}")

    draw.rounded_rectangle([36, 112, 564, 590], radius=24, fill=252, outline=0, width=3)
    draw_centered_text(draw, title, 155, load_font(CN_FONT_CANDIDATES, 54 if len(title) <= 6 else 42), fill=0)
    draw_centered_text(draw, f"★ {fact} ★", 250, load_font(CN_FONT_CANDIDATES, 30), fill=40)
    draw.line([90, 315, 510, 315], fill=180, width=2)
    draw_wrapped_text(draw, detail, 355, load_font(CN_FONT_CANDIDATES, 30), max_width=460, line_gap=16, fill=20)

    draw.rounded_rectangle([110, 650, 490, 742], radius=22, fill=0, outline=0, width=3)
    draw_centered_text(draw, "我听懂啦 · 去答科普题 →", 678, load_font(CN_FONT_CANDIDATES, 30), fill=255)

    learn_name = f"{cid}_learn"
    img.save(ART_DIR / f"{learn_name}.png", optimize=True)

    # 2) Quiz card
    qimg = Image.new("L", (W, H), 255)
    qdraw = ImageDraw.Draw(qimg)
    draw_header(qdraw, "← 返回", f"科普问答 · {theme}")

    qdraw.rounded_rectangle([36, 120, 564, 490], radius=24, fill=248, outline=0, width=3)
    draw_centered_text(qdraw, f"关于「{title}」的小问题：", 160, load_font(CN_FONT_CANDIDATES, 28), fill=60)
    draw_wrapped_text(qdraw, question, 240, load_font(CN_FONT_CANDIDATES, 36), max_width=470, line_gap=16, fill=0)

    opts = stable_shuffle(cid, [row["opt1"], row["opt2"], row["opt3"]])
    ans_idx = opts.index(answer) + 1
    draw_three_buttons(qdraw, opts, CN_FONT_CANDIDATES, 30)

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


def main():
    ART_DIR.mkdir(parents=True, exist_ok=True)
    family_cfg, cfg_name = load_family_config()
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

    deck_lua = PLUGIN_DIR / "deck_data.lua"
    deck_lua.write_text("-- Auto-generated by scripts/build_cards.py\nreturn " + to_lua(cards) + "\n", encoding="utf-8")

    family_lua = PLUGIN_DIR / "family_config.lua"
    family_lua.write_text("-- Auto-generated by scripts/build_cards.py\nreturn " + to_lua(family_cfg) + "\n", encoding="utf-8")

    print(f"[InkSprout] Built {len(cards)} cards using {cfg_name} -> {ART_DIR}")


if __name__ == "__main__":
    main()
