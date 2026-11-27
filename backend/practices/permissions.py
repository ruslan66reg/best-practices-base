"""Роли и права (см. docs/Матрица_прав.md).

Гость — неавторизованный. Партнёр видит закрытую часть только после подтверждения администратором.
"""
from rest_framework.permissions import BasePermission


def _role(user):
    return getattr(user, "role", "") if user is not None and user.is_authenticated else ""


def is_admin(user) -> bool:
    return bool(user is not None and user.is_authenticated and (user.is_superuser or _role(user) == "admin"))


def is_author(user) -> bool:
    return is_admin(user) or _role(user) == "author"


def is_partner(user) -> bool:
    return _role(user) == "partner" and bool(getattr(user, "is_approved", False))


def can_see_closed(user) -> bool:
    """Мероприятия, предприятие, файлы."""
    return is_partner(user) or is_author(user)


def is_owner(user, practice) -> bool:
    return user is not None and user.is_authenticated and practice.author_id == user.id


def can_see_confidential(user, practice) -> bool:
    return is_admin(user) or is_owner(user, practice)


class IsAuthorRole(BasePermission):
    message = "Действие доступно авторам и администратору"

    def has_permission(self, request, view):
        return is_author(request.user)


class IsAdminRole(BasePermission):
    message = "Действие доступно только администратору"

    def has_permission(self, request, view):
        return is_admin(request.user)


class ReadAnyWriteAdmin(BasePermission):
    """Справочники: смотреть может любой, менять — только администратор (требование 16)."""
    message = "Справочники изменяет только администратор"

    def has_permission(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return is_admin(request.user)
