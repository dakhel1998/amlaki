"""Tests for the financial rules: schedules, partial/advance/late payments, contracts spanning
two years, multi-unit contracts, overlap prevention and the year summary."""
from datetime import date
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from estate.models import LeaseContract, Payment, Property, PropertyFloor, RentInstallment, Tenant, Unit
from estate.services import finance, leases, payments
from estate.services.schedule import contract_months, default_total_value, generate_schedule

D = Decimal


def freeze(day):
    """Freeze 'today' (Asia/Riyadh local date) for the whole stack."""
    return mock.patch("django.utils.timezone.localdate", return_value=day)


class Fixture(TestCase):
    def setUp(self):
        self.prop = Property.objects.create(name="عمارة 1")
        self.prop2 = Property.objects.create(name="عمارة 2")
        g = PropertyFloor.objects.create(property=self.prop, name="الأرضي", level=0)
        g2 = PropertyFloor.objects.create(property=self.prop2, name="الأرضي", level=0)
        self.u1 = Unit.objects.create(property=self.prop, floor=g, number="01", name="محل 01",
                                      expected_annual_rent=D("50000"))
        self.u2 = Unit.objects.create(property=self.prop, floor=g, number="02", name="محل 02",
                                      expected_annual_rent=D("40000"))
        self.u3 = Unit.objects.create(property=self.prop, floor=g, number="03", name="محل 03",
                                      expected_annual_rent=D("30000"))
        self.v1 = Unit.objects.create(property=self.prop2, floor=g2, number="01", name="محل 01",
                                      expected_annual_rent=D("20000"))
        self.ahmad = Tenant.objects.create(name="أحمد")
        self.khalid = Tenant.objects.create(name="خالد")

    def contract(self, number, tenant, units, start, end, annual, freq, total=None, activate=True, prop=None):
        c = LeaseContract(
            tenant=tenant, property=prop or self.prop, contract_number=number, start_date=start, end_date=end,
            annual_rent=D(annual), total_value=D(total) if total else default_total_value(D(annual), start, end),
            payment_frequency=freq, first_payment_date=start,
        )
        rows = generate_schedule(start, end, D(annual), freq, start, c.total_value)
        return leases.save_contract(c, [u.id for u in units], rows, activate=activate)

    def pay(self, tenant, amount, when, contract=None, allocations=None):
        with freeze(max(when, date(2026, 12, 31))):
            return payments.create_payment(tenant=tenant, amount=D(amount), received_date=when,
                                           contract_id=contract.id if contract else None, allocations=allocations)


class ScheduleTests(TestCase):
    def test_frequencies_for_60000_per_year(self):
        start, end = date(2027, 1, 1), date(2027, 12, 31)
        expected = {"monthly": (12, D("5000")), "quarterly": (4, D("15000")),
                    "semiannual": (2, D("30000")), "annual": (1, D("60000"))}
        for freq, (count, amount) in expected.items():
            rows = generate_schedule(start, end, D("60000"), freq)
            self.assertEqual(len(rows), count, freq)
            self.assertTrue(all(r["amount"] == amount for r in rows), freq)
            self.assertEqual(sum(r["amount"] for r in rows), D("60000"))

    def test_due_dates_do_not_drift(self):
        rows = generate_schedule(date(2026, 1, 31), date(2026, 12, 30), D("12000"), "monthly")
        self.assertEqual([r["due_date"].day for r in rows[:4]], [31, 28, 31, 30])

    def test_multi_year_contract_with_partial_final_period(self):
        rows = generate_schedule(date(2026, 1, 1), date(2027, 6, 30), D("60000"), "annual")
        self.assertEqual([r["amount"] for r in rows], [D("60000.00"), D("30000.00")])
        self.assertEqual(contract_months(date(2026, 1, 1), date(2027, 6, 30)), D(18))

    def test_rounding_sums_exactly(self):
        rows = generate_schedule(date(2026, 1, 1), date(2026, 12, 31), D("100000"), "monthly")
        self.assertEqual(sum(r["amount"] for r in rows), D("100000.00"))
        self.assertTrue(all(isinstance(r["amount"], Decimal) for r in rows))

    def test_agreed_total_value_is_respected(self):
        rows = generate_schedule(date(2026, 1, 1), date(2026, 12, 31), D("60000"), "quarterly",
                                 total_value=D("57000"))
        self.assertEqual(sum(r["amount"] for r in rows), D("57000.00"))
        self.assertEqual(rows[0]["amount"], D("14250.00"))

    def test_custom_frequency_single_editable_row(self):
        rows = generate_schedule(date(2026, 1, 1), date(2026, 12, 31), D("60000"), "custom")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["amount"], D("60000.00"))


