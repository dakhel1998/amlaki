from rest_framework import serializers

from .models import (
    AppSettings, AuditLog, Document, LeaseContract, Notification, Payment, PaymentAllocation,
    Property, PropertyFloor, RentInstallment, Tenant, Unit,
)


class PropertySerializer(serializers.ModelSerializer):
    units_count = serializers.IntegerField(read_only=True)
    floors_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Property
        fields = [
            "id", "name", "code", "city", "district", "address", "kind", "image", "notes",
            "units_count", "floors_count", "created_at",
        ]


class UnitSerializer(serializers.ModelSerializer):
    floor_name = serializers.CharField(source="floor.name", read_only=True)
    property_name = serializers.CharField(source="property.name", read_only=True)
    has_history = serializers.SerializerMethodField()

    class Meta:
        model = Unit
        fields = [
            "id", "property", "floor", "floor_name", "property_name", "number", "name", "kind", "area",
            "expected_annual_rent", "sort_order", "notes", "has_history",
        ]
        read_only_fields = ["property"]

    def get_has_history(self, obj):
        return obj.lease_units.exists()

    def validate(self, attrs):
        floor = attrs.get("floor") or (self.instance.floor if self.instance else None)
        number = attrs.get("number") or (self.instance.number if self.instance else None)
        if floor and number:
            qs = Unit.objects.filter(property_id=floor.property_id, number=number)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"number": ["رقم الوحدة مستخدم في هذا العقار / Unit number already used"]})
        return attrs

    def create(self, validated):
        validated["property_id"] = validated["floor"].property_id
        return super().create(validated)

    def update(self, instance, validated):
        if "floor" in validated:
            if validated["floor"].property_id != instance.property_id:
                raise serializers.ValidationError({"floor": ["الدور يجب أن يكون في نفس العقار"]})
        return super().update(instance, validated)


class FloorSerializer(serializers.ModelSerializer):
    units = UnitSerializer(many=True, read_only=True)

    class Meta:
        model = PropertyFloor
        fields = ["id", "property", "name", "level", "units"]


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ["id", "name", "kind", "id_number", "phone", "activity", "notes", "created_at"]


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["id", "title", "file", "tenant", "contract", "property", "created_at"]


class InstallmentInputSerializer(serializers.Serializer):
    due_date = serializers.DateField()
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    period_start = serializers.DateField(required=False, allow_null=True)
    period_end = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class InstallmentSerializer(serializers.ModelSerializer):
    paid = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    remaining = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = RentInstallment
        fields = ["id", "sequence", "due_date", "amount", "period_start", "period_end", "notes", "paid", "remaining"]


class ContractSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source="tenant.name", read_only=True)
    property_name = serializers.CharField(source="property.name", read_only=True)
    unit_ids = serializers.SerializerMethodField()
    unit_names = serializers.SerializerMethodField()
    renewed_from_number = serializers.CharField(source="renewed_from.contract_number", read_only=True, default=None)

    class Meta:
        model = LeaseContract
        fields = [
            "id", "tenant", "tenant_name", "property", "property_name", "unit_ids", "unit_names",
            "contract_number", "ejar_number", "start_date", "end_date", "annual_rent", "total_value",
            "payment_frequency", "first_payment_date", "contract_file", "notes", "status", "terminated_on",
            "renewed_from", "renewed_from_number", "created_at",
        ]
        read_only_fields = ["status", "terminated_on"]

    def get_unit_ids(self, obj):
        return [u.id for u in obj.units.all()]

    def get_unit_names(self, obj):
        return "، ".join(u.name for u in obj.units.all())


class AllocationSerializer(serializers.ModelSerializer):
    due_date = serializers.DateField(source="installment.due_date", read_only=True)
    installment_amount = serializers.DecimalField(
        source="installment.amount", max_digits=14, decimal_places=2, read_only=True
    )
    contract_number = serializers.CharField(source="installment.contract.contract_number", read_only=True)
    contract_id = serializers.IntegerField(source="installment.contract_id", read_only=True)
    property = serializers.CharField(source="installment.contract.property.name", read_only=True)
    units = serializers.SerializerMethodField()

    class Meta:
        model = PaymentAllocation
        fields = ["id", "installment", "amount", "due_date", "installment_amount", "contract_number",
                  "contract_id", "property", "units"]

    def get_units(self, obj):
        return "، ".join(u.name for u in obj.installment.contract.units.all())


class PaymentSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source="tenant.name", read_only=True)
    tenant_phone = serializers.CharField(source="tenant.phone", read_only=True)
    allocations = AllocationSerializer(many=True, read_only=True)
    receipt_number = serializers.CharField(read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id", "receipt_number", "tenant", "tenant_name", "tenant_phone", "amount", "received_date",
            "method", "reference", "transfer_file", "notes", "is_historical", "allocations", "created_at",
        ]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "date", "data", "is_read", "tenant", "contract", "created_at"]


class AppSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AppSettings
        fields = ["owner_name", "owner_phone", "payment_reminder_days", "lease_expiry_days",
                  "whatsapp_template", "receipt_footer"]


class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.username", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = ["id", "user_name", "action", "model", "object_id", "object_repr", "changes", "created_at"]
