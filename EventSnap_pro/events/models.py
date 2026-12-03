from django.db import models

# Create your models here.

from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Event(models.Model):
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="organized_events"
    )

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)

    slide_duration_seconds = models.PositiveIntegerField(default=6)
    max_file_size_mb = models.PositiveIntegerField(default=10)
    max_batch_size = models.PositiveIntegerField(default=5)
    retention_days = models.PositiveIntegerField(default=30)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1

            while Event.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

from django.conf import settings



class EventPhotographer(models.Model):

    event = models.ForeignKey(
        "events.Event",
        on_delete=models.CASCADE,
        related_name="event_photographers"
    )

    photographer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="photographer_events"
    )

    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="photographer_assignments_created"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "photographer"],
                name="unique_event_photographer"
            )
        ]

    def __str__(self):
        return f"{self.photographer} - {self.event}"