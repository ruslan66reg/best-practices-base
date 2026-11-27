from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from accounts.views import MeView, PartnerRequestViewSet, RegisterPartnerView
from practices.views import (
    IndustryViewSet, MetricsCalcView, PortfolioExportView, PracticeViewSet,
    ProcessViewSet, ToolViewSet, attachment_download,
)

router = DefaultRouter()
router.register("practices", PracticeViewSet, basename="practice")
router.register("industries", IndustryViewSet, basename="industry")
router.register("processes", ProcessViewSet, basename="process")
router.register("tools", ToolViewSet, basename="tool")
router.register("partners/requests", PartnerRequestViewSet, basename="partner-request")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/token", obtain_auth_token, name="auth-token"),
    path("api/v1/auth/me", MeView.as_view(), name="auth-me"),
    path("api/v1/partners/register", RegisterPartnerView.as_view(), name="partner-register"),
    path("api/v1/metrics/calc", MetricsCalcView.as_view(), name="metrics-calc"),
    path("api/v1/portfolio/export", PortfolioExportView.as_view(), name="portfolio-export"),
    path("api/v1/attachments/<int:pk>/download", attachment_download, name="attachment-download"),
    path("api/v1/", include(router.urls)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
