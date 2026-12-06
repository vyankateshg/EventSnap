from django.contrib import admin

# Register your models here.

from django.contrib import admin

from .models import Photo


@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "event",
        "uploader",
        "status",
        "file_size_bytes",
        "mime_type",
        "uploaded_at",
        "expires_at",
    )

    list_filter = (
        "status",
        "event",
        "uploaded_at",
    )

    search_fields = (
        "uploader__full_name",
        "uploader__phone_number",
        "event__title",
    )

    readonly_fields = (
        "uploaded_at",
        "file_size_bytes",
        "mime_type",
    )
    def has_add_permission(self, request):
        # Photos must be created through the upload view so every image
        # is validated, sanitised and stored.
        return False