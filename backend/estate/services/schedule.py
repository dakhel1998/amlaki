"""Generation of rent installment schedules for lease contracts."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from dateutil.relativedelta import relativedelta

CENT = Decimal("0.01")
STEP_MONTHS = {"monthly": 1, "quarterly": 3, "semiannual": 6, "annual": 12}


def q2(value) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def contract_months(start: date, end: date) -> Decimal:
    """Length of the inclusive period [start, end] in months.

    Whole calendar months are counted exactly; leftover days are a fraction of the
    following month (e.g. 1 Jan - 15 Feb = 1 + 15/28 months)."""
    if end < start:
        return Decimal(0)
    rd = relativedelta(end + timedelta(days=1), start)
    months = rd.years * 12 + rd.months
    result = Decimal(months)
    if rd.days:
        anchor = start + relativedelta(months=months)
        nxt = start + relativedelta(months=months + 1)
        result += Decimal(rd.days) / Decimal((nxt - anchor).days)
    return result


def default_total_value(annual_rent, start: date, end: date) -> Decimal:
    return q2(Decimal(annual_rent) * contract_months(start, end) / 12)


def generate_schedule(start: date, end: date, annual_rent, frequency: str,
                      first_payment_date: date | None = None, total_value=None) -> list[dict]:
    """Return a list of installments: dicts with sequence, due_date, amount,
    period_start, period_end. The amounts always sum exactly to total_value."""
    annual_rent = Decimal(annual_rent)
    first = first_payment_date or start
    total = q2(total_value) if total_value not in (None, "") else default_total_value(annual_rent, start, end)

    if frequency not in STEP_MONTHS:  # custom: one row the owner can split/edit
        return [{
            "sequence": 1, "due_date": first, "amount": total,
            "period_start": start, "period_end": end,
        }]

    step = STEP_MONTHS[frequency]
    rows = []
    k = 0
    while True:
        p_start = start + relativedelta(months=k * step)
        if p_start > end:
            break
        p_end = min(start + relativedelta(months=(k + 1) * step) - timedelta(days=1), end)
        rows.append({
            "sequence": k + 1,
            # anchored on the first due date (not iterated) to avoid day drift
            "due_date": first + relativedelta(months=k * step),
            "amount": q2(annual_rent * contract_months(p_start, p_end) / 12),
            "period_start": p_start,
            "period_end": p_end,
        })
        k += 1

    if not rows:
        return rows

    computed = sum((r["amount"] for r in rows), Decimal(0))
    if computed and computed != total:
        # Scale proportionally to an explicitly agreed total contract value.
        for r in rows:
            r["amount"] = q2(r["amount"] * total / computed)
    # Put any rounding difference on the last installment so the sum is exact.
    diff = total - sum((r["amount"] for r in rows), Decimal(0))
    rows[-1]["amount"] = q2(rows[-1]["amount"] + diff)
    return rows
