from rest_framework import mixins, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from ..models import AppSettings, AuditLog, Notification
from ..serializers import AppSettingsSerializer, AuditLogSerializer, NotificationSerializer
from ..services import notifications
from .common import audit


class NotificationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        qs = Notification.objects.all()
        if self.request.query_params.get("unread"):
            qs = qs.filter(is_read=False)
        return qs

    def list(self, request, *args, **kwargs):
        notifications.sync_notifications()
        qs = self.get_queryset()
        return Response({
            "unread": Notification.objects.filter(is_read=False).count(),
            "results": self.get_serializer(qs[:200], many=True).data,
        })

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        Notification.objects.filter(pk=pk).update(is_read=True)
        return Response({"ok": True})

    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        Notification.objects.filter(is_read=False).update(is_read=True)
        return Response({"ok": True})


@api_view(["GET", "PUT", "PATCH"])
def app_settings(request):
    obj = AppSettings.load()
    if request.method == "GET":
        return Response(AppSettingsSerializer(obj).data)
    ser = AppSettingsSerializer(obj, data=request.data, partial=True)
    ser.is_valid(raise_exception=True)
    ser.save()
    audit(request, "update", obj, ser.validated_data)
    notifications.invalidate()
    return Response(ser.data)


class AuditLogViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related("user")

    def list(self, request, *args, **kwargs):
        return Response(self.get_serializer(self.get_queryset()[:300], many=True).data)
