# -*- coding: utf-8 -*-
"""Генератор PPTX защиты StaffSense (16:9, белая тема, Fade на всех слайдах).

Запуск:
    python _gen_pptx.py

Выход: docs/presentation/StaffSense_защита.pptx
Содержание берётся из _deck_content.py (общий источник с _gen_html.py),
изображения — из img/ (готовятся _prep_images.py).
"""
import math
import sys
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.enum.dml import MSO_LINE
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _deck_content as C  # noqa: E402

IMG = HERE / "img"
OUT = HERE / "StaffSense_защита.pptx"

W, H = 13.333, 7.5
ML, MR = 0.95, 0.95
CW = W - ML - MR
TOTAL_MAIN = C.TOTAL_MAIN

FONT = "Segoe UI"
INK = RGBColor.from_string(C.INK)
ACCENT = RGBColor.from_string(C.ACCENT)
TEAL = RGBColor.from_string(C.TEAL)
MUTED = RGBColor.from_string(C.MUTED)
RULE = RGBColor.from_string(C.RULE)
SOFT = RGBColor.from_string(C.SOFT)
WHITE = RGBColor.from_string(C.WHITE)

warnings = []


# --------------------------------------------------------------- утилиты
def new_prs():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    return prs


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def tb(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    tf.auto_size = None
    return box


def style(run, size, bold=False, color=INK, spc=None, italic=False):
    f = run.font
    f.name = FONT
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    # кириллица наследует тот же шрифт
    for tag in ("latin", "ea", "cs"):
        el = rPr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}" + tag)
        if el is None:
            el = etree.SubElement(rPr, "{http://schemas.openxmlformats.org/drawingml/2006/main}" + tag)
        el.set("typeface", FONT)
    if spc:
        rPr.set("spc", str(spc))
    return run


def para(tf, first=False):
    return tf.paragraphs[0] if first else tf.add_paragraph()


def line(slide, x, y, w, color=RULE, weight=0.75):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                 Inches(w), Pt(weight))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def est_lines(text, size, width_in):
    cpl = max(10, int(144 * width_in / size))
    return max(1, math.ceil(len(text) / cpl))


def header(slide, s):
    n, step = s["n"], s["step"]
    y = 0.46
    if s.get("sec"):
        box = tb(slide, ML, y, CW - 1.2, 0.26)
        p = box.text_frame.paragraphs[0]
        style(p.add_run(), 10.5, True, ACCENT, spc=110).text = s["sec"].upper()
    if step[1] > 1:
        b = tb(slide, W - MR - 1.0, y, 1.0, 0.26)
        p = b.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT
        style(p.add_run(), 9.5, False, MUTED).text = f"шаг {step[0]}/{step[1]}"

    title = s.get("title", "")
    size = 30 if len(title) <= 42 else (27 if len(title) <= 58 else 24)
    box = tb(slide, ML, 0.78, CW, 0.78)
    tf = box.text_frame
    p = tf.paragraphs[0]
    p.line_spacing = 0.95
    style(p.add_run(), size, True, INK).text = title
    line(slide, ML, 1.63, CW, RULE, 0.75)


def footer(slide, s, show_foot=True):
    n = s["n"]
    left = tb(slide, ML, 7.02, 3.0, 0.24)
    p = left.text_frame.paragraphs[0]
    style(p.add_run(), 9, False, MUTED).text = "StaffSense"

    right = tb(slide, W - MR - 3.0, 7.02, 3.0, 0.24)
    p = right.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    if isinstance(n, int):
        label = f"{n:02d} / {TOTAL_MAIN}" if n <= TOTAL_MAIN else "Спасибо"
    else:
        label = f"{n} / 4"
    style(p.add_run(), 9, False, MUTED).text = label

    if s.get("foot") and show_foot:
        f = tb(slide, ML, 6.62, CW, 0.34)
        p = f.text_frame.paragraphs[0]
        style(p.add_run(), 10.5, False, MUTED).text = s["foot"]


