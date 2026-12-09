"""Excel import of existing properties, units, tenants, contracts and historical payments.

Historical payments keep their real received date (never the import date), so cash-basis
reports stay correct. The whole import is atomic: any error rolls everything back."""
import io
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.db import transaction
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from rest_framework.exceptions import ValidationError

from ..models import LeaseContract, Payment, Property, PropertyFloor, Tenant, Unit
from . import leases, payments
from .schedule import default_total_value, generate_schedule

SHEETS = {
    "units": ("الوحدات", [
        ("property", "العقار"), ("property_code", "رقم العقار"), ("city", "المدينة"), ("district", "الحي"),
        ("floor", "الدور"), ("floor_level", "رقم الدور"), ("number", "رقم الوحدة"), ("name", "اسم الوحدة"),
        ("kind", "نوع الوحدة"), ("area", "المساحة"), ("expected_annual_rent", "الإيجار السنوي المتوقع"),
    ]),
    "tenants": ("المستأجرون", [
        ("name", "الاسم"), ("kind", "النوع"), ("id_number", "رقم الهوية/السجل"), ("phone", "الجوال"),
        ("activity", "النشاط"), ("notes", "ملاحظات"),
    ]),
    "contracts": ("العقود", [
        ("contract_number", "رقم العقد"), ("ejar_number", "رقم عقد إيجار"), ("tenant", "المستأجر (الهوية أو الاسم)"),
        ("property", "العقار"), ("units", "أرقام الوحدات"), ("start_date", "تاريخ البداية"),
        ("end_date", "تاريخ النهاية"), ("annual_rent", "الإيجار السنوي"), ("total_value", "قيمة العقد"),
        ("payment_frequency", "طريقة السداد"), ("first_payment_date", "تاريخ أول دفعة"), ("notes", "ملاحظات"),
    ]),
    "payments": ("المدفوعات", [
        ("contract_number", "رقم العقد"), ("amount", "المبلغ"), ("received_date", "تاريخ الاستلام"),
        ("method", "طريقة السداد"), ("reference", "المرجع"), ("notes", "ملاحظات"),
    ]),
}

EXAMPLES = {
    "units": [["عمارة حي الياسمين", "101", "الرياض", "الياسمين", "الدور الأرضي", 0, "01", "محل 01", "محل", 60, 60000]],
    "tenants": [["مؤسسة المثال التجارية", "مؤسسة", "7001234567", "0500000000", "بقالة", ""]],
    "contracts": [["C-2026-001", "", "7001234567", "عمارة حي الياسمين", "01", "2026-01-01", "2026-12-31",
                   60000, 60000, "ربع سنوي", "2026-01-01", ""]],
    "payments": [["C-2026-001", 15000, "2026-01-03", "حوالة", "TRX-1", ""]],
}

CHOICES = {
    "unit_kind": {"محل": "shop", "شقة": "apartment", "مكتب": "office", "مستودع": "warehouse"},
    "tenant_kind": {"فرد": "individual", "مؤسسة": "establishment", "شركة": "company"},
    "frequency": {"شهري": "monthly", "ربع سنوي": "quarterly", "نصف سنوي": "semiannual", "سنوي": "annual",
                  "مخصص": "custom", "دفعات مخصصة": "custom"},
    "method": {"حوالة": "bank_transfer", "حوالة بنكية": "bank_transfer", "نقد": "cash", "نقدا": "cash",
               "نقدًا": "cash", "شيك": "cheque", "شبكة": "pos", "أخرى": "other"},
}


def template_xlsx() -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    for key, (title, cols) in SHEETS.items():
        ws = wb.create_sheet(title)
        ws.sheet_view.rightToLeft = True
        for j, (_, label) in enumerate(cols, start=1):
            c = ws.cell(row=1, column=j, value=label)
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1E3A5F")
            ws.column_dimensions[c.column_letter].width = 22
        for i, row in enumerate(EXAMPLES[key], start=2):
            for j, v in enumerate(row, start=1):
                ws.cell(row=i, column=j, value=v)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _choice(kind, value, default):
    v = str(value or "").strip()
    if not v:
        return default
    mapping = CHOICES[kind]
    if v in mapping:
        return mapping[v]
    if v in mapping.values():
        return v
    raise ValueError(f"قيمة غير معروفة: {v}")


def _date(v):
    if v in (None, ""):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"تاريخ غير صحيح: {s}")


def _dec(v, default=None):
    if v in (None, ""):
        return default
    try:
        return Decimal(str(v).replace(",", "").strip())
    except InvalidOperation:
        raise ValueError(f"رقم غير صحيح: {v}")


