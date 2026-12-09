"""Financial calculations.

Definitions (see the requirements, section 12):
  remaining(installment)  = amount - allocations to it
  overdue (arrears)       = sum(remaining) where due_date <  today
  upcoming                = sum(remaining) where due_date >= today
  year dues               = sum(amount)   where due_date in year           (accrual basis)
  collected of year dues  = sum(allocations to installments due in year)
  year cash collection    = sum(allocations of payments RECEIVED in year)  (cash basis)
  expected by year end    = year cash collection + remaining due between max(today, 1 Jan) and 31 Dec
Draft contracts are never counted. Contract value lives on the contract, never per unit.
"""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Min, Q, Sum
from django.db.models.functions import ExtractMonth, ExtractYear
from django.utils import timezone

from ..models import (
    ZERO, AppSettings, LeaseContract, LeaseUnit, Payment, PaymentAllocation, Property,
    RentInstallment, Tenant, Unit,
)

ACTIVE = LeaseContract.Status.ACTIVE
TERMINATED = LeaseContract.Status.TERMINATED
DRAFT = LeaseContract.Status.DRAFT


def today() -> date:
    return timezone.localdate()


def pct(part: Decimal, whole: Decimal) -> Decimal:
    if not whole:
        return Decimal("0.0")
    return (Decimal(part) * 100 / Decimal(whole)).quantize(Decimal("0.1"))


# ----------------------------------------------------------------- querysets
def installments_qs(property_id=None, tenant_id=None, contract_id=None):
    qs = RentInstallment.objects.counted().with_paid().select_related(
        "contract", "contract__tenant", "contract__property"
    )
    if property_id:
        qs = qs.filter(contract__property_id=property_id)
    if tenant_id:
        qs = qs.filter(contract__tenant_id=tenant_id)
    if contract_id:
        qs = qs.filter(contract_id=contract_id)
    return qs


def allocations_qs(property_id=None, tenant_id=None):
    qs = PaymentAllocation.objects.all()
    if property_id:
        qs = qs.filter(installment__contract__property_id=property_id)
    if tenant_id:
        qs = qs.filter(payment__tenant_id=tenant_id)
    return qs


def _sum(qs, field="amount") -> Decimal:
    return qs.aggregate(s=Sum(field))["s"] or ZERO


# ------------------------------------------------------------------- states
def installment_state(inst, t=None) -> str:
    t = t or today()
    remaining = inst.amount - inst.paid
    if remaining <= 0:
        return "paid"
    if inst.due_date < t:
        return "overdue"
    if inst.paid > 0:
        return "partial"
    if inst.due_date == t:
        return "due_today"
    return "upcoming"


def contract_state(c: LeaseContract, t=None) -> str:
    t = t or today()
    if c.status == DRAFT:
        return "draft"
    if c.status == TERMINATED and c.terminated_on and c.terminated_on < t:
        return "terminated"
    if c.start_date > t:
        return "upcoming"
    if c.end_date < t:
        return "renewed" if c.renewals.exists() else "expired"
    return "active"


def occupying_q(t, prefix="contract__"):
    """Q selecting contracts (via prefix) that occupy their units on date t."""
    p = prefix
    return Q(**{f"{p}start_date__lte": t}) & (
        Q(**{f"{p}status": ACTIVE, f"{p}end_date__gte": t})
        | Q(**{f"{p}status": TERMINATED, f"{p}terminated_on__gte": t})
    )


def totals(insts, t=None) -> dict:
    """Aggregate an iterable of installments annotated with `paid`."""
    t = t or today()
    due = paid = overdue = upcoming = ZERO
    for i in insts:
        due += i.amount
        paid += i.paid
        rem = i.amount - i.paid
        if rem > 0:
            if i.due_date < t:
                overdue += rem
            else:
                upcoming += rem
    return {
        "due": due, "collected": paid, "remaining": due - paid,
        "overdue": overdue, "upcoming": upcoming, "collection_rate": pct(paid, due),
    }


