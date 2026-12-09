"""Report definitions. Each report returns a uniform table:
{key, title, subtitle, columns:[{key,label,type}], rows:[...], totals:{...}, notes:[...]}
which is rendered as JSON, Excel or PDF."""
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta
from django.db.models import Q
from rest_framework.exceptions import ValidationError

from ..models import ZERO, AppSettings, LeaseContract, Payment, PaymentAllocation, Property, RentInstallment, Tenant, Unit
from . import finance
from .finance import installment_row, today, unit_names

MONTHS = {
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"],
}

LABELS = {
    # column labels
    "property": ("العقار", "Property"), "city": ("المدينة", "City"), "district": ("الحي", "District"),
    "floors": ("الأدوار", "Floors"), "units": ("الوحدات", "Units"), "shops": ("المحلات", "Shops"),
    "apartments": ("الشقق", "Apartments"), "others": ("أخرى", "Other"), "occupied": ("المؤجرة", "Occupied"),
    "vacant": ("المتاحة", "Vacant"), "occupancy_rate": ("نسبة الإشغال", "Occupancy"),
    "floor": ("الدور", "Floor"), "unit": ("الوحدة", "Unit"), "number": ("الرقم", "No."), "kind": ("النوع", "Type"),
    "area": ("المساحة", "Area"), "status": ("الحالة", "Status"), "tenant": ("المستأجر", "Tenant"),
    "phone": ("الجوال", "Phone"), "id_number": ("الهوية/السجل", "ID / CR"), "activity": ("النشاط", "Activity"),
    "expected_annual_rent": ("الإيجار المتوقع", "Expected rent"), "annual_rent": ("الإيجار السنوي", "Annual rent"),
    "end_date": ("نهاية العقد", "End date"), "start_date": ("بداية العقد", "Start date"),
    "contracts_value": ("قيمة العقود", "Contracts value"), "paid": ("المسدد", "Paid"),
    "remaining": ("المتبقي", "Remaining"), "overdue": ("المتأخر", "Overdue"), "receipt": ("رقم الإيصال", "Receipt"),
    "received_date": ("تاريخ الاستلام", "Received"), "due_date": ("الاستحقاق", "Due date"),
    "amount": ("المبلغ", "Amount"), "method": ("طريقة السداد", "Method"), "days_late": ("أيام التأخير", "Days late"),
    "contract_number": ("رقم العقد", "Contract"), "days_left": ("الأيام المتبقية", "Days left"),
    "month": ("الشهر", "Month"), "year": ("السنة", "Year"), "due": ("إجمالي الاستحقاقات", "Total due"),
    "collected": ("المحصل منها", "Collected"), "cash": ("التحصيل النقدي الفعلي", "Actual cash received"),
    "collection_rate": ("نسبة التحصيل", "Collection rate"), "cumulative": ("التراكمي المتوقع", "Cumulative expected"),
    "date": ("التاريخ", "Date"), "description": ("البيان", "Description"), "debit": ("مدين (مستحق)", "Debit (due)"),
    "credit": ("دائن (مسدد)", "Credit (paid)"), "balance": ("الرصيد", "Balance"),
    "vacancy_potential": ("القيمة المحتملة للشواغر", "Vacancy potential"), "contract_amount": ("مبلغ الدفعة", "Installment"),
    "active_units": ("الوحدات الحالية", "Current units"),
}

VALUES = {
    "shop": ("محل", "Shop"), "apartment": ("شقة", "Apartment"), "office": ("مكتب", "Office"),
    "warehouse": ("مستودع", "Warehouse"), "occupied": ("مؤجرة", "Occupied"), "vacant": ("متاحة", "Vacant"),
    "individual": ("فرد", "Individual"), "establishment": ("مؤسسة", "Establishment"), "company": ("شركة", "Company"),
    "bank_transfer": ("حوالة بنكية", "Bank transfer"), "cash": ("نقدًا", "Cash"), "cheque": ("شيك", "Cheque"),
    "pos": ("شبكة", "POS"), "other": ("أخرى", "Other"),
    "installment": ("دفعة إيجار مستحقة", "Rent installment due"), "payment": ("سداد", "Payment"),
}

