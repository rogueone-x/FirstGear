from django.shortcuts import get_object_or_404

from common.errors import invalid
from learning.models import ChecklistItem

CAR = {"theory": 3, "simulator": 4}
TOTALS = {"two-wheeler": {"road_signs": 1}, "car-learner": CAR, "car-licence": CAR}


def create_checklists(enrolments):
    ChecklistItem.objects.bulk_create([
        ChecklistItem(enrolment=row, kind=kind, total=total, created_at=row.created_at)
        for row in enrolments for kind, total in TOTALS.get(row.course.code, {}).items()
    ])


def update(item_id, done):
    item = get_object_or_404(ChecklistItem, pk=item_id)
    if not 0 <= done <= item.total:
        raise invalid(f"Enter a count from 0 to {item.total}.", field="done")
    item.done = done
    item.save(update_fields=["done"])
    return item
