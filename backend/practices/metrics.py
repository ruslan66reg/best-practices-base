"""Расчёт показателей пилотного потока.

Главная боль заказчика: проценты считают руками и ошибаются
(«140 % вместо 14 %»), а цвет ставят по знаку, хотя снижение запасов — это хорошо.

Правила:
* автор вводит только «было» и «стало»;
* изменение в процентах = (стало - было) / было * 100;
* у каждого показателя есть направление: 'up' (больше — лучше) или 'down' (меньше — лучше);
* цвет (good / bad / neutral) зависит от направления, а не от знака;
* множитель «X 1,15» на слайде = во сколько раз стало лучше
  (для 'up' — стало/было, для 'down' — было/стало).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Optional

UP, DOWN = "up", "down"
SUSPICIOUS_PCT = Decimal(100)  # изменение больше 100 % — повод проверить единицы


@dataclass(frozen=True)
class MetricResult:
    ok: bool
    pct: Optional[Decimal] = None        # изменение, %
    multiplier: Optional[Decimal] = None # во сколько раз стало лучше
    verdict: str = "neutral"             # good | bad | neutral
    warning: str = ""


def to_decimal(value) -> Optional[Decimal]:
    """Принимает 12,5 / '12,5' / '1 200' / 12.5. Пустое или мусор -> None."""
    if value is None:
        return None
    s = str(value).replace(" ", "").replace(" ", "").replace(",", ".")
    if not s:
        return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def calc(before, after, direction: str = UP) -> MetricResult:
    if direction not in (UP, DOWN):
        raise ValueError("direction must be 'up' or 'down'")
    b, a = to_decimal(before), to_decimal(after)
    if b is None or a is None:
        return MetricResult(ok=False, warning="введите числа «было» и «стало»")
    if b == 0:
        return MetricResult(ok=False, warning="«было» = 0, процент не считается")
    if a == 0 and direction == DOWN:
        # снижение до нуля: процент есть (-100 %), а множителя нет
        return MetricResult(ok=True, pct=Decimal(-100), multiplier=None, verdict="good")

    pct = (a - b) / b * 100
    multiplier = a / b if direction == UP else b / a
    if a == b:
        verdict = "neutral"
    elif (a > b) == (direction == UP):
        verdict = "good"
    else:
        verdict = "bad"

    warning = ""
    if b < 0 or a < 0:
        warning = "отрицательное значение — проверьте ввод"
    elif abs(pct) > SUSPICIOUS_PCT:
        warning = "изменение больше 100 % — проверьте единицы измерения"
    return MetricResult(ok=True, pct=pct, multiplier=multiplier, verdict=verdict, warning=warning)


def fmt_pct(pct: Decimal) -> str:
    """+14,6% / -66,7%"""
    q = pct.quantize(Decimal("0.1"))
    sign = "+" if q > 0 else ""
    return f"{sign}{q}%".replace(".", ",")


def fmt_mult(m: Decimal) -> str:
    """1,15"""
    return str(m.quantize(Decimal("0.01"))).replace(".", ",")
