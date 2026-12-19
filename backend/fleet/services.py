"""Taking a vehicle out of service and back."""

from django.db import transaction
from django.shortcuts import get_object_or_404

from common import clock
from fleet.models import Vehicle


def _lock(vehicle_id):
    """Holds the vehicle until the transaction ends, so that two reports at once become one."""
    return get_object_or_404(Vehicle.objects.select_for_update(), pk=vehicle_id)


@transaction.atomic
def take_out_of_service(vehicle_id, user):
    """The vehicle's current breakdown, recorded now unless it already has one."""
    vehicle = _lock(vehicle_id)
    current = vehicle.breakdowns.filter(returned_at=None).order_by("reported_at", "pk").first()
    return current or vehicle.breakdowns.create(reported_by=user, reported_at=clock.now())


@transaction.atomic
def return_to_service(vehicle_id):
    vehicle = _lock(vehicle_id)
    vehicle.breakdowns.filter(returned_at=None).update(returned_at=clock.now())
    return vehicle