def bullets(slide, items, x, y, w, size=16.5, gap=10, color=INK, lead_color=None):
    box = tb(slide, x, y, w, 0.6)
    tf = box.text_frame
    total = 0
    for i, it in enumerate(items):
        p = para(tf, i == 0)
        p.line_spacing = 1.12
        p.space_after = Pt(gap)
        p.space_before = Pt(0)
        if isinstance(it, tuple):
            lead, text = it
            style(p.add_run(), size, True, lead_color or color).text = lead
            style(p.add_run(), size, False, MUTED).text = " — "
            style(p.add_run(), size, False, color).text = text
            plain = lead + " — " + text
        else:
            style(p.add_run(), size, False, MUTED).text = "—  "
            style(p.add_run(), size, False, color).text = it
            plain = it
        total += est_lines(plain, size, w) * size * 1.32 / 72 + gap / 72
    if total > 4.9:
        warnings.append(f"[{slide}] пуля-блок ~{total:.2f}in при доступных 4.9in")
    return box


def metrics(slide, items, x, y, w, value_size=40, label_size=11):
    line(slide, x, y, w, ACCENT, 1.0)
    n = len(items)
    colw = w / n
    for i, (val, label) in enumerate(items):
        box = tb(slide, x + i * colw, y + 0.18, colw - 0.25, 1.0)
        tf = box.text_frame
        p = tf.paragraphs[0]
        p.line_spacing = 0.9
        style(p.add_run(), value_size, True, INK).text = val
        p2 = tf.add_paragraph()
        p2.space_before = Pt(7)
        style(p2.add_run(), label_size, False, MUTED).text = label


def picture(slide, name, x, y, w=None, h=None, border=True):
    path = IMG / name
    with Image.open(path) as im:
        aspect = im.width / im.height
    if w and not h:
        h = w / aspect
    elif h and not w:
        w = h * aspect
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if border:
        pic.line.color.rgb = RULE
        pic.line.width = Pt(0.75)
    return pic, w, h


# --------------------------------------------------------------- переходы
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def add_fade(slide):
    sld = slide._element
    # порядок: cSld, clrMapOvr, transition, timing
    old = sld.find(f"{{{P_NS}}}transition")
    if old is not None:
        sld.remove(old)
    tr = etree.SubElement(sld, f"{{{P_NS}}}transition")
    tr.set("spd", "med")
    fade = etree.SubElement(tr, f"{{{P_NS}}}fade")
    clr = sld.find(f"{{{P_NS}}}clrMapOvr")
    if clr is not None:
        clr.addnext(tr)
    return len(tr.findall(f"{{{P_NS}}}fade")) == 1


def notes(slide, s):
    txt = C.note_text(s)
    n = s["n"]
    prefix = f"Слайд {n}" + (f" (шаг {s['step'][0]}/{s['step'][1]})" if s["step"][1] > 1 else "")
    slide.notes_slide.notes_text_frame.text = f"{prefix}\n\n{txt}"


# --------------------------------------------------------------- слайды
def slide_title(prs, s):
    sl = blank(prs)
    line(sl, ML, 1.30, 1.15, ACCENT, 3.0)

    box = tb(sl, ML, 1.62, CW, 1.25)
    p = box.text_frame.paragraphs[0]
    style(p.add_run(), 66, True, INK).text = s["title"]

    box = tb(sl, ML, 3.02, 8.6, 1.0)
    tf = box.text_frame
    for i, chunk in enumerate(s["lead"].split("\n")):
        p = para(tf, i == 0)
        p.line_spacing = 1.15
        style(p.add_run(), 19, False, INK).text = chunk

    line(sl, ML, 4.34, 8.6, RULE, 0.75)

    box = tb(sl, ML, 4.52, 8.8, 1.55)
    tf = box.text_frame
    for i, m in enumerate(s["meta"]):
        p = para(tf, i == 0)
        p.space_after = Pt(5)
        style(p.add_run(), 12.5, False, MUTED if i else INK).text = m

    box = tb(sl, W - MR - 3.9, 5.35, 3.9, 1.3)
    p = box.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    style(p.add_run(), 11, False, TEAL).text = s["foot"]
    footer(sl, s, show_foot=False)
    return sl


