import io

from django.conf import settings
from django.db.models import Q
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from decimal import Decimal

from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .checks import auto_check, practice_check_args, submit_errors
from .metrics import calc
from .models import Attachment, Industry, Practice, Process, Tool
from .permissions import (IsAdminRole, IsAuthorRole, ReadAnyWriteAdmin, can_see_closed,
                          is_admin, is_author, is_owner)
from .pptx_export import build_portfolio, practice_to_dict
from .serializers import (
    AttachmentSerializer, IndustrySerializer, PracticeReadSerializer, PracticeWriteSerializer,
    ProcessSerializer, StatusHistorySerializer, ToolSerializer,
)

PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
PUBLISHED = Practice.Status.PUBLISHED


class IndustryViewSet(viewsets.ModelViewSet):
    queryset = Industry.objects.all()
    serializer_class = IndustrySerializer
    permission_classes = [ReadAnyWriteAdmin]
    pagination_class = None


class ProcessViewSet(viewsets.ModelViewSet):
    queryset = Process.objects.all()
    serializer_class = ProcessSerializer
    permission_classes = [ReadAnyWriteAdmin]
    pagination_class = None


class ToolViewSet(viewsets.ModelViewSet):
    queryset = Tool.objects.all()
    serializer_class = ToolSerializer
    permission_classes = [ReadAnyWriteAdmin]
    pagination_class = None


def _pptx_response(practices, filename):
    buf = io.BytesIO()
    build_portfolio([practice_to_dict(p) for p in practices], buf)
    resp = HttpResponse(buf.getvalue(), content_type=PPTX_MIME)
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


class PracticeViewSet(viewsets.ModelViewSet):
    """
    Каталог и работа с карточками.
    GET  /practices/?q=&industry=&tool=&year=      — каталог опубликованных (все)
    GET  /practices/?mine=1                         — свои карточки (автор)
    GET  /practices/?status=review                  — по статусу (админ)
    POST /practices/{id}/submit | approve | return | unpublish
    """

    def get_queryset(self):
        user = self.request.user
        qs = (Practice.objects.select_related("industry", "process", "author")
              .prefetch_related("tools", "metrics", "activities", "attachments"))
        if self.action == "list":
            params = self.request.query_params
            if params.get("mine") == "1":
                if not is_author(user):
                    raise PermissionDenied("Список своих карточек доступен авторам")
                qs = qs.filter(author=user)
            elif params.get("status") and is_admin(user):
                qs = qs.filter(status=params["status"])
            else:
                qs = qs.filter(status=PUBLISHED)
            q = (params.get("q") or "").strip()
            if q:
                qs = qs.filter(Q(title__icontains=q) | Q(flow__icontains=q) | Q(result__icontains=q)
                               | Q(industry__name__icontains=q) | Q(tools__name__icontains=q)
                               | Q(metrics__name__icontains=q)).distinct()
            for param, field in (("industry", "industry_id"), ("process", "process_id"),
                                 ("tool", "tools__id"), ("year", "year")):
                if params.get(param):
                    qs = qs.filter(**{field: params[param]})
            return qs
        if is_admin(user):
            return qs
        if user.is_authenticated:
            return qs.filter(Q(status=PUBLISHED) | Q(author=user))
        return qs.filter(status=PUBLISHED)

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return PracticeWriteSerializer
        return PracticeReadSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve", "slide"):
            return [AllowAny()]
        if self.action in ("approve", "return_", "unpublish", "moderation_queue"):
            return [IsAdminRole()]
        return [IsAuthorRole()]

    # ---------- CRUD ----------
    def perform_create(self, serializer):
        serializer.save(author=self.request.user, status=Practice.Status.DRAFT)

    def _ensure_editable(self, practice):
        user = self.request.user
        if is_admin(user):
            return
        if not is_owner(user, practice):
            raise PermissionDenied("Можно менять только свои карточки")
        if practice.status not in (Practice.Status.DRAFT, Practice.Status.REWORK):
            raise PermissionDenied("Карточку можно менять только в статусе «Черновик» или «На доработке»")

    def perform_update(self, serializer):
        self._ensure_editable(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        if not is_admin(user) and not (is_owner(user, instance) and instance.status == Practice.Status.DRAFT):
            raise PermissionDenied("Автор может удалить только свой черновик")
        instance.delete()

    # ---------- статусы ----------
    def _transition(self, practice, to_status, comment=""):
        try:
            practice.change_status(to_status, self.request.user, comment)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PracticeReadSerializer(practice, context=self.get_serializer_context()).data)

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        practice = self.get_object()
        if not (is_admin(request.user) or is_owner(request.user, practice)):
            raise PermissionDenied("Отправить на модерацию может только автор")
        metrics, activities = practice_check_args(practice)
        errors = submit_errors(practice.title, bool(practice.industry_id), practice.flow, practice.result,
                               activities, metrics)
        if errors:
            return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)
        return self._transition(practice, Practice.Status.REVIEW, "Отправлено на модерацию")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._transition(self.get_object(), Practice.Status.PUBLISHED, "Опубликовано")

    @action(detail=True, methods=["post"], url_path="return")
    def return_(self, request, pk=None):
        comment = (request.data.get("comment") or "").strip()
        if not comment:
            raise ValidationError({"comment": "Напишите автору, что исправить"})
        return self._transition(self.get_object(), Practice.Status.REWORK, comment)

    @action(detail=True, methods=["post"])
    def unpublish(self, request, pk=None):
        return self._transition(self.get_object(), Practice.Status.UNPUBLISHED, "Снято с публикации")

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        practice = self.get_object()
        if not (is_admin(request.user) or is_owner(request.user, practice)):
            raise PermissionDenied()
        return Response(StatusHistorySerializer(practice.history.all(), many=True).data)

    @action(detail=False, methods=["get"], url_path="moderation-queue")
    def moderation_queue(self, request):
        items = []
        qs = Practice.objects.filter(status=Practice.Status.REVIEW).select_related(
            "industry", "author").prefetch_related("metrics", "activities", "tools", "attachments")
        for p in qs:
            metrics, activities = practice_check_args(p)
            errors = submit_errors(p.title, bool(p.industry_id), p.flow, p.result, activities, metrics)
            data = PracticeReadSerializer(p, context=self.get_serializer_context()).data
            data["auto_check"] = auto_check(errors, metrics, bool(p.image), p.confidential)
            items.append(data)
        return Response(items)

    # ---------- файлы ----------
    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def image(self, request, pk=None):
        practice = self.get_object()
        self._ensure_editable(practice)
        upload = request.FILES.get("image")
        if not upload:
            raise ValidationError({"image": "Файл не передан"})
        practice.image = upload
        practice.save(update_fields=["image", "updated_at"])
        return Response(PracticeReadSerializer(practice, context=self.get_serializer_context()).data)

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def attachments(self, request, pk=None):
        practice = self.get_object()
        self._ensure_editable(practice)
        upload = request.FILES.get("file")
        if not upload:
            raise ValidationError({"file": "Файл не передан"})
        if upload.size > settings.MAX_ATTACHMENT_MB * 1024 * 1024:
            raise ValidationError({"file": f"Файл больше {settings.MAX_ATTACHMENT_MB} МБ"})
        att = Attachment.objects.create(practice=practice, file=upload, name=upload.name, size=upload.size)
        return Response(AttachmentSerializer(att).data, status=status.HTTP_201_CREATED)

    # ---------- экспорт ----------
    @action(detail=True, methods=["get"])
    def slide(self, request, pk=None):
        practice = self.get_object()
        if not can_see_closed(request.user):
            raise PermissionDenied("Слайд доступен партнёрам, авторам и администраторам")
        return _pptx_response([practice], f"practice_{practice.pk}.pptx")


