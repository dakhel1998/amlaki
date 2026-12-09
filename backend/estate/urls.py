from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import analytics, auth, reports, system
from .views.contracts import ContractViewSet, InstallmentListView
from .views.payments import PaymentViewSet
from .views.properties import FloorViewSet, PropertyViewSet, UnitViewSet
from .views.tenants import DocumentViewSet, TenantViewSet

router = DefaultRouter()
router.register("properties", PropertyViewSet, basename="property")
router.register("floors", FloorViewSet, basename="floor")
router.register("units", UnitViewSet, basename="unit")
router.register("tenants", TenantViewSet, basename="tenant")
router.register("documents", DocumentViewSet, basename="document")
router.register("contracts", ContractViewSet, basename="contract")
router.register("payments", PaymentViewSet, basename="payment")
router.register("notifications", system.NotificationViewSet, basename="notification")
router.register("audit-logs", system.AuditLogViewSet, basename="auditlog")

urlpatterns = [
    path("auth/login/", auth.login),
    path("auth/me/", auth.me),
    path("auth/logout/", auth.logout),
    path("auth/password/", auth.change_password),
    path("installments/", InstallmentListView.as_view()),
    path("dashboard/", analytics.dashboard),
    path("cashflow/", analytics.cashflow),
    path("cashflow/month/", analytics.cashflow_month),
    path("calendar/", analytics.calendar),
    path("settings/", system.app_settings),
    path("reports/", reports.report_list),
    path("reports/<str:key>/", reports.report_detail),
    path("import/template/", reports.import_template),
    path("import/", reports.import_data),
    path("", include(router.urls)),
]
