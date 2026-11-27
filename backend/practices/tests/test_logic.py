"""Тесты бизнес-логики без базы данных: расчёт показателей и проверки перед модерацией.

Запуск без Django:   cd backend && python -m unittest practices.tests.test_logic
Запуск через Django: python manage.py test
"""
import unittest
from decimal import Decimal

from practices.checks import auto_check, submit_errors
from practices.metrics import calc, fmt_mult, fmt_pct


class MetricsTest(unittest.TestCase):
    def test_example_from_customer_slide(self):
        # Слайд из портфеля заказчика: выработка +14,6 %, запасы -66,7 %, ВПП -11,7 %, X 1,15
        out = calc(7, "8,02", "up")
        self.assertEqual(fmt_pct(out.pct), "+14,6%")
        self.assertEqual(fmt_mult(out.multiplier), "1,15")
        self.assertEqual(out.verdict, "good")
        stock = calc(6, 2, "down")
        self.assertEqual(fmt_pct(stock.pct), "-66,7%")
        self.assertEqual(stock.verdict, "good")  # снижение запасов — хорошо
        self.assertEqual(fmt_pct(calc("69 863", "61 697", "down").pct), "-11,7%")

    def test_worse_is_red(self):
        self.assertEqual(calc("4,2", 5, "down").verdict, "bad")
        self.assertEqual(calc(10, 8, "up").verdict, "bad")

    def test_neutral(self):
        self.assertEqual(calc(5, 5, "up").verdict, "neutral")

    def test_suspicious_change_flagged(self):
        out = calc(14, 140, "down")  # «140 % вместо 14 %»
        self.assertTrue(out.ok)
        self.assertIn("больше 100", out.warning)

    def test_bad_input(self):
        self.assertFalse(calc("", 5).ok)
        self.assertFalse(calc("abc", 5).ok)
        self.assertFalse(calc(0, 5).ok)

    def test_down_to_zero(self):
        out = calc(10, 0, "down")
        self.assertEqual(out.pct, Decimal(-100))
        self.assertIsNone(out.multiplier)

    def test_wrong_direction(self):
        with self.assertRaises(ValueError):
            calc(1, 2, "sideways")


class ChecksTest(unittest.TestCase):
    def test_complete_card_has_no_errors(self):
        errs = submit_errors("Практика", True, "Поток", "Результат", ["Мероприятие"], [(7, 8, "up")])
        self.assertEqual(errs, [])

    def test_missing_fields_listed(self):
        errs = submit_errors("", False, " ", "", ["  "], [("", "", "up")])
        self.assertEqual(len(errs), 6)

    def test_auto_check_flags_suspicious_metric(self):
        checks = auto_check([], [(14, 140, "down")], has_image=False, confidential=False)
        self.assertTrue(checks[0]["ok"])
        self.assertFalse(checks[1]["ok"])
        self.assertFalse(checks[2]["ok"])

    def test_confidential_without_photo_is_ok(self):
        checks = auto_check([], [(7, 8, "up")], has_image=False, confidential=True)
        self.assertTrue(all(c["ok"] for c in checks))


if __name__ == "__main__":
    unittest.main()
