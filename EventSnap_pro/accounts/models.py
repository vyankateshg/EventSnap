from django.contrib.auth.base_user import AbstractBaseUser
from django.db import models
from django.utils import timezone

from .manager import CustomUserManager


class User(AbstractBaseUser):
    """A reusable EventSnap account; users are not tied to one event."""

    # class Role(models.TextChoices):
    #     VISITOR = "VISITOR", "Visitor"
    #     PHOTOGRAPHER = "PHOTOGRAPHER", "Photographer"
    #     MODERATOR_ORGANIZER = (
    #         "MODERATOR_ORGANIZER",
    #         "Photo Moderator / Event Organizer",
    #     )
    class Role(models.TextChoices):
        VISITOR = "VISITOR", "Visitor"
        MODERATOR_ORGANIZER = "MODERATOR_ORGANIZER", "Moderator / Organizer"

    phone_number = models.CharField(
        max_length=16,
        unique=True,
        db_index=True,
        error_messages={
            "unique": "A user with this phone number already exists."
        },
    )
    email = models.EmailField(
        max_length=254,
        unique=True,
        null=True,
        blank=True,
        error_messages={
            "unique": "A user with this email address already exists."
        },
    )
    full_name = models.CharField(max_length=150)

    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.VISITOR,
        db_index=True,
    )

    # Consent is opt-in. Upload views must enforce it server-side.
    consent_public_display = models.BooleanField(default=False)

    # This is a preference, not permission to replay unapproved photos.
    allow_return_replay = models.BooleanField(default=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = "phone_number"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["-date_joined"]
        verbose_name = "user"
        verbose_name_plural = "users"

    def __str__(self):
        return f"{self.phone_number} ({self.role})"

    def get_full_name(self):
        return self.full_name

    def get_short_name(self):
        return self.full_name.split()[0] if self.full_name else ""

    def has_perm(self, perm, obj=None):
        # Minimal hooks; this model intentionally does not use PermissionsMixin.
        return self.is_active and (self.is_superuser or self.is_staff)

    def has_module_perms(self, app_label):
        return self.is_active and (self.is_superuser or self.is_staff)