def slide_statement(prs, s):
    sl = blank(prs)
    header(sl, s)
    y = 2.02
    for mark, text in s["lines"]:
        mbox = tb(sl, ML, y - 0.04, 1.3, 0.6)
        p = mbox.text_frame.paragraphs[0]
        style(p.add_run(), 24, True, ACCENT).text = mark
        tbox = tb(sl, ML + 1.42, y, CW - 1.42, 0.9)
        p = tbox.text_frame.paragraphs[0]
        p.line_spacing = 1.15
        style(p.add_run(), 18.5, False, INK).text = text
        y += 1.02
    footer(sl, s)
    return sl


def slide_bullets(prs, s):
    sl = blank(prs)
    header(sl, s)
    n = len(s["bullets"])
    size = 22 if n <= 3 else (20.5 if n == 4 else (19 if n == 5 else (17.5 if n == 6 else 16)))
    gap = 26 if n <= 4 else (20 if n == 5 else 12)
    bullets(sl, s["bullets"], ML, 2.02, CW - 0.4, size=size, gap=gap)
    footer(sl, s)
    return sl


def slide_img_wide(prs, s):
    """Широкая схема сверху, короткие тезисы в две колонки под ней."""
    sl = blank(prs)
    header(sl, s)
    aspect = _aspect(s["image"])
    iw = s.get("img_w", 9.7)
    ih = iw / aspect
    ix = ML + (CW - iw) / 2
    picture(sl, s["image"], ix, 1.80, w=iw)
    y = 1.80 + ih + 0.18
    n = len(s["bullets"])
    colw = (CW - 0.55) / 2
    for i, item in enumerate(s["bullets"]):
        cx = ML + (i % 2) * (colw + 0.55)
        cy = y + (i // 2) * 0.52
        box = tb(sl, cx, cy, colw, 0.5)
        p = box.text_frame.paragraphs[0]
        p.line_spacing = 1.1
        style(p.add_run(), 13.5, False, MUTED).text = "—  "
        style(p.add_run(), 13.5, False, INK).text = item
    footer(sl, s)
    return sl


def slide_columns(prs, s):
    sl = blank(prs)
    header(sl, s)
    n = len(s["cols"])
    colw = (CW - 0.5 * (n - 1)) / n
    for i, col in enumerate(s["cols"]):
        x = ML + i * (colw + 0.5)
        box = tb(sl, x, 1.95, colw, 0.4)
        p = box.text_frame.paragraphs[0]
        color = MUTED if col.get("muted") else ACCENT
        style(p.add_run(), 12, True, color, spc=90).text = col["head"].upper()
        line(sl, x, 2.3, colw, RULE, 0.75)
        box = tb(sl, x, 2.48, colw, 3.6)
        tf = box.text_frame
        for j, it in enumerate(col["items"]):
            p = para(tf, j == 0)
            p.space_after = Pt(16)
            p.line_spacing = 1.1
            style(p.add_run(), 16, False, INK if not col.get("muted") else MUTED).text = it
    footer(sl, s)
    return sl


def slide_tiers(prs, s):
    sl = blank(prs)
    header(sl, s)
    # два верхних столбца
    cw = 3.55
    for i, col in enumerate(s["cols"]):
        x = ML + i * (cw + 0.35)
        box = tb(sl, x, 1.9, cw, 0.4)
        p = box.text_frame.paragraphs[0]
        style(p.add_run(), 11, True, ACCENT, spc=90).text = col["head"].upper()
        line(sl, x, 2.22, cw, RULE, 0.75)
        box = tb(sl, x, 2.42, cw, 2.6)
        tf = box.text_frame
        for j, it in enumerate(col["items"]):
            p = para(tf, j == 0)
            p.space_after = Pt(15)
            p.line_spacing = 1.12
            style(p.add_run(), 13.5, False, INK).text = it

    # пять ролей
    rx = ML + 2 * (cw + 0.35) + 0.15
    rw = W - MR - rx
    box = tb(sl, rx, 1.9, rw, 0.4)
    p = box.text_frame.paragraphs[0]
    style(p.add_run(), 11, True, ACCENT, spc=90).text = "РОЛИ-ПОЛЬЗОВАТЕЛИ"
    line(sl, rx, 2.22, rw, RULE, 0.75)
    y = 2.48
    for name, what in s["roles"]:
        nbox = tb(sl, rx, y + 0.02, 1.2, 0.3)
        style(nbox.text_frame.paragraphs[0].add_run(), 12, True, TEAL).text = name
        tbox = tb(sl, rx + 1.25, y - 0.02, rw - 1.25, 0.7)
        p = tbox.text_frame.paragraphs[0]
        p.line_spacing = 1.08
        style(p.add_run(), 11.5, False, INK).text = what
        y += 0.76
    footer(sl, s)
    return sl


def slide_grid(prs, s):
    sl = blank(prs)
    header(sl, s)
    cols, rows = 4, 3
    gap = 0.18
    cw = (CW - gap * (cols - 1)) / cols
    ch = 0.72
    for i, name in enumerate(s["items"]):
        r, c = divmod(i, cols)
        x = ML + c * (cw + gap)
        y = 1.92 + r * (ch + gap)
        shp = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                  Inches(cw), Inches(ch))
        shp.fill.background()
        shp.line.color.rgb = RULE
        shp.line.width = Pt(0.75)
        shp.shadow.inherit = False
        tf = shp.text_frame
        tf.margin_left = 0
        tf.margin_right = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        style(p.add_run(), 14.5, False, INK).text = name
    metrics(sl, s["metrics"], ML, 4.85, CW, value_size=34, label_size=11)
    footer(sl, s)
    return sl