REPORTS = {
    "properties": ("تقرير العقارات والوحدات", "Properties & units"),
    "occupancy": ("تقرير الوحدات المؤجرة والمتاحة", "Occupied & vacant units"),
    "tenants": ("تقرير المستأجرين", "Tenants"),
    "paid": ("تقرير الإيجارات المسددة", "Paid rents"),
    "overdue": ("تقرير الإيجارات المتأخرة", "Overdue rents"),
    "upcoming": ("تقرير الدفعات القادمة", "Upcoming payments"),
    "expiring": ("تقرير العقود القريبة من الانتهاء", "Contracts expiring soon"),
    "monthly": ("تقرير الإيرادات الشهرية", "Monthly revenue"),
    "annual": ("تقرير الإيرادات السنوية", "Annual revenue"),
    "forecast": ("تقرير التدفق النقدي المتوقع", "Cash-flow forecast"),
    "statement": ("كشف حساب المستأجر", "Tenant statement"),
    "property_revenue": ("تقرير إيرادات كل عقار", "Revenue by property"),
}


class Ctx:
    def __init__(self, lang, params):
        self.lang = "en" if lang == "en" else "ar"
        self.i = 1 if self.lang == "en" else 0
        self.p = params
        self.t = today()

    def label(self, key):
        return LABELS[key][self.i]

    def val(self, key):
        return VALUES.get(key, (key, key))[self.i] if key else ""

    def cols(self, spec):
        return [{"key": k, "label": self.label(k), "type": typ} for k, typ in spec]

    def int(self, name, default=None):
        v = self.p.get(name)
        try:
            return int(v) if v not in (None, "", "all") else default
        except ValueError:
            return default

    def date(self, name, default=None):
        v = self.p.get(name)
        if not v:
            return default
        try:
            return date.fromisoformat(v)
        except ValueError:
            raise ValidationError({name: ["تاريخ غير صحيح / Invalid date"]})

    @property
    def year(self):
        return self.int("year", self.t.year)

    @property
    def prop(self):
        return self.int("property")


def _sum(rows, *keys):
    """Column totals; integer columns stay integers, money stays Decimal."""
    return {k: sum((r[k] or 0 for r in rows), 0) for k in keys}


def r_properties(c: Ctx):
    stats = {s["property_id"]: s for s in finance.property_comparison(c.year, c.t)}
    rows = []
    props = Property.objects.prefetch_related("floors", "units")
    if c.prop:
        props = props.filter(id=c.prop)
    for p in props:
        units = list(p.units.all())
        s = stats.get(p.id, {})
        rows.append({
            "property": p.name, "city": p.city, "district": p.district, "floors": len(p.floors.all()),
            "units": len(units), "shops": sum(1 for u in units if u.kind == "shop"),
            "apartments": sum(1 for u in units if u.kind == "apartment"),
            "others": sum(1 for u in units if u.kind not in ("shop", "apartment")),
            "occupied": s.get("occupied", 0), "vacant": s.get("vacant", 0),
            "occupancy_rate": s.get("occupancy_rate", 0), "vacancy_potential": s.get("vacancy_potential", ZERO),
        })
    totals = _sum(rows, "floors", "units", "shops", "apartments", "others", "occupied", "vacant", "vacancy_potential")
    totals["occupancy_rate"] = finance.pct(totals["occupied"], totals["units"])
    return {
        "columns": c.cols([("property", "text"), ("city", "text"), ("district", "text"), ("floors", "int"),
                           ("units", "int"), ("shops", "int"), ("apartments", "int"), ("others", "int"),
                           ("occupied", "int"), ("vacant", "int"), ("occupancy_rate", "pct"),
                           ("vacancy_potential", "money")]),
        "rows": rows, "totals": totals,
    }


def r_occupancy(c: Ctx):
    states = finance.unit_states(c.prop, c.t)
    status = c.p.get("status")
    contracts = {
        x.id: x for x in LeaseContract.objects.filter(
            id__in=[s["contract_id"] for s in states.values() if s["contract_id"]]).prefetch_related("units")
    }
    rows = []
    for u in Unit.objects.filter(id__in=states).select_related("property", "floor").order_by(
            "property__name", "floor__level", "sort_order", "number"):
        s = states[u.id]
        if status and s["occupancy"] != status:
            continue
        ct = contracts.get(s["contract_id"])
        rows.append({
            "property": u.property.name, "floor": u.floor.name, "unit": u.name, "kind": c.val(u.kind),
            "status": c.val(s["occupancy"]), "tenant": s["tenant_name"] or "",
            "annual_rent": ct.annual_rent if ct else None, "end_date": s["contract_end"],
            "expected_annual_rent": u.expected_annual_rent,
        })
    notes = []
    multi = [x for x in contracts.values() if len(x.units.all()) > 1]
    if multi:
        notes.append("الإيجار السنوي للعقود متعددة الوحدات يظهر لكل وحدة بقيمة العقد كاملة ولا يُجمع."
                     if c.lang == "ar" else "Annual rent of multi-unit contracts is the whole contract value; not summed.")
    return {
        "columns": c.cols([("property", "text"), ("floor", "text"), ("unit", "text"), ("kind", "text"),
                           ("status", "text"), ("tenant", "text"), ("annual_rent", "money"), ("end_date", "date"),
                           ("expected_annual_rent", "money")]),
        "rows": rows,
        "totals": {"unit": len(rows), "expected_annual_rent": sum((r["expected_annual_rent"] for r in rows), ZERO)},
        "notes": notes,
    }


