"""Lease contract business rules: validation, overlap prevention, activation, termination."""
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from rest_framework.exceptions import ValidationError

from ..models import LeaseContract, LeaseUnit, PaymentAllocation, RentInstallment, Unit
from .schedule import q2

ACTIVE = LeaseContract.Status.ACTIVE
TERMINATED = LeaseContract.Status.TERMINATED
DRAFT = LeaseContract.Status.DRAFT


def overlapping_contracts(unit_ids, start: date, end: date, exclude_contract_id=None):
    """Booked (non-draft) contracts sharing a unit with an overlapping period."""
    qs = (
        LeaseUnit.objects.filter(unit_id__in=unit_ids)
        .exclude(contract__status=DRAFT)
        .filter(contract__start_date__lte=end)
        .filter(
            Q(contract__status=ACTIVE, contract__end_date__gte=start)
            | Q(contract__status=TERMINATED, contract__terminated_on__gte=start)
        )
        .select_related("unit", "contract", "contract__tenant")
    )
    if exclude_contract_id:
        qs = qs.exclude(contract_id=exclude_contract_id)
    return list(qs)


def assert_no_overlap(unit_ids, start, end, exclude_contract_id=None):
    conflicts = overlapping_contracts(unit_ids, start, end, exclude_contract_id)
    if conflicts:
        details = [
            {
                "unit": lu.unit.name,
                "contract_number": lu.contract.contract_number,
                "tenant": lu.contract.tenant.name,
                "start_date": str(lu.contract.start_date),
                "end_date": str(lu.contract.effective_end),
            }
            for lu in conflicts
        ]
        raise ValidationError({
            "units": ["الوحدة مؤجرة بعقد آخر خلال فترة متداخلة / Unit already leased in an overlapping period"],
            "conflicts": details,
        })


def validate_installments(rows, total_value: Decimal):
    if not rows:
        raise ValidationError({"installments": ["جدول الدفعات فارغ / Payment schedule is empty"]})
    total = Decimal(0)
    for idx, r in enumerate(rows, start=1):
        amount = q2(r["amount"])
        if amount <= 0:
            raise ValidationError({"installments": [f"مبلغ الدفعة {idx} غير صحيح / Invalid amount in row {idx}"]})
        if not r.get("due_date"):
            raise ValidationError({"installments": [f"تاريخ الدفعة {idx} مطلوب / Due date required in row {idx}"]})
        total += amount
    if q2(total) != q2(total_value):
        raise ValidationError({
            "installments": [
                f"مجموع الدفعات ({q2(total)}) لا يساوي قيمة العقد ({q2(total_value)}) / "
                f"Schedule total does not equal contract value"
            ]
        })


@transaction.atomic
def save_contract(contract: LeaseContract, unit_ids, installment_rows, activate=False) -> LeaseContract:
    """Create/update a contract (must be draft when updating financial data)."""
    if contract.end_date < contract.start_date:
        raise ValidationError({"end_date": ["تاريخ النهاية قبل تاريخ البداية / End date before start date"]})
    unit_ids = list(dict.fromkeys(int(u) for u in unit_ids))
    if not unit_ids:
        raise ValidationError({"units": ["اختر وحدة واحدة على الأقل / Select at least one unit"]})
    units = list(Unit.objects.filter(id__in=unit_ids))
    if len(units) != len(unit_ids) or any(u.property_id != contract.property_id for u in units):
        raise ValidationError({"units": ["الوحدات يجب أن تتبع العقار المحدد / Units must belong to the selected property"]})
    validate_installments(installment_rows, contract.total_value)

    if contract.pk and PaymentAllocation.objects.filter(installment__contract=contract).exists():
        raise ValidationError({"detail": "لا يمكن تعديل جدول عقد عليه مدفوعات / Contract has payments; schedule locked"})

    if activate:
        contract.status = ACTIVE
    if contract.status != DRAFT:
        assert_no_overlap(unit_ids, contract.start_date, contract.end_date, contract.pk)

    contract.save()
    LeaseUnit.objects.filter(contract=contract).exclude(unit_id__in=unit_ids).delete()
    existing = set(LeaseUnit.objects.filter(contract=contract).values_list("unit_id", flat=True))
    LeaseUnit.objects.bulk_create([LeaseUnit(contract=contract, unit_id=u) for u in unit_ids if u not in existing])

    contract.installments.all().delete()
    rows = sorted(installment_rows, key=lambda r: str(r["due_date"]))
    RentInstallment.objects.bulk_create([
        RentInstallment(
            contract=contract, sequence=n, due_date=r["due_date"], amount=q2(r["amount"]),
            period_start=r.get("period_start") or None, period_end=r.get("period_end") or None,
            notes=r.get("notes") or "",
        )
        for n, r in enumerate(rows, start=1)
    ])
    return contract


@transaction.atomic
def activate(contract: LeaseContract):
    if contract.status != DRAFT:
        raise ValidationError({"detail": "العقد معتمد مسبقًا / Contract already active"})
    if not contract.installments.exists():
        raise ValidationError({"detail": "جدول الدفعات فارغ / Payment schedule is empty"})
    unit_ids = list(contract.lease_units.values_list("unit_id", flat=True))
    assert_no_overlap(unit_ids, contract.start_date, contract.end_date, contract.pk)
    contract.status = ACTIVE
    contract.save(update_fields=["status", "updated_at"])
    return contract


@transaction.atomic
def revert_to_draft(contract: LeaseContract):
    if PaymentAllocation.objects.filter(installment__contract=contract).exists():
        raise ValidationError({"detail": "لا يمكن إرجاع عقد عليه مدفوعات إلى مسودة / Contract has payments"})
    contract.status = DRAFT
    contract.terminated_on = None
    contract.save(update_fields=["status", "terminated_on", "updated_at"])
    return contract


@transaction.atomic
def terminate(contract: LeaseContract, on: date):
    if contract.status != ACTIVE:
        raise ValidationError({"detail": "يمكن إنهاء العقود المعتمدة فقط / Only active contracts can be terminated"})
    if on < contract.start_date or on > contract.end_date:
        raise ValidationError({"terminated_on": ["تاريخ الإنهاء خارج مدة العقد / Date outside contract period"]})
    contract.status = TERMINATED
    contract.terminated_on = on
    contract.save(update_fields=["status", "terminated_on", "updated_at"])
    # Future installments that were never paid are no longer due.
    contract.installments.filter(due_date__gt=on, allocations__isnull=True).delete()
    return contract
