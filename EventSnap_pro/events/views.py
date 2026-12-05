import base64
from functools import wraps
from io import BytesIO

import qrcode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.db.models import Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Event, EventPhotographer

User = get_user_model()


# --------------------------------------------------
# ROLE DECORATOR
# --------------------------------------------------

def organizer_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect("accounts:login")

        if request.user.role != "MODERATOR_ORGANIZER":
            return HttpResponseForbidden(
                "You are not authorized to access this page."
            )

        return view_func(request, *args, **kwargs)

    return wrapper


# --------------------------------------------------
# HELPER: GET ORGANIZER'S EVENT
# --------------------------------------------------

def get_organizer_event(request, slug):
    return get_object_or_404(
        Event,
        slug=slug,
        organizer=request.user
    )


# --------------------------------------------------
# HELPER: GENERATE QR CODE
# --------------------------------------------------

def generate_qr_code(url):

    qr = qrcode.QRCode(
        version=1,
        box_size=8,
        border=4
    )

    qr.add_data(url)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    buffer = BytesIO()
    image.save(buffer, format="PNG")

    encoded_image = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    return f"data:image/png;base64,{encoded_image}"


# --------------------------------------------------
# HELPER: PUBLIC URL FOR QR CODES
# --------------------------------------------------

def build_public_url(request, path):
    """
    Build an absolute URL that phones can open.

    If the organizer browses the dashboard as http://localhost:8000,
    request.build_absolute_uri() would put "localhost" into the QR code,
    which no other device can reach. Set SITE_BASE_URL (for example
    http://192.168.1.20:8000 or https://eventsnap.example.com) to
    override the host used for QR codes and shared links.
    """

    base_url = getattr(settings, "SITE_BASE_URL", "").rstrip("/")

    if base_url:
        return f"{base_url}{path}"

    return request.build_absolute_uri(path)


# --------------------------------------------------
# HELPER: EVENT FORM DATA
# --------------------------------------------------

def get_event_form_data(request):

    title = request.POST.get("title", "").strip()

    if not title:
        raise ValueError("Event title is required.")

    try:
        slide_duration = int(
            request.POST.get("slide_duration_seconds", 6)
        )

        max_file_size = int(
            request.POST.get("max_file_size_mb", 10)
        )

        max_batch_size = int(
            request.POST.get("max_batch_size", 5)
        )

        retention_days = int(
            request.POST.get("retention_days", 30)
        )

    except (TypeError, ValueError):
        raise ValueError("Please enter valid numeric settings.")

    if not 2 <= slide_duration <= 60:
        raise ValueError("Slide duration must be between 2 and 60 seconds.")

    if not 1 <= max_file_size <= 10:
        raise ValueError("Maximum file size must be between 1 and 10 MB.")

    if not 1 <= max_batch_size <= 5:
        raise ValueError("Maximum batch size must be between 1 and 5.")

    if retention_days < 1:
        raise ValueError("Retention days must be at least 1.")

    return {
        "title": title,
        "slide_duration_seconds": slide_duration,
        "max_file_size_mb": max_file_size,
        "max_batch_size": max_batch_size,
        "retention_days": retention_days,
    }


# ==================================================
# ORGANIZER EVENT MANAGEMENT
# ==================================================


# --------------------------------------------------
# 1. EVENT LIST
# --------------------------------------------------

@login_required
@organizer_required
def event_list(request):

    events = Event.objects.filter(
        organizer=request.user
    )

    return render(
        request,
        "events/event_list.html",
        {"events": events}
    )


# --------------------------------------------------
# 2. CREATE EVENT
# --------------------------------------------------

@login_required
@organizer_required
def create_event(request):

    if request.method == "POST":

        try:
            event_data = get_event_form_data(request)

            event = Event.objects.create(
                organizer=request.user,
                **event_data
            )

            messages.success(
                request,
                f"Event '{event.title}' created successfully."
            )

            return redirect(
                "events:event_detail",
                slug=event.slug
            )

        except (ValueError, IntegrityError) as error:
            messages.error(request, str(error))

    return render(
        request,
        "events/event_form.html",
        {
            "page_title": "Create New Event",
            "event": None
        }
    )


# --------------------------------------------------
# 3. EVENT DETAILS
# --------------------------------------------------

@login_required
@organizer_required
def event_detail(request, slug):

    event = get_organizer_event(request, slug)

    photographers = EventPhotographer.objects.filter(
        event=event
    ).select_related("photographer", "added_by")

    entry_url = build_public_url(
        request,
        reverse("events:event_entry", kwargs={"slug": event.slug})
    )

    qr_code = generate_qr_code(entry_url)

    return render(
        request,
        "events/event_detail.html",
        {
            "event": event,
            "photographers": photographers,
            "entry_url": entry_url,
            "qr_code": qr_code,
        }
    )


# --------------------------------------------------
# 4. UPDATE EVENT
# --------------------------------------------------

@login_required
@organizer_required
def update_event(request, slug):

    event = get_organizer_event(request, slug)

    if request.method == "POST":

        try:
            event_data = get_event_form_data(request)

            for field, value in event_data.items():
                setattr(event, field, value)

            event.save()

            messages.success(
                request,
                "Event settings updated successfully."
            )

            return redirect(
                "events:event_detail",
                slug=event.slug
            )

        except ValueError as error:
            messages.error(request, str(error))

    return render(
        request,
        "events/event_form.html",
        {
            "page_title": "Update Event",
            "event": event
        }
    )


