# -*- coding: utf-8 -*-
"""Проверка PPTX: слайды, заметки, переходы, шрифты, границы, картинки."""
import re
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _deck_content as C  # noqa: E402

P_NS = "{http://schemas.openxmlformats.org/presentationml/2006/main}"


def main():
    prs = Presentation(str(HERE / "StaffSense_защита.pptx"))
    W, H = prs.slide_width, prs.slide_height
    print(f"слайдов: {len(prs.slides)}")
    problems = []
    timing_total = 0
    for i, slide in enumerate(prs.slides, 1):
        sld = slide._element
        tr = sld.find(f"{P_NS}transition")
        fade = tr is not None and tr.find(f"{P_NS}fade") is not None
        if not fade:
            problems.append(f"слайд {i}: нет перехода Fade")

        texts = [sh.text_frame.text.strip() for sh in slide.shapes if sh.has_text_frame]
        if not any(texts):
            problems.append(f"слайд {i}: нет текста")

        for sh in slide.shapes:
            if sh.left is None:
                continue
            if sh.left < 0 or sh.top < 0 or sh.left + sh.width > W + 1000 or sh.top + sh.height > H + 1000:
                problems.append(f"слайд {i}: фигура за границей кадра "
                                f"({Emu(sh.left).inches:.2f},{Emu(sh.top).inches:.2f})")

        notes = slide.notes_slide.notes_text_frame.text
        if "Тайминг" not in notes:
            problems.append(f"слайд {i}: в заметках нет тайминга")
        m = re.search(r"\((\d+) с\)", notes)
        if m:
            timing_total += int(m.group(1))

        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if r.font.name and r.font.name != "Segoe UI":
                        problems.append(f"слайд {i}: шрифт {r.font.name}")

    print(f"сумма тайминга из заметок: {timing_total} с "
          f"= {timing_total // 60}:{timing_total % 60:02d}")
    print(f"картинок в файле: {sum(1 for s in prs.slides for sh in s.shapes if sh.shape_type == 13)}")
    print(f"заметок: {sum(1 for s in prs.slides if s.has_notes_slide)}")
    if problems:
        print("ПРОБЛЕМЫ:")
        for p in problems[:20]:
            print("  ", p)
    else:
        print("проблем не найдено")
    print(f"размер файла: {(HERE / 'StaffSense_защита.pptx').stat().st_size / 1048576:.1f} МБ")


if __name__ == "__main__":
    main()