class PortfolioExportView(APIView):
    """POST {"ids": [1, 2]} или {"industry": 3, "year": 2025} -> один PPTX из опубликованных карточек."""
    permission_classes = [IsAuthorRole]

    def post(self, request):
        qs = (Practice.objects.filter(status=PUBLISHED).select_related("industry")
              .prefetch_related("metrics", "activities"))
        ids = request.data.get("ids")
        if ids:
            qs = qs.filter(pk__in=ids)
        if request.data.get("industry"):
            qs = qs.filter(industry_id=request.data["industry"])
        if request.data.get("year"):
            qs = qs.filter(year=request.data["year"])
        practices = list(qs.order_by("industry__name", "title"))
        if not practices:
            raise ValidationError("Нет опубликованных карточек по выбранным условиям")
        return _pptx_response(practices, "portfolio.pptx")


class MetricsCalcView(APIView):
    """Живой предпросмотр для формы: та же формула, что при сохранении."""
    permission_classes = [AllowAny]

    def post(self, request):
        direction = request.data.get("direction", "up")
        if direction not in ("up", "down"):
            raise ValidationError({"direction": "Ожидается up или down"})
        r = calc(request.data.get("before"), request.data.get("after"), direction)
        # округляем так же, как при сохранении: иначе форма показывает 14.571428571428571
        q2 = lambda v: str(v.quantize(Decimal("0.01"))) if v is not None else None
        return Response({
            "ok": r.ok,
            "pct": q2(r.pct),
            "multiplier": q2(r.multiplier),
            "verdict": r.verdict,
            "warning": r.warning,
        })


@api_view(["GET"])
@permission_classes([AllowAny])
def attachment_download(request, pk):
    att = get_object_or_404(Attachment.objects.select_related("practice"), pk=pk)
    practice, user = att.practice, request.user
    allowed = is_admin(user) or is_owner(user, practice) or (
        practice.status == PUBLISHED and can_see_closed(user))
    if not allowed:
        raise PermissionDenied("Файлы доступны подтверждённым партнёрам")
    return FileResponse(att.file.open("rb"), as_attachment=True, filename=att.name)
