from django.shortcuts import render

# Create your views here.

from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from events.models import Event, EventPhotographer
from .models import Photo
from .utils import process_uploaded_image, PhotoProcessingError


def moderator_organizer_required(view_func):
    """
    Restrict a view to MODERATOR_ORGANIZER accounts.
    Event ownership is checked separately in each view.
    """

    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):

        if request.user.role != "MODERATOR_ORGANIZER":
            return HttpResponseForbidden(
                "You are not authorized to access this page."
            )

        return view_func(request, *args, **kwargs)

    return wrapper


@login_required
def upload_photos(request, slug):
    """
    Upload multiple images for one active event.
    Each image creates one Photo record.
    """

    event = get_object_or_404(
        Event,
        slug=slug,
        is_active=True
    )

    if request.method == "GET":
        return render(
            request,
            "photos/upload.html",
            {"event": event}
        )

    if request.method != "POST":
        return redirect("photos:upload_photos", slug=slug)

    # Public display requires explicit consent.
    if not request.user.consent_public_display:
        messages.error(
            request,
            "Please enable public display consent in your account settings before uploading photos."
        )
        return redirect("photos:upload_photos", slug=slug)

    uploaded_files = request.FILES.getlist("images")

    if not uploaded_files:
        messages.error(request, "Please select at least one image.")
        return redirect("photos:upload_photos", slug=slug)

    max_batch_size = event.max_batch_size or 5
    max_file_size = (event.max_file_size_mb or 10) * 1024 * 1024

    if len(uploaded_files) > max_batch_size:
        messages.error(
            request,
            f"You can upload a maximum of {max_batch_size} images at once."
        )
        return redirect("photos:upload_photos", slug=slug)

    # Photographer status is determined for this event only.
    is_event_photographer = EventPhotographer.objects.filter(
        event=event,
        photographer=request.user
    ).exists()

    photo_status = (
        Photo.Status.APPROVED
        if is_event_photographer
        else Photo.Status.PENDING
    )

    successful_uploads = 0
    upload_errors = []

    for uploaded_file in uploaded_files:

        if uploaded_file.size > max_file_size:
            upload_errors.append(
                f"{uploaded_file.name}: file exceeds the "
                f"{event.max_file_size_mb} MB limit."
            )
            continue

        try:
            clean_file, extension, mime_type = (
                process_uploaded_image(uploaded_file)
            )

            photo = Photo(
                event=event,
                uploader=request.user,
                file_size_bytes=uploaded_file.size,
                mime_type=mime_type,
                status=photo_status,
                expires_at=(
                    timezone.now()
                    + timedelta(days=event.retention_days)
                )
            )

            # Store the sanitized bytes. The model's upload_to
            # function generates a UUID-based filename.
            photo.image.save(
                f"upload.{extension}",
                clean_file,
                save=False
            )

            with transaction.atomic():
                photo.save()

            successful_uploads += 1

        except PhotoProcessingError as error:
            upload_errors.append(
                f"{uploaded_file.name}: {error}"
            )

        except Exception:
            upload_errors.append(
                f"{uploaded_file.name}: could not be saved."
            )

    if successful_uploads:
        if is_event_photographer:
            messages.success(
                request,
                f"{successful_uploads} photo(s) uploaded and approved for this event."
            )
        else:
            messages.success(
                request,
                f"{successful_uploads} photo(s) uploaded and sent for moderator approval."
            )

    for error in upload_errors:
        messages.error(request, error)

    return redirect("photos:upload_photos", slug=slug)


def get_organizer_event(request, slug):
    """
    Return an event only when the current organizer owns it.
    """

    return get_object_or_404(
        Event,
        slug=slug,
        organizer=request.user
    )


@moderator_organizer_required
def moderation_queue(request, slug):

    event = get_organizer_event(request, slug)

    pending_photos = Photo.objects.filter(
        event=event,
        status=Photo.Status.PENDING
    ).select_related("uploader").order_by("uploaded_at")

    approved_photos = Photo.objects.filter(
        event=event,
        status=Photo.Status.APPROVED
    ).select_related("uploader").order_by("-uploaded_at")

    hidden_photos = Photo.objects.filter(
        event=event,
        status=Photo.Status.HIDDEN
    ).select_related("uploader").order_by("-uploaded_at")

    context = {
        "event": event,
        "pending_photos": pending_photos,
        "approved_photos": approved_photos,
        "hidden_photos": hidden_photos,
    }

    return render(
        request,
        "photos/moderation_queue.html",
        context
    )


@moderator_organizer_required
@require_POST
def approve_photo(request, slug, photo_id):

    event = get_organizer_event(request, slug)

    photo = get_object_or_404(
        Photo,
        id=photo_id,
        event=event,
        status=Photo.Status.PENDING
    )

    photo.status = Photo.Status.APPROVED
    photo.save(update_fields=["status"])

    messages.success(request, "Photo approved successfully.")

    return redirect("photos:moderation_queue", slug=slug)


@moderator_organizer_required
@require_POST
def hide_photo(request, slug, photo_id):

    event = get_organizer_event(request, slug)

    photo = get_object_or_404(
        Photo,
        id=photo_id,
        event=event
    )

    if photo.status == Photo.Status.DELETED:
        messages.error(request, "This photo has already been deleted.")
    else:
        photo.status = Photo.Status.HIDDEN
        photo.save(update_fields=["status"])

        messages.success(request, "Photo hidden successfully.")

    return redirect("photos:moderation_queue", slug=slug)


@moderator_organizer_required
@require_POST
def delete_photo(request, slug, photo_id):

    event = get_organizer_event(request, slug)

    photo = get_object_or_404(
        Photo,
        id=photo_id,
        event=event
    )

    if photo.image:
        photo.image.storage.delete(photo.image.name)

    photo.image = ""
    photo.status = Photo.Status.DELETED
    photo.save(update_fields=["image", "status"])

    messages.success(
        request,
        "Photo deleted. Its stored image file has been removed."
    )

    return redirect("photos:moderation_queue", slug=slug)


@moderator_organizer_required
@require_POST
def cleanup_expired_photos(request, slug):

    event = get_organizer_event(request, slug)

    expired_photos = Photo.objects.filter(
        event=event,
        expires_at__lte=timezone.now()
    ).exclude(
        status=Photo.Status.DELETED
    )

    deleted_count = 0

    for photo in expired_photos:

        if photo.image:
            photo.image.storage.delete(photo.image.name)

        photo.image = ""
        photo.status = Photo.Status.DELETED
        photo.save(update_fields=["image", "status"])

        deleted_count += 1

    messages.success(
        request,
        f"Retention cleanup completed. {deleted_count} expired photo(s) removed."
    )

    return redirect("photos:moderation_queue", slug=slug)
