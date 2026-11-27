from decimal import Decimal

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models

from .metrics import calc

# Закрытые вложения лежат вне MEDIA_ROOT: прямой ссылки нет, только скачивание через API с проверкой прав
def private_storage():
    """Хранилище закрытых файлов.

    Это функция, а не объект: Django записывает в миграцию ссылку на неё,
    а не абсолютный путь. Иначе путь с машины разработчика попадёт в репозиторий
    и проект не поднимется у остальных.
    """
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


class Industry(models.Model):
    name = models.CharField("Отрасль", max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name, verbose_name_plural = "отрасль", "отрасли"

    def __str__(self):
        return self.name


class Process(models.Model):
    name = models.CharField("Процесс", max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name, verbose_name_plural = "процесс", "процессы"

    def __str__(self):
        return self.name


class Tool(models.Model):
    name = models.CharField("Инструмент", max_length=120, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name, verbose_name_plural = "инструмент БП", "инструменты БП"

    def __str__(self):
        return self.name


class Practice(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Черновик"
        REVIEW = "review", "На модерации"
        REWORK = "rework", "На доработке"
        PUBLISHED = "published", "Опубликовано"
        UNPUBLISHED = "unpublished", "Снято с публикации"

    # Разрешённые переходы статусов (конечный автомат)
    TRANSITIONS = {
        "draft": {"review"},
        "review": {"published", "rework"},
        "rework": {"review"},
        "published": {"unpublished"},
        "unpublished": {"review"},
    }

    title = models.CharField("Название", max_length=200)
    industry = models.ForeignKey(Industry, on_delete=models.PROTECT, verbose_name="Отрасль")
    process = models.ForeignKey(Process, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Процесс")
    flow = models.CharField("Пилотный поток", max_length=300)
    company = models.CharField("Предприятие", max_length=255, blank=True)
    confidential = models.BooleanField("Конфиденциально (ОПК)", default=False)
    year = models.PositiveSmallIntegerField("Год", null=True, blank=True)
    result = models.TextField("Основной результат", max_length=600)
    image = models.ImageField("Фото потока", upload_to="practices/", blank=True)
    tools = models.ManyToManyField(Tool, blank=True, verbose_name="Инструменты")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="practices")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    moderator_comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name, verbose_name_plural = "практика", "практики"

    def __str__(self):
        return self.title

    def change_status(self, new_status: str, user, comment: str = "") -> None:
        if new_status not in self.TRANSITIONS.get(self.status, set()):
            raise ValueError(f"Переход «{self.get_status_display()}» → «{self.Status(new_status).label}» запрещён")
        StatusHistory.objects.create(practice=self, from_status=self.status, to_status=new_status,
                                     comment=comment, user=user)
        self.status = new_status
        if new_status == self.Status.REWORK:
            self.moderator_comment = comment
        elif new_status == self.Status.PUBLISHED:
            self.moderator_comment = ""
        self.save(update_fields=["status", "moderator_comment", "updated_at"])


class Metric(models.Model):
    class Direction(models.TextChoices):
        UP = "up", "Больше — лучше"
        DOWN = "down", "Меньше — лучше"

    practice = models.ForeignKey(Practice, on_delete=models.CASCADE, related_name="metrics")
    name = models.CharField("Показатель", max_length=150)
    unit = models.CharField("Ед. изм.", max_length=60, blank=True)
    before = models.DecimalField("Было", max_digits=16, decimal_places=4)
    after = models.DecimalField("Стало", max_digits=16, decimal_places=4)
    direction = models.CharField(max_length=4, choices=Direction.choices, default=Direction.UP)
    is_key = models.BooleanField("Ключевой", default=False)
    position = models.PositiveSmallIntegerField(default=0)
    # Вычисляемые поля — заполняет только сервер (metrics.calc)
    pct = models.DecimalField(max_digits=12, decimal_places=2, null=True, editable=False)
    multiplier = models.DecimalField(max_digits=12, decimal_places=4, null=True, editable=False)
    verdict = models.CharField(max_length=8, default="neutral", editable=False)

    class Meta:
        ordering = ["position"]

    def save(self, *args, **kwargs):
        r = calc(self.before, self.after, self.direction)
        self.pct = r.pct.quantize(Decimal("0.01")) if r.ok and r.pct is not None else None
        self.multiplier = r.multiplier.quantize(Decimal("0.0001")) if r.ok and r.multiplier is not None else None
        self.verdict = r.verdict
        super().save(*args, **kwargs)


class Activity(models.Model):
    practice = models.ForeignKey(Practice, on_delete=models.CASCADE, related_name="activities")
    text = models.TextField("Мероприятие")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position"]


class Attachment(models.Model):
    practice = models.ForeignKey(Practice, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="attachments/", storage=private_storage)
    name = models.CharField(max_length=255)
    size = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)


class StatusHistory(models.Model):
    practice = models.ForeignKey(Practice, on_delete=models.CASCADE, related_name="history")
    from_status = models.CharField(max_length=16)
    to_status = models.CharField(max_length=16)
    comment = models.TextField(blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-at"]
