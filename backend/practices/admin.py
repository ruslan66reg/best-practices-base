from django.contrib import admin

from .models import Activity, Attachment, Industry, Metric, Practice, Process, StatusHistory, Tool

admin.site.site_header = "База стандартов и лучших практик — администрирование"


class MetricInline(admin.TabularInline):
    model = Metric
    extra = 0
    readonly_fields = ("pct", "multiplier", "verdict")


class ActivityInline(admin.TabularInline):
    model = Activity
    extra = 0


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0


class HistoryInline(admin.TabularInline):
    model = StatusHistory
    extra = 0
    readonly_fields = ("from_status", "to_status", "comment", "user", "at")
    can_delete = False


@admin.register(Practice)
class PracticeAdmin(admin.ModelAdmin):
    list_display = ("title", "industry", "status", "author", "confidential", "updated_at")
    list_filter = ("status", "industry", "confidential", "year")
    search_fields = ("title", "flow", "result")
    filter_horizontal = ("tools",)
    inlines = [MetricInline, ActivityInline, AttachmentInline, HistoryInline]


admin.site.register(Industry)
admin.site.register(Process)
admin.site.register(Tool)
