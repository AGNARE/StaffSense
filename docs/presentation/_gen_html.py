# -*- coding: utf-8 -*-
"""Генератор офлайн-HTML защиты StaffSense.

Один файл: изображения встроены base64, внешних ссылок нет.
Разметка повторяет геометрию PPTX (сцена 1280×720 = 13,333×7,5 дюйма при 96 dpi),
поэтому слайды выглядят одинаково в двух форматах.

Управление: клик / пробел / → / PageDown — вперёд; ← / PageUp — назад;
Home / End — в начало и в конец; N — заметки; F — полный экран; H — помощь.

Запуск: python _gen_html.py
"""
import base64
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _deck_content as C  # noqa: E402

IMG = HERE / "img"
OUT = HERE / "StaffSense_защита.html"

W_IN, H_IN = 13.333, 7.5
ML, MR = 0.95, 0.95
CW = W_IN - ML - MR
TOTAL_MAIN = C.TOTAL_MAIN

INK, ACCENT, TEAL, MUTED, RULE, SOFT = ("#0B1524", "#174CA3", "#0B7A5F",
                                        "#5C6775", "#D9DFE7", "#F4F6F9")


def px(v):
    return round(v * 96)


ASSETS = {}


def img_src(name):
    if name not in ASSETS:
        data = base64.b64encode((IMG / name).read_bytes()).decode()
        ASSETS[name] = "data:image/png;base64," + data
    return ASSETS[name]


def aspect(name):
    with Image.open(IMG / name) as im:
        return im.width / im.height


def box(x, y, w, h, extra=""):
    return (f"left:{px(x)}px;top:{px(y)}px;width:{px(w)}px;height:{px(h)}px;{extra}")


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def nbsp(s):
    import re
    for _ in range(3):
        s2 = re.sub(r"(?<=\d) (?=\d{3}\b)", "\u00A0", s)
        if s2 == s:
            break
        s = s2
    return s


def slide_open(cls=""):
    return f'<section class="slide {cls}">'


def head_html(s):
    out = []
    n, step = s["n"], s["step"]
    if s.get("sec"):
        out.append(f'<div class="kicker" style="{box(ML, 0.46, CW - 1.2, 0.28)}">'
                   f'{esc(s["sec"].upper())}</div>')
    if step[1] > 1:
        out.append(f'<div class="stepbadge" style="{box(W_IN - MR - 1.1, 0.46, 1.1, 0.28)}">'
                   f'шаг {step[0]}/{step[1]}</div>')
    title = s.get("title", "")
    size = 30 if len(title) <= 42 else (27 if len(title) <= 58 else 24)
    out.append(f'<h1 class="title" style="{box(ML, 0.78, CW, 0.82)};font-size:{round(size * 4 / 3)}px">'
               f'{esc(title)}</h1>')
    out.append(f'<div class="rule" style="{box(ML, 1.63, CW, 0.01)}"></div>')
    return "".join(out)


def foot_html(s):
    n = s["n"]
    out = [f'<div class="brand" style="{box(ML, 7.02, 3.0, 0.26)}">StaffSense</div>']
    if isinstance(n, int):
        label = f"{n:02d} / {TOTAL_MAIN}" if n <= TOTAL_MAIN else "Спасибо"
    else:
        label = f"{n} / 4"
    out.append(f'<div class="pagenum" style="{box(W_IN - MR - 3.0, 7.02, 3.0, 0.26)}">{label}</div>')
    if s.get("foot"):
        out.append(f'<div class="foot" style="{box(ML, 6.62, CW, 0.36)}">{esc(s["foot"])}</div>')
    return "".join(out)


def bullets_html(items, x, y, w, size_pt, gap_pt):
    parts = []
    for it in items:
        if isinstance(it, tuple):
            lead, text = it
            body = f"<b>{esc(lead)}</b> <span class='dash'>—</span> {esc(text)}"
        else:
            body = f"<span class='dash'>—</span> {esc(it)}"
        parts.append(f'<p class="b" style="font-size:{round(size_pt * 4 / 3)}px;'
                     f'margin-bottom:{round(gap_pt * 4 / 3)}px">{body}</p>')
    return (f'<div class="bullets" style="left:{px(x)}px;top:{px(y)}px;width:{px(w)}px">'
            f'{"".join(parts)}</div>')


