import re
from urllib.parse import quote

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from ..models import AppSettings, Document, LeaseContract, Payment, Tenant
from ..serializers import DocumentSerializer, PaymentSerializer, TenantSerializer
from ..services import finance
from ..services.finance import contract_balance, contract_state, installment_row, today
from .common import AuditMixin


def whatsapp_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("05") and len(digits) == 10:
        digits = "966" + digits[1:]
    elif digits.startswith("5") and len(digits) == 9:
        digits = "966" + digits
    return digits


class TenantViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = TenantSerializer
    queryset = Tenant.objects.all()
    filterset_fields = ["kind"]
    search_fields = ["name", "id_number", "phone", "activity"]

    def list(self, request, *args, **kwargs):
        data = self.get_serializer(self.filter_queryset(self.get_queryset()), many=True).data
        t = today()
        balances = {}
        for i in finance.installments_qs():
            b = balances.setdefault(i.contract.tenant_id, {"remaining": 0, "overdue": 0})
            rem = i.amount - i.paid
            b["remaining"] += rem
            if rem > 0 and i.due_date < t:
                b["overdue"] += rem
        active = {}
        for c in LeaseContract.objects.filter(finance.occupying_q(t, prefix="")).prefetch_related("units"):
            active.setdefault(c.tenant_id, []).extend(u.name for u in c.units.all())
        with_contracts = set(LeaseContract.objects.values_list("tenant_id", flat=True))
        for row in data:
            b = balances.get(row["id"], {"remaining": 0, "overdue": 0})
            row["remaining"] = str(b["remaining"])
            row["overdue"] = str(b["overdue"])
            row["active_units"] = "، ".join(active.get(row["id"], []))
            row["is_active"] = row["id"] in active
            # "former" only once a tenant has had a contract; a newly added tenant has none yet
            row["is_former"] = row["id"] not in active and row["id"] in with_contracts
        return Response(data)

    @action(detail=True, methods=["get"])
    def profile(self, request, pk=None):
        tenant = self.get_object()
        t = today()
        contracts = []
        current_units = []
        for c in (
            LeaseContract.objects.filter(tenant=tenant).select_related("property")
            .prefetch_related("units", "renewals").order_by("-start_date")
        ):
            state = contract_state(c, t)
            bal = contract_balance(c.id, t) if c.status != LeaseContract.Status.DRAFT else None
            contracts.append({
                "id": c.id, "contract_number": c.contract_number, "property_id": c.property_id,
                "property": c.property.name, "units": "، ".join(u.name for u in c.units.all()),
                "start_date": c.start_date, "end_date": c.effective_end, "annual_rent": c.annual_rent,
                "total_value": c.total_value, "payment_frequency": c.payment_frequency, "state": state,
                "balance": bal,
            })
            if state == "active":
                current_units += [
                    {"unit_id": u.id, "unit": u.name, "property": c.property.name, "property_id": c.property_id,
                     "contract_id": c.id, "end_date": c.effective_end}
                    for u in c.units.all()
                ]
        insts = finance.installments_qs(tenant_id=tenant.id).prefetch_related("contract__units")
        upcoming = [installment_row(i, t) for i in insts.filter(remaining__gt=0).order_by("due_date")[:24]]
        payments = PaymentSerializer(
            Payment.objects.filter(tenant=tenant).prefetch_related(
                "allocations__installment__contract__units", "allocations__installment__contract__property"
            ),
            many=True, context={"request": request},
        ).data
        active_ends = [c["end_date"] for c in contracts if c["state"] == "active"]
        return Response({
            "tenant": TenantSerializer(tenant).data,
            "balance": finance.tenant_balance(tenant.id, t),
            "contracts": contracts,
            "current_units": current_units,
            "open_installments": upcoming,
            "payments": payments,
            "documents": DocumentSerializer(tenant.documents.all(), many=True, context={"request": request}).data,
            "nearest_end_date": min(active_ends) if active_ends else None,
            "whatsapp": self._whatsapp(tenant, upcoming),
        })

    def _whatsapp(self, tenant, open_rows):
        phone = whatsapp_phone(tenant.phone)
        if not phone:
            return None
        cfg = AppSettings.load()
        target = next((r for r in open_rows if r["state"] == "overdue"), None) or (open_rows[0] if open_rows else None)
        if target is None:
            return {"phone": phone, "url": f"https://wa.me/{phone}"}
        try:
            text = cfg.whatsapp_template.format(
                tenant=tenant.name, due_date=target["due_date"].strftime("%d/%m/%Y"),
                amount=f"{target['remaining']:,.2f}", units=target["units"], property=target["property"],
            )
        except (KeyError, IndexError, ValueError):
            text = cfg.whatsapp_template
        return {"phone": phone, "url": f"https://wa.me/{phone}?text={quote(text)}", "text": text}


class DocumentViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    queryset = Document.objects.all()
    filterset_fields = ["tenant", "contract", "property"]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
