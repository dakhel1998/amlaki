from decimal import Decimal

from django.db import transaction
from django.db.models import Count
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from ..models import LeaseContract, Property, PropertyFloor, Unit
from ..serializers import FloorSerializer, PropertySerializer, UnitSerializer
from ..services import finance, notifications
from ..services.finance import contract_balance, contract_state, today
from .common import AuditMixin, audit, param_year


def _make_units(floor, count, kind, prefix, start_number, pad, rent):
    count = int(count or 0)
    if count < 0 or count > 500:
        raise ValidationError({"count": ["عدد غير صالح / Invalid count"]})
    start_number = int(start_number or 1)
    pad = int(pad or 0)
    used = set(Unit.objects.filter(property_id=floor.property_id).values_list("number", flat=True))
    order = floor.units.count()
    created = []
    n = start_number
    for _ in range(count):
        while str(n).zfill(pad) in used:
            n += 1
        number = str(n).zfill(pad)
        used.add(number)
        order += 1
        created.append(Unit(
            property_id=floor.property_id, floor=floor, number=number,
            name=f"{prefix} {number}".strip(), kind=kind or Unit.Kind.SHOP,
            expected_annual_rent=Decimal(str(rent or 0)), sort_order=order,
        ))
        n += 1
    Unit.objects.bulk_create(created)
    return created


class PropertyViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = PropertySerializer
    search_fields = ["name", "code", "city", "district"]

    def get_queryset(self):
        return Property.objects.annotate(
            units_count=Count("units", distinct=True), floors_count=Count("floors", distinct=True)
        )

    def list(self, request, *args, **kwargs):
        data = self.get_serializer(self.filter_queryset(self.get_queryset()), many=True).data
        stats = {s["property_id"]: s for s in finance.property_comparison(today().year)}
        for row in data:
            s = stats.get(row["id"], {})
            row.update({
                "occupied": s.get("occupied", 0), "vacant": s.get("vacant", 0),
                "occupancy_rate": s.get("occupancy_rate", 0), "year_due": s.get("due", 0),
                "collected": s.get("collected", 0), "overdue": s.get("overdue", 0),
            })
        return Response(data)

    @action(detail=True, methods=["post"], url_path="setup-floors")
    @transaction.atomic
    def setup_floors(self, request, pk=None):
        """Create floors and auto-generate their units in one step.
        Body: {floors: [{name, level, units_count, kind, prefix, start_number, pad, expected_annual_rent}]}"""
        prop = self.get_object()
        for f in request.data.get("floors", []):
            if not str(f.get("name", "")).strip():
                raise ValidationError({"floors": ["اسم الدور مطلوب / Floor name required"]})
            floor = PropertyFloor.objects.create(property=prop, name=f["name"], level=int(f.get("level", 0)))
            _make_units(floor, f.get("units_count", 0), f.get("kind"), f.get("prefix", ""),
                        f.get("start_number", 1), f.get("pad", 0), f.get("expected_annual_rent", 0))
        audit(request, "setup_floors", prop, request.data)
        return Response(self._layout(prop))

    @action(detail=True, methods=["get"])
    def layout(self, request, pk=None):
        return Response(self._layout(self.get_object()))

    @action(detail=True, methods=["get"])
    def summary(self, request, pk=None):
        prop = self.get_object()
        year = param_year(request)
        return Response({
            "stats": finance.portfolio_stats(prop.id),
            "finance": finance.year_summary(year, prop.id),
        })

    def _layout(self, prop):
        states = finance.unit_states(prop.id)
        floors = []
        for floor in prop.floors.prefetch_related("units").order_by("-level", "-id"):
            units = []
            for u in floor.units.all().order_by("sort_order", "number"):
                row = UnitSerializer(u).data
                row.update(states.get(u.id, {}))
                units.append(row)
            floors.append({"id": floor.id, "name": floor.name, "level": floor.level, "units": units})
        return {"property": PropertySerializer(prop, context={"request": self.request}).data, "floors": floors}


class FloorViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = FloorSerializer
    queryset = PropertyFloor.objects.prefetch_related("units")
    filterset_fields = ["property"]

    @action(detail=True, methods=["post"], url_path="generate-units")
    @transaction.atomic
    def generate_units(self, request, pk=None):
        floor = self.get_object()
        d = request.data
        created = _make_units(floor, d.get("count", 0), d.get("kind"), d.get("prefix", ""),
                              d.get("start_number", 1), d.get("pad", 0), d.get("expected_annual_rent", 0))
        audit(request, "generate_units", floor, d)
        return Response(UnitSerializer(created, many=True).data)


class UnitViewSet(AuditMixin, viewsets.ModelViewSet):
    serializer_class = UnitSerializer
    filterset_fields = ["property", "floor", "kind"]
    search_fields = ["name", "number", "property__name"]

    def get_queryset(self):
        return Unit.objects.select_related("property", "floor")

    def list(self, request, *args, **kwargs):
        data = self.get_serializer(self.filter_queryset(self.get_queryset()), many=True).data
        states = finance.unit_states(request.query_params.get("property") or None)
        occ = request.query_params.get("occupancy")
        out = []
        for row in data:
            row.update(states.get(row["id"], {}))
            if not occ or row.get("occupancy") == occ:
                out.append(row)
        return Response(out)

    @action(detail=True, methods=["get"])
    def details(self, request, pk=None):
        unit = self.get_object()
        t = today()
        state = finance.unit_states(unit.property_id, t).get(unit.id, {})
        contracts = (
            LeaseContract.objects.filter(lease_units__unit=unit)
            .exclude(status=LeaseContract.Status.DRAFT)
            .select_related("tenant").prefetch_related("units").order_by("-start_date")
        )
        current = upcoming = None
        history = []
        for c in contracts:
            cs = contract_state(c, t)
            row = {
                "id": c.id, "contract_number": c.contract_number, "tenant_id": c.tenant_id,
                "tenant": c.tenant.name, "tenant_phone": c.tenant.phone, "start_date": c.start_date,
                "end_date": c.effective_end, "annual_rent": c.annual_rent, "total_value": c.total_value,
                "payment_frequency": c.payment_frequency, "state": cs,
                "units_count": c.units.count(), "units": "، ".join(u.name for u in c.units.all()),
            }
            if cs == "active" and current is None and c.id == state.get("contract_id"):
                current = {**row, "balance": contract_balance(c.id, t)}
            elif cs == "upcoming" and upcoming is None:
                upcoming = row
            else:
                history.append(row)
        return Response({
            "unit": UnitSerializer(unit).data, "state": state, "current": current,
            "upcoming": upcoming, "history": history,
        })

    def perform_destroy(self, instance):
        if instance.lease_units.exists():
            raise ValidationError({"detail": "الوحدة مرتبطة بعقود ولا يمكن حذفها / Unit has contracts"})
        super().perform_destroy(instance)
        notifications.invalidate()