def metrics_html(items, x, y, w, value_pt, label_pt):
    n = len(items)
    colw = w / n
    cells = []
    for i, (val, label) in enumerate(items):
        cells.append(
            f'<div class="metric" style="{box(x + i * colw, y + 0.18, colw - 0.25, 1.0)}">'
            f'<div class="v" style="font-size:{round(value_pt * 4 / 3)}px">{esc(val)}</div>'
            f'<div class="l" style="font-size:{round(label_pt * 4 / 3)}px">{esc(label)}</div></div>')
    rule = f'<div class="rule accent" style="{box(x, y, w, 0.01)}"></div>'
    return rule + "".join(cells)


def image_html(name, x, y, w=None, h=None):
    a = aspect(name)
    if w and not h:
        h = w / a
    elif h and not w:
        w = h * a
    return (f'<img class="pic" src="{img_src(name)}" alt="" '
            f'style="{box(x, y, w, h)}">')


# ------------------------------------------------------------------ макеты
def s_title(s):
    out = [slide_open(), f'<div class="rule accent" style="{box(ML, 1.30, 1.15, 0.035)}"></div>',
           f'<div class="mega" style="{box(ML, 1.55, CW, 1.3)}">{esc(s["title"])}</div>',
           f'<div class="lead" style="{box(ML, 3.02, 8.6, 1.0)}">'
           + "<br>".join(esc(x) for x in s["lead"].split("\n")) + "</div>",
           f'<div class="rule" style="{box(ML, 4.34, 8.6, 0.01)}"></div>']
    meta = "".join(f'<div class="meta{" strong" if i == 0 else ""}">{esc(m)}</div>'
                   for i, m in enumerate(s["meta"]))
    out.append(f'<div class="meta-wrap" style="{box(ML, 4.52, 8.8, 1.6)}">{meta}</div>')
    out.append(f'<div class="tealfoot" style="{box(W_IN - MR - 3.9, 5.35, 3.9, 1.3)}">{esc(s["foot"])}</div>')
    out.append(f'<div class="brand" style="{box(ML, 7.02, 3.0, 0.26)}">StaffSense</div>')
    out.append(f'<div class="pagenum" style="{box(W_IN - MR - 3.0, 7.02, 3.0, 0.26)}">01 / {TOTAL_MAIN}</div>')
    out.append("</section>")
    return "".join(out)


def s_statement(s):
    out = [slide_open(), head_html(s)]
    y = 2.02
    for mark, text in s["lines"]:
        out.append(f'<div class="mark" style="{box(ML, y - 0.05, 1.3, 0.6)}">{esc(mark)}</div>')
        out.append(f'<div class="stmt" style="{box(ML + 1.42, y, CW - 1.42, 0.9)}">{esc(text)}</div>')
        y += 1.02
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_bullets(s):
    n = len(s["bullets"])
    size = 22 if n <= 3 else (20.5 if n == 4 else (19 if n == 5 else (17.5 if n == 6 else 16)))
    gap = 26 if n <= 4 else (20 if n == 5 else 12)
    return "".join([slide_open(), head_html(s),
                    bullets_html(s["bullets"], ML, 2.02, CW - 0.4, size, gap),
                    foot_html(s), "</section>"])