class YearSplitTests(Fixture):
    def test_contract_spanning_two_years_is_split_by_due_date(self):
        """Requirement example: 1 Oct 2026 – 30 Sep 2027, 120,000, monthly 10,000."""
        self.contract("C1", self.ahmad, [self.u1], date(2026, 10, 1), date(2027, 9, 30), 120000, "monthly")
        t = date(2026, 9, 1)
        self.assertEqual(finance.year_summary(2026, t=t)["year_due"], D("30000.00"))
        self.assertEqual(finance.year_summary(2027, t=t)["year_due"], D("90000.00"))

    def test_draft_contracts_are_not_counted(self):
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual",
                      activate=False)
        self.assertEqual(finance.year_summary(2026, t=date(2026, 6, 1))["year_due"], D("0"))


class PaymentTests(Fixture):
    def setUp(self):
        super().setUp()
        self.c = self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000,
                               "quarterly")
        self.insts = list(self.c.installments.order_by("due_date"))

    def test_partial_payment(self):
        self.pay(self.ahmad, 10000, date(2026, 1, 5), self.c)
        i = RentInstallment.objects.with_paid().get(pk=self.insts[0].pk)
        self.assertEqual(i.paid, D("10000.00"))
        self.assertEqual(i.remaining, D("5000.00"))
        self.assertEqual(finance.installment_state(i, date(2025, 12, 31)), "partial")
        self.assertEqual(finance.installment_state(i, date(2026, 1, 10)), "overdue")
        s = finance.year_summary(2026, t=date(2026, 2, 1))
        self.assertEqual(s["collected"], D("10000.00"))
        self.assertEqual(s["overdue"], D("5000.00"))
        self.assertEqual(s["upcoming"], D("45000.00"))
        self.assertEqual(s["remaining"], s["overdue"] + s["upcoming"])

    def test_one_payment_covers_several_installments(self):
        p = self.pay(self.ahmad, 30000, date(2026, 1, 2), self.c)
        self.assertEqual(p.allocations.count(), 2)
        s = finance.year_summary(2026, t=date(2026, 1, 3))
        self.assertEqual(s["collected"], D("30000.00"))
        self.assertEqual(s["collection_rate"], D("50.0"))

    def test_advance_payment_not_expected_again(self):
        t = date(2026, 1, 15)
        self.pay(self.ahmad, 15000, date(2026, 1, 1), self.c)
        before = finance.year_summary(2026, t=t)["to_collect_until_year_end"]
        self.pay(self.ahmad, 15000, date(2026, 1, 10), self.c)  # pays April's installment early
        after = finance.year_summary(2026, t=t)
        self.assertEqual(before - after["to_collect_until_year_end"], D("15000.00"))
        self.assertEqual(after["expected_by_year_end"], D("60000.00"))
        self.assertEqual(after["cash_collected"], D("30000.00"))

    def test_late_payment_counts_in_due_month_but_cash_in_received_month(self):
        c = self.contract("C2", self.khalid, [self.u2], date(2026, 12, 1), date(2027, 11, 30), 12000, "monthly")
        dec = c.installments.get(due_date=date(2026, 12, 1))
        self.pay(self.khalid, 1000, date(2027, 1, 10), allocations=[{"installment": dec.id, "amount": "1000"}])
        months26 = finance.cashflow_months(2026, t=date(2027, 1, 20))
        months27 = finance.cashflow_months(2027, t=date(2027, 1, 20))
        self.assertEqual(months26[11]["due"], D("1000.00"))
        self.assertEqual(months26[11]["collected"], D("1000.00"))
        self.assertEqual(months26[11]["cash"], D("0"))
        self.assertEqual(months27[0]["cash"], D("1000.00"))
        self.assertEqual(
            RentInstallment.objects.with_paid().get(pk=dec.pk).remaining, D("0.00")
        )

    def test_allocation_cannot_exceed_remaining(self):
        with self.assertRaises(ValidationError):
            self.pay(self.ahmad, 20000, date(2026, 1, 1),
                     allocations=[{"installment": self.insts[0].id, "amount": "20000"}])

    def test_amount_above_open_balance_rejected(self):
        with self.assertRaises(ValidationError):
            self.pay(self.ahmad, 60001, date(2026, 1, 1), self.c)

    def test_allocations_must_equal_amount(self):
        with self.assertRaises(ValidationError):
            self.pay(self.ahmad, 15000, date(2026, 1, 1),
                     allocations=[{"installment": self.insts[0].id, "amount": "10000"}])

    def test_future_received_date_rejected(self):
        with freeze(date(2026, 1, 1)):
            with self.assertRaises(ValidationError):
                payments.create_payment(tenant=self.ahmad, amount=D(1), received_date=date(2026, 1, 2))

    def test_historical_payment_uses_real_received_date(self):
        old = self.contract("C0", self.ahmad, [self.u3], date(2024, 1, 1), date(2024, 12, 31), 24000, "annual")
        self.pay(self.ahmad, 24000, date(2024, 1, 3), old)
        self.assertEqual(finance.year_summary(2024, t=date(2026, 12, 8))["cash_collected"], D("24000.00"))
        self.assertEqual(finance.year_summary(2026, t=date(2026, 12, 8))["cash_collected"], D("0"))


