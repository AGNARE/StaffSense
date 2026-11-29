# -*- coding: utf-8 -*-
"""Проверка собранного отчёта: структура, таблицы, рисунки, оглавление, ссылки."""
import sys, re
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding='utf-8')
PATH = r"C:\Users\Argen\Products\StaffSense\docs\report\StaffSense_Отчет_Аргенбаев.docx"
doc = Document(PATH)


def blocks(parent):
    for ch in parent.element.body.iterchildren():
        if ch.tag == qn('w:p'):
            yield Paragraph(ch, parent)
        elif ch.tag == qn('w:tbl'):
            yield Table(ch, parent)


headings = []
tables = 0
figures = 0
caps_fig, caps_tab = [], []
refs = []          # ссылки вида (рис. N) / рисунке N
words = 0
texts = []
for b in blocks(doc):
    if isinstance(b, Paragraph):
        t = b.text.strip()
        n_img = len(b._p.findall('.//' + qn('w:drawing')))
        figures += n_img
        if t:
            words += len(t.split())
            texts.append(t)
        if re.match(r'^Рис\.\s*\d+ —', t):
            caps_fig.append(t)
        if re.match(r'^Таблица\s+\d+ —', t):
            caps_tab.append(t)
        if b.style.name.startswith('Heading'):
            headings.append((b.style.name, t))
        for m in re.finditer(r'\(рис(?:унке|унок|\.)\s*(\d+)\)|\(рис\.\s*(\d+)\)|рис(?:унке|унок)\s+(\d+)', t):
            num = int([g for g in m.groups() if g][0])
            refs.append(num)
    else:
        tables += 1

print("=== ЗАГОЛОВКИ ===")
for style, t in headings:
    print(f"  [{style}] {t}")

print(f"\nРазделов H1: {sum(1 for s, _ in headings if s == 'Heading 1')}")
print(f"Подразделов H2: {sum(1 for s, _ in headings if s == 'Heading 2')}")
print(f"Таблиц: {tables}; подписей таблиц: {len(caps_tab)} -> {[c[:40] for c in caps_tab]}")
print(f"Рисунков: {figures}; подписей: {len(caps_fig)}")
for c in caps_fig:
    print("   ", c[:95])
print(f"Слов в тексте: {words}")
print(f"Ссылки на рисунки в тексте: {sorted(set(refs))}")
print(f"Оглавление (поле TOC): {'TOC \\\\o' in doc.element.body.xml}")
print(f"updateFields: {'updateFields' in doc.settings.element.xml}")
print(f"Поле PAGE в нижнем колонтитуле: {'PAGE' in doc.sections[0].footer.paragraphs[0]._p.xml}")
print(f"Секций: {len(doc.sections)}; страница: {doc.sections[0].page_width.cm:.1f}x{doc.sections[0].page_height.cm:.1f}")
print(f"Поля: L{doc.sections[0].left_margin.cm:.2f} R{doc.sections[0].right_margin.cm:.2f} "
      f"T{doc.sections[0].top_margin.cm:.2f} B{doc.sections[0].bottom_margin.cm:.2f}")
print(f"Normal: {doc.styles['Normal'].font.name} {doc.styles['Normal'].font.size.pt} pt, "
      f"интервал {doc.styles['Normal'].paragraph_format.line_spacing}")

nums_fig = [int(re.match(r'^Рис\.\s*(\d+)', c).group(1)) for c in caps_fig]
print("\nНумерация рисунков подряд:", nums_fig == list(range(1, len(nums_fig) + 1)), nums_fig)
missing = [n for n in set(refs) if n not in nums_fig]
print("Ссылки без рисунка:", missing or "нет")
unref = [n for n in nums_fig if n not in refs]
print("Рисунки без ссылки в тексте:", unref or "нет")
print("\nТитул (первые 14 непустых абзацев):")
for t in texts[:14]:
    print("   |", t)
print("\nКлючевые числа в тексте:")
for key in ("12 доменов", "37 экранов", "20 ", "370", "0,617", "0,623", "14,27",
            "1 208 962,50", "280 800", "413 475,98", "4 385 382,89", "15 085 541,19", "63"):
    hit = [t for t in texts if key in t]
    print(f"   {key!r}: {len(hit)} вхождений")