def s_columns(s):
    out = [slide_open(), head_html(s)]
    n = len(s["cols"])
    colw = (CW - 0.5 * (n - 1)) / n
    for i, col in enumerate(s["cols"]):
        x = ML + i * (colw + 0.5)
        color = MUTED if col.get("muted") else ACCENT
        out.append(f'<div class="colhead" style="{box(x, 1.95, colw, 0.34)};color:{color}">'
                   f'{esc(col["head"].upper())}</div>')
        out.append(f'<div class="rule" style="{box(x, 2.30, colw, 0.01)}"></div>')
        items = "".join(
            f'<p class="ci" style="color:{MUTED if col.get("muted") else INK}">{esc(it)}</p>'
            for it in col["items"])
        out.append(f'<div class="colitems" style="{box(x, 2.48, colw, 3.6)}">{items}</div>')
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_tiers(s):
    out = [slide_open(), head_html(s)]
    cw = 3.55
    for i, col in enumerate(s["cols"]):
        x = ML + i * (cw + 0.35)
        out.append(f'<div class="colhead" style="{box(x, 1.90, cw, 0.32)}">{esc(col["head"].upper())}</div>')
        out.append(f'<div class="rule" style="{box(x, 2.22, cw, 0.01)}"></div>')
        items = "".join(f'<p class="ti">{esc(it)}</p>' for it in col["items"])
        out.append(f'<div class="tieritems" style="{box(x, 2.42, cw, 2.7)}">{items}</div>')
    rx = ML + 2 * (cw + 0.35) + 0.15
    rw = W_IN - MR - rx
    out.append(f'<div class="colhead" style="{box(rx, 1.90, rw, 0.32)}">РОЛИ-ПОЛЬЗОВАТЕЛИ</div>')
    out.append(f'<div class="rule" style="{box(rx, 2.22, rw, 0.01)}"></div>')
    for i, (name, what) in enumerate(s["roles"]):
        y = 2.48 + i * 0.76
        out.append(f'<div class="role" style="{box(rx, y + 0.02, 1.2, 0.3)}">{esc(name)}</div>')
        out.append(f'<div class="roletext" style="{box(rx + 1.25, y - 0.02, rw - 1.25, 0.7)}">{esc(what)}</div>')
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_grid(s):
    out = [slide_open(), head_html(s)]
    cols, rows, gap, ch = 4, 3, 0.18, 0.72
    cw = (CW - gap * (cols - 1)) / cols
    for i, name in enumerate(s["items"]):
        r, c = divmod(i, cols)
        out.append(f'<div class="cell" style="{box(ML + c * (cw + gap), 1.92 + r * (ch + gap), cw, ch)}">'
                   f'{esc(name)}</div>')
    out.append(metrics_html(s["metrics"], ML, 4.85, CW, 34, 11))
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_metrics(s):
    return "".join([slide_open(), head_html(s),
                    metrics_html(s["metrics"], ML, 1.88, CW, 44, 11.5),
                    bullets_html(s["bullets"], ML, 3.32, CW - 0.6, 15.5, 10),
                    foot_html(s), "</section>"])


