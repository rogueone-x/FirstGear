from uuid import uuid4

from django.db import transaction
from django.shortcuts import get_object_or_404
from PIL import Image

from common import clock
from common.errors import invalid, not_found
from courses.models import Enrolment
from documents.models import Document


def enrolment(person_id, *, lock=False):
    rows = Enrolment.objects.filter(person_id=person_id, completed_at=None).order_by("-created_at", "-pk")
    return (rows.select_for_update() if lock else rows).first()


def incomplete(row):
    return bool(row and (not row.signed_at or row.person.documents.count() < len(Document.KINDS)))


def summary(person_id):
    row = enrolment(person_id)
    if not row:
        return {"course": None, "signed_at": None, "documents": []}
    docs = Document.objects.filter(person_id=person_id).select_related("checked_by")
    return {"course": row.course.name, "signed_at": row.signed_at, "documents": docs}


def validate_file(file):
    if file.size > 5 * 1024 * 1024:
        raise invalid("Choose a file of 5 MB or less.", "file")
    try:
        with Image.open(file, formats=["PNG", "JPEG"]) as image:
            if image.width * image.height > 30_000_000:
                raise invalid("Choose a photo under 30 megapixels.", "file")
            suffix = image.format.lower()
            image.verify()
        file.seek(0)
        with Image.open(file, formats=["PNG", "JPEG"]) as image:
            image.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise invalid("Choose a readable JPEG or PNG image.", "file") from None
    file.seek(0)
    file.name = f"{uuid4().hex}.{suffix}"


@transaction.atomic
def upload(person_id, *, kind, file):
    validate_file(file)
    row = enrolment(person_id, lock=True)
    if not row:
        raise not_found()
    if kind == "signature":
        if row.signed_at:
            raise invalid("This enrolment is already signed.", "file")
        row.signature_file = file
        row.signed_at = clock.now()
        row.save(update_fields=["signature_file", "signed_at"])
    else:
        if Document.objects.filter(person_id=person_id, kind=kind).exists():
            raise invalid("This document has already been uploaded.", "kind")
        Document.objects.create(person_id=person_id, kind=kind, file=file)


def private_file(person_id, kind):
    if kind == "signature":
        row = enrolment(person_id)
        if not row or not row.signature_file:
            raise not_found()
        return row.signature_file
    return get_object_or_404(Document, person_id=person_id, kind=kind).file


@transaction.atomic
def check(document_id, user):
    doc = get_object_or_404(Document.objects.select_for_update(), pk=document_id)
    if not doc.checked_at:
        doc.checked_by = user
        doc.checked_at = clock.now()
        doc.save(update_fields=["checked_by", "checked_at"])
