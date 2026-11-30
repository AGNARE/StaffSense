# -*- coding: utf-8 -*-
"""Проверка PPTX: слайды, заметки, переходы, шрифты, границы, тайминг, пометки.

Дополнительно к геометрии проверяется главное правило колоды: кадры, где
что-то заявлено как «проектное решение» или «макет», обязаны нести эту
пометку текстом, а карточки проекта — пунктирную рамку. Если пометку
убрать, проверка падает: макет нельзя выдать за работающую функцию.
"""
import re
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _deck_content as C  # noqa: E402

P_NS = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

# Какие слова обязаны стоять на кадре: (n, шаг) -> список подстрок в нижнем регистре.
DESIGN_REQUIRED = {
    (15, 2): ["проектное решение", "макет", "risk.model"],
    (16, 1): ["проектное решение", "в коде отсутствуют"],
    (17, 1): ["макет", "проектное решение", "модуля премирования в коде нет"],
}


def slide_text(slide):
    parts = []
    for sh in slide.shapes:
        if sh.has_text_frame:
            parts.append(sh.text_frame.text)
    return "\n".join(parts).lower()


def main():
    prs = Presentation(str(HERE / "StaffSense_защита.pptx"))
    W, H = prs.slide_width, prs.slide_height
    print(f"слайдов: {len(prs.slides)} (в содержании {len(C.SLIDES)})")
    problems = []
    if len(prs.slides) != len(C.SLIDES):
        problems.append(f"слайдов {len(prs.slides)}, а в содержании {len(C.SLIDES)}")

    timing_total = 0
    for i, (slide, spec) in enumerate(zip(prs.slides, C.SLIDES), 1):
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
        if "Слайд" not in notes:
            problems.append(f"слайд {i}: в заметках нет номера кадра")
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

        # пометки «проектное решение» / «макет» на кадрах, где это заявлено
        key = (spec["n"], spec["step"][0])
        if key in DESIGN_REQUIRED:
            body = slide_text(slide)
            for needle in DESIGN_REQUIRED[key]:
                if needle not in body:
                    problems.append(f"слайд {i} ({key[0]}/{key[1]}): нет пометки «{needle}»")
            if spec["layout"] == "cards":
                dashed = [el for el in sld.iter(f"{A_NS}prstDash")
                          if el.get("val") in ("dash", "sysDash")]
                if not dashed:
                    problems.append(f"слайд {i}: у карточки проекта нет пунктирной рамки")

    print(f"сумма тайминга из заметок: {timing_total} с "
          f"= {timing_total // 60}:{timing_total % 60:02d}")
    if timing_total != C.TOTAL_MIN:
        problems.append(f"сумма тайминга {timing_total} с вместо {C.TOTAL_MIN} с")

    print(f"картинок в файле: {sum(1 for s in prs.slides for sh in s.shapes if sh.shape_type == 13)}")
    print(f"заметок: {sum(1 for s in prs.slides if s.has_notes_slide)}")
    if problems:
        print("ПРОБЛЕМЫ:")
        for p in problems[:25]:
            print("  ", p)
    else:
        print("проблем не найдено")
    print(f"размер файла: {(HERE / 'StaffSense_защита.pptx').stat().st_size / 1048576:.1f} МБ")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
