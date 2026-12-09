from datetime import date

from django.db.models import Q
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from ..models import AppSettings, Payment, Tenant
from ..serializers import AppSettingsSerializer, PaymentSerializer
from ..services import notifications, payments
from ..services.finance import installment_row, today
from .common import AuditMixin, audit, param_date, param_int


class PaymentViewSet(AuditMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                     mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = PaymentSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        qs = Payment.objects.select_related("tenant").prefetch_related(
            "allocations__installment__contract__units", "allocations__installment__contract__property"
        )
        p = self.request.query_params
        if p.get("tenant"):
            qs = qs.filter(tenant_id=p["tenant"])
        if param_int(self.request, "property"):
            qs = qs.filter(allocations__installment__contract__property_id=p["property"]).distinct()
        if p.get("contract"):
            qs = qs.filter(allocations__installment__contract_id=p["contract"]).distinct()
        year, month = param_int(self.request, "year"), param_int(self.request, "month")
        if year:
            qs = qs.filter(received_date__year=year)
        if month:
            qs = qs.filter(received_date__month=month)
        d_from, d_to = param_date(self.request, "date_from"), param_date(self.request, "date_to")
        if d_from:
            qs = qs.filter(received_date__gte=d_from)
        if d_to:
            qs = qs.filter(received_date__lte=d_to)
        if p.get("search"):
            s = p["search"].strip()
            qs = qs.filter(Q(tenant__name__icontains=s) | Q(reference__icontains=s) | Q(notes__icontains=s))
        return qs

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        limit = param_int(request, "limit")
        if limit:
            qs = qs[:limit]
        return Response(self.get_serializer(qs, many=True).data)

    def create(self, request, *args, **kwargs):
        d = request.data
        try:
            tenant = Tenant.objects.get(pk=d.get("tenant"))
        except (Tenant.DoesNotExist, ValueError, TypeError):
            raise ValidationError({"tenant": ["المستأجر مطلوب / Tenant required"]})
        try:
            received = date.fromisoformat(str(d.get("received_date")))
        except ValueError:
            raise ValidationError({"received_date": ["تاريخ الاستلام مطلوب / Received date required"]})
        allocations = [a for a in (d.get("allocations") or []) if str(a.get("amount", "")).strip() not in ("", "0", "0.00")]
        payment = payments.create_payment(
            tenant=tenant, amount=d.get("amount") or 0, received_date=received, allocations=allocations,
            contract_id=d.get("contract") or None, method=d.get("method") or Payment.Method.BANK_TRANSFER,
            reference=d.get("reference") or "", notes=d.get("notes") or "",
            is_historical=str(d.get("is_historical", "")).lower() in ("1", "true", "yes"),
        )
        audit(request, "create", payment, d)
        notifications.invalidate()
        return Response(self.get_serializer(payment).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        """Only descriptive fields; to change amounts delete and re-record the payment."""
        payment = self.get_object()
        allowed = {k: v for k, v in request.data.items() if k in ("method", "reference", "notes")}
        if "received_date" in request.data:
            try:
                rd = date.fromisoformat(str(request.data["received_date"]))
            except ValueError:
                raise ValidationError({"received_date": ["تاريخ غير صحيح"]})
            if rd > today():
                raise ValidationError({"received_date": ["تاريخ الاستلام في المستقبل / Future date"]})
            allowed["received_date"] = rd
        for k, v in allowed.items():
            setattr(payment, k, v)
        payment.save()
        audit(request, "update", payment, allowed)
        return Response(self.get_serializer(payment).data)

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def upload(self, request, pk=None):
        payment = self.get_object()
        f = request.FILES.get("file")
        if not f:
            raise ValidationError({"file": ["الملف مطلوب / File required"]})
        payment.transfer_file = f
        payment.save(update_fields=["transfer_file", "updated_at"])
        audit(request, "upload", payment, {"file": f.name})
        return Response(self.get_serializer(payment).data)

    @action(detail=False, methods=["get"], url_path="open-installments")
    def open_installments(self, request):
        tenant = param_int(request, "tenant")
        if not tenant:
            return Response([])
        t = today()
        qs = payments.open_installments(tenant, param_int(request, "contract")).prefetch_related("contract__units")
        return Response([installment_row(i, t) for i in qs])

    @action(detail=False, methods=["post"], url_path="suggest-allocation")
    def suggest_allocation(self, request):
        return Response(payments.auto_allocate(
            int(request.data.get("tenant")), request.data.get("amount") or 0, request.data.get("contract") or None
        ))

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        payment = self.get_object()
        return Response({
            "payment": self.get_serializer(payment).data,
            "settings": AppSettingsSerializer(AppSettings.load()).data,
        })
