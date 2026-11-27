"""Демо-данные: справочники, три пользователя, опубликованные практики.

python manage.py seed_demo
Пароли — только для локальной разработки, на стенде заменить.
"""
import json
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Organization, User
from practices.metrics import to_decimal
from practices.models import Activity, Industry, Metric, Practice, Process, Tool

INDUSTRIES = ["Металлообработка", "Строительные материалы", "Машиностроение", "Пищевая промышленность",
              "Деревообработка", "Химическая промышленность", "ОПК"]
PROCESSES = ["Производство", "Сборка", "Механообработка", "Логистика и склад", "Офисные процессы"]
TOOLS = ["5S", "Стандартизированная работа", "SMED", "Картирование потока", "Канбан", "TPM",
         "Визуальный менеджмент", "Почасовой анализ", "Кайдзен"]
DEMO_PASSWORD = "demo-pass-2026"


class Command(BaseCommand):
    help = "Заполнить базу демо-данными"

    @transaction.atomic
    def handle(self, *args, **options):
        for n in INDUSTRIES:
            Industry.objects.get_or_create(name=n)
        for n in PROCESSES:
            Process.objects.get_or_create(name=n)
        for n in TOOLS:
            Tool.objects.get_or_create(name=n)

        def user(email, role, **extra):
            u, created = User.objects.get_or_create(email=email, defaults={"username": email, "role": role, **extra})
            if created:
                u.set_password(DEMO_PASSWORD)
                u.save()
            return u

        user("admin@demo.local", User.Role.ADMIN, full_name="Администратор базы", is_staff=True, is_superuser=True)
        author = user("author@demo.local", User.Role.AUTHOR, full_name="Иванов И. (автор)")
        org, _ = Organization.objects.get_or_create(name="АО «Завод металлоконструкций» (демо)")
        user("partner@demo.local", User.Role.PARTNER, full_name="Партнёр (демо)", organization=org, is_approved=True)

        data = json.loads((Path(__file__).resolve().parents[2] / "fixtures" / "sample_practices.json").read_text("utf-8"))
        created = 0
        for item in data:
            if Practice.objects.filter(title=item["title"]).exists():
                continue
            p = Practice.objects.create(
                title=item["title"], industry=Industry.objects.get(name=item["industry"]), flow=item["flow"],
                company=item.get("company", ""), confidential=item.get("confidential", False), year=item.get("year"),
                result=item["result"], author=author, status=Practice.Status.PUBLISHED,
            )
            for i, text in enumerate(item.get("activities", [])):
                Activity.objects.create(practice=p, position=i, text=text)
            for i, m in enumerate(item.get("metrics", [])):
                Metric.objects.create(practice=p, position=i, name=m["name"], unit=m.get("unit", ""),
                                      before=to_decimal(m["before"]) or Decimal(0),
                                      after=to_decimal(m["after"]) or Decimal(0),
                                      direction=m.get("direction", "up"), is_key=m.get("key", False))
            created += 1
        self.stdout.write(self.style.SUCCESS(
            f"Готово: практик добавлено {created}. Вход: admin@demo.local / author@demo.local / partner@demo.local, "
            f"пароль {DEMO_PASSWORD}"))
