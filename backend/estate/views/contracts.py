from datetime import date
from decimal import Decimal, InvalidOperation

from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import LeaseContract, RentInstallment
from ..serializers import AllocationSerializer, ContractSerializer, InstallmentInputSerializer
from ..services import finance, leases, notifications
from ..services.finance import contract_balance, contract_state, installment_row, today
from ..services.schedule import contract_months, default_total_value, generate_schedule
from .common import AuditMixin, audit, param_date, param_int


def _parse_schedule_input(data):
    try:
        start = date.fromisoformat(str(data.get("start_date")))
        end = date.fromisoformat(str(data.get("end_date")))
        annual = Decimal(str(data.get("annual_rent") or 0))
    except (ValueError, InvalidOperation):
        raise ValidationError({"detail": "بيانات العقد غير مكتملة / Incomplete contract data"})
    first = data.get("first_payment_date")
    first = date.fromisoformat(str(first)) if first else start
    total = data.get("total_value")
    return start, end, annual, first, (Decimal(str(total)) if total not in (None, "") else None)


class ContractViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = ContractSerializer
    filterset_fields = ["tenant", "property", "status", "payment_frequency"]
    search_fields = ["contract_number", "ejar_number", "tenant__name", "units__name"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        return LeaseContract.objects.select_related("tenant", "property", "renewed_from").prefetch_related(
            "units", "renewals"
        ).distinct()

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        t = today()
        state = request.query_params.get("state")
        rows = []
        contracts = list(qs)
        flags = finance.contract_payment_flags([c.id for c in contracts], t)
        for c in contracts:
            cs = contract_state(c, t)
            if state == "expiring":
                days = int(request.query_params.get("days") or 60)
                if not (cs == "active" and (c.end_date - t).days <= days):
                    continue
            elif state and cs != state:
                continue
            row = self.get_serializer(c).data
            row["state"] = cs
            row["payment_flag"] = flags.get(c.id) if c.status != LeaseContract.Status.DRAFT else None
            row["days_to_end"] = (c.effective_end - t).days
            rows.append(row)
        return Response(rows)

    def retrieve(self, request, *args, **kwargs):
        c = self.get_object()
        t = today()
        data = self.get_serializer(c).data
        insts = RentInstallment.objects.with_paid().filter(contract=c).select_related(
            "contract__tenant", "contract__property").prefetch_related("contract__units", "allocations__payment")
        rows = []
        for i in insts:
            r = installment_row(i, t)
            r["period_start"], r["period_end"], r["notes"] = i.period_start, i.period_end, i.notes
            r["payments"] = [
                {"payment_id": a.payment_id, "amount": a.amount, "received_date": a.payment.received_date,
                 "receipt_number": a.payment.receipt_number}
                for a in i.allocations.all()
            ]
            rows.append(r)
        data.update({
            "state": contract_state(c, t),
            "installments": rows,
            "balance": contract_balance(c.id, t) if c.status != LeaseContract.Status.DRAFT else None,
            "has_payments": any(r["paid"] > 0 for r in rows),
            "renewals": [{"id": r.id, "contract_number": r.contract_number} for r in c.renewals.all()],
            "documents": [
                {"id": d.id, "title": d.title, "file": request.build_absolute_uri(d.file.url)}
                for d in c.documents.all()
            ],
        })
        return Response(data)

    def _save(self, request, instance=None):
        payload = request.data
        rows = payload.get("installments") or []
        rows_ser = InstallmentInputSerializer(data=rows, many=True)
        rows_ser.is_valid(raise_exception=True)
        ser = self.get_serializer(instance, data=payload, partial=instance is not None)
        ser.is_valid(raise_exception=True)
        contract = instance or LeaseContract()
        # An approved contract sent without a schedule only updates its descriptive fields.
        meta_only = instance is not None and instance.status != LeaseContract.Status.DRAFT and not rows
        for k, v in ser.validated_data.items():
            if k == "contract_file" or (meta_only and k not in ("notes", "ejar_number")):
                continue
            setattr(contract, k, v)
        if meta_only:
            contract.save()
        else:
            leases.save_contract(contract, payload.get("unit_ids") or [], rows_ser.validated_data,
                                 activate=bool(payload.get("activate")))
        audit(request, "update" if instance else "create", contract, payload)
        notifications.invalidate()
        return Response(self.get_serializer(contract).data,
                        status=status.HTTP_200_OK if instance else status.HTTP_201_CREATED)

    def create(self, request, *args, **kwargs):
        return self._save(request)

    def update(self, request, *args, **kwargs):
        return self._save(request, self.get_object())

    @action(detail=False, methods=["post"], url_path="preview-schedule")
    def preview_schedule(self, request):
        start, end, annual, first, total = _parse_schedule_input(request.data)
        if end < start:
            raise ValidationError({"end_date": ["تاريخ النهاية قبل البداية / End before start"]})
        rows = generate_schedule(start, end, annual, request.data.get("payment_frequency", "annual"), first, total)
        return Response({
            "months": round(float(contract_months(start, end)), 2),
            "default_total_value": default_total_value(annual, start, end),
            "total_value": sum((r["amount"] for r in rows), Decimal(0)),
            "installments": rows,
        })

    @action(detail=False, methods=["post"], url_path="check-availability")
    def check_availability(self, request):
        start, end, *_ = _parse_schedule_input({**request.data, "annual_rent": 0})
        conflicts = leases.overlapping_contracts(
            request.data.get("unit_ids") or [], start, end, request.data.get("exclude")
        )
        return Response([
            {"unit_id": lu.unit_id, "unit": lu.unit.name, "contract_number": lu.contract.contract_number,
             "tenant": lu.contract.tenant.name, "start_date": lu.contract.start_date,
             "end_date": lu.contract.effective_end}
            for lu in conflicts
        ])

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        c = leases.activate(self.get_object())
        audit(request, "activate", c)
        notifications.invalidate()
        return Response({"status": c.status})

    @action(detail=True, methods=["post"], url_path="revert-draft")
    def revert_draft(self, request, pk=None):
        c = leases.revert_to_draft(self.get_object())
        audit(request, "revert_draft", c)
        notifications.invalidate()
        return Response({"status": c.status})

    @action(detail=True, methods=["post"])
    def terminate(self, request, pk=None):
        try:
            on = date.fromisoformat(str(request.data.get("terminated_on")))
        except ValueError:
            raise ValidationError({"terminated_on": ["تاريخ غير صحيح / Invalid date"]})
        c = leases.terminate(self.get_object(), on)
        audit(request, "terminate", c, {"terminated_on": on})
        notifications.invalidate()
        return Response({"status": c.status, "terminated_on": c.terminated_on})

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def upload(self, request, pk=None):
        c = self.get_object()
        f = request.FILES.get("file")
        if not f:
            raise ValidationError({"file": ["الملف مطلوب / File required"]})
        c.contract_file = f
        c.save(update_fields=["contract_file", "updated_at"])
        audit(request, "upload", c, {"file": f.name})
        return Response(self.get_serializer(c).data)


TABS = {
    "all": Q(),
    "paid": Q(remaining__lte=0),
    "partial": Q(paid__gt=0, remaining__gt=0),
    "overdue": Q(remaining__gt=0),  # + due_date < today (added at runtime)
    "due_today": Q(remaining__gt=0),
    "upcoming": Q(remaining__gt=0),
}


def _tab_q(tab, t):
    q = TABS.get(tab, Q())
    if tab == "overdue":
        q &= Q(due_date__lt=t)
    elif tab == "due_today":
        q &= Q(due_date=t)
    elif tab == "upcoming":
        q &= Q(due_date__gt=t)
    return q


class InstallmentListView(APIView):
    """Central collection page: all installments with tab filters and totals."""

    def get(self, request):
        t = today()
        qs = finance.installments_qs(
            property_id=param_int(request, "property"), tenant_id=param_int(request, "tenant"),
            contract_id=param_int(request, "contract"),
        ).prefetch_related("contract__units")
        year, month = param_int(request, "year"), param_int(request, "month")
        if year:
            qs = qs.filter(due_date__year=year)
        if month:
            qs = qs.filter(due_date__month=month)
        d_from, d_to = param_date(request, "date_from"), param_date(request, "date_to")
        if d_from:
            qs = qs.filter(due_date__gte=d_from)
        if d_to:
            qs = qs.filter(due_date__lte=d_to)
        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(
                Q(contract__tenant__name__icontains=search) | Q(contract__contract_number__icontains=search)
                | Q(contract__units__name__icontains=search) | Q(contract__property__name__icontains=search)
            ).distinct()

        counts = {tab: qs.filter(_tab_q(tab, t)).count() for tab in TABS}
        tab = request.query_params.get("tab", "all")
        filtered = qs.filter(_tab_q(tab, t))
        if tab in ("paid", "all"):
            filtered = filtered.order_by("-due_date", "contract__tenant__name") if tab == "paid" else filtered.order_by(
                "due_date", "contract__tenant__name")
        else:
            filtered = filtered.order_by("due_date", "contract__tenant__name")

        all_rows = list(filtered)
        summary = finance.totals(all_rows, t)
        page = max(param_int(request, "page", 1), 1)
        size = min(max(param_int(request, "page_size", 50), 1), 1000)
        page_rows = all_rows[(page - 1) * size: page * size]
        return Response({
            "count": len(all_rows), "page": page, "page_size": size, "counts": counts, "summary": summary,
            "results": [installment_row(i, t) for i in page_rows],
        })