def contract_payment_flags(contract_ids, t=None, reminder_days=None) -> dict:
    """contract_id -> 'late' | 'due_soon' | 'good'."""
    t = t or today()
    if reminder_days is None:
        reminder_days = AppSettings.load().payment_reminder_days
    first_unpaid = dict(
        RentInstallment.objects.with_paid()
        .filter(contract_id__in=list(contract_ids), remaining__gt=0)
        .values("contract_id").annotate(m=Min("due_date")).values_list("contract_id", "m")
    )
    flags = {}
    for cid in contract_ids:
        m = first_unpaid.get(cid)
        if m is None:
            flags[cid] = "good"
        elif m < t:
            flags[cid] = "late"
        elif m <= t + timedelta(days=reminder_days):
            flags[cid] = "due_soon"
        else:
            flags[cid] = "good"
    return flags


def unit_states(property_id=None, t=None) -> dict:
    """unit_id -> {occupancy, payment, contract_id, tenant_id, tenant_name}.

    occupancy ('occupied'/'vacant') is independent from payment status
    ('good'/'due_soon'/'late') so a late tenant never makes a unit look vacant."""
    t = t or today()
    units = Unit.objects.all()
    if property_id:
        units = units.filter(property_id=property_id)
    lus = LeaseUnit.objects.filter(occupying_q(t)).select_related("contract__tenant")
    if property_id:
        lus = lus.filter(unit__property_id=property_id)
    by_unit = {lu.unit_id: lu.contract for lu in lus}
    flags = contract_payment_flags({c.id for c in by_unit.values()}, t)
    result = {}
    for uid in units.values_list("id", flat=True):
        c = by_unit.get(uid)
        if c:
            result[uid] = {
                "occupancy": "occupied", "payment": flags.get(c.id, "good"), "contract_id": c.id,
                "tenant_id": c.tenant_id, "tenant_name": c.tenant.name, "contract_end": c.effective_end,
            }
        else:
            result[uid] = {"occupancy": "vacant", "payment": None, "contract_id": None,
                           "tenant_id": None, "tenant_name": None, "contract_end": None}
    return result


def portfolio_stats(property_id=None, t=None) -> dict:
    t = t or today()
    units = Unit.objects.all()
    props = Property.objects.all()
    if property_id:
        units = units.filter(property_id=property_id)
        props = props.filter(id=property_id)
    states = unit_states(property_id, t)
    occupied = [uid for uid, s in states.items() if s["occupancy"] == "occupied"]
    vacant_ids = [uid for uid, s in states.items() if s["occupancy"] == "vacant"]
    late_tenants = {s["tenant_id"] for s in states.values() if s["payment"] == "late"}
    # tenants late on any counted contract (not only on currently occupying ones)
    late_tenants |= set(
        installments_qs(property_id).filter(due_date__lt=t, remaining__gt=0)
        .values_list("contract__tenant_id", flat=True).distinct()
    )
    days = AppSettings.load().lease_expiry_days
    expiring = LeaseContract.objects.filter(status=ACTIVE, end_date__gte=t, end_date__lte=t + timedelta(days=days))
    if property_id:
        expiring = expiring.filter(property_id=property_id)
    total = len(states)
    return {
        "properties": props.count(),
        "units": total,
        "shops": units.filter(kind=Unit.Kind.SHOP).count(),
        "apartments": units.filter(kind=Unit.Kind.APARTMENT).count(),
        "offices": units.filter(kind=Unit.Kind.OFFICE).count(),
        "warehouses": units.filter(kind=Unit.Kind.WAREHOUSE).count(),
        "occupied": len(occupied),
        "vacant": len(vacant_ids),
        "occupancy_rate": pct(len(occupied), total),
        "late_tenants": len(late_tenants - {None}),
        "expiring_contracts": expiring.count(),
        "vacancy_potential": _sum(Unit.objects.filter(id__in=vacant_ids), "expected_annual_rent"),
    }


