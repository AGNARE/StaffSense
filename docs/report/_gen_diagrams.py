# -*- coding: utf-8 -*-
"""
Три схемы к отчёту StaffSense в стиле эталона кафедры.

Эталон (Отчет ППР ПО, рис. 2, 3, 4): актёр-человечек слева от тонкой рамки
системы с подписью «СИСТЕМА «…»»; прецеденты — белые овалы, связи —
тонкие пунктирные стрелки с подписями «включить»/«расширить». Диаграмма
классов — прямоугольники из трёх отсеков (имя / атрибуты «− имя: тип» /
методы «+ метод()») и пунктирные связи. Последовательность — шапки
участников над пунктирными линиями жизни, полосы активации, подписанные
стрелки вызовов и возвратов, фрагмент alt.

Отличие от эталона задано условием: всё в чёрном по белому (в эталоне
схемы цветные от инструмента), кегль не меньше 8 пт при ширине 15 см.

1 единица координат = 1 мм бумаги, поэтому кегль шрифта совпадает с
результатом: figsize = (W/25.4, H/25.4), dpi=200.
"""

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle, Ellipse
from pathlib import Path

ROOT = Path(r"C:\Users\Argen\Products\StaffSense")
OUT = ROOT / "docs" / "report" / "img"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 8,
    "text.color": "black",
    "axes.edgecolor": "black",
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 200,
    "lines.dash_capstyle": "butt",
})


def canvas(width_mm, height_mm, y0=0.0):
    """Оси в миллиметрах: 1 единица = 1 мм на бумаге."""
    fig = plt.figure(figsize=(width_mm / 25.4, height_mm / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width_mm)
    ax.set_ylim(y0, y0 + height_mm)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def save(fig, name):
    path = OUT / name
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    return path


def dashed(ax, points, lw=0.75, style="->", scale=7):
    """Пунктирная ломаная со стрелкой на последнем сегменте."""
    ax.plot([p[0] for p in points], [p[1] for p in points], color="black",
            lw=lw, ls=(0, (3, 2)), zorder=3, solid_capstyle="butt")
    ax.add_patch(FancyArrowPatch(points[-2], points[-1], arrowstyle=style,
                                 mutation_scale=scale, lw=lw, color="black",
                                 linestyle="solid", shrinkA=0, shrinkB=0,
                                 zorder=4))


def wrap(text, limit):
    words, lines, cur = text.split(), [], ""
    for word in words:
        probe = (cur + " " + word).strip()
        if len(probe) <= limit or not cur:
            cur = probe
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def ellipse_edge(center, semi, target):
    dx, dy = target[0] - center[0], target[1] - center[1]
    k = 1.0 / ((dx / semi[0]) ** 2 + (dy / semi[1]) ** 2) ** 0.5
    return (center[0] + dx * k, center[1] + dy * k)


def actor(ax, x, y, label, size=8):
    """Человечек, как в эталоне; (x, y) — центр фигуры."""
    ax.add_patch(plt.Circle((x, y + 4.2), 1.5, fill=False, lw=0.9, zorder=4))
    ax.plot([x, x], [y + 2.7, y - 1.2], color="black", lw=0.9, zorder=4)
    ax.plot([x - 2.2, x + 2.2], [y + 1.4, y + 1.4], color="black", lw=0.9, zorder=4)
    ax.plot([x, x - 1.9], [y - 1.2, y - 4.6], color="black", lw=0.9, zorder=4)
    ax.plot([x, x + 1.9], [y - 1.2, y - 4.6], color="black", lw=0.9, zorder=4)
    ax.text(x, y - 7.4, label, ha="center", va="center", fontsize=size,
            linespacing=1.1, zorder=6,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.2))


# ─────────────────────────── 1. USE CASE ──────────────────────────────────

