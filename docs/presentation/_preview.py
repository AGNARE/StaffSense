# -*- coding: utf-8 -*-
"""Черновой рендер PPTX в PNG для визуальной проверки (без PowerPoint/LibreOffice).

Читает готовый файл и рисует текст поабзацно и по-ранно: учитывает размер,
насыщенность, цвет, выравнивание, межстрочный интервал, отступы и вертикальный
якорь. Это контроль геометрии (переполнения, наложения, поля), а не точная
полиграфия.
"""
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu

HERE = Path(__file__).resolve().parent
SRC = HERE / "StaffSense_защита.pptx"
OUT = HERE / "_preview"
SCALE = 1.6

FONTS = {
    (False, False): r"C:\Windows\Fonts\segoeui.ttf",
    (True, False): r"C:\Windows\Fonts\segoeuib.ttf",
    (False, True): r"C:\Windows\Fonts\segoeuii.ttf",
    (True, True): r"C:\Windows\Fonts\segoeuibi.ttf",
}
_cache = {}


def font(size_pt, bold=False, italic=False):
    key = (round(size_pt * SCALE), bold, italic)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(FONTS[(bold, italic)], max(6, key[0]))
    return _cache[key]


def px(emu):
    return int(Emu(emu).pt * SCALE)


def rgb(color, default=(11, 21, 36)):
    try:
        c = color.rgb
        return (c[0], c[1], c[2])
    except Exception:
        return default


def paragraph_runs(p, default_size=14):
    out = []
    for r in p.runs:
        size = r.font.size.pt if r.font.size else default_size
        out.append({"t": r.text, "size": size, "bold": bool(r.font.bold),
                    "italic": bool(r.font.italic), "color": rgb(r.font.color)})
    return out


def wrap_tokens(tokens, width):
    """tokens: список (word, run) — возвращает список строк (списки токенов)."""
    lines, cur, curw = [], [], 0.0
    space_w = None
    for word, run in tokens:
        f = font(run["size"], run["bold"], run["italic"])
        w = f.getlength(word)
        sw = f.getlength(" ")
        if space_w is None:
            space_w = sw
        need = w if not cur else curw + sw + w
        if cur and need > width:
            lines.append(cur)
            cur, curw = [(word, run, w)], w
        else:
            cur.append((word, run, w))
            curw = need
    if cur:
        lines.append(cur)
    return lines


def draw_paragraph(dr, p, x, y, width, default_size=14):
    runs = paragraph_runs(p, default_size)
    if not runs:
        return 0
    tokens = []
    for r in runs:
        for i, word in enumerate(r["t"].split(" ")):
            if word == "":
                continue
            tokens.append((word, r))
    if not tokens:
        return 0
    size = max(r["size"] for r in runs)
    ls = p.line_spacing if isinstance(p.line_spacing, float) else 1.0
    line_h = int(size * SCALE * 1.22 * ls)
    lines = wrap_tokens(tokens, width)
    total = len(lines) * line_h
    for ln in lines:
        lw = sum(w for _, _, w in ln) + font(ln[0][1]["size"]).getlength(" ") * (len(ln) - 1)
        if p.alignment == PP_ALIGN.CENTER:
            cx = x + (width - lw) / 2
        elif p.alignment == PP_ALIGN.RIGHT:
            cx = x + width - lw
        else:
            cx = x
        for word, run, w in ln:
            f = font(run["size"], run["bold"], run["italic"])
            dr.text((cx, y), word, font=f, fill=run["color"])
            cx += w + f.getlength(" ")
        y += line_h
    return total


def draw_frame(dr, shp, box):
    x, y, w, h = box
    tf = shp.text_frame
    # высота блока для вертикального якоря
    heights = []
    for p in tf.paragraphs:
        runs = paragraph_runs(p)
        if not runs:
            heights.append(0)
            continue
        size = max(r["size"] for r in runs)
        ls = p.line_spacing if isinstance(p.line_spacing, float) else 1.0
        tokens = [(wd, r) for r in runs for wd in r["t"].split(" ") if wd]
        n = len(wrap_tokens(tokens, w)) if tokens else 1
        heights.append(int(n * size * SCALE * 1.22 * ls))
    total = sum(heights)
    cy = y
    if tf.vertical_anchor == MSO_ANCHOR.MIDDLE:
        cy = y + max(0, (h - total) / 2)
    for p, hh in zip(tf.paragraphs, heights):
        used = draw_paragraph(dr, p, x, cy, w, 14)
        cy += used + int((p.space_after.pt if p.space_after else 0) * SCALE)


def main():
    prs = Presentation(str(SRC))
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    sw, sh = px(prs.slide_width), px(prs.slide_height)
    for i, slide in enumerate(prs.slides, 1):
        img = Image.new("RGB", (sw, sh), "white")
        dr = ImageDraw.Draw(img)
        for shp in slide.shapes:
            x, y = px(shp.left), px(shp.top)
            w, h = px(shp.width), px(shp.height)
            if shp.shape_type == 13:
                pic = Image.open(io.BytesIO(shp.image.blob)).convert("RGB").resize((max(w, 1), max(h, 1)))
                img.paste(pic, (x, y))
                dr.rectangle([x, y, x + w, y + h], outline=(217, 223, 231), width=1)
                continue
            if shp.shape_type == 1:  # autoshape
                try:
                    if shp.fill.type is not None and shp.fill.type == 1:
                        c = shp.fill.fore_color.rgb
                        dr.rectangle([x, y, x + max(w, 1), y + max(h, 2)],
                                     fill=(c[0], c[1], c[2]))
                    try:
                        lc = shp.line.color.rgb
                        dr.rectangle([x, y, x + w, y + max(h, 1)],
                                     outline=(lc[0], lc[1], lc[2]))
                    except Exception:
                        pass
                except Exception:
                    pass
            if shp.has_text_frame and shp.text_frame.text.strip():
                draw_frame(dr, shp, (x, y, w, h))
        img.save(OUT / f"slide-{i:02d}.png")
    print("готово:", OUT, len(list(OUT.glob('*.png'))), "файлов")


if __name__ == "__main__":
    main()