# -------------------------------------------------------------- year summary
def year_summary(year: int, property_id=None, t=None) -> dict:
    t = t or today()
    jan1, dec31 = date(year, 1, 1), date(year, 12, 31)
    base = installments_qs(property_id)
    year_insts = list(base.filter(due_date__range=(jan1, dec31)))
    s = totals(year_insts, t)

    cash = _sum(allocations_qs(property_id).filter(payment__received_date__range=(jan1, dec31)))
    expected_from = max(t, jan1)
    to_collect = sum(
        (i.amount - i.paid for i in year_insts if i.due_date >= expected_from and i.amount > i.paid), ZERO
    )
    all_overdue = sum((i.remaining for i in base.filter(due_date__lt=t, remaining__gt=0)), ZERO)
    upcoming_window = list(base.filter(due_date__gte=t, due_date__lte=t + timedelta(days=90), remaining__gt=0))

    def within(days):
        limit = t + timedelta(days=days)
        return sum((i.remaining for i in upcoming_window if i.due_date <= limit), ZERO)

    next_year = totals(base.filter(due_date__year=year + 1), t)
    stats_vacancy = portfolio_stats(property_id, t)["vacancy_potential"]
    contractual_annual = _sum(
        LeaseContract.objects.filter(occupying_q(t, prefix="")).filter(
            **({"property_id": property_id} if property_id else {})
        ), "annual_rent"
    )
    return {
        "year": year,
        "year_due": s["due"],
        "collected": s["collected"],
        "remaining": s["remaining"],
        "overdue": s["overdue"],
        "upcoming": s["upcoming"],
        "collection_rate": s["collection_rate"],
        "cash_collected": cash,
        "all_overdue": all_overdue,
        "due_30": within(30),
        "due_60": within(60),
        "due_90": within(90),
        "to_collect_until_year_end": to_collect,
        "expected_by_year_end": cash + to_collect,
        "next_year_due": next_year["due"],
        "next_year_remaining": next_year["remaining"],
        "vacancy_potential": stats_vacancy,
        "contractual_annual": contractual_annual,
        "total_capacity": contractual_annual + stats_vacancy,
    }


def cashflow_months(year: int, property_id=None, t=None) -> list[dict]:
    t = t or today()
    rows = [
        {"month": m, "due": ZERO, "collected": ZERO, "remaining": ZERO, "overdue": ZERO,
         "cash": ZERO, "count": 0}
        for m in range(1, 13)
    ]
    for i in installments_qs(property_id).filter(due_date__year=year):
        r = rows[i.due_date.month - 1]
        r["due"] += i.amount
        r["collected"] += i.paid
        r["remaining"] += i.amount - i.paid
        r["count"] += 1
        if i.due_date < t:
            r["overdue"] += i.amount - i.paid
    cash = (
        allocations_qs(property_id).filter(payment__received_date__year=year)
        .annotate(m=ExtractMonth("payment__received_date")).values("m").annotate(s=Sum("amount"))
    )
    for c in cash:
        rows[c["m"] - 1]["cash"] += c["s"] or ZERO
    return rows


def yearly_comparison(property_id=None, years=None) -> list[dict]:
    base = installments_qs(property_id)
    due = dict(base.annotate(y=ExtractYear("due_date")).values("y").annotate(s=Sum("amount")).values_list("y", "s"))
    collected = dict(
        allocations_qs(property_id).annotate(y=ExtractYear("installment__due_date"))
        .values("y").annotate(s=Sum("amount")).values_list("y", "s")
    )
    cash = dict(
        allocations_qs(property_id).annotate(y=ExtractYear("payment__received_date"))
        .values("y").annotate(s=Sum("amount")).values_list("y", "s")
    )
    if years is None:
        years = sorted(set(due) | set(cash))
    return [
        {"year": y, "due": due.get(y) or ZERO, "collected": collected.get(y) or ZERO,
         "remaining": (due.get(y) or ZERO) - (collected.get(y) or ZERO), "cash": cash.get(y) or ZERO}
        for y in years
    ]


