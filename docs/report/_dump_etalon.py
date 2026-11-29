# -*- coding: utf-8 -*-
"""Полный дамп структуры эталонного .docx: стили, абзацы, таблицы, рисунки, колонтитулы."""
import sys, io, re
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf-8')

path = r"C:\Users\Argen\Products\StaffSense\docs\report\_etalon.docx"
doc = Document(path)

body = doc.element.body

# --- порядок элементов body ---
from docx.table import Table
from docx.text.paragraph import Paragraph

def iter_block_items(parent):
    for child in parent.element.body.iterchildren():
        if child.tag == qn('w:p'):
            yield Paragraph(child, parent)
        elif child.tag == qn('w:tbl'):
            yield Table(child, parent)

print("="*100)
print("СТИЛИ, ИСПОЛЬЗУЕМЫЕ В ДОКУМЕНТЕ")
print("="*100)
used = {}
for p in doc.paragraphs:
    used.setdefault(p.style.name, 0)
    used[p.style.name] += 1
for k, v in sorted(used.items(), key=lambda x: -x[1]):
    print(f"  {k!r}: {v}")

print()
print("="*100)
print("ПОСЛЕДОВАТЕЛЬНОСТЬ БЛОКОВ")
print("="*100)

idx_p = 0
idx_t = 0
idx_img = 0
total_words = 0

for i, block in enumerate(iter_block_items(doc)):
    if isinstance(block, Paragraph):
        idx_p += 1
        txt = block.text.strip()
        style = block.style.name
        pf = block.paragraph_format
        align = pf.alignment
        img_count = len(block._p.findall('.//' + qn('a:blip')))
        flags = []
        if img_count:
            idx_img += 1
            flags.append(f"IMG#{idx_img}")
        if block._p.findall('.//' + qn('w:fldSimple')) or 'TOC' in block._p.xml or 'PAGEREF' in block._p.xml:
            flags.append("FIELD")
        if not txt and not img_count:
            continue
        wc = len(txt.split())
        total_words += wc
        sz = None
        try:
            if block.runs:
                sz = block.runs[0].font.size
                sz = sz.pt if sz else None
        except Exception:
            pass
        fl = block.runs[0].font.name if block.runs else None
        bold = block.runs[0].bold if block.runs else None
        print(f"[p{idx_p:04d}] <{style}> align={align} sz={sz} font={fl} bold={bold} "
              f"ind_first={pf.first_line_indent} sp_before={pf.space_before} sp_after={pf.space_after} "
              f"line={pf.line_spacing} {' '.join(flags)}")
        print(f"        {txt[:400]}")
    else:
        idx_t += 1
        rows = len(block.rows)
        cols = len(block.columns)
        print(f"[t{idx_t:02d}] TABLE {rows}x{cols}")
        for r in block.rows[:6]:
            cells = []
            for c in r.cells:
                cells.append(c.text.replace('\n', ' / ')[:40])
            print("        | " + " | ".join(cells))
        if rows > 6:
            print(f"        ... ({rows} rows total)")

print()
print("="*100)
print(f"ИТОГО: абзацев с текстом={idx_p}, таблиц={idx_t}, рисунков={idx_img}, слов(грубо)={total_words}")
print("="*100)

# --- колонтитулы ---
print("\nКОЛОНТИТУЛЫ / СЕКЦИИ:")
for si, s in enumerate(doc.sections):
    print(f"  section {si}: page {s.page_width}x{s.page_height}, margins L{s.left_margin} R{s.right_margin} "
          f"T{s.top_margin} B{s.bottom_margin}, header_dist={s.header_distance}, footer_dist={s.footer_distance}")
    for name, hf in (("header", s.header), ("footer", s.footer)):
        try:
            t = " | ".join(p.text for p in hf.paragraphs if p.text.strip())
            print(f"      {name}: {t!r}  linked={hf.is_linked_to_previous} has_field={'PAGE' in hf.paragraphs[0]._p.xml if hf.paragraphs else False}")
        except Exception as e:
            print(f"      {name}: ERR {e}")

# --- свойства ---
print("\nCORE PROPERTIES:", doc.core_properties.author, "|", doc.core_properties.title)

# --- нумерация страниц в TOC / pageref ---
xml = doc.element.body.xml
print("\nTOC field present:", 'TOC \\o' in xml or 'TOC \\' in xml)
print("PAGEREF count:", xml.count('PAGEREF'))
