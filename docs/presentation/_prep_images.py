# -*- coding: utf-8 -*-
"""Подготовка изображений для защиты StaffSense.

Что делает:
  1) строит графики из данных репозитория (диаграмма Ганта, веса модели,
     абляция, распределение автотестов, путь признаков);
  2) обрезает готовые скриншоты стенда так, чтобы в кадр не попадали пункты,
     которых в системе нет (симулятор удержания) и история прогнозов.

Данные: docs/report (таблица этапов), StaffSenseML/model/{weights,analysis}.json,
demo/target/surefire-reports, docs/screens.
"""
import json
import os
import re
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from PIL import Image

ROOT = Path(r"C:\Users\Argen\Products\StaffSense")
OUT = ROOT / "docs" / "presentation" / "img"
ML = Path(r"C:\Users\Tima\PythonProjects\StaffSenseML")
SURESAFE = ROOT / "demo" / "target" / "surefire-reports"

INK = "#0B1524"
ACCENT = "#174CA3"
TEAL = "#0B7A5F"
MUTED = "#5C6775"
RULE = "#D9DFE7"

plt.rcParams.update({
    "font.family": "Segoe UI",
    "font.size": 13,
    "text.color": INK,
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": INK,
    "axes.edgecolor": RULE,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
})


def save(fig, name, dpi=200):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    fig.savefig(path, dpi=dpi, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print("saved", name, path.stat().st_size)


# --------------------------------------------------------------- Гант
def gantt():
    tasks = [
        ("1. Инициация", "28.09.2026", "02.10.2026"),
        ("2. Требования", "03.10.2026", "09.10.2026"),
        ("3. Проектирование", "10.10.2026", "16.10.2026"),
        ("4. Разработка", "17.10.2026", "07.11.2026"),
        ("5. Проверки", "08.11.2026", "11.11.2026"),
        ("6. Документация", "12.11.2026", "13.11.2026"),
    ]
    d = lambda s: date(int(s[6:]), int(s[3:5]), int(s[:2]))
    rows = [(n, d(a), d(b)) for n, a, b in tasks]

    fig, ax = plt.subplots(figsize=(11.2, 4.3))
    for i, (name, a, b) in enumerate(rows):
        y = len(rows) - 1 - i
        days = (b - a).days + 1
        ax.barh(y, (b - a).days + 1, left=a, height=0.44,
                color=ACCENT if name.startswith("4") else "#9DB2CF",
                edgecolor="none", zorder=3)
        ax.text(b, y + 0.30, f"{days} дн.", va="bottom", ha="right",
                fontsize=11, color=MUTED,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2), zorder=5)

    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in reversed(rows)], fontsize=14)
    ax.set_xlim(d("27.09.2026"), d("18.11.2026"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.tick_params(axis="x", labelsize=11)
    ax.grid(axis="x", color=RULE, linewidth=0.8, linestyle=(0, (2, 3)), zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.tick_params(axis="y", length=0)

    for when, label in [("16.10.2026", "проектирование"), ("07.11.2026", "разработка"),
                        ("13.11.2026", "документы")]:
        x = d(when)
        ax.axvline(x, color=TEAL, linewidth=1.0, linestyle=(0, (1, 3)), zorder=2)
        ax.plot([x], [5.62], marker="D", color=TEAL, markersize=7, zorder=4)
        ax.text(x, 5.78, label, ha="center", va="bottom", fontsize=10, color=TEAL)

    ax.set_ylim(-0.6, 6.5)
    ax.set_xlim(d("27.09.2026"), d("18.11.2026"))
    fig.tight_layout()
    save(fig, "gantt.png")


# --------------------------------------------------------------- веса
def weights():
    w = json.loads((ML / "model" / "weights.json").read_text(encoding="utf-8"))
    names = ["Оклад к грейду", "Индекс нагрузки", "KPI", "Стаж",
             "Удовлетворённость", "Пропуски 1:1", "Переработки"]
    vals = [w["b1"], w["b2"], w["b3"], w["b4"], w["b5"], w["b6"], w["b7"]]
    order = sorted(range(len(vals)), key=lambda i: vals[i])

    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    for y, i in enumerate(order):
        v = vals[i]
        ax.barh(y, v, height=0.52, color=ACCENT if v > 0 else TEAL,
                edgecolor="none", zorder=3)
        ax.text(v + (0.012 if v > 0 else -0.012), y, f"{v:+.2f}".replace(".", ","),
                va="center", ha="left" if v > 0 else "right", fontsize=12,
                color=INK)
    ax.set_yticks(range(len(vals)))
    ax.set_yticklabels([names[i] for i in order], fontsize=12)
    ax.axvline(0, color=INK, linewidth=1.0, zorder=2)
    ax.set_xlim(-0.45, 0.40)
    ax.grid(axis="x", color=RULE, linewidth=0.8, linestyle=(0, (2, 3)), zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("коэффициент модели (вклад в логит)", fontsize=11, color=MUTED)
    fig.tight_layout()
    save(fig, "weights.png")


# --------------------------------------------------------------- абляция
def ablation():
    a = json.loads((ML / "model" / "analysis.json").read_text(encoding="utf-8"))
    abl = a["ablation"]
    labels = ["оклад\nи стаж", "+ нагрузка\nи переработки", "все 7\nпризнаков"]
    vals = [x["roc_auc"] for x in abl]
    ceil = a["ceiling"]["roc_auc"]

    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.bar(range(3), vals, width=0.52,
           color=["#9DB2CF", "#6D89B8", ACCENT], edgecolor="none", zorder=3)
    for i, v in enumerate(vals):
        ax.text(i, v - 0.004, f"{v:.3f}".replace(".", ","), ha="center",
                va="top", fontsize=13.5, color="white", zorder=5)
    ax.axhline(ceil, color=TEAL, linewidth=1.2, linestyle=(0, (5, 3)), zorder=4)
    ax.text(-0.42, ceil + 0.0025, f"потолок {ceil:.3f}".replace(".", ","),
            ha="left", va="bottom", fontsize=11, color=TEAL, zorder=5)
    ax.set_xticks(range(3))
    ax.set_xticklabels(labels, fontsize=12)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(0.548, 0.638)
    ax.set_ylabel("ROC-AUC", fontsize=11, color=MUTED)
    ax.grid(axis="y", color=RULE, linewidth=0.8, linestyle=(0, (2, 3)), zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(RULE)
    ax.spines["bottom"].set_color(RULE)
    ax.tick_params(axis="x", length=0)
    fig.tight_layout()
    save(fig, "ablation.png")


# --------------------------------------------------------------- тесты
def tests():
    counts = {}
    total = classes = 0
    for f in SURESAFE.glob("TEST-*.xml"):
        r = ET.parse(f).getroot()
        total += int(r.get("tests"))
        classes += 1
        parts = r.get("name").split(".")
        i = parts.index("demo") if "demo" in parts else -1
        grp = parts[i + 1] if 0 <= i < len(parts) - 2 else "корень"
        counts[grp] = counts.get(grp, 0) + int(r.get("tests"))
    order = ["service", "api", "journey", "controller", "config", "корень", "repository"]
    labels = {"service": "service/**", "api": "api/**", "journey": "journey/**",
              "controller": "controller/**", "config": "config/**",
              "корень": "корневой пакет", "repository": "repository/**"}
    keys = [k for k in order if k in counts]
    vals = [counts[k] for k in keys]

    fig, ax = plt.subplots(figsize=(7.8, 4.2))
    ax.barh(range(len(keys))[::-1], vals, height=0.55, color=ACCENT, zorder=3)
    for i, v in enumerate(vals):
        ax.text(v + 3, len(keys) - 1 - i, str(v), va="center", fontsize=12, color=INK)
    ax.set_yticks(range(len(keys))[::-1])
    ax.set_yticklabels([labels[k] for k in keys], fontsize=12)
    ax.set_xlim(0, max(vals) * 1.16)
    ax.set_xlabel(f"тестов в пакете · всего {total} в {classes} классах",
                  fontsize=11, color=MUTED)
    ax.grid(axis="x", color=RULE, linewidth=0.8, linestyle=(0, (2, 3)), zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    save(fig, "tests.png")
    print("tests:", total, classes, counts)


# --------------------------------------------------------------- путь признаков
def featurepath():
    fig, ax = plt.subplots(figsize=(11.2, 4.1))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 40)
    ax.axis("off")

    def box(x, y, w, h, title, sub="", fill="#FFFFFF", edge=RULE, tcol=INK, subsize=10.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.2",
                                    linewidth=1.1, edgecolor=edge, facecolor=fill, zorder=2))
        ax.text(x + w / 2, y + h / 2 + (2.0 if sub else 0), title, ha="center", va="center",
                fontsize=13, color=tcol, zorder=3)
        if sub:
            ax.text(x + w / 2, y + h / 2 - 2.6, sub, ha="center", va="center",
                    fontsize=subsize, color=MUTED, zorder=3, linespacing=1.35)

    def arrow(x1, y1, x2, y2, rad=0.0):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=13, linewidth=1.1, color=MUTED,
                                     connectionstyle=f"arc3,rad={rad}", zorder=1))

    sources = [("Табель", "часы, переработки"), ("Задачи и KPI", "сроки, переоткрытия"),
               ("Опросы", "LIKERT, неанонимные"), ("Встречи 1:1", "пропуски")]
    for i, (t, s) in enumerate(sources):
        box(2, 33 - i * 8.4, 22, 6.4, t, s)
        arrow(24.6, 36.2 - i * 8.4, 31.2, 20.4)

    box(31.4, 10.2, 19.6, 16.0, "Семь признаков", "нормировка в [0; 1]", fill="#F4F6F9")
    arrow(51.2, 18.2, 57.4, 18.2)
    box(57.6, 10.6, 16.4, 15.2, "ML-сервис", "FastAPI · логит → p", fill="#F4F6F9")
    arrow(74.2, 18.2, 79.2, 18.2)
    box(79.4, 8.6, 19.2, 19.2, "Оценка", "0–100, уровень,\nвклады признаков")

    ax.add_patch(FancyBboxPatch((57.6, 1.0), 41.0, 7.0, boxstyle="round,pad=0.3,rounding_size=1.0",
                                linewidth=1.0, edgecolor=TEAL, facecolor="#FFFFFF",
                                linestyle=(0, (4, 3)), zorder=2))
    ax.text(78.1, 5.9, "Тайм-аут 2,0 с → эвристика,", ha="center", fontsize=10.5, color=TEAL, zorder=3)
    ax.text(78.1, 3.1, "источник помечен HEURISTIC (BR-006)", ha="center", fontsize=10.5,
            color=TEAL, zorder=3)
    arrow(65.8, 10.2, 65.8, 8.2)

    ax.text(2, 1.8, "Java собирает признаки · Python считает оценку · контракт — JSON по HTTP",
            fontsize=10.5, color=MUTED)
    fig.tight_layout()
    save(fig, "featurepath.png")


# --------------------------------------------------------------- путь оценки
def risk_pipeline():
    """Схема «признаки → очки риска → процент → уровень».

    Числа на схеме не рисуются: веса нормированных признаков не переводятся
    в «проценты» без масштабирования, поэтому здесь только формулы и то,
    что действительно зафиксировано в коде (порог из настроек, тайм-аут,
    пометка HEURISTIC).
    """
    fig, ax = plt.subplots(figsize=(11.4, 4.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 42)
    ax.axis("off")

    def box(x, y, w, h, title, sub="", fill="#FFFFFF", edge=RULE,
            tcol=INK, subsize=10.5, dashed=False):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.35,rounding_size=1.2",
            linewidth=1.1, edgecolor=edge, facecolor=fill, zorder=2,
            linestyle=(0, (4, 3)) if dashed else "solid"))
        ax.text(x + w / 2, y + h / 2 + (2.3 if sub else 0), title,
                ha="center", va="center", fontsize=12.5, color=tcol, zorder=3)
        if sub:
            ax.text(x + w / 2, y + h / 2 - 2.8, sub, ha="center", va="center",
                    fontsize=subsize, color=MUTED, zorder=3, linespacing=1.4)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=13, linewidth=1.1,
                                     color=MUTED, zorder=1))

    # ── четыре шага расчёта ──────────────────────────────────────────
    box(1.5, 17.5, 21.5, 14.0, "7 признаков",
        "оклад · нагрузка · KPI\nстаж · опросы · 1:1 · переработки",
        fill="#F4F6F9")
    arrow(23.4, 24.5, 28.0, 24.5)
    box(28.5, 17.5, 20.0, 14.0, "Очки риска",
        "z = b₀ + Σ bᵢ·xᵢ\nлогит, веса выучены", fill="#F4F6F9")
    arrow(48.9, 24.5, 53.4, 24.5)
    box(54.0, 17.5, 19.0, 14.0, "Процент",
        "100·σ(z) = 100/(1+e⁻ᶻ)\nшкала 0–100", fill="#F4F6F9")
    arrow(73.4, 24.5, 77.9, 24.5)
    box(78.5, 17.5, 20.0, 14.0, "Уровень",
        "< 33 · 33–66 · ≥ 66\nпорог из настроек (BR-007)")

    # подписи над шагами
    for x, text in [(12.2, "нормировка в [0; 1]"),
                    (38.5, "700 синтетических записей"),
                    (63.5, "сигмоида"),
                    (88.5, "порог — к проценту")]:
        ax.text(x, 33.4, text, ha="center", va="bottom", fontsize=10, color=MUTED)

    # ── две оговорки под схемой ──────────────────────────────────────
    box(1.5, 2.6, 47.0, 10.4, "Объяснение рядом с баллом",
        "дефицит признака × 100, топ-3;\nвес используется только для знака",
        edge=TEAL, subsize=10.0, dashed=True)
    box(50.5, 2.6, 48.0, 10.4, "Если ML не ответил за 2,0 с",
        "эвристика, источник HEURISTIC;\nподмена без пометки запрещена (BR-006)",
        edge=TEAL, subsize=10.0, dashed=True)

    fig.tight_layout()
    save(fig, "risk-pipeline.png")


