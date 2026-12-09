"""Demo data covering the main scenarios: multi-unit contracts, partial payments,
advance payments, contracts spanning two years, renewals and vacant units."""
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from estate.models import LeaseContract, Property, PropertyFloor, RentInstallment, Tenant, Unit
from estate.services import leases, payments
from estate.services.schedule import default_total_value, generate_schedule


def make_building(name, code, district, layout):
    prop = Property.objects.create(name=name, code=code, city="الرياض", district=district,
                                   address=f"حي {district}، الرياض")
    for level, floor_name, count, kind, rent in layout:
        floor = PropertyFloor.objects.create(property=prop, name=floor_name, level=level)
        for i in range(1, count + 1):
            number = f"{i:02d}" if level == 0 else f"{level}{i:02d}"
            label = "محل" if kind == "shop" else "شقة"
            Unit.objects.create(property=prop, floor=floor, number=number, name=f"{label} {number}", kind=kind,
                                expected_annual_rent=Decimal(rent), sort_order=i)
    return prop


def contract(number, tenant, prop, unit_numbers, start, end, annual, freq, first=None):
    c = LeaseContract(
        tenant=tenant, property=prop, contract_number=number, start_date=start, end_date=end,
        annual_rent=Decimal(annual), total_value=default_total_value(Decimal(annual), start, end),
        payment_frequency=freq, first_payment_date=first or start,
    )
    units = Unit.objects.filter(property=prop, number__in=unit_numbers)
    leases.save_contract(c, [u.id for u in units], generate_schedule(start, end, annual, freq, first or start),
                         activate=True)
    return c


def pay(tenant, amount, when, contract_obj=None, method="bank_transfer", historical=False):
    return payments.create_payment(tenant=tenant, amount=Decimal(amount), received_date=when,
                                   contract_id=contract_obj.id if contract_obj else None, method=method,
                                   is_historical=historical)


class Command(BaseCommand):
    help = "Load demo data (only when the database has no properties)."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Seed even if properties exist")

    @transaction.atomic
    def handle(self, *args, **opts):
        if Property.objects.exists() and not opts["force"]:
            self.stdout.write("Data exists; skipping demo seed.")
            return
        yas = make_building("عمارة حي الياسمين", "YAS-01", "الياسمين", [
            (0, "الدور الأرضي", 6, "shop", 55000), (1, "الدور الأول", 4, "apartment", 32000),
            (2, "الدور الثاني", 4, "apartment", 32000)])
        nar = make_building("عمارة حي النرجس", "NAR-01", "النرجس", [
            (0, "الدور الأرضي", 8, "shop", 48000), (1, "الدور الأول", 3, "apartment", 30000)])

        T = lambda name, kind, idn, phone, act="": Tenant.objects.create(  # noqa: E731
            name=name, kind=kind, id_number=idn, phone=phone, activity=act)
        ahmad = T("أحمد بن علي القحطاني", "individual", "1012345678", "0501234567", "مطعم")
        rawabi = T("شركة الروابي للتجارة", "company", "1010654321", "0559876543", "ملابس جاهزة")
        mohammed = T("محمد عبدالله السبيعي", "individual", "1023456789", "0533334444")
        khalid = T("خالد إبراهيم الدوسري", "individual", "1034567890", "0544445555")
        noor = T("مؤسسة نور الصباح", "establishment", "7012345678", "0566667777", "صيدلية")
        sara = T("سارة محمد العتيبي", "individual", "1045678901", "0577778888")
        faisal = T("فيصل سعد الشمري", "individual", "1056789012", "0588889999", "مغسلة")
        bader = T("بدر ناصر الحربي", "individual", "1067890123", "0599990000")

        # 1) Shop 01 — full year 2026, quarterly, fully paid on time
        c1 = contract("YAS-2026-001", ahmad, yas, ["01"], date(2026, 1, 1), date(2026, 12, 31), 60000, "quarterly")
        for d in (date(2026, 1, 2), date(2026, 4, 1), date(2026, 7, 3), date(2026, 10, 1)):
            pay(ahmad, 15000, d, c1)

        # 2) Shops 02+03 — one multi-unit contract, semi-annual, second installment partially paid
        c2 = contract("YAS-2026-002", rawabi, yas, ["02", "03"], date(2026, 3, 1), date(2027, 2, 28), 100000,
                      "semiannual")
        pay(rawabi, 50000, date(2026, 3, 1), c2)
        pay(rawabi, 20000, date(2026, 9, 10), c2)

        # 3) Apartment 101 — 1 Oct 2026 → 30 Sep 2027, monthly 10,000 (spans two years)
        c3 = contract("YAS-2026-003", mohammed, yas, ["101"], date(2026, 10, 1), date(2027, 9, 30), 120000,
                      "monthly")
        pay(mohammed, 10000, date(2026, 10, 1), c3)
        pay(mohammed, 10000, date(2026, 11, 2), c3)  # December left unpaid -> overdue

        # 4) Apartment 102 — annual, paid
        c4 = contract("YAS-2026-004", sara, yas, ["102"], date(2026, 6, 1), date(2027, 5, 31), 30000, "annual")
        pay(sara, 30000, date(2026, 6, 1), c4, method="cash")

        # 5) Shop 05 — legacy two-year contract (pre-system), ending this month, last installment overdue
        c5 = contract("YAS-2025-005", noor, yas, ["05"], date(2025, 1, 1), date(2026, 12, 31), 45000, "semiannual")
        for d in (date(2025, 1, 5), date(2025, 7, 2), date(2026, 1, 4)):
            pay(noor, 22500, d, c5, historical=True)

        # 6) Apartment 201 — quarterly, next installment due within days
        c6 = contract("YAS-2026-006", khalid, yas, ["201"], date(2026, 3, 15), date(2027, 3, 14), 32000,
                      "quarterly")
        for d in (date(2026, 3, 15), date(2026, 6, 14), date(2026, 9, 15)):
            pay(khalid, 8000, d, c6)

        # 7) Narjis shops 01-03 — laundry, monthly, paid in advance including January 2027
        c7 = contract("NAR-2026-001", faisal, nar, ["01"], date(2026, 7, 1), date(2027, 6, 30), 48000, "monthly")
        for m in range(7, 13):
            pay(faisal, 4000, date(2026, m, 1), c7)
        pay(faisal, 4000, date(2026, 12, 1), c7)  # advance payment for January 2027

        # 8) Narjis shop 02 — expired 2025 contract renewed for 2026
        old = contract("NAR-2025-002", bader, nar, ["02"], date(2025, 1, 1), date(2025, 12, 31), 44000, "annual")
        pay(bader, 44000, date(2025, 1, 3), old, historical=True)
        new = contract("NAR-2026-002", bader, nar, ["02"], date(2026, 1, 1), date(2026, 12, 31), 46000,
                       "semiannual")
        new.renewed_from = old
        new.save(update_fields=["renewed_from"])
        pay(bader, 23000, date(2026, 1, 2), new)  # July installment overdue

        # 9) Narjis apartment 101 — starts next year (upcoming)
        contract("NAR-2027-003", sara, nar, ["101"], date(2027, 1, 1), date(2027, 12, 31), 30000, "annual")

        self.stdout.write(self.style.SUCCESS(
            f"Demo data loaded: {Property.objects.count()} properties, {Unit.objects.count()} units, "
            f"{LeaseContract.objects.count()} contracts, {RentInstallment.objects.count()} installments."
        ))