def property_comparison(year: int, t=None) -> list[dict]:
    t = t or today()
    by_prop = defaultdict(list)
    for i in installments_qs().filter(due_date__year=year):
        by_prop[i.contract.property_id].append(i)
    cash = dict(
        allocations_qs().filter(payment__received_date__year=year)
        .values("installment__contract__property_id").annotate(s=Sum("amount"))
        .values_list("installment__contract__property_id", "s")
    )
    states = unit_states(None, t)
    unit_props = dict(Unit.objects.values_list("id", "property_id"))
    unit_rents = dict(Unit.objects.values_list("id", "expected_annual_rent"))
    out = []
    for p in Property.objects.all():
        s = totals(by_prop.get(p.id, []), t)
        p_units = [u for u, pid in unit_props.items() if pid == p.id]
        occ = sum(1 for u in p_units if states[u]["occupancy"] == "occupied")
        vac_pot = sum((unit_rents[u] for u in p_units if states[u]["occupancy"] == "vacant"), ZERO)
        out.append({
            "property_id": p.id, "property": p.name, **s, "cash": cash.get(p.id) or ZERO,
            "units": len(p_units), "occupied": occ, "vacant": len(p_units) - occ,
            "occupancy_rate": pct(occ, len(p_units)), "vacancy_potential": vac_pot,
        })
    return out


# ---------------------------------------------------------- serialization aid
def installment_row(i, t=None) -> dict:
    t = t or today()
    c = i.contract
    return {
        "id": i.id,
        "contract_id": c.id,
        "contract_number": c.contract_number,
        "tenant_id": c.tenant_id,
        "tenant": c.tenant.name,
        "tenant_phone": c.tenant.phone,
        "property_id": c.property_id,
        "property": c.property.name,
        "units": unit_names(c),
        "sequence": i.sequence,
        "due_date": i.due_date,
        "amount": i.amount,
        "paid": i.paid,
        "remaining": i.amount - i.paid,
        "state": installment_state(i, t),
        "is_partial": i.paid > 0 and i.amount > i.paid,
        "days_late": (t - i.due_date).days if (i.due_date < t and i.amount > i.paid) else 0,
    }


_unit_cache_key = "_unit_names_cache"


def unit_names(contract) -> str:
    cached = getattr(contract, _unit_cache_key, None)
    if cached is None:
        cached = "، ".join(u.name for u in contract.units.all())
        setattr(contract, _unit_cache_key, cached)
    return cached


def tenant_overdue_list(property_id=None, t=None, limit=None) -> list[dict]:
    t = t or today()
    groups = {}
    for i in installments_qs(property_id).filter(due_date__lt=t, remaining__gt=0).order_by("due_date"):
        tid = i.contract.tenant_id
        g = groups.setdefault(tid, {
            "tenant_id": tid, "tenant": i.contract.tenant.name, "phone": i.contract.tenant.phone,
            "overdue": ZERO, "count": 0, "oldest_due": i.due_date, "properties": set(), "units": set(),
        })
        g["overdue"] += i.remaining
        g["count"] += 1
        g["properties"].add(i.contract.property.name)
        g["units"].add(unit_names(i.contract))
    rows = sorted(groups.values(), key=lambda g: -g["overdue"])
    for g in rows:
        g["properties"] = "، ".join(sorted(g["properties"]))
        g["units"] = "، ".join(sorted(g["units"]))
        g["days_late"] = (t - g["oldest_due"]).days
    return rows[:limit] if limit else rows


def tenant_balance(tenant_id, t=None) -> dict:
    t = t or today()
    insts = list(installments_qs(tenant_id=tenant_id))
    s = totals(insts, t)
    contracts_value = _sum(LeaseContract.objects.filter(tenant_id=tenant_id).exclude(status=DRAFT), "total_value")
    return {**s, "contracts_value": contracts_value,
            "payments_total": _sum(Payment.objects.filter(tenant_id=tenant_id))}


def contract_balance(contract_id, t=None) -> dict:
    t = t or today()
    insts = list(RentInstallment.objects.with_paid().filter(contract_id=contract_id))
    s = totals(insts, t)
    nxt = next((i for i in insts if i.amount > i.paid), None)
    s["next_installment"] = (
        {"id": nxt.id, "due_date": nxt.due_date, "amount": nxt.amount, "remaining": nxt.amount - nxt.paid}
        if nxt else None
    )
    return s
