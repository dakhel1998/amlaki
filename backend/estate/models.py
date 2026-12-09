"""Data model for the owner's property, lease and rent-collection system.

All money fields are DecimalField (never float).
"""
import builtins
import os
import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import DecimalField, OuterRef, Subquery, Sum, Value, F
from django.db.models.functions import Coalesce

ZERO = Decimal("0.00")


def money(**kwargs):
    kwargs.setdefault("max_digits", 14)
    kwargs.setdefault("decimal_places", 2)
    return models.DecimalField(**kwargs)


MONEY_OUTPUT = DecimalField(max_digits=14, decimal_places=2)


def _uuid_path(folder, filename):
    ext = os.path.splitext(filename)[1].lower()[:10]
    return f"{folder}/{uuid.uuid4().hex}{ext}"


def property_upload(instance, filename):
    return _uuid_path("properties", filename)


def contract_upload(instance, filename):
    return _uuid_path("contracts", filename)


def payment_upload(instance, filename):
    return _uuid_path("payments", filename)


def document_upload(instance, filename):
    return _uuid_path("documents", filename)


class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# ---------------------------------------------------------------- Properties
class Property(TimeStamped):
    class Kind(models.TextChoices):
        RESIDENTIAL_COMMERCIAL = "mixed", "سكني تجاري"
        COMMERCIAL = "commercial", "تجاري"
        RESIDENTIAL = "residential", "سكني"
        OFFICE = "office", "مكتبي"
        WAREHOUSE = "warehouse", "مستودعات"
        OTHER = "other", "أخرى"

    name = models.CharField(max_length=200)
    code = models.CharField("رقم العقار", max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    address = models.CharField(max_length=300, blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.RESIDENTIAL_COMMERCIAL)
    image = models.ImageField(upload_to=property_upload, blank=True, null=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class PropertyFloor(TimeStamped):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="floors")
    name = models.CharField(max_length=100)
    level = models.IntegerField(default=0, help_text="0 = ground floor; negative for basements")

    class Meta:
        ordering = ["property_id", "level", "id"]

    def __str__(self):
        return f"{self.property.name} - {self.name}"


class Unit(TimeStamped):
    class Kind(models.TextChoices):
        SHOP = "shop", "محل"
        APARTMENT = "apartment", "شقة"
        OFFICE = "office", "مكتب"
        WAREHOUSE = "warehouse", "مستودع"

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="units")
    floor = models.ForeignKey(PropertyFloor, on_delete=models.CASCADE, related_name="units")
    number = models.CharField(max_length=50)
    name = models.CharField(max_length=100)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.SHOP)
    area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    expected_annual_rent = money(default=ZERO)
    sort_order = models.IntegerField(default=0)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["property_id", "floor__level", "sort_order", "number"]
        constraints = [
            models.UniqueConstraint(fields=["property", "number"], name="unique_unit_number_per_property"),
        ]

    def __str__(self):
        return f"{self.name} ({self.property.name})"

    def save(self, *args, **kwargs):
        if self.floor_id and not self.property_id:
            self.property_id = self.floor.property_id
        super().save(*args, **kwargs)


# ------------------------------------------------------------------- Tenants
class Tenant(TimeStamped):
    class Kind(models.TextChoices):
        INDIVIDUAL = "individual", "فرد"
        ESTABLISHMENT = "establishment", "مؤسسة"
        COMPANY = "company", "شركة"

    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.INDIVIDUAL)
    id_number = models.CharField("رقم الهوية/الإقامة/السجل", max_length=50, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    activity = models.CharField("النشاط التجاري", max_length=200, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


# -------------------------------------------------------------------- Leases
class LeaseContract(TimeStamped):
    class Frequency(models.TextChoices):
        MONTHLY = "monthly", "شهري"
        QUARTERLY = "quarterly", "ربع سنوي"
        SEMIANNUAL = "semiannual", "نصف سنوي"
        ANNUAL = "annual", "سنوي"
        CUSTOM = "custom", "دفعات مخصصة"

    class Status(models.TextChoices):
        DRAFT = "draft", "مسودة"
        ACTIVE = "active", "معتمد"
        TERMINATED = "terminated", "منتهي مبكرًا"

    tenant = models.ForeignKey(Tenant, on_delete=models.PROTECT, related_name="contracts")
    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name="contracts")
    units = models.ManyToManyField(Unit, through="LeaseUnit", related_name="contracts")
    contract_number = models.CharField(max_length=100, unique=True)
    ejar_number = models.CharField("رقم عقد إيجار", max_length=100, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    annual_rent = money()
    total_value = money()
    payment_frequency = models.CharField(max_length=20, choices=Frequency.choices, default=Frequency.ANNUAL)
    first_payment_date = models.DateField()
    contract_file = models.FileField(upload_to=contract_upload, blank=True, null=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    terminated_on = models.DateField(null=True, blank=True)
    renewed_from = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="renewals"
    )

    class Meta:
        ordering = ["-start_date", "-id"]

    def __str__(self):
        return self.contract_number

    @builtins.property
    def effective_end(self):
        return self.terminated_on or self.end_date


class LeaseUnit(models.Model):
    """A unit included in a contract. Contract value lives on the contract only,
    so multi-unit contracts are never double counted."""

    contract = models.ForeignKey(LeaseContract, on_delete=models.CASCADE, related_name="lease_units")
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="lease_units")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["contract", "unit"], name="unique_unit_per_contract")]


