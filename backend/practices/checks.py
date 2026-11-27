"""Проверки карточки перед модерацией и автопроверка для модератора.

Чистые функции без Django: принимают уже собранные данные, поэтому тестируются отдельно.
"""
from .metrics import calc


def submit_errors(title, industry_set, flow, result, activities, metrics) -> list[str]:
    """metrics: список (before, after, direction). Возвращает список незаполненных обязательных полей."""
    errors = []
    if not (title or "").strip():
        errors.append("название")
    if not industry_set:
        errors.append("отрасль")
    if not (flow or "").strip():
        errors.append("пилотный поток")
    if not (result or "").strip():
        errors.append("основной результат")
    if not [a for a in activities if (a or "").strip()]:
        errors.append("хотя бы одно мероприятие")
    if not any(calc(b, a, d).ok for b, a, d in metrics):
        errors.append("хотя бы один показатель с «было» и «стало»")
    return errors


def auto_check(errors: list[str], metrics, has_image: bool, confidential: bool) -> list[dict]:
    """То, что видит модератор: ✓ / ⚠ по каждому пункту."""
    warnings = [calc(b, a, d).warning for b, a, d in metrics]
    warnings = [w for w in warnings if w]
    if has_image:
        photo = "Есть фото потока"
    elif confidential:
        photo = "Без фото (конфиденциально)"
    else:
        photo = "Нет фото: слайд будет менее наглядным"
    return [
        {"ok": not errors, "text": "Не заполнено: " + ", ".join(errors) if errors else "Обязательные поля заполнены"},
        {"ok": not warnings, "text": "Подозрительные показатели: " + "; ".join(warnings) if warnings else "Показатели выглядят корректно"},
        {"ok": has_image or confidential, "text": photo},
    ]


def practice_check_args(practice):
    """Собирает аргументы для проверок из модели Practice."""
    metrics = [(m.before, m.after, m.direction) for m in practice.metrics.all()]
    activities = [a.text for a in practice.activities.all()]
    return metrics, activities