class MultiUnitAndOccupancyTests(Fixture):
    def test_multi_unit_contract_counted_once(self):
        c = self.contract("C1", self.ahmad, [self.u1, self.u2], date(2026, 1, 1), date(2026, 12, 31), 100000,
                          "annual")
        t = date(2026, 6, 1)
        self.assertEqual(finance.year_summary(2026, t=t)["year_due"], D("100000.00"))
        comp = {r["property_id"]: r for r in finance.property_comparison(2026, t)}
        self.assertEqual(comp[self.prop.id]["due"], D("100000.00"))
        self.assertEqual(comp[self.prop.id]["occupied"], 2)
        self.assertEqual(finance.year_summary(2026, t=t)["contractual_annual"], D("100000.00"))
        states = finance.unit_states(t=t)
        self.assertEqual(states[self.u1.id]["contract_id"], c.id)
        self.assertEqual(states[self.u2.id]["contract_id"], c.id)

    def test_late_tenant_unit_stays_occupied(self):
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "quarterly")
        states = finance.unit_states(t=date(2026, 2, 1))
        self.assertEqual(states[self.u1.id]["occupancy"], "occupied")
        self.assertEqual(states[self.u1.id]["payment"], "late")
        self.assertEqual(states[self.u3.id]["occupancy"], "vacant")

    def test_vacancy_potential_separate_from_contractual(self):
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual")
        s = finance.year_summary(2026, t=date(2026, 6, 1))
        self.assertEqual(s["vacancy_potential"], D("90000.00"))  # u2 40k + u3 30k + v1 20k
        self.assertEqual(s["contractual_annual"], D("60000.00"))
        self.assertEqual(s["total_capacity"], D("150000.00"))
        self.assertEqual(s["year_due"], D("60000.00"))

    def test_property_filter(self):
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual")
        self.contract("C2", self.khalid, [self.v1], date(2026, 1, 1), date(2026, 12, 31), 20000, "annual",
                      prop=self.prop2)
        t = date(2026, 6, 1)
        self.assertEqual(finance.year_summary(2026, self.prop.id, t)["year_due"], D("60000.00"))
        self.assertEqual(finance.year_summary(2026, self.prop2.id, t)["year_due"], D("20000.00"))
        self.assertEqual(finance.year_summary(2026, None, t)["year_due"], D("80000.00"))


class OverlapAndLifecycleTests(Fixture):
    def test_overlapping_lease_rejected(self):
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual")
        with self.assertRaises(ValidationError):
            self.contract("C2", self.khalid, [self.u1, self.u2], date(2026, 6, 1), date(2027, 5, 31), 60000,
                          "annual")
        self.assertFalse(LeaseContract.objects.filter(contract_number="C2").exists())

    def test_renewal_without_overlap_keeps_history(self):
        old = self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual")
        self.pay(self.ahmad, 60000, date(2026, 1, 1), old)
        new = self.contract("C2", self.ahmad, [self.u1], date(2027, 1, 1), date(2027, 12, 31), 66000, "annual")
        new.renewed_from = old
        new.save()
        self.assertEqual(finance.contract_state(old, date(2027, 2, 1)), "renewed")
        self.assertEqual(Payment.objects.filter(tenant=self.ahmad).count(), 1)
        self.assertEqual(finance.year_summary(2026, t=date(2027, 2, 1))["collected"], D("60000.00"))

    def test_draft_does_not_block_and_activation_checks_overlap(self):
        self.contract("D1", self.khalid, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual",
                      activate=False)
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual")
        draft = LeaseContract.objects.get(contract_number="D1")
        with self.assertRaises(ValidationError):
            leases.activate(draft)

    def test_schedule_total_must_match_contract_value(self):
        c = LeaseContract(tenant=self.ahmad, property=self.prop, contract_number="X", start_date=date(2026, 1, 1),
                          end_date=date(2026, 12, 31), annual_rent=D(60000), total_value=D(60000),
                          payment_frequency="custom", first_payment_date=date(2026, 1, 1))
        with self.assertRaises(ValidationError):
            leases.save_contract(c, [self.u1.id], [{"due_date": date(2026, 1, 1), "amount": D(50000)}], True)

    def test_termination_drops_unpaid_future_installments(self):
        c = self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "monthly")
        self.pay(self.ahmad, 5000, date(2026, 1, 1), c)
        leases.terminate(c, date(2026, 3, 31))
        self.assertEqual(c.installments.count(), 3)
        self.assertEqual(finance.unit_states(t=date(2026, 4, 1))[self.u1.id]["occupancy"], "vacant")

    def test_unit_with_history_cannot_be_deleted_via_api(self):
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual")
        client = APIClient()
        client.force_authenticate(get_user_model().objects.create_user("o", password="x" * 10))
        self.assertEqual(client.delete(f"/api/units/{self.u1.id}/").status_code, 400)
        self.assertEqual(client.delete(f"/api/units/{self.u3.id}/").status_code, 204)