def r_tenants(c: Ctx):
    rows = []
    for tn in Tenant.objects.all():
        b = finance.tenant_balance(tn.id, c.t)
        active = LeaseContract.objects.filter(finance.occupying_q(c.t, prefix=""), tenant=tn).prefetch_related("units")
        if c.prop:
            if not LeaseContract.objects.filter(tenant=tn, property_id=c.prop).exists():
                continue
        rows.append({
            "tenant": tn.name, "kind": c.val(tn.kind), "id_number": tn.id_number, "phone": tn.phone,
            "active_units": "، ".join(u.name for ct in active for u in ct.units.all()),
            "contracts_value": b["contracts_value"], "paid": b["collected"], "remaining": b["remaining"],
            "overdue": b["overdue"],
        })
    return {
        "columns": c.cols([("tenant", "text"), ("kind", "text"), ("id_number", "text"), ("phone", "text"),
                           ("active_units", "text"), ("contracts_value", "money"), ("paid", "money"),
                           ("remaining", "money"), ("overdue", "money")]),
        "rows": rows, "totals": _sum(rows, "contracts_value", "paid", "remaining", "overdue"),
    }


def _range(c: Ctx):
    d_from = c.date("date_from", date(c.year, 1, 1))
    d_to = c.date("date_to", date(c.year, 12, 31))
    return d_from, d_to


def r_paid(c: Ctx):
    d_from, d_to = _range(c)
    qs = PaymentAllocation.objects.filter(payment__received_date__range=(d_from, d_to)).select_related(
        "payment__tenant", "installment__contract__property").prefetch_related("installment__contract__units")
    if c.prop:
        qs = qs.filter(installment__contract__property_id=c.prop)
    if c.int("tenant"):
        qs = qs.filter(payment__tenant_id=c.int("tenant"))
    rows = [{
        "receipt": a.payment.receipt_number, "received_date": a.payment.received_date,
        "tenant": a.payment.tenant.name, "property": a.installment.contract.property.name,
        "unit": unit_names(a.installment.contract), "due_date": a.installment.due_date, "amount": a.amount,
        "method": c.val(a.payment.method),
    } for a in qs.order_by("payment__received_date", "payment_id")]
    return {
        "columns": c.cols([("receipt", "text"), ("received_date", "date"), ("tenant", "text"), ("property", "text"),
                           ("unit", "text"), ("due_date", "date"), ("amount", "money"), ("method", "text")]),
        "rows": rows, "totals": _sum(rows, "amount"), "subtitle_range": (d_from, d_to),
    }


def _inst_rows(c: Ctx, qs, with_late=False):
    rows = []
    for i in qs.prefetch_related("contract__units"):
        r = installment_row(i, c.t)
        row = {"tenant": r["tenant"], "phone": r["tenant_phone"], "property": r["property"], "unit": r["units"],
               "contract_number": r["contract_number"], "due_date": r["due_date"], "amount": r["amount"],
               "paid": r["paid"], "remaining": r["remaining"]}
        if with_late:
            row["days_late"] = r["days_late"]
        rows.append(row)
    return rows


def r_overdue(c: Ctx):
    qs = finance.installments_qs(c.prop, c.int("tenant")).filter(due_date__lt=c.t, remaining__gt=0).order_by(
        "due_date")
    rows = _inst_rows(c, qs, with_late=True)
    return {
        "columns": c.cols([("tenant", "text"), ("phone", "text"), ("property", "text"), ("unit", "text"),
                           ("contract_number", "text"), ("due_date", "date"), ("amount", "money"), ("paid", "money"),
                           ("remaining", "money"), ("days_late", "int")]),
        "rows": rows, "totals": _sum(rows, "amount", "paid", "remaining"),
    }


