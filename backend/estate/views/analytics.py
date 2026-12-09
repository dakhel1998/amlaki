from datetime import date, timedelta

from django.db.models.functions import ExtractYear
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from ..models import AppSettings, LeaseContract, Payment, RentInstallment, Unit
from ..serializers import PaymentSerializer
from ..services import finance, notifications
from ..services.finance import installment_row, today, unit_names
from .common import param_date, param_int, param_year


def _years_available():
    years = set(
        RentInstallment.objects.counted().annotate(y=ExtractYear("due_date")).values_list("y", flat=True).distinct()
    )
    years.add(today().year)
    return sorted(years)


def _vacant_units(property_id, limit=None):
    states = finance.unit_states(property_id)
    vacant_ids = [uid for uid, s in states.items() if s["occupancy"] == "vacant"]
    qs = Unit.objects.filter(id__in=vacant_ids).select_related("property", "floor").order_by(
        "property__name", "floor__level", "sort_order")
    rows = [
        {"id": u.id, "name": u.name, "kind": u.kind, "property": u.property.name, "property_id": u.property_id,
         "floor": u.floor.name, "expected_annual_rent": u.expected_annual_rent}
        for u in qs
    ]
    return rows[:limit] if limit else rows


def _expiring(property_id, days, limit=None):
    t = today()
    qs = (
        LeaseContract.objects.filter(status=LeaseContract.Status.ACTIVE, end_date__gte=t,
                                     end_date__lte=t + timedelta(days=days))
        .select_related("tenant", "property").prefetch_related("units", "renewals").order_by("end_date")
    )
    if property_id:
        qs = qs.filter(property_id=property_id)
    rows = [
        {"id": c.id, "contract_number": c.contract_number, "tenant": c.tenant.name, "tenant_id": c.tenant_id,
         "property": c.property.name, "units": unit_names(c), "end_date": c.end_date,
         "days_left": (c.end_date - t).days, "annual_rent": c.annual_rent, "renewed": c.renewals.exists()}
        for c in qs
    ]
    return rows[:limit] if limit else rows


@api_view(["GET"])
def dashboard(request):
    year = param_year(request)
    prop = param_int(request, "property")
    t = today()
    notifications.sync_notifications()
    cfg = AppSettings.load()

    upcoming = (
        finance.installments_qs(prop).filter(remaining__gt=0, due_date__gte=t, due_date__lte=t + timedelta(days=30))
        .prefetch_related("contract__units").order_by("due_date")[:10]
    )
    latest = Payment.objects.select_related("tenant").prefetch_related(
        "allocations__installment__contract__units", "allocations__installment__contract__property")
    if prop:
        latest = latest.filter(allocations__installment__contract__property_id=prop).distinct()
    comparison = finance.property_comparison(year, t)
    if prop:
        comparison = [r for r in comparison if r["property_id"] == prop]
    return Response({
        "year": year,
        "property": prop,
        "today": t,
        "years": _years_available(),
        "finance": finance.year_summary(year, prop, t),
        "stats": finance.portfolio_stats(prop, t),
        "charts": {
            "monthly": finance.cashflow_months(year, prop, t),
            "properties": comparison,
            "yearly": finance.yearly_comparison(prop, list(range(year - 4, year + 2))),
        },
        "lists": {
            "upcoming": [installment_row(i, t) for i in upcoming],
            "overdue_tenants": finance.tenant_overdue_list(prop, t, limit=10),
            "vacant_units": _vacant_units(prop, limit=10),
            "expiring": _expiring(prop, cfg.lease_expiry_days, limit=10),
            "latest_payments": PaymentSerializer(latest[:8], many=True, context={"request": request}).data,
        },
    })


@api_view(["GET"])
def cashflow(request):
    year = param_year(request)
    prop = param_int(request, "property")
    t = today()
    months = finance.cashflow_months(year, prop, t)
    totals = {k: sum((m[k] for m in months), 0) for k in ("due", "collected", "remaining", "overdue", "cash", "count")}
    return Response({
        "year": year, "property": prop, "years": _years_available(),
        "summary": finance.year_summary(year, prop, t),
        "months": months,
        "totals": totals,
        "next_year_months": finance.cashflow_months(year + 1, prop, t),
        "vacant_units": _vacant_units(prop),
    })


@api_view(["GET"])
def cashflow_month(request):
    year = param_year(request)
    month = param_int(request, "month")
    if not month or not 1 <= month <= 12:
        raise ValidationError({"month": ["شهر غير صحيح / Invalid month"]})
    prop = param_int(request, "property")
    t = today()
    insts = (
        finance.installments_qs(prop).filter(due_date__year=year, due_date__month=month)
        .prefetch_related("contract__units").order_by("due_date", "contract__tenant__name")
    )
    cash = (
        Payment.objects.filter(received_date__year=year, received_date__month=month)
        .select_related("tenant").prefetch_related(
            "allocations__installment__contract__units", "allocations__installment__contract__property")
    )
    if prop:
        cash = cash.filter(allocations__installment__contract__property_id=prop).distinct()
    return Response({
        "installments": [installment_row(i, t) for i in insts],
        "payments": PaymentSerializer(cash, many=True, context={"request": request}).data,
    })


@api_view(["GET"])
def calendar(request):
    t = today()
    start = param_date(request, "start", t.replace(day=1))
    end = param_date(request, "end", start + timedelta(days=41))
    if (end - start).days > 400:
        raise ValidationError({"end": ["المدة طويلة جدًا / Range too long"]})
    prop = param_int(request, "property")
    events = []
    for i in (
        finance.installments_qs(prop).filter(due_date__range=(start, end)).prefetch_related("contract__units")
    ):
        r = installment_row(i, t)
        events.append({
            "type": "installment", "date": i.due_date, "state": r["state"], "amount": r["amount"],
            "remaining": r["remaining"], "tenant": r["tenant"], "tenant_id": r["tenant_id"], "units": r["units"],
            "property": r["property"], "contract_id": r["contract_id"], "id": i.id,
        })
    contracts = LeaseContract.objects.exclude(status=LeaseContract.Status.DRAFT).select_related(
        "tenant", "property").prefetch_related("units")
    if prop:
        contracts = contracts.filter(property_id=prop)
    for c in contracts.filter(start_date__range=(start, end)):
        events.append({"type": "contract_start", "date": c.start_date, "tenant": c.tenant.name,
                       "tenant_id": c.tenant_id, "units": unit_names(c), "property": c.property.name,
                       "contract_id": c.id, "contract_number": c.contract_number})
    for c in contracts.filter(end_date__range=(start, end)):
        events.append({"type": "contract_end", "date": c.effective_end, "tenant": c.tenant.name,
                       "tenant_id": c.tenant_id, "units": unit_names(c), "property": c.property.name,
                       "contract_id": c.id, "contract_number": c.contract_number})
    events.sort(key=lambda e: (e["date"], e["type"]))
    overdue_total = sum((i.remaining for i in finance.installments_qs(prop).filter(due_date__lt=t, remaining__gt=0)), 0)
    return Response({"start": start, "end": end, "events": events, "overdue_total": overdue_total})