def use_case_diagram():
    W, H = 150, 190
    fig, ax = canvas(W, H)

    ax.add_patch(Rectangle((18, 8), 108, 176, fill=False, lw=0.9, zorder=1))
    ax.text(72, 178.5, "СИСТЕМА «StaffSense»", ha="center", va="center",
            fontsize=9.5, fontweight="bold", zorder=5)

    left_x, right_x = 46, 100
    rows = [166, 145, 124, 103, 82, 61, 40, 19]

    left = [
        "Пройти опрос", "Посмотреть свой день", "Создать служебную записку",
        "Запросить отпуск", "Вести проект и задачи", "Разобрать риск сотрудника",
        "Провести встречу 1:1", "Завизировать записку",
    ]
    right = [
        "Смотреть сводку по компании", "Смотреть стоимость под риском",
        "Провести кандидата", "Подписать документ", "Вести табель",
        "Начислить отпуск", "Пересчитать прогноз", "Управлять пользователями",
    ]

    cases = {}
    for x, items in ((left_x, left), (right_x, right)):
        for y, text in zip(rows, items):
            lines = wrap(text, 22)
            h = 15 if len(lines) > 1 else 9.5
            ax.add_patch(Ellipse((x, y), 48, h, facecolor="white",
                                 edgecolor="black", lw=0.9, zorder=2))
            ax.text(x, y, "\n".join(lines), ha="center", va="center",
                    fontsize=8.2, linespacing=1.08, zorder=5)
            cases[text] = (x, y, (24, h / 2))

    left_actors = [
        ("Сотрудник", 10, 134.5, [left[0], left[1], left[2], left[3]]),
        ("Руководитель\n(PM)", 10, 50.5, [left[4], left[5], left[6], left[7]]),
    ]
    right_actors = [
        ("Руководство\n(EXEC)", 139, 155.5, [right[0], right[1]]),
        ("Кадровик\n(HR)", 139, 92.5, [right[2], right[3], right[4], right[5]]),
        ("Администратор", 139, 29.5, [right[6], right[7]]),
    ]

    for label, x, y, targets in left_actors:
        actor(ax, x, y, label)
        for name in targets:
            cx, cy, semi = cases[name]
            # целимся в левую точку овала: иначе пологая дуга срезает соседний
            dashed(ax, [(x + 5.0, y + 1.4), (cx - semi[0], cy)])

    for label, x, y, targets in right_actors:
        actor(ax, x, y, label)
        for name in targets:
            cx, cy, semi = cases[name]
            dashed(ax, [(x - 5.0, y + 1.4), (cx + semi[0], cy)])

    links = [
        (right[0], right[1], "«включить»"),
        (right[2], right[3], "«включить»"),
        (left[6], left[5], "«расширить»"),
    ]
    for src, dst, caption in links:
        sx, sy, ss = cases[src]
        dx, dy, ds = cases[dst]
        start = ellipse_edge((sx, sy), ss, (dx, dy))
        end = ellipse_edge((dx, dy), ds, (sx, sy))
        dashed(ax, [start, end])
        ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2,
                caption, ha="center", va="center", fontsize=8, style="italic",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.0), zorder=6)

    return save(fig, "usecase.png")


# ────────────────────────── 2. КЛАССЫ ─────────────────────────────────────

def class_box(ax, cx, cy, name, attrs, methods, width=40):
    header, line, pad = 8.0, 4.3, 2.0
    height = header + line * (len(attrs) + len(methods)) + pad * 2
    top = cy + height / 2
    left = cx - width / 2
    ax.add_patch(Rectangle((left, top - height), width, height, facecolor="white",
                           edgecolor="black", lw=0.9, zorder=3))
    ax.text(cx, top - header / 2, name, ha="center", va="center",
            fontsize=8.4, fontweight="bold", zorder=5)
    sep = top - header
    ax.plot([left, left + width], [sep, sep], color="black", lw=0.8, zorder=4)
    y = sep - pad
    for attr in attrs:
        ax.text(left + 2.2, y - line / 2 + 0.6, attr, ha="left", va="center",
                fontsize=8, zorder=5)
        y -= line
    if methods:
        ax.plot([left, left + width], [y, y], color="black", lw=0.8, zorder=4)
        y -= pad
        for method in methods:
            ax.text(left + 2.2, y - line / 2 + 0.6, method, ha="left", va="center",
                    fontsize=8, zorder=5)
            y -= line
    return {"cx": cx, "cy": cy, "top": top, "bottom": top - height,
            "left": left, "right": left + width}


def mult(ax, x, y, text):
    ax.text(x, y, text, ha="center", va="center", fontsize=8, zorder=6,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.5))