def slide_metrics(prs, s):
    sl = blank(prs)
    header(sl, s)
    metrics(sl, s["metrics"], ML, 1.88, CW, value_size=44, label_size=11.5)
    bullets(sl, s["bullets"], ML, 3.32, CW - 0.6, size=15.5, gap=10)
    footer(sl, s)
    return sl


def slide_metrics_img(prs, s):
    sl = blank(prs)
    header(sl, s)
    metrics(sl, s["metrics"], ML, 1.86, CW, value_size=38, label_size=11)
    aspect = _aspect(s["image"])
    ih = 3.28
    iw = ih * aspect
    iw = min(iw, CW * 0.60)
    ih = iw / aspect
    ix = W - MR - iw
    iy = 3.20
    picture(sl, s["image"], ix, iy, w=iw)
    bw = ix - ML - 0.5
    bullets(sl, s["bullets"], ML, 3.28, bw, size=14.5, gap=12)
    footer(sl, s)
    return sl


def slide_img(prs, s, side="right"):
    sl = blank(prs)
    header(sl, s)
    iw = s.get("img_w", 5.4)
    aspect = _aspect(s["image"])
    ih = iw / aspect
    if ih > 4.55:
        ih = 4.55
        iw = ih * aspect
    ix = W - MR - iw if side == "right" else ML
    iy = 1.9 + max(0, (4.55 - ih) / 2)
    picture(sl, s["image"], ix, iy, w=iw)
    if side == "right":
        bx, bw = ML, ix - ML - 0.55
    else:
        bx, bw = ix + iw + 0.6, W - MR - (ix + iw + 0.6)
    bullets(sl, s["bullets"], bx, 2.02, bw, size=15.5 if bw > 6 else 15, gap=12)
    footer(sl, s)
    return sl


def slide_img_full(prs, s):
    sl = blank(prs)
    header(sl, s)
    aspect = _aspect(s["image"])
    iw = CW
    ih = iw / aspect
    if ih > 3.62:
        ih = 3.62
        iw = ih * aspect
    ix = ML + (CW - iw) / 2
    picture(sl, s["image"], ix, 1.82, w=iw)
    y = 1.82 + ih + 0.14
    if s.get("caption"):
        box = tb(sl, ML, y, CW, 0.28)
        p = box.text_frame.paragraphs[0]
        style(p.add_run(), 10.5, False, MUTED).text = s["caption"]
        y += 0.34
    if s.get("bullets"):
        for i, b in enumerate(s["bullets"]):
            box = tb(sl, ML, y + i * 0.32, CW, 0.3)
            p = box.text_frame.paragraphs[0]
            style(p.add_run(), 14, False, INK).text = b
    footer(sl, s)
    return sl