class ApiFlowTests(Fixture):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(get_user_model().objects.create_user("owner", password="x" * 10))

    def test_create_contract_with_edited_schedule_then_pay(self):
        with freeze(date(2026, 12, 8)):
            preview = self.client.post("/api/contracts/preview-schedule/", {
                "start_date": "2026-01-01", "end_date": "2026-12-31", "annual_rent": "60000",
                "payment_frequency": "semiannual"}, format="json").json()
            rows = preview["installments"]
            self.assertEqual(len(rows), 2)
            rows[0]["amount"], rows[1]["amount"] = "35000.00", "25000.00"  # owner edits the schedule
            rows[1]["due_date"] = "2026-07-15"
            r = self.client.post("/api/contracts/", {
                "tenant": self.ahmad.id, "property": self.prop.id, "unit_ids": [self.u1.id, self.u2.id],
                "contract_number": "API-1", "start_date": "2026-01-01", "end_date": "2026-12-31",
                "annual_rent": "60000", "total_value": "60000", "payment_frequency": "semiannual",
                "first_payment_date": "2026-01-01", "installments": rows, "activate": True}, format="json")
            self.assertEqual(r.status_code, 201, r.content)
            cid = r.json()["id"]
            r = self.client.post("/api/payments/", {
                "tenant": self.ahmad.id, "amount": "40000", "received_date": "2026-01-03",
                "method": "cash"}, format="json")
            self.assertEqual(r.status_code, 201, r.content)
            self.assertEqual(len(r.json()["allocations"]), 2)
            detail = self.client.get(f"/api/contracts/{cid}/").json()
            self.assertEqual(detail["installments"][1]["due_date"], "2026-07-15")
            self.assertEqual(detail["installments"][1]["remaining"], "20000.00")
            dash = self.client.get("/api/dashboard/?year=2026").json()
            self.assertEqual(dash["finance"]["year_due"], "60000.00")
            self.assertEqual(dash["finance"]["collected"], "40000.00")
            self.assertEqual(dash["finance"]["overdue"], "20000.00")
            self.assertEqual(dash["stats"]["occupied"], 2)
            tabs = self.client.get("/api/installments/?tab=overdue").json()
            self.assertEqual(tabs["counts"]["overdue"], 1)
            self.assertEqual(tabs["counts"]["paid"], 1)
            self.assertEqual(tabs["counts"]["partial"], 1)
            month = self.client.get("/api/cashflow/month/?year=2026&month=7").json()
            self.assertEqual(len(month["installments"]), 1)

    def test_overlap_via_api_returns_400(self):
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "annual")
        r = self.client.post("/api/contracts/", {
            "tenant": self.khalid.id, "property": self.prop.id, "unit_ids": [self.u1.id],
            "contract_number": "C2", "start_date": "2026-06-01", "end_date": "2027-05-31",
            "annual_rent": "60000", "total_value": "60000", "payment_frequency": "annual",
            "first_payment_date": "2026-06-01",
            "installments": [{"due_date": "2026-06-01", "amount": "60000"}], "activate": True}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("conflicts", r.json())

    def test_reports_render_all_formats(self):
        self.contract("C1", self.ahmad, [self.u1], date(2026, 1, 1), date(2026, 12, 31), 60000, "quarterly")
        self.pay(self.ahmad, 15000, date(2026, 1, 1))
        from estate.services.reports import BUILDERS
        for key in BUILDERS:
            for fmt in ("json", "xlsx", "html"):
                r = self.client.get(f"/api/reports/{key}/?year=2026&tenant={self.ahmad.id}&export={fmt}")
                self.assertEqual(r.status_code, 200, f"{key} {fmt}")
        st = self.client.get(f"/api/reports/statement/?tenant={self.ahmad.id}&date_to=2026-12-31").json()
        self.assertEqual(st["totals"]["balance"], "45000.00")