def class_diagram():
    W, H, y0 = 150, 182, 12
    fig, ax = canvas(W, H, y0=y0)

    b = {}
    b["User"] = class_box(
        ax, 32, 158, "User",
        ["− id: Long", "− fullName: String", "− role: Role",
         "− department: String", "− salary: BigDecimal"],
        ["+ getAuthorities()", "+ isEnabled(): boolean"])

    b["ServiceMemo"] = class_box(
        ax, 32, 104, "ServiceMemo",
        ["− user: User", "− memoType: MemoType", "− status: MemoStatus",
         "− startDate: LocalDate", "− endDate: LocalDate"],
        ["+ getDaysCount(): long", "+ isEditable(): boolean"])

    b["Notification"] = class_box(
        ax, 32, 46, "Notification",
        ["− user: User", "− type: NotificationType",
         "− title: String", "− readAt: LocalDateTime"],
        ["+ getCreatedAt()"])

    b["Project"] = class_box(
        ax, 80, 168, "Project",
        ["− name: String", "− ownerPm: User",
         "− createdAt: LocalDateTime"],
        ["+ getOwnerPm(): User"])

    b["Task"] = class_box(
        ax, 80, 124, "Task",
        ["− project: Project", "− assignee: User", "− title: String",
         "− status: TaskStatus", "− dueDate: LocalDate"],
        ["+ getAssignee(): User"])

    b["KpiRecord"] = class_box(
        ax, 80, 80, "KpiRecord",
        ["− user: User", "− periodEnd: LocalDate",
         "− kpiScore: Double", "− computedAt: LocalDateTime"],
        ["+ getKpiScore(): Double"])

    b["AttritionPrediction"] = class_box(
        ax, 80, 34, "AttritionPrediction",
        ["− user: User", "− computedAt: LocalDateTime",
         "− riskScore: Double", "− riskLevel: RiskLevel",
         "− featuresSnapshotJson: String"],
        ["+ getRiskScore(): Double"])

    b["Document"] = class_box(
        ax, 128, 168, "Document",
        ["− regNumber: String", "− docType: DocumentType",
         "− author: User", "− status: DocumentStatus",
         "− dueAt: LocalDateTime"],
        ["+ getRegNumber(): String"])

    b["DocumentSignature"] = class_box(
        ax, 128, 122, "DocumentSignature",
        ["− document: Document", "− signer: User",
         "− decision: SignatureDecision", "− signedAt: LocalDateTime"],
        ["+ getDecision()"])

    b["Vacancy"] = class_box(
        ax, 128, 76, "Vacancy",
        ["− title: String", "− status: VacancyStatus",
         "− openings: Integer", "− createdBy: User"],
        ["+ getStatus()"])

    b["Candidate"] = class_box(
        ax, 128, 30, "Candidate",
        ["− vacancy: Vacancy", "− fullName: String",
         "− stage: CandidateStage", "− appliedAt: LocalDateTime"],
        ["+ getStage()"])

    # User — Project (ответственный руководитель)
    dashed(ax, [(52, 172), (60, 168)])
    mult(ax, 54.5, 172.8, "1")
    mult(ax, 56.5, 165.5, "0..*")

    # User — Task (исполнитель)
    dashed(ax, [(52, 164), (60, 138)])
    mult(ax, 53.0, 158.0, "1")
    mult(ax, 57.5, 134.5, "0..*")

    # Project — Task
    dashed(ax, [(80, b["Project"]["bottom"]), (80, b["Task"]["top"])])
    mult(ax, 84.5, b["Project"]["bottom"] - 3.2, "1")
    mult(ax, 84.5, b["Task"]["top"] + 3.2, "0..*")

    # User — KpiRecord
    dashed(ax, [(52, 156), (60, 84)])
    mult(ax, 53.0, 136.0, "1")
    mult(ax, 58.0, 89.0, "0..*")

    # User — AttritionPrediction
    dashed(ax, [(52, 148), (60, 38)])
    mult(ax, 53.0, 117.0, "1")
    mult(ax, 58.0, 43.0, "0..*")

    # User — ServiceMemo (вертикально вниз)
    dashed(ax, [(32, b["User"]["bottom"]), (32, b["ServiceMemo"]["top"])])
    mult(ax, 37.5, b["User"]["bottom"] - 3.0, "1")
    mult(ax, 39.0, b["ServiceMemo"]["top"] + 3.0, "0..*")

    # User — Notification (обход по левому полю)
    dashed(ax, [(12, 148), (4, 148), (4, 46), (12, 46)])
    mult(ax, 7.5, 151.5, "1")
    mult(ax, 7.5, 41.5, "0..*")

    # User — Document (автор), обход сверху
    dashed(ax, [(52, 174), (56, 174), (56, 187), (104, 187), (104, 181), (108, 181)])
    mult(ax, 54.5, 177.5, "1")
    mult(ax, 105.5, 183.5, "0..*")

    # Document — DocumentSignature
    dashed(ax, [(128, b["Document"]["bottom"]), (128, b["DocumentSignature"]["top"])])
    mult(ax, 122.5, b["Document"]["bottom"] - 3.2, "1")
    mult(ax, 122.5, b["DocumentSignature"]["top"] + 3.2, "0..*")

    # Vacancy — Candidate
    dashed(ax, [(128, b["Vacancy"]["bottom"]), (128, b["Candidate"]["top"])])
    mult(ax, 122.5, b["Vacancy"]["bottom"] - 3.2, "1")
    mult(ax, 122.5, b["Candidate"]["top"] + 3.2, "0..*")

    # самоссылка User.manager
    u = b["User"]
    ax.plot([26, 26, 38, 38], [u["top"], 183.5, 183.5, u["top"]],
            color="black", lw=0.75, ls=(0, (3, 2)), zorder=3)
    ax.add_patch(FancyArrowPatch((38, 183.0), (38, u["top"] + 0.4),
                                 arrowstyle="->", mutation_scale=7, lw=0.75,
                                 color="black", linestyle="solid",
                                 shrinkA=0, shrinkB=0, zorder=4))
    mult(ax, 43.0, 181.2, "0..1")

    return save(fig, "class-diagram.png")