def slide_cards(prs, s):
    """Карточки «сделано / проектное решение»: цветная полоса и рамка несут смысл.

    Сделано — сплошная серая рамка и зелёная полоса; проектное решение —
    пунктирная синяя рамка и синяя полоса. Так кадр нельзя прочитать как
    «всё уже работает», даже мельком.
    """
    sl = blank(prs)
    header(sl, s)
    cards = s["cards"]
    n = len(cards)
    gap = 0.34
    cw = (CW - gap * (n - 1)) / n
    ch = 3.15 if n <= 2 else 2.70
    y0 = 1.98
    for i, card in enumerate(cards):
        x = ML + i * (cw + gap)
        design = card.get("kind") == "design"
        edge = ACCENT if design else RULE
        shp = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y0),
                                  Inches(cw), Inches(ch))
        shp.fill.background()
        shp.line.color.rgb = edge
        shp.line.width = Pt(0.9 if design else 0.75)
        if design:
            shp.line.dash_style = MSO_LINE.DASH
        shp.shadow.inherit = False
        line(sl, x, y0, cw, ACCENT if design else TEAL, 4.5)

        tag = tb(sl, x + 0.17, y0 + 0.15, cw - 0.34, 0.24)
        p = tag.text_frame.paragraphs[0]
        style(p.add_run(), 9.5, True, ACCENT if design else TEAL,
              spc=90).text = card["tag"].upper()

        head = tb(sl, x + 0.17, y0 + 0.44, cw - 0.34, 0.56)
        p = head.text_frame.paragraphs[0]
        p.line_spacing = 1.0
        style(p.add_run(), 14.5, True, INK).text = card["head"]

        items = tb(sl, x + 0.17, y0 + 0.98, cw - 0.34, ch - 1.06)
        tf = items.text_frame
        used = 0.0
        for j, it in enumerate(card["items"]):
            p = para(tf, j == 0)
            p.line_spacing = 1.12
            p.space_after = Pt(6)
            style(p.add_run(), 12.0, False, MUTED).text = "—  "
            style(p.add_run(), 12.0, False, INK).text = it
            used += est_lines("—  " + it, 12.0, cw - 0.34) * 12.0 * 1.32 / 72 + 6 / 72
        if used > ch - 1.02:
            warnings.append(f"[слайд {s['n']}] карточка «{card['head']}» ~{used:.2f}in "
                            f"при {ch - 1.02:.2f}in")
    if s.get("bullets"):
        bullets(sl, s["bullets"], ML, y0 + ch + 0.24, CW - 0.3, size=14.5, gap=9)
    footer(sl, s)
    return sl


def slide_shots(prs, s):
    sl = blank(prs)
    header(sl, s)
    n = len(s["shots"])
    gap = 0.22
    w = (CW - gap * (n - 1)) / n
    h = w / _aspect(s["shots"][0]["path"])
    y = 1.86
    for i, shot in enumerate(s["shots"]):
        x = ML + i * (w + gap)
        picture(sl, shot["path"], x, y, w=w)
        cap = tb(sl, x, y + h + 0.1, w, 0.5)
        p = cap.text_frame.paragraphs[0]
        p.line_spacing = 1.1
        style(p.add_run(), 10.5, False, MUTED).text = shot["cap"]

    # три короткие колонки-вывода
    cy = y + h + 0.72
    cw = (CW - 0.4 * 2) / 3
    for i, col in enumerate(s["cols"]):
        x = ML + i * (cw + 0.4)
        box = tb(sl, x, cy, cw, 0.26)
        p = box.text_frame.paragraphs[0]
        style(p.add_run(), 10, True, TEAL, spc=90).text = col["head"].upper()
        box = tb(sl, x, cy + 0.28, cw, 0.6)
        p = box.text_frame.paragraphs[0]
        p.line_spacing = 1.1
        style(p.add_run(), 13, False, INK).text = col["items"][0]
    footer(sl, s)
    return sl