def r_upcoming(c: Ctx):
    d_to = c.date("date_to", date(c.year if c.year >= c.t.year else c.t.year, 12, 31))
    qs = finance.installments_qs(c.prop, c.int("tenant")).filter(
        due_date__gte=c.t, due_date__lte=d_to, remaining__gt=0).order_by("due_date")
    rows = _inst_rows(c, qs)
    return {
        "columns": c.cols([("tenant", "text"), ("phone", "text"), ("property", "text"), ("unit", "text"),
                           ("contract_number", "text"), ("due_date", "date"), ("amount", "money"), ("paid", "money"),
                           ("remaining", "money")]),
        "rows": rows, "totals": _sum(rows, "amount", "paid", "remaining"), "subtitle_range": (c.t, d_to),
    }


def r_expiring(c: Ctx):
    days = c.int("days", AppSettings.load().lease_expiry_days)
    qs = LeaseContract.objects.filter(
        status=LeaseContract.Status.ACTIVE, end_date__gte=c.t, end_date__lte=c.t + timedelta(days=days)
    ).select_related("tenant", "property").prefetch_related("units").order_by("end_date")
    if c.prop:
        qs = qs.filter(property_id=c.prop)
    rows = [{
        "contract_number": x.contract_number, "tenant": x.tenant.name, "phone": x.tenant.phone,
        "property": x.property.name, "unit": unit_names(x), "start_date": x.start_date, "end_date": x.end_date,
        "days_left": (x.end_date - c.t).days, "annual_rent": x.annual_rent,
    } for x in qs]
    return {
        "columns": c.cols([("contract_number", "text"), ("tenant", "text"), ("phone", "text"), ("property", "text"),
                           ("unit", "text"), ("start_date", "date"), ("end_date", "date"), ("days_left", "int"),
                           ("annual_rent", "money")]),
        "rows": rows, "totals": _sum(rows, "annual_rent"),
    }


def r_monthly(c: Ctx):
    rows = [{
        "month": MONTHS[c.lang][m["month"] - 1], "due": m["due"], "collected": m["collected"],
        "remaining": m["remaining"], "overdue": m["overdue"], "cash": m["cash"],
    } for m in finance.cashflow_months(c.year, c.prop, c.t)]
    return {
        "columns": c.cols([("month", "text"), ("due", "money"), ("collected", "money"), ("remaining", "money"),
                           ("overdue", "money"), ("cash", "money")]),
        "rows": rows, "totals": _sum(rows, "due", "collected", "remaining", "overdue", "cash"),
        "notes": ["عمود التحصيل النقدي الفعلي يعتمد على تاريخ استلام المبلغ وليس تاريخ الاستحقاق."
                  if c.lang == "ar" else "Actual cash is by the date money was received, not the due date."],
    }


def r_annual(c: Ctx):
    rows = [{**r, "collection_rate": finance.pct(r["collected"], r["due"])}
            for r in finance.yearly_comparison(c.prop)]
    totals = _sum(rows, "due", "collected", "remaining", "cash")
    totals["collection_rate"] = finance.pct(totals["collected"], totals["due"])
    return {
        "columns": c.cols([("year", "text"), ("due", "money"), ("collected", "money"), ("remaining", "money"),
                           ("collection_rate", "pct"), ("cash", "money")]),
        "rows": [{**r, "year": str(r["year"])} for r in rows], "totals": totals,
    }


def r_forecast(c: Ctx):
    start = c.t.replace(day=1)
    months = c.int("months", 12)
    rows, cumulative = [], ZERO
    insts = list(finance.installments_qs(c.prop).filter(
        due_date__gte=start, due_date__lt=start + relativedelta(months=months)))
    for k in range(months):
        m0 = start + relativedelta(months=k)
        m1 = m0 + relativedelta(months=1)
        part = [i for i in insts if m0 <= i.due_date < m1]
        due = sum((i.amount for i in part), ZERO)
        paid = sum((i.paid for i in part), ZERO)
        expected = due - paid
        cumulative += expected
        rows.append({"month": f"{MONTHS[c.lang][m0.month - 1]} {m0.year}", "due": due, "collected": paid,
                     "remaining": expected, "cumulative": cumulative})
    vac = finance.portfolio_stats(c.prop, c.t)["vacancy_potential"]
    return {
        "columns": c.cols([("month", "text"), ("due", "money"), ("collected", "money"), ("remaining", "money"),
                           ("cumulative", "money")]),
        "rows": rows, "totals": _sum(rows, "due", "collected", "remaining"),
        "notes": [
            ("التحصيل المتوقع مبني على العقود الموقعة وجداول الدفعات وليس مضمونًا. "
             f"القيمة الإيجارية السنوية المحتملة للوحدات الشاغرة: {vac:,.2f} ريال (غير مشمولة).")
            if c.lang == "ar" else
            ("Expected collections are based on signed contracts and schedules and are not guaranteed. "
             f"Potential annual rent of vacant units: SAR {vac:,.2f} (not included).")
        ],
    }


