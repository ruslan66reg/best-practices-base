"""Экспорт карточек практик в PPTX в стиле слайда заказчика.

Работает без интернета, нужна только библиотека python-pptx:
    pip install python-pptx
    python pptx_export.py sample_practices.json portfolio.pptx

В рабочей версии эту функцию вызывает эндпоинт
GET /api/v1/practices/{id}/slide/ и POST /api/v1/portfolio/export.
Когда заказчик пришлёт свой шаблон, его можно подложить как основу:
Presentation("template.pptx") вместо Presentation().
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

try:
    from .metrics import calc, fmt_mult, fmt_pct, to_decimal
except ImportError:  # запуск как отдельного скрипта
    from metrics import calc, fmt_mult, fmt_pct, to_decimal

NAVY = RGBColor(0x0B, 0x2A, 0x5B)
BLUE = RGBColor(0x1F, 0x5F, 0xBF)
GREEN = RGBColor(0x1E, 0x9E, 0x5A)
RED = RGBColor(0xD2, 0x3C, 0x3C)
GREY = RGBColor(0x8A, 0x94, 0xA6)
BAR_GREY = RGBColor(0xB8, 0xC2, 0xD3)
LIGHT = RGBColor(0xEE, 0xF3, 0xFB)
TEXT = RGBColor(0x33, 0x33, 0x33)
FONT = "Arial"
VERDICT_COLOR = {"good": GREEN, "bad": RED, "neutral": GREY}


def _text(slide, x, y, w, h, text, size=11, bold=False, color=TEXT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size, r.font.bold, r.font.name = Pt(size), bold, FONT
    r.font.color.rgb = color
    return box


def _rect(slide, x, y, w, h, fill, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
    shp.shadow.inherit = False
    return shp


def _key_multiplier(metrics):
    candidates = [m for m in metrics if m.get("key")] + [m for m in metrics if m.get("direction") == "up"]
    for m in candidates:
        r = calc(m["before"], m["after"], m.get("direction", "up"))
        if r.ok and r.multiplier:
            return r.multiplier
    return None


def add_practice_slide(prs: Presentation, p: dict) -> None:
    s = prs.slides.add_slide(prs.slide_layouts[6])  # пустой макет
    # шапка
    _rect(s, 0, 0, 13.333, 0.75, NAVY)
    _text(s, 0.4, 0.12, 10.5, 0.5, "Примеры вскрытия резервов производительности", 20, True, RGBColor(255, 255, 255))
    _text(s, 11.4, 0.12, 1.55, 0.5, "БП", 18, True, RGBColor(255, 255, 255), PP_ALIGN.RIGHT)
    # отрасль и поток
    _text(s, 0.4, 0.88, 12.5, 0.33, f"Отрасль: {p.get('industry') or '—'}", 12)
    _text(s, 0.4, 1.22, 12.5, 0.33, f"Пилотный поток: {p.get('flow') or '—'}", 12)
    line = s.shapes.add_connector(1, Inches(0.4), Inches(1.68), Inches(12.9), Inches(1.68))
    line.line.color.rgb = RGBColor(0xC9, 0xD3, 0xE3)
    # заголовки колонок
    for title, x in (("Основной результат", 0.4), ("Основные мероприятия", 4.55), ("Показатели пилотного потока", 8.9)):
        _text(s, x, 1.8, 4.1, 0.35, title, 13, True, NAVY)
    # колонка 1: результат, фото, множитель
    _text(s, 0.4, 2.15, 3.9, 1.1, p.get("result", ""), 11)
    image = p.get("image_path")
    if image and Path(image).exists():
        s.shapes.add_picture(image, Inches(0.4), Inches(3.35), Inches(3.9), Inches(2.3))
    else:
        _rect(s, 0.4, 3.35, 3.9, 2.3, LIGHT, RGBColor(0xC9, 0xD3, 0xE3))
        _text(s, 0.4, 3.35, 3.9, 2.3, "Фото не предоставляется" if p.get("confidential") else "Фото потока",
              12, color=GREY, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    km = _key_multiplier(p.get("metrics", []))
    if km:
        _text(s, 0.4, 5.8, 3.9, 0.8, f"X {fmt_mult(km)}", 30, True, BLUE)
    # колонка 2: мероприятия нумерованным списком
    box = s.shapes.add_textbox(Inches(4.55), Inches(2.15), Inches(4.1), Inches(4.6))
    tf = box.text_frame
    tf.word_wrap = True
    for i, a in enumerate(p.get("activities", []), 1):
        para = tf.paragraphs[0] if i == 1 else tf.add_paragraph()
        para.space_after = Pt(4)
        r = para.add_run()
        r.text = f"{i}. {a}"
        r.font.size, r.font.name = Pt(11), FONT
        r.font.color.rgb = TEXT
    # колонка 3: до трёх показателей «было/стало» столбиками
    for i, m in enumerate(p.get("metrics", [])[:3]):
        y = 2.2 + i * 1.55
        unit = f", {m['unit']}" if m.get("unit") else ""
        _text(s, 8.9, y, 4.1, 0.3, f"{m['name']}{unit}", 11, True)
        r = calc(m["before"], m["after"], m.get("direction", "up"))
        if not r.ok:
            _text(s, 8.9, y + 0.35, 4, 0.3, "нет данных", 9, color=GREY)
            continue
        b, a = abs(to_decimal(m["before"])), abs(to_decimal(m["after"]))
        mx = max(b, a) or 1
        H, base = 0.6, y + 1.25
        hb = max(0.05, float(b / mx) * H)
        ha = max(0.05, float(a / mx) * H)
        _rect(s, 9.0, base - hb, 0.9, hb, BAR_GREY)
        _rect(s, 11.3, base - ha, 0.9, ha, BLUE)
        _text(s, 8.8, base - hb - 0.27, 1.3, 0.24, m["before"], 9, align=PP_ALIGN.CENTER)
        _text(s, 11.1, base - ha - 0.27, 1.3, 0.24, m["after"], 9, align=PP_ALIGN.CENTER)
        _text(s, 8.8, base + 0.02, 1.3, 0.22, "Было", 9, color=GREY, align=PP_ALIGN.CENTER)
        _text(s, 11.1, base + 0.02, 1.3, 0.22, "Стало", 9, color=GREY, align=PP_ALIGN.CENTER)
        _text(s, 9.95, base - 0.5, 1.3, 0.35, fmt_pct(r.pct), 13, True, VERDICT_COLOR[r.verdict], PP_ALIGN.CENTER)
    footer = "Данные обезличены по требованию предприятия" if p.get("confidential") else p.get("company", "")
    if p.get("year"):
        footer = f"{footer} · {p['year']}" if footer else str(p["year"])
    _text(s, 0.4, 7.0, 8, 0.3, footer, 9, color=GREY)


def build_portfolio(practices: list[dict], out):
    """out — путь к файлу или file-like объект (BytesIO для HTTP-ответа)."""
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)  # 16:9
    for p in practices:
        add_practice_slide(prs, p)
    prs.save(out)
    return out


def _num(d) -> str:
    """Decimal('8.0200') -> '8,02'; Decimal('69863.0000') -> '69863'."""
    return format(d.normalize(), "f").replace(".", ",")


def practice_to_dict(practice) -> dict:
    """Модель Practice -> словарь для add_practice_slide."""
    image = None
    if practice.image and not practice.confidential:
        try:
            image = practice.image.path
        except (ValueError, NotImplementedError):
            image = None
    return {
        "title": practice.title,
        "industry": practice.industry.name if practice.industry_id else "",
        "flow": practice.flow,
        "company": "" if practice.confidential else practice.company,
        "confidential": practice.confidential,
        "year": practice.year,
        "result": practice.result,
        "image_path": image,
        "activities": [a.text for a in practice.activities.all()],
        "metrics": [{"name": m.name, "unit": m.unit, "before": _num(m.before), "after": _num(m.after),
                     "direction": m.direction, "key": m.is_key} for m in practice.metrics.all()],
    }


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "sample_practices.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "portfolio.pptx"
    data = json.loads(Path(src).read_text(encoding="utf-8"))
    print("Готово:", build_portfolio(data, out))