class InstallmentQuerySet(models.QuerySet):
    def with_paid(self):
        paid_sq = (
            PaymentAllocation.objects.filter(installment=OuterRef("pk"))
            .values("installment")
            .annotate(s=Sum("amount"))
            .values("s")
        )
        return self.annotate(
            paid=Coalesce(Subquery(paid_sq, output_field=MONEY_OUTPUT), Value(ZERO), output_field=MONEY_OUTPUT)
        ).annotate(remaining=F("amount") - F("paid"))

    def counted(self):
        """Installments that are part of the books (draft contracts excluded)."""
        return self.exclude(contract__status=LeaseContract.Status.DRAFT)


class RentInstallment(TimeStamped):
    contract = models.ForeignKey(LeaseContract, on_delete=models.CASCADE, related_name="installments")
    sequence = models.PositiveIntegerField(default=1)
    due_date = models.DateField(db_index=True)
    amount = money()
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=300, blank=True)

    objects = InstallmentQuerySet.as_manager()

    class Meta:
        ordering = ["due_date", "sequence", "id"]

    def __str__(self):
        return f"{self.contract.contract_number} #{self.sequence}"

    def paid_amount(self):
        return self.allocations.aggregate(s=Sum("amount"))["s"] or ZERO


# ------------------------------------------------------------------ Payments
class Payment(TimeStamped):
    class Method(models.TextChoices):
        BANK_TRANSFER = "bank_transfer", "حوالة بنكية"
        CASH = "cash", "نقدًا"
        CHEQUE = "cheque", "شيك"
        POS = "pos", "شبكة"
        OTHER = "other", "أخرى"

    tenant = models.ForeignKey(Tenant, on_delete=models.PROTECT, related_name="payments")
    amount = money()
    received_date = models.DateField(db_index=True, help_text="Actual date the money was received")
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.BANK_TRANSFER)
    reference = models.CharField(max_length=100, blank=True)
    transfer_file = models.FileField(upload_to=payment_upload, blank=True, null=True)
    notes = models.TextField(blank=True)
    is_historical = models.BooleanField(default=False, help_text="Entered retroactively (pre-system)")

    class Meta:
        ordering = ["-received_date", "-id"]

    def __str__(self):
        return f"#{self.pk} {self.tenant} {self.amount}"

    @builtins.property
    def receipt_number(self):
        return f"R-{self.pk:06d}" if self.pk else ""


class PaymentAllocation(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="allocations")
    installment = models.ForeignKey(RentInstallment, on_delete=models.PROTECT, related_name="allocations")
    amount = money()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["payment", "installment"], name="unique_allocation"),
        ]


# ---------------------------------------------------------- Supporting data
class Document(TimeStamped):
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=document_upload)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, null=True, blank=True, related_name="documents")
    contract = models.ForeignKey(
        LeaseContract, on_delete=models.CASCADE, null=True, blank=True, related_name="documents"
    )
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, null=True, blank=True, related_name="documents"
    )

    class Meta:
        ordering = ["-created_at"]


class Notification(TimeStamped):
    class Kind(models.TextChoices):
        PAYMENT_DUE_SOON = "payment_due_soon", "اقتراب موعد السداد"
        PAYMENT_OVERDUE = "payment_overdue", "تأخر بالسداد"
        LEASE_ENDING_SOON = "lease_ending_soon", "اقتراب انتهاء العقد"
        LEASE_ENDED = "lease_ended", "انتهاء العقد"

    kind = models.CharField(max_length=30, choices=Kind.choices)
    key = models.CharField(max_length=100, unique=True)
    date = models.DateField()
    data = models.JSONField(default=dict)
    is_read = models.BooleanField(default=False)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, null=True, blank=True)
    contract = models.ForeignKey(LeaseContract, on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        ordering = ["is_read", "date", "-id"]


class AppSettings(models.Model):
    owner_name = models.CharField(max_length=200, blank=True)
    owner_phone = models.CharField(max_length=30, blank=True)
    payment_reminder_days = models.PositiveIntegerField(default=7)
    lease_expiry_days = models.PositiveIntegerField(default=60)
    whatsapp_template = models.TextField(
        default=(
            "السلام عليكم {tenant}،\n"
            "نود تذكيركم بموعد سداد الإيجار المستحق بتاريخ {due_date} بمبلغ {amount} ريال "
            "عن {units} في {property}.\nشاكرين تعاونكم."
        )
    )
    receipt_footer = models.CharField(max_length=300, blank=True)

    class Meta:
        verbose_name = "Settings"

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=30)
    model = models.CharField(max_length=60)
    object_id = models.CharField(max_length=40, blank=True)
    object_repr = models.CharField(max_length=300, blank=True)
    changes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
