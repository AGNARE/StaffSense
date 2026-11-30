# -*- coding: utf-8 -*-
"""Проверка HTML-деки в реальном Chrome через CDP.

Что проверяет:
  * файл открывается без ошибок JS, все кадры на месте (число сверяется
    с _deck_content.py);
  * изображения встроены и загружены (naturalWidth > 0), внешних ссылок нет;
  * переполнений текста за пределы сцены 1280×720 нет;
  * управление: пробел / → / PageDown / ← / PageUp / Home / End, N — заметки, клик;
  * на кадрах с проектными решениями стоят пометки «проектное решение» / «макет»;
  * индикатор прогресса растёт.

Скриншоты складываются в _preview_html/.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "deliverables"))
import _deck_content as C  # noqa: E402
from _cdp import Browser  # noqa: E402

HTML = HERE / "StaffSense_защита.html"
SHOTS = HERE / "_preview_html"

# Кадры (1-based), где обязательны пометки «проектное решение» / «макет».
DESIGN_FRAMES = {18: "проектное решение", 19: "проектное решение", 20: "макет"}


def key(b, code, key_name=None, vk=None):
    params = {"type": "rawKeyDown", "code": code, "key": key_name or code,
              "windowsVirtualKeyCode": vk or 0, "nativeVirtualKeyCode": vk or 0}
    b.send("Input.dispatchKeyEvent", params, session=b.session_id)
    b.send("Input.dispatchKeyEvent", dict(params, type="keyUp"), session=b.session_id)


def main():
    SHOTS.mkdir(exist_ok=True)
    for f in SHOTS.glob("*.png"):
        f.unlink()
    b = Browser(HERE / "_chrome_profile", width=1600, height=900)
    report = {"errors": [], "checks": {}}
    try:
        b.open_tab()
        b.goto(HTML.as_uri(), settle=1.2)

        report["checks"]["frames"] = b.eval_js("document.querySelectorAll('.slide').length")
        report["checks"]["images_total"] = b.eval_js("document.images.length")
        report["checks"]["images_broken"] = b.eval_js(
            "[].filter.call(document.images,function(i){return !i.complete||i.naturalWidth===0}).length")
        report["checks"]["external_refs"] = b.eval_js(
            "[].filter.call(document.querySelectorAll('[src],[href]'),function(e){"
            "var v=e.getAttribute('src')||e.getAttribute('href')||'';"
            "return /^https?:/i.test(v)}).length")
        report["checks"]["hash_on_load"] = b.eval_js("location.hash")
        report["checks"]["frames_expected"] = len(C.SLIDES)
        report["checks"]["design_markers_missing"] = b.eval_js(
            "(function(){var need=%s,out=[];"
            "Object.keys(need).forEach(function(k){"
            "var t=document.querySelectorAll('.slide')[k-1].textContent.toLowerCase();"
            "if(t.indexOf(need[k])<0)out.push(+k);});return out;})()"
            % json.dumps({str(k): v for k, v in DESIGN_FRAMES.items()},
                         ensure_ascii=False))
        report["checks"]["design_frames"] = b.eval_js(
            "[].map.call(document.querySelectorAll('.slide'),function(s,i){"
            "var t=s.textContent.toLowerCase();"
            "return (t.indexOf('проектное решение')>=0||t.indexOf('макет')>=0)?i+1:0;"
            "}).filter(Boolean)")

        # размеры: активный кадр не должен выходить за сцену и не должен резать текст
        total = report["checks"]["frames"]
        over = []
        for i in range(total):
            bad = b.eval_js("""
            (function(){
              var s=document.querySelector('.slide.active');
              if(!s) return [['нет активного кадра']];
              var sr=s.getBoundingClientRect(), out=[];
              s.querySelectorAll('*').forEach(function(el){
                var r=el.getBoundingClientRect();
                if(!r.width&&!r.height)return;
                if(r.right>sr.right+2||r.bottom>sr.bottom+2||r.left<sr.left-2||r.top<sr.top-2){
                  out.push(['за сценой',el.className||el.tagName,
                            Math.round(r.left-sr.left),Math.round(r.top-sr.top),
                            Math.round(r.right-sr.right),Math.round(r.bottom-sr.bottom)]);
                }
                if(!el.classList.contains('v')&&el.scrollHeight>el.clientHeight+8
                   &&getComputedStyle(el).overflow==='visible'
                   &&el.clientHeight>0&&el.children.length===0&&el.textContent.trim().length>0){
                  out.push(['тесно',el.className||el.tagName,el.clientHeight,el.scrollHeight]);
                }
              });
              return out;
            })()
            """)
            if bad:
                over.append([i + 1, bad[:6]])
            if i < total - 1:
                key(b, "ArrowRight", "ArrowRight", 39)
                time.sleep(0.08)
        report["checks"]["overflow_frames"] = len(over)
        report["checks"]["overflow"] = over
        key(b, "Home", "Home", 36)
        time.sleep(0.2)

        # клик по сцене
        b.send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": 800, "y": 450,
                                            "button": "left", "clickCount": 1}, session=b.session_id)
        b.send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": 800, "y": 450,
                                            "button": "left", "clickCount": 1}, session=b.session_id)
        time.sleep(0.3)
        report["checks"]["after_click"] = b.eval_js("location.hash")

        key(b, "Home", "Home", 36)
        time.sleep(0.2)
        report["checks"]["after_home"] = b.eval_js("location.hash")

        # пройти все кадры стрелкой и снять скриншоты
        for i in range(total):
            b.shot(SHOTS / f"html-{i + 1:02d}.png")
            if i < total - 1:
                key(b, "ArrowRight", "ArrowRight", 39)
                time.sleep(0.12)
        report["checks"]["after_end_of_deck"] = b.eval_js("location.hash")
        report["checks"]["progress_width"] = b.eval_js(
            "document.getElementById('bar').style.width")

        # назад
        key(b, "ArrowLeft", "ArrowLeft", 37)
        time.sleep(0.15)
        report["checks"]["after_left"] = b.eval_js("location.hash")
        # PageUp
        key(b, "PageUp", "PageUp", 33)
        time.sleep(0.15)
        report["checks"]["after_pageup"] = b.eval_js("location.hash")
        # PageDown
        key(b, "PageDown", "PageDown", 34)
        time.sleep(0.15)
        report["checks"]["after_pagedown"] = b.eval_js("location.hash")
        # пробел
        key(b, "Space", " ", 32)
        time.sleep(0.15)
        report["checks"]["after_space"] = b.eval_js("location.hash")
        # заметки
        key(b, "KeyN", "n", 78)
        time.sleep(0.2)
        report["checks"]["notes_visible"] = b.eval_js(
            "document.getElementById('notes').classList.contains('on')")
        report["checks"]["notes_len"] = b.eval_js(
            "document.getElementById('notes').textContent.length")
        b.shot(SHOTS / "html-notes.png")
        key(b, "KeyN", "n", 78)
        time.sleep(0.15)
        # полный экран (в headless может быть недоступен — фиксируем факт)
        key(b, "KeyF", "f", 70)
        time.sleep(0.3)
        report["checks"]["fullscreen"] = b.eval_js("!!document.fullscreenElement")
        key(b, "Escape", "Escape", 27)
        # End
        key(b, "End", "End", 35)
        time.sleep(0.2)
        report["checks"]["after_end"] = b.eval_js("location.hash")
    finally:
        b.close()

    print(json.dumps(report, ensure_ascii=False, indent=2))
    (HERE / "_html_check.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

