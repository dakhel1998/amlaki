"""Delete all operational data (properties, units, tenants, leases, payments, documents, alerts, audit log)
and restart numbering (so the first receipt is R-000001 again). Users and app settings are kept.

    python manage.py clear_data --yes
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from estate import models as m

# Children first (matters for the generic DELETE path).
MODELS = [
    m.PaymentAllocation, m.Payment, m.RentInstallment, m.LeaseUnit, m.Document, m.LeaseContract,
    m.Tenant, m.Unit, m.PropertyFloor, m.Property, m.Notification, m.AuditLog,
]


class Command(BaseCommand):
    help = "Delete all properties/tenants/leases/payments data and reset numbering (keeps users and settings)."

    def add_arguments(self, parser):
        parser.add_argument("--yes", action="store_true", help="Confirm the deletion.")

    def handle(self, *args, **opts):
        if not opts["yes"]:
            raise CommandError("This deletes ALL data. Re-run with --yes to confirm.")
        tables = [model._meta.db_table for model in MODELS]
        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as c:
                    c.execute(f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE")
            else:
                for model in MODELS:
                    model.objects.all().delete()
                if connection.vendor == "sqlite":
                    with connection.cursor() as c:
                        c.execute(
                            f"DELETE FROM sqlite_sequence WHERE name IN ({', '.join(['%s'] * len(tables))})", tables
                        )
        try:
            from estate.services.notifications import invalidate
            invalidate()
        except Exception:  # noqa: BLE001 — cache reset is best-effort
            pass
        self.stdout.write(self.style.SUCCESS("All data deleted; numbering restarted."))