# --------------------------------------------------------------- скриншоты
def crops():
    shots = ROOT / "docs" / "screens"
    targets = [
        ("shot-radar.png", shots / "app-risk-final.png", (262, 64, 1440, 796)),
        ("shot-card.png", ROOT / "docs" / "deliverables" / "img" / "risk-card.png",
         (283, 190, 1035, 657)),
        ("shot-recalc.png", shots / "app-risk-detail-react.png", (283, 0, 1035, 468)),
    ]
    for name, src, box in targets:
        if not src.exists():
            print("!! нет файла", src)
            continue
        im = Image.open(src).convert("RGB")
        w, h = im.size
        x1, y1, x2, y2 = box
        if (x2, y2) > (w, h):
            print("!! кадр за пределами", src, im.size)
        im.crop((x1, y1, min(x2, w), min(y2, h))).save(OUT / name, optimize=True)
        print("crop", name, im.crop((x1, y1, min(x2, w), min(y2, h))).size)


def collect():
    """Копирует готовые изображения проекта в img/ (с перекодированием в PNG)."""
    ready = [
        ("class-diagram.png", ROOT / "docs" / "report" / "img" / "class-diagram.png"),
        ("sequence-risk.png", ROOT / "docs" / "report" / "img" / "sequence-risk.png"),
        ("roc-curve.png", ROOT / "docs" / "paper" / "img" / "roc-curve.png"),
        ("arch.png", ROOT / "docs" / "deliverables" / "img" / "arch.png"),
        ("db-tables.png", ROOT / "docs" / "deliverables" / "img" / "db-tables.png"),
        ("cost-structure.png", ROOT / "docs" / "deliverables" / "img" / "cost-structure.png"),
    ]
    for name, src in ready:
        if not src.exists():
            print("!! нет файла", src)
            continue
        im = Image.open(src).convert("RGB")
        im.save(OUT / name, optimize=True)
        print("copy", name, im.size)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    gantt()
    weights()
    ablation()
    tests()
    featurepath()
    risk_pipeline()
    crops()
    collect()
