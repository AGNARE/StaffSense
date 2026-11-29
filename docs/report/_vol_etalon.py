# -*- coding: utf-8 -*-
"""Объёмы разделов эталона: слова, абзацы, рисунки, границы страниц."""
import sys, re
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding='utf-8')
path = r"C:\Users\Argen\Products\StaffSense\docs\report\_etalon.docx"
doc = Document(path)

def iter_blocks(parent):
    for child in parent.element.body.iterchildren():
        if child.tag == qn('w:p'):
            yield Paragraph(child, parent)
        elif child.tag == qn('w:tbl'):
            yield Table(child, parent)

sections = []   # (level, title, words, paras, images, captions)
cur = {"level": 0, "title": "ТИТУЛ И ОГЛАВЛЕНИЕ", "words": 0, "paras": 0, "images": 0, "caps": 0}
total_img = 0
inline = len(doc.inline_shapes)
print("inline_shapes:", inline)
for i, b in enumerate(iter_blocks(doc)):
    if isinstance(b, Paragraph):
        st = b.style.name
        txt = b.text.strip()
        # изображения
        n_img = len(b._p.findall('.//' + qn('w:drawing'))) + len(b._p.findall('.//' + qn('w:pict')))
        n_vml = len(b._p.findall('.//' + '{urn:schemas-microsoft-com:vml}imagedata'))
        total_img += n_img + n_vml
        cur["images"] += n_img + n_vml
        if re.match(r'^Рис', txt):
            cur["caps"] += 1
        if st in ("Heading 1", "Heading 2", "TOC Heading"):
            sections.append(cur)
            cur = {"level": 1 if st == "Heading 1" else 2, "title": txt, "words": 0, "paras": 0,
                   "images": 0, "caps": 0}
            continue
        if txt:
            cur["words"] += len(txt.split())
            cur["paras"] += 1
sections.append(cur)

print(f"ВСЕГО изображений (drawing/pict/imagedata): {total_img}, inline_shapes={inline}")
print()
W = 0
for s in sections:
    W += s["words"]
    print(f"L{s['level']} | {s['title'][:70]:70s} | слов={s['words']:5d} абз={s['paras']:3d} рис={s['images']:3d} подп={s['caps']:3d}")
print("ИТОГО слов:", W)

# реальные размеры картинок
from docx.shared import Emu
print("\nРазмеры inline-рисунков (см):")
for i, sh in enumerate(doc.inline_shapes, 1):
    print(f"  {i}: {sh.width.cm:.1f} x {sh.height.cm:.1f}")

# размеры шрифта заголовков
print("\nШрифты заголовков:")
for p in doc.paragraphs:
    if p.style.name in ("Heading 1", "Heading 2"):
        r = p.runs[0] if p.runs else None
        sz = r.font.size.pt if (r and r.font.size) else None
        print(f"  [{p.style.name}] size={sz} bold={r.bold if r else None} font={r.font.name if r else None} :: {p.text[:60]}")

