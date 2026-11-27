from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from practices.permissions import IsAdminRole

from .models import Organization, PartnerRequest, User


class MeSerializer(serializers.ModelSerializer):
    organization = serializers.StringRelatedField()

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "is_approved", "organization"]


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(MeSerializer(request.user).data)


class RegisterPartnerSerializer(serializers.Serializer):
    organization = serializers.CharField(max_length=255)
    inn = serializers.CharField(max_length=12, required=False, allow_blank=True)
    full_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Пользователь с такой почтой уже зарегистрирован")
        return value.lower()

    def validate(self, attrs):
        validate_password(attrs["password"], User(email=attrs["email"]))
        return attrs

    @transaction.atomic
    def create(self, data):
        org = Organization.objects.create(name=data["organization"], inn=data.get("inn", ""))
        user = User.objects.create_user(
            username=data["email"], email=data["email"], password=data["password"],
            full_name=data.get("full_name", ""), role=User.Role.PARTNER, organization=org, is_approved=False,
        )
        PartnerRequest.objects.create(user=user)
        return user


class RegisterPartnerView(APIView):
    """Гость подаёт заявку. Закрытая часть откроется после подтверждения администратором."""
    permission_classes = [AllowAny]

    def post(self, request):
        s = RegisterPartnerSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        s.save()
        return Response({"detail": "Заявка отправлена. Администратор подтвердит доступ."},
                        status=status.HTTP_201_CREATED)


class PartnerRequestSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    organization = serializers.CharField(source="user.organization.name", read_only=True, default="")
    inn = serializers.CharField(source="user.organization.inn", read_only=True, default="")

    class Meta:
        model = PartnerRequest
        fields = ["id", "email", "full_name", "organization", "inn", "status", "created_at", "reviewed_at"]


class PartnerRequestViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAdminRole]
    serializer_class = PartnerRequestSerializer

    def get_queryset(self):
        qs = PartnerRequest.objects.select_related("user", "user__organization")
        st = self.request.query_params.get("status")
        return qs.filter(status=st) if st else qs

    def _decide(self, approved: bool):
        req = self.get_object()
        req.status = PartnerRequest.Status.APPROVED if approved else PartnerRequest.Status.REJECTED
        req.reviewed_at, req.reviewed_by = timezone.now(), self.request.user
        req.save()
        req.user.is_approved = approved
        req.user.save(update_fields=["is_approved"])
        return Response(PartnerRequestSerializer(req).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._decide(True)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._decide(False)
