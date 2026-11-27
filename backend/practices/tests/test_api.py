"""Сквозной сценарий через API: автор → модерация → каталог, разграничение доступа.

Запуск: python manage.py test
"""
from rest_framework.test import APITestCase

from accounts.models import User
from practices.models import Industry, Practice


class PracticeFlowTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.industry = Industry.objects.create(name="Металлообработка")
        cls.author = User.objects.create_user(username="a@x.ru", email="a@x.ru", password="p", role="author")
        cls.admin = User.objects.create_user(username="m@x.ru", email="m@x.ru", password="p", role="admin")
        cls.partner = User.objects.create_user(username="p@x.ru", email="p@x.ru", password="p",
                                               role="partner", is_approved=True)
        cls.pending = User.objects.create_user(username="q@x.ru", email="q@x.ru", password="p",
                                               role="partner", is_approved=False)

    def _create(self):
        self.client.force_authenticate(self.author)
        payload = {
            "title": "Оптимизация потока", "industry": self.industry.id, "flow": "Сборка",
            "company": "Завод", "result": "Выросла выработка",
            "activities": ["Стандартизированная работа"],
            "metrics": [
                {"name": "Выработка", "unit": "шт.", "before": "7", "after": "8.02", "direction": "up", "is_key": True},
                {"name": "Запасы", "unit": "шт.", "before": "6", "after": "2", "direction": "down"},
            ],
        }
        r = self.client.post("/api/v1/practices/", payload, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["id"]

    def test_metrics_calculated_on_server(self):
        pid = self._create()
        r = self.client.get(f"/api/v1/practices/{pid}/")
        m = r.data["metrics"]
        self.assertEqual(m[0]["pct"], "14.57")
        self.assertEqual(m[0]["verdict"], "good")
        self.assertEqual(m[1]["verdict"], "good")  # снижение запасов — зелёное
        self.assertEqual(r.data["key_multiplier"], "1.15")

    def test_full_moderation_flow(self):
        pid = self._create()
        self.assertEqual(self.client.post(f"/api/v1/practices/{pid}/submit/").status_code, 200)
        # автор не может публиковать
        self.assertEqual(self.client.post(f"/api/v1/practices/{pid}/approve/").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f"/api/v1/practices/{pid}/return/", {}, format="json").status_code, 400)
        r = self.client.post(f"/api/v1/practices/{pid}/return/", {"comment": "Добавьте фото"}, format="json")
        self.assertEqual(r.data["status"], "rework")
        self.client.force_authenticate(self.author)
        self.client.post(f"/api/v1/practices/{pid}/submit/")
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f"/api/v1/practices/{pid}/approve/").data["status"], "published")
        self.client.force_authenticate(None)
        r = self.client.get("/api/v1/practices/")
        self.assertEqual(r.data["count"], 1)

    def test_guest_does_not_get_closed_fields(self):
        pid = self._create()
        Practice.objects.filter(pk=pid).update(status="published")
        for user, locked in ((None, True), (self.pending, True), (self.partner, False)):
            self.client.force_authenticate(user)
            r = self.client.get(f"/api/v1/practices/{pid}/")
            self.assertEqual(r.data["locked"], locked)
            self.assertEqual("activities" in r.data, not locked)
            self.assertEqual("company" in r.data, not locked)

    def test_draft_hidden_from_guests(self):
        pid = self._create()
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(f"/api/v1/practices/{pid}/").status_code, 404)

    def test_submit_requires_fields(self):
        self.client.force_authenticate(self.author)
        r = self.client.post("/api/v1/practices/", {"title": "Пусто", "industry": self.industry.id,
                                                     "flow": "", "result": ""}, format="json")
        # flow и result обязательны на уровне модели — сериализатор не даст сохранить пустые
        self.assertEqual(r.status_code, 400)

    def test_portfolio_export_returns_pptx(self):
        pid = self._create()
        Practice.objects.filter(pk=pid).update(status="published")
        r = self.client.post("/api/v1/portfolio/export", {"ids": [pid]}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b"PK"))  # pptx = zip
