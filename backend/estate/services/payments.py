"""Recording payments and allocating them to installments."""
from decimal import Decimal

from django.db import transaction
from rest_framework.exceptions import ValidationError

from ..models import ZERO, LeaseContract, Payment, PaymentAllocation, RentInstallment
from .finance import today
from .schedule import q2


def open_installments(tenant_id, contract_id=None):
    qs = (
        RentInstallment.objects.counted().with_paid()
        .filter(contract__tenant_id=tenant_id, remaining__gt=0)
        .select_related("contract", "contract__property")
        .order_by("due_date", "sequence", "id")
    )
    if contract_id:
        qs = qs.filter(contract_id=contract_id)
    return qs


def auto_allocate(tenant_id, amount: Decimal, contract_id=None) -> list[dict]:
    """Allocate oldest-due first (FIFO)."""
    left = q2(amount)
    out = []
    for inst in open_installments(tenant_id, contract_id):
        if left <= 0:
            break
        part = min(left, inst.remaining)
        out.append({"installment": inst.id, "amount": part})
        left -= part
    if left > 0:
        raise ValidationError({
            "amount": [f"المبلغ يتجاوز المستحقات المفتوحة بمقدار {left} / Amount exceeds open balance by {left}"]
        })
    return out


@transaction.atomic
def create_payment(*, tenant, amount, received_date, allocations=None, contract_id=None, **fields) -> Payment:
    amount = q2(amount)
    if amount <= 0:
        raise ValidationError({"amount": ["المبلغ يجب أن يكون أكبر من صفر / Amount must be positive"]})
    if received_date > today():
        raise ValidationError({"received_date": ["تاريخ الاستلام في المستقبل / Received date is in the future"]})
    if not allocations:
        allocations = auto_allocate(tenant.id, amount, contract_id)

    alloc_total = q2(sum((Decimal(str(a["amount"])) for a in allocations), ZERO))
    if alloc_total != amount:
        raise ValidationError({
            "allocations": [f"مجموع التوزيع ({alloc_total}) لا يساوي المبلغ ({amount}) / Allocations must equal amount"]
        })

    ids = [int(a["installment"]) for a in allocations]
    if len(set(ids)) != len(ids):
        raise ValidationError({"allocations": ["دفعة مكررة / Duplicate installment"]})
    # Lock the rows so concurrent payments cannot over-allocate.
    list(RentInstallment.objects.select_for_update().filter(id__in=ids))
    insts = {
        i.id: i for i in RentInstallment.objects.with_paid().filter(id__in=ids).select_related("contract")
    }
    for a in allocations:
        inst = insts.get(int(a["installment"]))
        part = q2(a["amount"])
        if inst is None or inst.contract.tenant_id != tenant.id or inst.contract.status == LeaseContract.Status.DRAFT:
            raise ValidationError({"allocations": ["دفعة غير صالحة لهذا المستأجر / Installment not valid for tenant"]})
        if part <= 0 or part > inst.remaining:
            raise ValidationError({
                "allocations": [
                    f"المبلغ المخصص للدفعة المستحقة في {inst.due_date} يتجاوز المتبقي ({inst.remaining}) / "
                    f"Allocation exceeds remaining"
                ]
            })

    payment = Payment.objects.create(tenant=tenant, amount=amount, received_date=received_date, **fields)
    PaymentAllocation.objects.bulk_create([
        PaymentAllocation(payment=payment, installment_id=int(a["installment"]), amount=q2(a["amount"]))
        for a in allocations
    ])
    return payment