def _text(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def _rows(wb, key):
    title, cols = SHEETS[key]
    if title not in wb.sheetnames:
        return []
    ws = wb[title]
    header = [(_text(c.value)) for c in next(ws.iter_rows(min_row=1, max_row=1))]
    index = {}
    for k, label in cols:
        if label in header:
            index[k] = header.index(label)
        elif k in header:
            index[k] = header.index(k)
    out = []
    for n, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not any(v not in (None, "") for v in row):
            continue
        out.append((n, {k: (row[i] if i < len(row) else None) for k, i in index.items()}))
    return out


def import_workbook(file_obj, dry_run=False) -> dict:
    try:
        wb = load_workbook(file_obj, data_only=True)
    except Exception:
        raise ValidationError({"file": ["ملف Excel غير صالح / Invalid Excel file"]})
    stats = {"properties": 0, "units": 0, "tenants": 0, "contracts": 0, "payments": 0, "skipped": 0}
    errors = []

    def do_unit(r):
        pname = _text(r.get("property"))
        if not pname or not _text(r.get("number")):
            raise ValueError("اسم العقار ورقم الوحدة مطلوبان")
        prop, created = Property.objects.get_or_create(name=pname, defaults={
            "code": _text(r.get("property_code")), "city": _text(r.get("city")),
            "district": _text(r.get("district"))})
        stats["properties"] += int(created)
        level = int(_dec(r.get("floor_level"), Decimal(0)))
        fname = _text(r.get("floor")) or f"الدور {level}"
        floor, _ = PropertyFloor.objects.get_or_create(property=prop, name=fname, defaults={"level": level})
        number = _text(r.get("number"))
        _, created = Unit.objects.update_or_create(property=prop, number=number, defaults={
            "floor": floor, "name": _text(r.get("name")) or number,
            "kind": _choice("unit_kind", r.get("kind"), "shop"), "area": _dec(r.get("area")),
            "expected_annual_rent": _dec(r.get("expected_annual_rent"), Decimal(0)),
        })
        stats["units"] += int(created)

    def do_tenant(r):
        name = _text(r.get("name"))
        if not name:
            raise ValueError("اسم المستأجر مطلوب")
        idn = _text(r.get("id_number"))
        lookup = {"id_number": idn} if idn else {"name": name}
        _, created = Tenant.objects.update_or_create(**lookup, defaults={
            "name": name, "kind": _choice("tenant_kind", r.get("kind"), "individual"), "id_number": idn,
            "phone": _text(r.get("phone")), "activity": _text(r.get("activity")),
            "notes": _text(r.get("notes")),
        })
        stats["tenants"] += int(created)

    def do_contract(r):
        number = _text(r.get("contract_number"))
        if not number:
            raise ValueError("رقم العقد مطلوب")
        if LeaseContract.objects.filter(contract_number=number).exists():
            stats["skipped"] += 1
            return
        tkey = _text(r.get("tenant"))
        tenant = Tenant.objects.filter(id_number=tkey).first() or Tenant.objects.filter(name=tkey).first()
        if not tenant:
            raise ValueError(f"المستأجر غير موجود: {tkey}")
        prop = Property.objects.filter(name=_text(r.get("property"))).first()
        if not prop:
            raise ValueError(f"العقار غير موجود: {_text(r.get('property'))}")
        numbers = [x.strip() for x in _text(r.get("units")).replace("،", ",").split(",") if x.strip()]
        units = list(Unit.objects.filter(property=prop, number__in=numbers))
        if not numbers or len(units) != len(numbers):
            raise ValueError(f"بعض الوحدات غير موجودة: {', '.join(numbers)}")
        start, end = _date(r.get("start_date")), _date(r.get("end_date"))
        if not start or not end:
            raise ValueError("تاريخ البداية والنهاية مطلوبان")
        annual = _dec(r.get("annual_rent"))
        if annual is None:
            raise ValueError("الإيجار السنوي مطلوب")
        total = _dec(r.get("total_value")) or default_total_value(annual, start, end)
        freq = _choice("frequency", r.get("payment_frequency"), "annual")
        first = _date(r.get("first_payment_date")) or start
        c = LeaseContract(
            tenant=tenant, property=prop, contract_number=number, ejar_number=_text(r.get("ejar_number")),
            start_date=start, end_date=end, annual_rent=annual, total_value=total,
            payment_frequency=freq, first_payment_date=first, notes=_text(r.get("notes")),
        )
        sched = generate_schedule(start, end, annual, freq, first, total)
        leases.save_contract(c, [u.id for u in units], sched, activate=True)
        stats["contracts"] += 1

    def do_payment(r):
        c = LeaseContract.objects.filter(contract_number=_text(r.get("contract_number"))).first()
        if not c:
            raise ValueError(f"العقد غير موجود: {_text(r.get('contract_number'))}")
        amount = _dec(r.get("amount"))
        received = _date(r.get("received_date"))
        if not amount or not received:
            raise ValueError("المبلغ وتاريخ الاستلام مطلوبان")
        ref = _text(r.get("reference"))
        if Payment.objects.filter(tenant=c.tenant, amount=amount, received_date=received, reference=ref).exists():
            stats["skipped"] += 1
            return
        payments.create_payment(
            tenant=c.tenant, amount=amount, received_date=received, contract_id=c.id,
            method=_choice("method", r.get("method"), "bank_transfer"), reference=ref,
            notes=_text(r.get("notes")), is_historical=True,
        )
        stats["payments"] += 1

    with transaction.atomic():
        sp = transaction.savepoint()
        for sheet, handler in (("units", do_unit), ("tenants", do_tenant), ("contracts", do_contract),
                               ("payments", do_payment)):
            for n, r in _rows(wb, sheet):
                try:
                    with transaction.atomic():  # per-row savepoint
                        handler(r)
                except ValidationError as e:
                    errors.append({"sheet": SHEETS[sheet][0], "row": n, "error": _flatten(e.detail)})
                except Exception as e:  # noqa: BLE001 - reported per row
                    errors.append({"sheet": SHEETS[sheet][0], "row": n, "error": str(e)})
        if errors or dry_run:
            transaction.savepoint_rollback(sp)
        else:
            transaction.savepoint_commit(sp)
    return {"ok": not errors, "dry_run": dry_run, "stats": stats, "errors": errors}


def _flatten(detail):
    if isinstance(detail, dict):
        return " ".join(_flatten(v) for k, v in detail.items() if k != "conflicts")
    if isinstance(detail, list):
        return " ".join(_flatten(v) for v in detail)
    return str(detail)
