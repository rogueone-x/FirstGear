from django.db import models

from common.models import Record


class Document(Record):
    KINDS = ("id", "address", "photo")
    person = models.ForeignKey("learners.Person", related_name="documents", on_delete=models.CASCADE)
    kind = models.CharField(max_length=7, choices=[(k, k) for k in KINDS])
    file = models.FileField(upload_to="documents/")
    checked_at = models.DateTimeField(null=True)
    checked_by = models.ForeignKey("accounts.User", null=True, on_delete=models.PROTECT)

    class Meta:
        db_table = "documents"
        constraints = [models.UniqueConstraint(fields=["person", "kind"], name="one_document_per_kind")]
