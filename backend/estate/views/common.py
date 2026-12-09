from datetime import date
from decimal import Decimal

from django.db.models import ProtectedError
from django.db.models.fields.files import FieldFile
from rest_framework.exceptions import ValidationError

from ..models import AuditLog
from ..services import notifications
from ..services.finance import today


def _jsonable(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, (Decimal, date)):
        return str(value)
    if isinstance(value, FieldFile) or hasattr(value, "read"):
        return getattr(value, "name", "file")
    if hasattr(value, "pk"):
        return value.pk
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    return str(value)


def audit(request, action, obj, changes=None):
    user = request.user if request and request.user.is_authenticated else None
    AuditLog.objects.create(
        user=user, action=action, model=obj.__class__.__name__, object_id=str(obj.pk or ""),
        object_repr=str(obj)[:300], changes=_jsonable(changes or {}),
    )


class AuditMixin:
    """Logs create/update/delete and refreshes alerts after data changes."""

    def perform_create(self, serializer):
        obj = serializer.save()
        audit(self.request, "create", obj, serializer.validated_data)
        notifications.invalidate()

    def perform_update(self, serializer):
        obj = serializer.save()
        audit(self.request, "update", obj, serializer.validated_data)
        notifications.invalidate()

    def perform_destroy(self, instance):
        audit(self.request, "delete", instance)
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({
                "detail": "لا يمكن الحذف لارتباطه بسجلات سابقة / Cannot delete: linked to existing records"
            })
        notifications.invalidate()


def param_int(request, name, default=None):
    v = request.query_params.get(name)
    try:
        return int(v) if v not in (None, "", "all") else default
    except ValueError:
        return default


def param_year(request):
    return param_int(request, "year", today().year)


def param_date(request, name, default=None):
    v = request.query_params.get(name)
    if not v:
        return default
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise ValidationError({name: ["تاريخ غير صحيح / Invalid date"]})
