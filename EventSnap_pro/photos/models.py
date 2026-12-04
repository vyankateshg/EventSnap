from django.db import models

# Create your models here.

import uuid

from django.conf import settings
from django.db import models


def photo_upload_path(instance, filename):
    """
    Generate a unique filename for every uploaded photo.
    Example: photos/event_12/8f...a2.jpg
    """
    extension = filename.rsplit(".", 1)[-1].lower()

    return (
        f"photos/event_{instance.event_id}/"
        f"{uuid.uuid4().hex}.{extension}"
    )


class Photo(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        HIDDEN = "HIDDEN", "Hidden"
        DELETED = "DELETED", "Deleted"

    event = models.ForeignKey(
        "events.Event",
        on_delete=models.CASCADE,
        related_name="photos"
    )

    uploader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="uploaded_photos"
    )

    image = models.ImageField(
        upload_to=photo_upload_path,
        blank=True
    )

    file_size_bytes = models.PositiveBigIntegerField(default=0)

    mime_type = models.CharField(max_length=100)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["event", "status"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self):
        return f"Photo #{self.pk} - {self.status}"
