from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Organization, PartnerRequest, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("email", "full_name", "role", "is_approved", "organization", "is_active")
    list_filter = ("role", "is_approved", "is_active")
    search_fields = ("email", "full_name")
    ordering = ("email",)
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Роль в модуле", {"fields": ("full_name", "role", "organization", "is_approved")}),
    )


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "inn")
    search_fields = ("name", "inn")


@admin.register(PartnerRequest)
class PartnerRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "status", "created_at", "reviewed_by")
    list_filter = ("status",)