def s_metrics_img(s):
    out = [slide_open(), head_html(s), metrics_html(s["metrics"], ML, 1.86, CW, 38, 11)]
    ih = 3.28
    iw = min(ih * aspect(s["image"]), CW * 0.60)
    ih = iw / aspect(s["image"])
    ix = W_IN - MR - iw
    out.append(image_html(s["image"], ix, 3.20, w=iw))
    out.append(bullets_html(s["bullets"], ML, 3.28, ix - ML - 0.5, 14.5, 12))
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_img(s, side):
    out = [slide_open(), head_html(s)]
    iw = s.get("img_w", 5.4)
    ih = iw / aspect(s["image"])
    if ih > 4.55:
        ih, iw = 4.55, 4.55 * aspect(s["image"])
    ix = W_IN - MR - iw if side == "right" else ML
    iy = 1.9 + max(0, (4.55 - ih) / 2)
    out.append(image_html(s["image"], ix, iy, w=iw))
    if side == "right":
        bx, bw = ML, ix - ML - 0.55
    else:
        bx, bw = ix + iw + 0.6, W_IN - MR - (ix + iw + 0.6)
    out.append(bullets_html(s["bullets"], bx, 2.02, bw, 15.5 if bw > 6 else 15, 12))
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_img_full(s):
    out = [slide_open(), head_html(s)]
    iw = CW
    ih = iw / aspect(s["image"])
    if ih > 3.62:
        ih, iw = 3.62, 3.62 * aspect(s["image"])
    ix = ML + (CW - iw) / 2
    out.append(image_html(s["image"], ix, 1.82, w=iw))
    y = 1.82 + ih + 0.14
    if s.get("caption"):
        out.append(f'<div class="cap" style="{box(ML, y, CW, 0.3)}">{esc(s["caption"])}</div>')
        y += 0.34
    if s.get("bullets"):
        for i, b in enumerate(s["bullets"]):
            out.append(f'<div class="under" style="{box(ML, y + i * 0.32, CW, 0.3)}">{esc(b)}</div>')
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_img_wide(s):
    out = [slide_open(), head_html(s)]
    iw = s.get("img_w", 9.7)
    ih = iw / aspect(s["image"])
    ix = ML + (CW - iw) / 2
    out.append(image_html(s["image"], ix, 1.80, w=iw))
    y = 1.80 + ih + 0.18
    colw = (CW - 0.55) / 2
    for i, item in enumerate(s["bullets"]):
        cx = ML + (i % 2) * (colw + 0.55)
        cy = y + (i // 2) * 0.52
        out.append(f'<div class="wbullet" style="{box(cx, cy, colw, 0.5)}">'
                   f'<span class="dash">—</span> {esc(item)}</div>')
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_cards(s):
    """Карточки «сделано / проектное решение» — та же геометрия, что в PPTX."""
    out = [slide_open(), head_html(s)]
    cards = s["cards"]
    n = len(cards)
    gap = 0.34
    cw = (CW - gap * (n - 1)) / n
    ch = 3.15 if n <= 2 else 2.70
    y0 = 1.98
    for i, card in enumerate(cards):
        design = card.get("kind") == "design"
        edge = ACCENT if design else RULE
        accent = ACCENT if design else TEAL
        style = (f"border:1px {'dashed' if design else 'solid'} {edge};"
                 f"border-top:5px solid {accent};")
        items = "".join(f'<p class="citem"><span class="dash">—  </span>{esc(it)}</p>'
                        for it in card["items"])
        out.append(
            f'<div class="card" style="{box(ML + i * (cw + gap), y0, cw, ch)};{style}">'
            f'<div class="ctag" style="color:{accent}">'
            f'{esc(card["tag"].upper())}</div>'
            f'<div class="chead">{esc(card["head"])}</div>'
            f'{items}</div>')
    if s.get("bullets"):
        out.append(bullets_html(s["bullets"], ML, y0 + ch + 0.24, CW - 0.3, 14.5, 9))
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_shots(s):
    out = [slide_open(), head_html(s)]
    n = len(s["shots"])
    gap = 0.22
    w = (CW - gap * (n - 1)) / n
    h = w / aspect(s["shots"][0]["path"])
    y = 1.86
    for i, shot in enumerate(s["shots"]):
        x = ML + i * (w + gap)
        out.append(image_html(shot["path"], x, y, w=w))
        out.append(f'<div class="cap" style="{box(x, y + h + 0.1, w, 0.55)}">{esc(shot["cap"])}</div>')
    cy = y + h + 0.72
    cw = (CW - 0.4 * 2) / 3
    for i, col in enumerate(s["cols"]):
        x = ML + i * (cw + 0.4)
        out.append(f'<div class="colhead teal" style="{box(x, cy, cw, 0.26)}">{esc(col["head"].upper())}</div>')
        out.append(f'<div class="colitem" style="{box(x, cy + 0.28, cw, 0.6)}">{esc(col["items"][0])}</div>')
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_table(s):
    out = [slide_open(), head_html(s)]
    spec = s["table"]
    x, y = ML, 1.92
    widths = spec["widths"]
    tw = sum(widths)
    row_h = 0.36
    head = "".join(f'<div class="th" style="width:{px(widths[i])}px">{esc(c.upper())}</div>'
                   for i, c in enumerate(spec["head"]))
    out.append(f'<div class="thead" style="{box(x, y, tw, 0.28)}">{head}</div>')
    out.append(f'<div class="rule dark" style="{box(x, y + 0.28, tw, 0.012)}"></div>')
    yy = y + 0.34
    for r, row in enumerate(spec["rows"]):
        total = r == len(spec["rows"]) - 1
        cells = "".join(f'<div class="td" style="width:{px(widths[i])}px">{esc(c)}</div>'
                        for i, c in enumerate(row))
        out.append(f'<div class="trow{" total" if total else ""}" style="{box(x, yy, tw, row_h)}">{cells}</div>')
        if total:
            out.append(f'<div class="rule dark" style="{box(x, yy, tw, 0.012)}"></div>')
        else:
            out.append(f'<div class="rule" style="{box(x, yy + row_h - 0.02, tw, 0.008)}"></div>')
        yy += row_h
    bx = x + tw + 0.55
    out.append(bullets_html(s["bullets"], bx, 2.05, W_IN - MR - bx, 13.5, 12))
    out.append(foot_html(s))
    out.append("</section>")
    return "".join(out)


def s_closing(s):
    out = [slide_open(),
           f'<div class="rule accent" style="{box(ML, 2.42, 1.15, 0.035)}"></div>',
           f'<div class="mega small" style="{box(ML, 2.66, CW, 1.0)}">{esc(s["title"])}</div>',
           f'<div class="clead" style="{box(ML, 3.88, CW, 0.5)}">{esc(s["lead"])}</div>',
           f'<div class="cnote" style="{box(ML, 4.62, CW, 0.5)}">{esc(s["foot"])}</div>',
           f'<div class="brand" style="{box(ML, 7.02, 3.0, 0.26)}">StaffSense</div>',
           f'<div class="pagenum" style="{box(W_IN - MR - 3.0, 7.02, 3.0, 0.26)}">Спасибо</div>',
           "</section>"]
    return "".join(out)


def render_slide(s):
    lay = s["layout"]
    if lay == "title":
        return s_title(s)
    if lay == "statement":
        return s_statement(s)
    if lay == "bullets":
        return s_bullets(s)
    if lay == "columns":
        return s_columns(s)
    if lay == "tiers":
        return s_tiers(s)
    if lay == "grid":
        return s_grid(s)
    if lay == "metrics":
        return s_metrics(s)
    if lay == "metrics_img":
        return s_metrics_img(s)
    if lay == "img_left":
        return s_img(s, "left")
    if lay == "img_right":
        return s_img(s, "right")
    if lay == "img_full":
        return s_img_full(s)
    if lay == "img_wide":
        return s_img_wide(s)
    if lay == "cards":
        return s_cards(s)
    if lay == "shots":
        return s_shots(s)
    if lay == "table":
        return s_table(s)
    if lay == "closing":
        return s_closing(s)
    raise ValueError(lay)


CSS = """
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#0B1524;overflow:hidden;
  font-family:"Segoe UI",Calibri,Arial,sans-serif;-webkit-font-smoothing:antialiased}
#viewport{position:fixed;inset:0;display:flex;align-items:center;justify-content:center}
#stage{position:relative;width:1280px;height:720px;transform-origin:center center;background:#fff;
  box-shadow:0 24px 80px rgba(0,0,0,.45)}
.slide{position:absolute;inset:0;background:#fff;display:none;color:#0B1524;overflow:hidden}
.slide.active{display:block}
.slide>*{position:absolute}
.slide.in{animation:fade .26s ease both}
@keyframes fade{from{opacity:0}to{opacity:1}}
.kicker{font-size:14px;font-weight:700;color:#174CA3;letter-spacing:.14em;text-transform:uppercase}
.stepbadge{font-size:12.5px;color:#5C6775;text-align:right}
.title{margin:0;font-weight:700;color:#0B1524;line-height:1.02;letter-spacing:-.01em}
.rule{position:absolute;background:#D9DFE7;height:1px}
.rule.accent{background:#174CA3;height:4px}
.rule.dark{background:#0B1524;height:1.2px}
.brand{font-size:12px;color:#5C6775}
.pagenum{font-size:12px;color:#5C6775;text-align:right}
.foot{font-size:14px;color:#5C6775}
.mega{font-size:88px;font-weight:700;line-height:.98;letter-spacing:-.02em}
.mega.small{font-size:59px}
.lead{font-size:25px;line-height:1.2}
.meta-wrap{position:absolute}
.meta{font-size:16.5px;color:#5C6775;margin-bottom:7px}
.meta.strong{color:#0B1524}
.tealfoot{font-size:14.5px;color:#0B7A5F;text-align:right}
.tealnote{font-size:17px;color:#0B7A5F}
.clead{font-size:20px;line-height:1.25}
.cnote{font-size:17.3px;color:#0B7A5F}
.mark{font-size:31px;font-weight:700;color:#174CA3}
.stmt{font-size:24.5px;line-height:1.18}
.bullets{position:absolute}
.bullets p.b{margin:0;line-height:1.13;color:#0B1524}
.dash{color:#5C6775}
.colhead{font-size:15px;font-weight:700;color:#174CA3;letter-spacing:.1em}
.colhead.teal{color:#0B7A5F}
.colitems p.ci{font-size:21.5px;line-height:1.1;margin:0 0 21px}
.tieritems p.ti{font-size:18px;line-height:1.12;margin:0 0 20px}
.role{font-size:16px;font-weight:700;color:#0B7A5F}
.roletext{font-size:15.3px;line-height:1.1}
.cell{position:absolute;border:1px solid #D9DFE7;display:flex;align-items:center;
  justify-content:center;font-size:19.3px}
.metric{position:absolute}
.metric .v{font-size:53px;font-weight:700;line-height:1.0}
.metric .l{font-size:15px;color:#5C6775;margin-top:7px}
.pic{position:absolute;border:1px solid #D9DFE7;object-fit:fill}
.cap{font-size:14px;color:#5C6775;line-height:1.15}
.card{background:#fff;padding:12px 15px 10px;position:absolute}
.ctag{font-size:12.5px;font-weight:700;letter-spacing:.11em;line-height:1.1}
.chead{font-size:19.3px;font-weight:700;color:#0B1524;margin:6px 0 9px;line-height:1.1}
.citem{font-size:16px;line-height:1.2;color:#0B1524;margin:0 0 8px}.under{font-size:18.5px}
.wbullet{font-size:18px;line-height:1.15}
.colitem{font-size:17.3px;line-height:1.15}
.thead{position:absolute;display:flex}
.th{font-size:12.3px;font-weight:700;color:#5C6775;letter-spacing:.08em}
.trow{position:absolute;display:flex;align-items:center}
.trow .td{font-size:16px;padding-top:4px}
.trow.total .td{font-weight:700}
#bar{position:fixed;left:0;bottom:0;height:3px;background:#174CA3;width:0;
  transition:width .22s ease;z-index:20}
#notes{position:fixed;left:0;right:0;bottom:0;max-height:46vh;overflow:auto;background:#fff;
  border-top:2px solid #174CA3;padding:16px 22px;font:15px/1.45 "Segoe UI",Arial,sans-serif;
  color:#0B1524;white-space:pre-wrap;z-index:30;display:none;box-shadow:0 -12px 40px rgba(0,0,0,.25)}
#notes.on{display:block}
#notes h3{margin:0 0 6px;font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:#174CA3}
#help{position:fixed;inset:0;background:rgba(11,21,36,.92);color:#fff;z-index:40;display:none;
  padding:8vh 10vw;font:16px/1.6 "Segoe UI",Arial,sans-serif}
#help.on{display:block}
#help h2{margin:0 0 14px;font-size:26px}
#help td{padding:3px 18px 3px 0;vertical-align:top}
#help kbd{background:#fff;color:#0B1524;border-radius:4px;padding:1px 7px;font:13px/1.4 monospace}
@media (prefers-reduced-motion:reduce){
  .slide.in{animation:none}
  #bar{transition:none}
}
"""

JS = """
(function(){
  var slides=[].slice.call(document.querySelectorAll('.slide'));
  var i=0, notes=document.getElementById('notes'), help=document.getElementById('help');
  var bar=document.getElementById('bar');
  function scale(){
    var k=Math.min(window.innerWidth/1280, window.innerHeight/720);
    document.getElementById('stage').style.transform='scale('+k+')';
  }
  function show(n, push){
    n=Math.max(0,Math.min(slides.length-1,n));
    slides[i].classList.remove('active','in');
    i=n;
    slides[i].classList.add('active','in');
    bar.style.width=((i+1)/slides.length*100)+'%';
    notes.innerHTML='<h3>Заметки к слайду '+slides[i].dataset.n+'</h3>'+slides[i].dataset.notes;
    if(push!==false){history.replaceState(null,'','#'+(i+1));}
  }
  function next(){show(i+1);}
  function prev(){show(i-1);}
  window.addEventListener('resize',scale);
  document.addEventListener('keydown',function(e){
    var k=e.key;
    if(k===' '||k==='ArrowRight'||k==='ArrowDown'||k==='PageDown'||k==='Enter'){e.preventDefault();next();}
    else if(k==='ArrowLeft'||k==='ArrowUp'||k==='PageUp'||k==='Backspace'){e.preventDefault();prev();}
    else if(k==='Home'){e.preventDefault();show(0);}
    else if(k==='End'){e.preventDefault();show(slides.length-1);}
    else if(k==='n'||k==='N'||k==='т'||k==='Т'){notes.classList.toggle('on');}
    else if(k==='f'||k==='F'||k==='а'||k==='А'){toggleFull();}
    else if(k==='h'||k==='H'||k==='?'||k==='р'||k==='Р'){help.classList.toggle('on');}
    else if(k==='Escape'){notes.classList.remove('on');help.classList.remove('on');}
  });
  function toggleFull(){
    if(!document.fullscreenElement){document.documentElement.requestFullscreen&&document.documentElement.requestFullscreen();}
    else{document.exitFullscreen&&document.exitFullscreen();}
  }
  document.addEventListener('click',function(e){
    if(notes.classList.contains('on')&&notes.contains(e.target))return;
    if(help.classList.contains('on'))return;
    next();
  });
  var x0=null;
  document.addEventListener('touchstart',function(e){x0=e.touches[0].clientX;},{passive:true});
  document.addEventListener('touchend',function(e){
    if(x0===null)return;
    var dx=e.changedTouches[0].clientX-x0;
    if(Math.abs(dx)>50){dx<0?next():prev();}
    x0=null;
  },{passive:true});
  scale();
  var h=parseInt((location.hash||'').replace('#',''),10);
  show(isNaN(h)?0:h-1,false);
})();
"""


def main():
    frames = []
    for s in C.SLIDES:
        html = render_slide(s)
        notes = esc(C.note_text(s)).replace('"', "&quot;").replace("\n", "&#10;")
        label = f"{s['n']}" + (f" · шаг {s['step'][0]}/{s['step'][1]}" if s["step"][1] > 1 else "")
        html = html.replace('<section class="slide ">',
                            f'<section class="slide" data-n="{esc(label)}" data-notes="{notes}">', 1)
        frames.append(html)

    page = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>StaffSense — защита проекта (ППРПО)</title>
<style>{CSS}</style>
</head>
<body>
<div id="viewport"><div id="stage">
{''.join(frames)}
</div></div>
<div id="bar"></div>
<div id="notes"></div>
<div id="help"><h2>Управление</h2>
<table>
<tr><td><kbd>клик</kbd> · <kbd>пробел</kbd> · <kbd>→</kbd> · <kbd>PageDown</kbd></td><td>следующий кадр</td></tr>
<tr><td><kbd>←</kbd> · <kbd>PageUp</kbd></td><td>предыдущий кадр</td></tr>
<tr><td><kbd>Home</kbd> · <kbd>End</kbd></td><td>начало и конец</td></tr>
<tr><td><kbd>N</kbd></td><td>заметки докладчика</td></tr>
<tr><td><kbd>F</kbd></td><td>полный экран</td></tr>
<tr><td><kbd>H</kbd></td><td>эта справка</td></tr>
<tr><td><kbd>Esc</kbd></td><td>закрыть заметки и справку</td></tr>
</table></div>
<script>{JS}</script>
</body>
</html>"""
    OUT.write_text(page, encoding="utf-8")
    print(f"сохранено: {OUT}")
    print(f"кадров: {len(C.SLIDES)}, размер: {OUT.stat().st_size / 1048576:.1f} МБ")


if __name__ == "__main__":
    main()