def slide_table(prs, s):
    sl = blank(prs)
    header(sl, s)
    spec = s["table"]
    x, y = ML, 1.92
    widths = spec["widths"]
    tw = sum(widths)
    row_h = 0.36
    # шапка
    cx = x
    for i, cell in enumerate(spec["head"]):
        box = tb(sl, cx, y, widths[i], 0.26)
        p = box.text_frame.paragraphs[0]
        style(p.add_run(), 9.5, True, MUTED, spc=60).text = cell.upper()
        cx += widths[i]
    line(sl, x, y + 0.28, tw, INK, 1.0)
    yy = y + 0.34
    for r, row in enumerate(spec["rows"]):
        total = r == len(spec["rows"]) - 1
        cx = x
        for i, cell in enumerate(row):
            box = tb(sl, cx, yy + 0.04, widths[i], 0.28)
            p = box.text_frame.paragraphs[0]
            style(p.add_run(), 12, total, INK).text = cell
            cx += widths[i]
        if total:
            line(sl, x, yy, tw, INK, 1.0)
        else:
            line(sl, x, yy + row_h - 0.02, tw, RULE, 0.5)
        yy += row_h
    bx = x + tw + 0.55
    bullets(sl, s["bullets"], bx, 2.05, W - MR - bx, size=13.5, gap=12)
    footer(sl, s)
    return sl


def slide_closing(prs, s):
    sl = blank(prs)
    line(sl, ML, 2.42, 1.15, ACCENT, 3.0)
    box = tb(sl, ML, 2.72, CW, 1.0)
    p = box.text_frame.paragraphs[0]
    style(p.add_run(), 44, True, INK).text = s["title"]
    box = tb(sl, ML, 3.88, CW, 0.5)
    p = box.text_frame.paragraphs[0]
    style(p.add_run(), 15, False, MUTED).text = s["lead"]
    box = tb(sl, ML, 4.62, CW, 0.5)
    p = box.text_frame.paragraphs[0]
    style(p.add_run(), 13, False, TEAL).text = s["foot"]
    footer(sl, s, show_foot=False)
    return sl


def _aspect(name):
    with Image.open(IMG / name) as im:
        return im.width / im.height


RENDER = {
    "title": slide_title,
    "statement": slide_statement,
    "bullets": slide_bullets,
    "columns": slide_columns,
    "tiers": slide_tiers,
    "grid": slide_grid,
    "metrics": slide_metrics,
    "metrics_img": slide_metrics_img,
    "img_full": slide_img_full,
    "img_wide": slide_img_wide,
    "cards": slide_cards,
    "shots": slide_shots,
    "table": slide_table,
    "closing": slide_closing,
}


NBSP = "\u00A0"


def nbsp_runs(prs):
    """Неразрывный пробел внутри чисел: «49 873», «1 208 962,50»."""
    import re
    pat = re.compile(r"(?<=\d) (?=\d{3}\b)")
    for slide in prs.slides:
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            for p in shape.text_frame.paragraphs:
                for r in p.runs:
                    t = r.text
                    for _ in range(3):
                        t2 = pat.sub(NBSP, t)
                        if t2 == t:
                            break
                        t = t2
                    r.text = t


def main():
    prs = new_prs()
    for s in C.SLIDES:
        if s["layout"] == "img_right":
            sl = slide_img(prs, s, "right")
        elif s["layout"] == "img_left":
            sl = slide_img(prs, s, "left")
        else:
            sl = RENDER[s["layout"]](prs, s)
        add_fade(sl)
        notes(sl, s)

    nbsp_runs(prs)

    # свойства файла
    prs.core_properties.title = "StaffSense — защита проекта (ППРПО)"
    prs.core_properties.author = "Аргенбаев А."
    prs.core_properties.subject = "20 основных слайдов + 4 резервных, 7 минут"
    prs.save(OUT)
    print(f"сохранено: {OUT}")
    print(f"слайдов: {len(prs.slides.__iter__.__self__._sldIdLst)}")
    if warnings:
        print("ПРЕДУПРЕЖДЕНИЯ:")
        for w in warnings:
            print("  ", w)
    else:
        print("переполнений текста не обнаружено")


if __name__ == "__main__":
    main()


