"""Справочники, файлы и заявки партнёров: права и сценарии.

Эти проверки закрывают требования 1, 9, 11, 12, 16 и 24 из ТЗ.
Запуск: python manage.py test
"""
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase

from accounts.models import PartnerRequest, User
from practices.models import Industry, Practice


def tiny_png() -> SimpleUploadedFile:
    """Минимальный валидный PNG 1×1, чтобы не тащить в тесты бинарный файл."""
    data = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06"
        b"\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05"
        b"\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    return SimpleUploadedFile("photo.png", data, content_type="image/png")


class DictionaryPermissionTest(APITestCase):
    """Требование 16: справочники читают все, меняет только администратор."""

    @classmethod
    def setUpTestData(cls):
        cls.industry = Industry.objects.create(name="Металлообработка")
        cls.admin = User.objects.create_user(username="m@x.ru", email="m@x.ru", password="p", role="admin")
        cls.author = User.objects.create_user(username="a@x.ru", email="a@x.ru", password="p", role="author")

    def test_guest_can_read(self):
        res = self.client.get("/api/v1/industries/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)

    def test_guest_cannot_create(self):
        res = self.client.post("/api/v1/industries/", {"name": "Приборостроение"})
        self.assertIn(res.status_code, (401, 403))

    def test_author_cannot_create(self):
        self.client.force_authenticate(self.author)
        res = self.client.post("/api/v1/industries/", {"name": "Приборостроение"})
        self.assertEqual(res.status_code, 403)

    def test_admin_creates_renames_and_deletes(self):
        self.client.force_authenticate(self.admin)
        created = self.client.post("/api/v1/industries/", {"name": "Приборостроение"})
        self.assertEqual(created.status_code, 201)
        pk = created.data["id"]

        renamed = self.client.patch(f"/api/v1/industries/{pk}/", {"name": "Приборостроение и электроника"})
        self.assertEqual(renamed.status_code, 200)
        self.assertEqual(renamed.data["name"], "Приборостроение и электроника")

        deleted = self.client.delete(f"/api/v1/industries/{pk}/")
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Industry.objects.filter(pk=pk).exists())


class AttachmentAccessTest(APITestCase):
    """Требования 1, 9 и 24: файлы грузит автор, качает партнёр, гостю отказ."""

    @classmethod
    def setUpTestData(cls):
        cls.industry = Industry.objects.create(name="Металлообработка")
        cls.author = User.objects.create_user(username="a@x.ru", email="a@x.ru", password="p", role="author")
        cls.admin = User.objects.create_user(username="m@x.ru", email="m@x.ru", password="p", role="admin")
        cls.partner = User.objects.create_user(username="p@x.ru", email="p@x.ru", password="p",
                                               role="partner", is_approved=True)

    def _draft(self) -> int:
        self.client.force_authenticate(self.author)
        res = self.client.post("/api/v1/practices/", {
            "title": "Проверка вложений", "industry": self.industry.id, "flow": "Участок",
            "result": "Результат", "activities": ["Шаг"],
            "metrics": [{"name": "Время", "unit": "ч", "before": "10", "after": "8",
                         "direction": "down", "is_key": True}],
        }, format="json")
        self.assertEqual(res.status_code, 201, res.data)
        return res.data["id"]

    def test_upload_and_download_by_role(self):
        pid = self._draft()

        uploaded = self.client.post(f"/api/v1/practices/{pid}/attachments/",
                                    {"file": SimpleUploadedFile("doc.txt", b"demo", content_type="text/plain")},
                                    format="multipart")
        self.assertEqual(uploaded.status_code, 201, uploaded.data)
        att_id = uploaded.data["id"]

        photo = self.client.post(f"/api/v1/practices/{pid}/image/", {"image": tiny_png()}, format="multipart")
        self.assertEqual(photo.status_code, 200, photo.data)

        # публикуем, иначе карточки для партнёра ещё не существует
        self.client.post(f"/api/v1/practices/{pid}/submit/")
        self.client.force_authenticate(self.admin)
        self.client.post(f"/api/v1/practices/{pid}/approve/")

        self.client.force_authenticate(self.partner)
        ok = self.client.get(f"/api/v1/attachments/{att_id}/download")
        self.assertEqual(ok.status_code, 200)

        self.client.force_authenticate(None)
        denied = self.client.get(f"/api/v1/attachments/{att_id}/download")
        self.assertIn(denied.status_code, (401, 403))

    def test_published_card_is_not_editable(self):
        pid = self._draft()
        self.client.post(f"/api/v1/practices/{pid}/submit/")
        self.client.force_authenticate(self.admin)
        self.client.post(f"/api/v1/practices/{pid}/approve/")

        self.client.force_authenticate(self.author)
        res = self.client.post(f"/api/v1/practices/{pid}/attachments/",
                               {"file": SimpleUploadedFile("late.txt", b"x", content_type="text/plain")},
                               format="multipart")
        # опубликованную карточку правит только администратор: сервер отвечает отказом в доступе
        self.assertEqual(res.status_code, 403)
        self.assertIn("Черновик", str(res.data))


class PartnerRequestTest(APITestCase):
    """Требования 11 и 12: самостоятельная регистрация и подтверждение администратором."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username="m@x.ru", email="m@x.ru", password="p", role="admin")

    def test_guest_registers_and_waits_for_approval(self):
        res = self.client.post("/api/v1/partners/register", {
            "organization": "ООО «Завод»", "inn": "6658123456",
            "full_name": "Петров П. П.", "email": "zavod@example.com",
            "password": "Zavod-pass-2026",
        }, format="json")
        self.assertEqual(res.status_code, 201, res.data)

        user = User.objects.get(email="zavod@example.com")
        self.assertEqual(user.role, "partner")
        self.assertFalse(user.is_approved, "до подтверждения закрытая часть должна быть недоступна")
        self.assertTrue(PartnerRequest.objects.filter(user=user, status="pending").exists())

    def test_duplicate_email_is_rejected(self):
        payload = {"organization": "ООО «Завод»", "email": "zavod@example.com", "password": "Zavod-pass-2026"}
        self.client.post("/api/v1/partners/register", payload, format="json")
        again = self.client.post("/api/v1/partners/register", payload, format="json")
        self.assertEqual(again.status_code, 400)

    def test_admin_approves_request(self):
        self.client.post("/api/v1/partners/register", {
            "organization": "ООО «Завод»", "email": "zavod@example.com", "password": "Zavod-pass-2026",
        }, format="json")
        req = PartnerRequest.objects.get()

        self.client.force_authenticate(self.admin)
        res = self.client.post(f"/api/v1/partners/requests/{req.id}/approve/")
        self.assertEqual(res.status_code, 200, res.data)

        req.refresh_from_db()
        req.user.refresh_from_db()
        self.assertEqual(req.status, "approved")
        self.assertTrue(req.user.is_approved)

    def test_author_cannot_see_requests(self):
        author = User.objects.create_user(username="a@x.ru", email="a@x.ru", password="p", role="author")
        self.client.force_authenticate(author)
        res = self.client.get("/api/v1/partners/requests/")
        self.assertEqual(res.status_code, 403)
