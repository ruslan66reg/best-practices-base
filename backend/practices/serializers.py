from decimal import Decimal

from django.db import transaction
from django.urls import reverse
from rest_framework import serializers

from .metrics import calc
from .models import Activity, Attachment, Industry, Metric, Practice, Process, StatusHistory, Tool
from .permissions import can_see_closed, can_see_confidential, is_admin, is_owner


class IndustrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Industry
        fields = ["id", "name"]


class ProcessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Process
        fields = ["id", "name"]


class ToolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tool
        fields = ["id", "name"]


class MetricSerializer(serializers.ModelSerializer):
    warning = serializers.SerializerMethodField()

    class Meta:
        model = Metric
        fields = ["name", "unit", "before", "after", "direction", "is_key", "pct", "multiplier", "verdict", "warning"]

    def get_warning(self, obj):
        return calc(obj.before, obj.after, obj.direction).warning


class AttachmentSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = Attachment
        fields = ["id", "name", "size", "url"]

    def get_url(self, obj):
        return reverse("attachment-download", args=[obj.pk])


class StatusHistorySerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField()

    class Meta:
        model = StatusHistory
        fields = ["from_status", "to_status", "comment", "user", "at"]


class PracticeReadSerializer(serializers.ModelSerializer):
    """Одна схема для всех ролей: лишние поля вырезаются в to_representation, а не прячутся на фронте."""
    CLOSED_FIELDS = ("activities", "attachments", "company")
    STAFF_FIELDS = ("author", "status", "moderator_comment", "created_at", "updated_at")

    industry = serializers.StringRelatedField()
    process = serializers.StringRelatedField()
    tools = serializers.StringRelatedField(many=True)
    metrics = MetricSerializer(many=True, read_only=True)
    activities = serializers.SerializerMethodField()
    attachments = AttachmentSerializer(many=True, read_only=True)
    author = serializers.StringRelatedField()
    key_multiplier = serializers.SerializerMethodField()
    locked = serializers.SerializerMethodField()

    class Meta:
        model = Practice
        fields = ["id", "title", "industry", "process", "flow", "year", "result", "image", "confidential",
                  "tools", "metrics", "key_multiplier", "activities", "company", "attachments",
                  "author", "status", "moderator_comment", "created_at", "updated_at", "locked"]

    def _user(self):
        request = self.context.get("request")
        return getattr(request, "user", None)

    def get_activities(self, obj):
        return [a.text for a in obj.activities.all()]

    def get_key_multiplier(self, obj):
        metrics = list(obj.metrics.all())
        for m in [m for m in metrics if m.is_key] + [m for m in metrics if m.direction == "up"]:
            if m.multiplier:
                return str(m.multiplier.quantize(Decimal("0.01")))
        return None

    def get_locked(self, obj):
        return not can_see_closed(self._user())

    def to_representation(self, obj):
        data = super().to_representation(obj)
        user = self._user()
        if not can_see_closed(user):
            for key in self.CLOSED_FIELDS:
                data.pop(key, None)
        if obj.confidential and not can_see_confidential(user, obj):
            data["image"] = None
            if "company" in data:
                data["company"] = None
        if not (is_admin(user) or is_owner(user, obj)):
            for key in self.STAFF_FIELDS:
                data.pop(key, None)
        return data


class MetricWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Metric
        fields = ["name", "unit", "before", "after", "direction", "is_key"]


class PracticeWriteSerializer(serializers.ModelSerializer):
    metrics = MetricWriteSerializer(many=True, required=False)
    activities = serializers.ListField(child=serializers.CharField(max_length=1000, allow_blank=True), required=False)
    tools = serializers.PrimaryKeyRelatedField(queryset=Tool.objects.all(), many=True, required=False)

    class Meta:
        model = Practice
        fields = ["id", "title", "industry", "process", "flow", "company", "confidential", "year", "result",
                  "tools", "metrics", "activities"]

    def validate_metrics(self, value):
        if len(value) > 6:
            raise serializers.ValidationError("Не больше 6 показателей")
        return value

    @staticmethod
    def _save_nested(practice, metrics, activities):
        if metrics is not None:
            practice.metrics.all().delete()
            for i, m in enumerate(metrics):
                Metric.objects.create(practice=practice, position=i, **m)  # save() считает %, множитель, цвет
        if activities is not None:
            practice.activities.all().delete()
            texts = [a.strip() for a in activities if a and a.strip()]
            for i, text in enumerate(texts):
                Activity.objects.create(practice=practice, position=i, text=text)

    @transaction.atomic
    def create(self, validated):
        metrics = validated.pop("metrics", None)
        activities = validated.pop("activities", None)
        tools = validated.pop("tools", None)
        practice = Practice.objects.create(**validated)
        if tools is not None:
            practice.tools.set(tools)
        self._save_nested(practice, metrics, activities)
        return practice

    @transaction.atomic
    def update(self, instance, validated):
        metrics = validated.pop("metrics", None)
        activities = validated.pop("activities", None)
        tools = validated.pop("tools", None)
        for key, value in validated.items():
            setattr(instance, key, value)
        instance.save()
        if tools is not None:
            instance.tools.set(tools)
        self._save_nested(instance, metrics, activities)
        return instance

    def to_representation(self, instance):
        return PracticeReadSerializer(instance, context=self.context).data
