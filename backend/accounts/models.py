from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class Organization(models.Model):
    name = models.CharField("Организация", max_length=255)
    inn = models.CharField("ИНН", max_length=12, blank=True)

    class Meta:
        verbose_name = "организация"
        verbose_name_plural = "организации"

    def __str__(self):
        return self.name


class User(AbstractUser):
    """Вход по почте. Гость = неавторизованный пользователь, отдельной роли не нужно."""

    class Role(models.TextChoices):
        PARTNER = "partner", "Партнёр"
        AUTHOR = "author", "Автор"
        ADMIN = "admin", "Администратор"

    email = models.EmailField("Почта", unique=True)
    full_name = models.CharField("ФИО", max_length=255, blank=True)
    role = models.CharField("Роль", max_length=16, choices=Role.choices, default=Role.PARTNER)
    organization = models.ForeignKey(Organization, null=True, blank=True, on_delete=models.SET_NULL)
    is_approved = models.BooleanField("Партнёр подтверждён", default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def __str__(self):
        return self.full_name or self.email


class PartnerRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Ждёт подтверждения"
        APPROVED = "approved", "Подтверждена"
        REJECTED = "rejected", "Отклонена"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="partner_request")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "заявка партнёра"
        verbose_name_plural = "заявки партнёров"