# ─────────────────────── 3. ПОСЛЕДОВАТЕЛЬНОСТЬ ────────────────────────────

def sequence_diagram():
    W, H = 150, 196
    fig, ax = canvas(W, H)

    xs = {"user": 10, "client": 36, "api": 62, "ml": 88, "py": 114, "db": 138}
    top = 192
    head_w = 22

    def head(x, title):
        ax.add_patch(Rectangle((x - head_w / 2, top - 11), head_w, 11,
                               facecolor="white", edgecolor="black", lw=0.9,
                               zorder=5))
        ax.text(x, top - 5.5, title, ha="center", va="center", fontsize=8.1,
                linespacing=1.12, zorder=6)

    # актёр
    ax.add_patch(plt.Circle((xs["user"], top - 1.6), 1.5, fill=False, lw=0.9, zorder=5))
    ax.plot([xs["user"], xs["user"]], [top - 3.1, top - 7.0], color="black", lw=0.9, zorder=5)
    ax.plot([xs["user"] - 2.2, xs["user"] + 2.2], [top - 4.7, top - 4.7],
            color="black", lw=0.9, zorder=5)
    ax.plot([xs["user"], xs["user"] - 1.9], [top - 7.0, top - 10.4], color="black", lw=0.9, zorder=5)
    ax.plot([xs["user"], xs["user"] + 1.9], [top - 7.0, top - 10.4], color="black", lw=0.9, zorder=5)
    ax.text(xs["user"], top - 13.6, "Пользователь", ha="center", va="center", fontsize=8.2)

    head(xs["client"], "Клиент\n(React)")
    head(xs["api"], "RiskApi\nController")
    head(xs["ml"], "AttritionMl\nService")
    head(xs["py"], "ML-сервис\n(FastAPI)")
    head(xs["db"], "PostgreSQL")

    for key, x in xs.items():
        start = top - 14.6 if key == "user" else top - 11
        ax.plot([x, x], [start, 8], color="black", lw=0.55, ls=(0, (2, 2)),
                zorder=1)

    def bar(x, y1, y2):
        ax.add_patch(Rectangle((x - 1.4, y2), 2.8, y1 - y2, facecolor="white",
                               edgecolor="black", lw=0.7, zorder=3))

    def msg(x1, x2, y, text, ret=False):
        style = "->" if ret else "-|>"
        ls = (0, (4, 2)) if ret else "solid"
        ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle=style,
                                     mutation_scale=8, lw=0.9, color="black",
                                     linestyle=ls, shrinkA=0, shrinkB=0, zorder=4))
        ax.text((x1 + x2) / 2, y + 1.6, text, ha="center", va="bottom",
                fontsize=8, linespacing=1.12, zorder=6,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.7))

    def self_msg(x, y, text):
        ax.plot([x, x + 8, x + 8], [y, y, y - 4], color="black", lw=0.9, zorder=4)
        ax.add_patch(FancyArrowPatch((x + 8, y - 4), (x, y - 4), arrowstyle="-|>",
                                     mutation_scale=8, lw=0.9, color="black",
                                     linestyle="solid", shrinkA=0, shrinkB=0, zorder=4))
        ax.text(x + 10, y - 2.0, text, ha="left", va="center", fontsize=8,
                linespacing=1.12, zorder=6,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.6))

    bar(xs["client"], 167, 10)
    bar(xs["api"], 156, 20)
    bar(xs["ml"], 124, 52)
    bar(xs["py"], 92, 81)

    msg(xs["user"], xs["client"], 167, "«Пересчитать прогноз»")
    msg(xs["client"], xs["api"], 156,
        "POST /api/v1/risk/{id}/recompute\napi.recompute(userId)")
    msg(xs["api"], xs["db"], 145, "userRepository.findById(userId)")
    self_msg(xs["api"], 134,
             "teamAccessService.\nrequireCanViewEmployee(viewer, employee)")
    msg(xs["api"], xs["ml"], 124, "mlService.computeAndSave(userId, viewer)")
    msg(xs["ml"], xs["db"], 112,
        "buildRequest(user): 7 признаков\n"
        "(WorkloadRecord, KpiRecord,\nSurveyResponse, OneOnOneMeeting)")

    # фрагмент alt: модель доступна / недоступна
    alt_top, alt_bottom = 108, 64
    alt_left, alt_right = xs["ml"] - 4.5, xs["py"] + 5.5
    ax.add_patch(Rectangle((alt_left, alt_bottom), alt_right - alt_left,
                           alt_top - alt_bottom, fill=False, lw=0.8,
                           ls=(0, (4, 2)), zorder=2))
    ax.add_patch(Rectangle((alt_left, alt_top - 5.5), 7, 5.5, facecolor="white",
                           edgecolor="black", lw=0.7, zorder=3))
    ax.text(alt_left + 3.5, alt_top - 2.75, "alt", ha="center", va="center",
            fontsize=8, zorder=5)
    ax.text(alt_left + 8.5, alt_top - 2.75, "[модель доступна]",
            ha="left", va="center", fontsize=8, zorder=5)

    msg(xs["ml"], xs["py"], 92, "POST /api/v1/predict\nPythonPredictRequest")
    msg(xs["py"], xs["ml"], 81,
        "PythonPredictResponse:\nriskScore, riskLevel, factors", ret=True)

    ax.plot([alt_left, alt_right], [75.5, 75.5], color="black", lw=0.7,
            ls=(0, (4, 2)), zorder=3)
    ax.text(alt_right - 2, 73.2, "[модель недоступна]", ha="right", va="center",
            fontsize=8, zorder=6,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    self_msg(xs["ml"], 69, "fallbackPrediction()")

    msg(xs["ml"], xs["db"], 52,
        "saveResult(): predictionRepository.save(),\n"
        "historyRepository.save()")
    msg(xs["ml"], xs["api"], 41, "AttritionPrediction (saved)", ret=True)
    msg(xs["api"], xs["db"], 30,
        "detail(): findFirstByUserId…,\nriskHistoryService.historyAscending(12)")
    msg(xs["api"], xs["client"], 20, "200 OK RiskApiDtos.Detail", ret=True)
    msg(xs["client"], xs["user"], 10,
        "setDetail(updated);\n«Прогноз пересчитан: N %»", ret=True)

    ax.text(75, 3.8,
            "При недоступном ML-сервисе (ошибка или тайм-аут 2,0 с) вызывается "
            "fallbackPrediction():\nоценка по эвристике и отметка источника "
            "HEURISTIC — пересчёт не прерывается.",
            ha="center", va="center", fontsize=8, style="italic", linespacing=1.25)

    return save(fig, "sequence-risk.png")


if __name__ == "__main__":
    for path in (use_case_diagram(), class_diagram(), sequence_diagram()):
        print(path)
