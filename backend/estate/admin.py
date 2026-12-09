from django.contrib import admin

from . import models


@admin.register(models.Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "city", "district", "kind"]
    search_fields = ["name", "code"]


@admin.register(models.Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ["name", "number", "property", "floor", "kind", "expected_annual_rent"]
    list_filter = ["property", "kind"]


@admin.register(models.Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "id_number", "phone"]
    search_fields = ["name", "id_number", "phone"]


class InstallmentInline(admin.TabularInline):
    model = models.RentInstallment
    extra = 0


@admin.register(models.LeaseContract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ["contract_number", "tenant", "property", "start_date", "end_date", "total_value", "status"]
    list_filter = ["status", "property", "payment_frequency"]
    inlines = [InstallmentInline]


class AllocationInline(admin.TabularInline):
    model = models.PaymentAllocation
    extra = 0


@admin.register(models.Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["id", "tenant", "amount", "received_date", "method"]
    inlines = [AllocationInline]


@admin.register(models.AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ["created_at", "user", "action", "model", "object_repr"]
    readonly_fields = [f.name for f in models.AuditLog._meta.fields]


admin.site.register([models.PropertyFloor, models.Document, models.Notification, models.AppSettings])