# --------------------------------------------------
# 5. ACTIVATE / DEACTIVATE EVENT
# --------------------------------------------------

@login_required
@organizer_required
@require_POST
def toggle_event_status(request, slug):

    event = get_organizer_event(request, slug)

    event.is_active = not event.is_active
    event.save(update_fields=["is_active"])

    if event.is_active:
        messages.success(request, "Event activated successfully.")
    else:
        messages.warning(request, "Event deactivated successfully.")

    return redirect(
        "events:event_detail",
        slug=event.slug
    )


# ==================================================
# EVENT PHOTOGRAPHER MANAGEMENT
# ==================================================


# --------------------------------------------------
# 6. ADD PHOTOGRAPHER TO EVENT
# --------------------------------------------------

@login_required
@organizer_required
def add_photographer(request, slug):

    event = get_organizer_event(request, slug)

    if request.method != "POST":
        return redirect("events:event_detail", slug=slug)

    user_id = request.POST.get("user_id", "").strip()

    if not user_id:
        messages.error(
            request,
            "Please select a user from the recommendation list."
        )
        return redirect("events:event_detail", slug=slug)

    photographer = get_object_or_404(
        User,
        id=user_id,
        is_active=True
    )

    assignment, created = EventPhotographer.objects.get_or_create(
        event=event,
        photographer=photographer,
        defaults={
            "added_by": request.user
        }
    )

    if created:
        messages.success(
            request,
            f"{photographer.full_name} has been added as an event photographer."
        )
    else:
        messages.warning(
            request,
            "This user is already assigned to this event."
        )

    return redirect("events:event_detail", slug=slug)


# --------------------------------------------------
# 7. REMOVE PHOTOGRAPHER FROM EVENT
# --------------------------------------------------

@login_required
@organizer_required
@require_POST
def remove_photographer(request, slug, photographer_id):

    event = get_organizer_event(request, slug)

    assignment = get_object_or_404(
        EventPhotographer,
        event=event,
        photographer_id=photographer_id
    )

    name = assignment.photographer.full_name

    assignment.delete()

    messages.success(
        request,
        f"{name} removed from this event."
    )

    return redirect(
        "events:event_detail",
        slug=event.slug
    )


# --------------------------------------------------
# 8. SEARCH USERS TO ASSIGN AS PHOTOGRAPHERS
# --------------------------------------------------

@login_required
@organizer_required
def search_event_photographers(request, slug):
    """
    Search active users by full name or phone number.
    Only the organizer of this event can search for users.
    """

    event = get_organizer_event(request, slug)

    query = request.GET.get("q", "").strip()

    if len(query) < 2:
        return JsonResponse({"results": []})

    assigned_user_ids = EventPhotographer.objects.filter(
        event=event
    ).values_list("photographer_id", flat=True)

    users = User.objects.filter(
        Q(full_name__icontains=query) |
        Q(phone_number__icontains=query),
        is_active=True
    ).exclude(
        id__in=assigned_user_ids
    ).order_by("full_name")[:8]

    results = [
        {
            "id": user.id,
            "full_name": user.full_name,
            "phone_number": user.phone_number,
        }
        for user in users
    ]

    return JsonResponse({"results": results})


# ==================================================
# PUBLIC EVENT ENTRY
# ==================================================


# --------------------------------------------------
# 9. EVENT ENTRY (PUBLIC LANDING PAGE)
# --------------------------------------------------

def event_entry(request, slug):
    """
    Public landing page opened from the QR code or link.

    The page stays reachable for inactive events (uploads are simply
    closed), as described in the project documentation.
    """

    event = get_object_or_404(Event, slug=slug)

    is_organizer = (
        request.user.is_authenticated
        and event.organizer_id == request.user.id
    )

    is_photographer = (
        request.user.is_authenticated
        and EventPhotographer.objects.filter(
            event=event,
            photographer=request.user
        ).exists()
    )

    return render(
        request,
        "events/event_entry.html",
        {
            "event": event,
            "is_organizer": is_organizer,
            "is_photographer": is_photographer,
        }
    )


# --------------------------------------------------
# 10. PHOTOGRAPHER EVENT ENTRY
# --------------------------------------------------

@login_required
def photographer_entry(request, slug):

    event = get_object_or_404(
        Event,
        slug=slug,
        is_active=True
    )

    is_assigned = EventPhotographer.objects.filter(
        event=event,
        photographer=request.user
    ).exists()

    if not is_assigned:
        messages.error(
            request,
            "You are not assigned as a photographer for this event."
        )
        return redirect("events:event_entry", slug=slug)

    return render(
        request,
        "events/photographer_entry.html",
        {"event": event}
    )


# --------------------------------------------------
# 11. DISPLAY SCREEN ENTRY
# --------------------------------------------------

def display_entry(request, slug):

    event = get_object_or_404(
        Event,
        slug=slug,
        is_active=True
    )

    return render(
        request,
        "events/display_entry.html",
        {"event": event}
    )