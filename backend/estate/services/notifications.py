"""In-app alerts, regenerated from the live data (idempotent, keyed)."""
from datetime import timedelta

from django.core.cache import cache
from django.db import transaction

from ..models import AppSettings, LeaseContract, Notification
from .finance import installments_qs, today, unit_names


def _desired(t):
    cfg = AppSettings.load()
    items = {}
    soon = t + timedelta(days=cfg.payment_reminder_days)
    for i in installments_qs().filter(remaining__gt=0, due_date__lte=soon).prefetch_related("contract__units"):
        c = i.contract
        overdue = i.due_date < t
        kind = Notification.Kind.PAYMENT_OVERDUE if overdue else Notification.Kind.PAYMENT_DUE_SOON
        items[f"{'overdue' if overdue else 'due'}:{i.id}"] = {
            "kind": kind, "date": i.due_date, "tenant_id": c.tenant_id, "contract_id": c.id,
            "data": {
                "tenant": c.tenant.name, "property": c.property.name, "units": unit_names(c),
                "amount": str(i.remaining), "due_date": str(i.due_date), "installment_id": i.id,
                "days_late": (t - i.due_date).days if overdue else 0,
            },
        }
    contracts = (
        LeaseContract.objects.filter(status=LeaseContract.Status.ACTIVE)
        .filter(end_date__gte=t - timedelta(days=30), end_date__lte=t + timedelta(days=cfg.lease_expiry_days))
        .select_related("tenant", "property").prefetch_related("units", "renewals")
    )
    for c in contracts:
        if c.renewals.exists():
            continue
        ended = c.end_date < t
        kind = Notification.Kind.LEASE_ENDED if ended else Notification.Kind.LEASE_ENDING_SOON
        items[f"{'ended' if ended else 'ending'}:{c.id}"] = {
            "kind": kind, "date": c.end_date, "tenant_id": c.tenant_id, "contract_id": c.id,
            "data": {
                "tenant": c.tenant.name, "property": c.property.name, "units": unit_names(c),
                "contract_number": c.contract_number, "end_date": str(c.end_date),
                "days_left": (c.end_date - t).days,
            },
        }
    return items


def sync_notifications(force=False):
    """Bring the Notification table in line with the current data.
    Throttled to once a minute unless forced (data changes force it)."""
    if not force and cache.get("notifications_synced"):
        return
    t = today()
    desired = _desired(t)
    with transaction.atomic():
        existing = {n.key: n for n in Notification.objects.all()}
        stale = [k for k in existing if k not in desired]
        Notification.objects.filter(key__in=stale).delete()
        new = []
        for key, d in desired.items():
            n = existing.get(key)
            if n is None:
                new.append(Notification(key=key, **d))
            elif n.data != d["data"] or n.date != d["date"]:
                n.data, n.date = d["data"], d["date"]
                n.save(update_fields=["data", "date", "updated_at"])
        Notification.objects.bulk_create(new)
    cache.set("notifications_synced", True, 60)


def invalidate():
    cache.delete("notifications_synced")