def r_statement(c: Ctx):
    tid = c.int("tenant")
    if not tid:
        raise ValidationError({"tenant": ["اختر المستأجر / Select a tenant"]})
    tenant = Tenant.objects.get(pk=tid)
    d_to = c.date("date_to", c.t)
    entries = []
    insts = finance.installments_qs(tenant_id=tid).filter(due_date__lte=d_to).prefetch_related("contract__units")
    if c.prop:
        insts = insts.filter(contract__property_id=c.prop)
    for i in insts:
        entries.append((i.due_date, 0, {
            "date": i.due_date, "description": f"{c.val('installment')} — {unit_names(i.contract)}",
            "contract_number": i.contract.contract_number, "debit": i.amount, "credit": ZERO,
        }))
    pays = Payment.objects.filter(tenant_id=tid, received_date__lte=d_to)
    if c.prop:
        pays = pays.filter(allocations__installment__contract__property_id=c.prop).distinct()
    for p in pays:
        desc = f"{c.val('payment')} {p.receipt_number} ({c.val(p.method)})"
        entries.append((p.received_date, 1, {
            "date": p.received_date, "description": desc, "contract_number": p.reference,
            "debit": ZERO, "credit": p.amount,
        }))
    entries.sort(key=lambda e: (e[0], e[1]))
    balance = ZERO
    rows = []
    for _, _, row in entries:
        balance += row["debit"] - row["credit"]
        rows.append({**row, "balance": balance})
    return {
        "columns": c.cols([("date", "date"), ("description", "text"), ("contract_number", "text"),
                           ("debit", "money"), ("credit", "money"), ("balance", "money")]),
        "rows": rows, "totals": {**_sum(rows, "debit", "credit"), "balance": balance},
        "subtitle_extra": tenant.name,
        "notes": ["الرصيد الموجب يعني مبالغ مستحقة على المستأجر حتى تاريخ الكشف."
                  if c.lang == "ar" else "A positive balance is the amount the tenant owes as of the statement date."],
    }


def r_property_revenue(c: Ctx):
    rows = [{
        "property": r["property"], "units": r["units"], "occupancy_rate": r["occupancy_rate"], "due": r["due"],
        "collected": r["collected"], "remaining": r["remaining"], "overdue": r["overdue"], "cash": r["cash"],
        "vacancy_potential": r["vacancy_potential"],
    } for r in finance.property_comparison(c.year, c.t) if not c.prop or r["property_id"] == c.prop]
    totals = _sum(rows, "units", "due", "collected", "remaining", "overdue", "cash", "vacancy_potential")
    return {
        "columns": c.cols([("property", "text"), ("units", "int"), ("occupancy_rate", "pct"), ("due", "money"),
                           ("collected", "money"), ("remaining", "money"), ("overdue", "money"), ("cash", "money"),
                           ("vacancy_potential", "money")]),
        "rows": rows, "totals": totals,
    }


BUILDERS = {
    "properties": r_properties, "occupancy": r_occupancy, "tenants": r_tenants, "paid": r_paid,
    "overdue": r_overdue, "upcoming": r_upcoming, "expiring": r_expiring, "monthly": r_monthly,
    "annual": r_annual, "forecast": r_forecast, "statement": r_statement, "property_revenue": r_property_revenue,
}


def build(key: str, params, lang="ar") -> dict:
    if key not in BUILDERS:
        raise ValidationError({"detail": "تقرير غير معروف / Unknown report"})
    c = Ctx(lang, params)
    out = BUILDERS[key](c)
    title = REPORTS[key][c.i]
    parts = []
    if c.prop:
        p = Property.objects.filter(id=c.prop).first()
        if p:
            parts.append(p.name)
    if out.pop("subtitle_extra", None):
        parts.insert(0, Tenant.objects.get(pk=c.int("tenant")).name)
    rng = out.pop("subtitle_range", None)
    if rng:
        parts.append(f"{rng[0]:%d/%m/%Y} — {rng[1]:%d/%m/%Y}")
    elif key in ("monthly", "properties", "property_revenue"):
        parts.append(str(c.year))
    parts.append(("تاريخ التقرير: " if c.lang == "ar" else "Generated: ") + c.t.strftime("%d/%m/%Y"))
    out.update({"key": key, "title": title, "subtitle": " | ".join(parts), "lang": c.lang})
    out.setdefault("notes", [])
    out.setdefault("totals", {})
    return out
