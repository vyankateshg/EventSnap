"""
Role-based dashboards.

Dashboards only read data. All real permission checks stay in the views
that change data (events and photos apps).
"""

import re
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.utils import timezone

from events.models import Event, EventPhotographer
from photos.models import Photo

ORGANIZER_ROLE = "MODERATOR_ORGANIZER"

TEMPLATE_DIR = "accounts/dashboard"


# --------------------------------------------------
# ROLE DECORATOR
# --------------------------------------------------

def organizer_only(view_func):
    """
    Allow only organizer accounts.

    Returns 403 (not a redirect to login) so an authenticated visitor
    can never be bounced into a redirect loop.
    """

    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):

        if request.user.role != ORGANIZER_ROLE:
            return HttpResponseForbidden(
                "You are not authorized to access this page."
            )

        return view_func(request, *args, **kwargs)

    return wrapper


# --------------------------------------------------
# /dashboard/  (ROLE REDIRECT)
# --------------------------------------------------

@login_required
def dashboard_home(request):
    if request.user.role == ORGANIZER_ROLE:
        return redirect("dashboard:organizer")

    return redirect("dashboard:visitor")


# ==================================================
# ORGANIZER
# ==================================================

def _organizer_events(user):
    """
    The organizer's events with photo and photographer counts.

    distinct=True is required because several counts share one join.
    """

    now = timezone.now()

    return (
        Event.objects.filter(organizer=user)
        .annotate(
            pending_count=Count(
                "photos",
                filter=Q(photos__status=Photo.Status.PENDING),
                distinct=True,
            ),
            # Published = approved and not past retention, i.e. what
            # the public gallery and slideshow can actually show.
            approved_count=Count(
                "photos",
                filter=Q(
                    photos__status=Photo.Status.APPROVED,
                    photos__expires_at__gt=now,
                ),
                distinct=True,
            ),
            hidden_count=Count(
                "photos",
                filter=Q(photos__status=Photo.Status.HIDDEN),
                distinct=True,
            ),
            expired_count=Count(
                "photos",
                filter=(
                    Q(photos__expires_at__lte=now)
                    & ~Q(photos__status=Photo.Status.DELETED)
                ),
                distinct=True,
            ),
            photographer_count=Count("event_photographers", distinct=True),
        )
        .order_by("-created_at")
    )


@organizer_only
def organizer_dashboard(request):
    events = list(_organizer_events(request.user))

    stats = {
        "total_events": len(events),
        "live_events": sum(1 for event in events if event.is_active),
        "pending": sum(event.pending_count for event in events),
        "approved": sum(event.approved_count for event in events),
        "photographers": sum(event.photographer_count for event in events),
    }

    # Oldest first: the photo that has been waiting longest.
    recent_pending = (
        Photo.objects.filter(
            event__organizer=request.user,
            status=Photo.Status.PENDING,
        )
        .select_related("event", "uploader")
        .order_by("uploaded_at")[:6]
    )

    return render(
        request,
        f"{TEMPLATE_DIR}/organizer_dashboard.html",
        {
            "events": events,
            "stats": stats,
            "recent_pending": recent_pending,
        },
    )


@organizer_only
def organizer_moderation(request):
    """Entry point to moderation: pick the event whose queue to open."""

    events = list(_organizer_events(request.user))

    return render(
        request,
        f"{TEMPLATE_DIR}/organizer_moderation.html",
        {
            "events": events,
            "pending_total": sum(event.pending_count for event in events),
            "expired_total": sum(event.expired_count for event in events),
        },
    )


# ==================================================
# VISITOR
# ==================================================

@login_required
def visitor_dashboard(request):
    user = request.user

    my_photos = Photo.objects.filter(uploader=user).exclude(
        status=Photo.Status.DELETED
    )

    now = timezone.now()

    stats = my_photos.aggregate(
        total=Count("id"),
        approved=Count(
            "id",
            filter=Q(status=Photo.Status.APPROVED, expires_at__gt=now),
        ),
        pending=Count("id", filter=Q(status=Photo.Status.PENDING)),
        hidden=Count("id", filter=Q(status=Photo.Status.HIDDEN)),
    )

    # Events the visitor has taken part in, with their own counts.
    my_events = (
        Event.objects.annotate(
            my_total=Count(
                "photos",
                filter=(
                    Q(photos__uploader=user)
                    & ~Q(photos__status=Photo.Status.DELETED)
                ),
                distinct=True,
            ),
            my_approved=Count(
                "photos",
                filter=Q(
                    photos__uploader=user,
                    photos__status=Photo.Status.APPROVED,
                    photos__expires_at__gt=now,
                ),
                distinct=True,
            ),
            my_pending=Count(
                "photos",
                filter=Q(
                    photos__uploader=user,
                    photos__status=Photo.Status.PENDING,
                ),
                distinct=True,
            ),
        )
        .filter(my_total__gt=0)
        .order_by("-created_at")
    )

    # Photographer access is per event, never a global role.
    assignments = (
        EventPhotographer.objects.filter(
            photographer=user,
            event__is_active=True,
        )
        .select_related("event")
        .order_by("-created_at")
    )

    recent_uploads = my_photos.select_related("event").order_by(
        "-uploaded_at"
    )[:6]

    return render(
        request,
        f"{TEMPLATE_DIR}/visitor_dashboard.html",
        {
            "stats": stats,
            "my_events": my_events,
            "assignments": assignments,
            "recent_uploads": recent_uploads,
        },
    )


@login_required
def visitor_uploads(request):
    allowed_statuses = {
        Photo.Status.PENDING,
        Photo.Status.APPROVED,
        Photo.Status.HIDDEN,
    }

    status = request.GET.get("status", "").upper()

    photos = (
        Photo.objects.filter(uploader=request.user)
        .exclude(status=Photo.Status.DELETED)
        .select_related("event")
        .order_by("-uploaded_at")
    )

    if status in allowed_statuses:
        photos = photos.filter(status=status)
    else:
        status = ""

    page_obj = Paginator(photos, 12).get_page(request.GET.get("page"))

    return render(
        request,
        f"{TEMPLATE_DIR}/visitor_uploads.html",
        {
            "page_obj": page_obj,
            "active_status": status,
        },
    )


# Accepts a bare event code ("tech-spark") or a pasted link
# ("http://host/events/e/tech-spark/").
EVENT_LINK_PATTERN = re.compile(r"/e/([-a-zA-Z0-9_]+)")


@login_required
def open_event(request):
    raw = (request.GET.get("code") or "").strip()

    if not raw:
        return render(request, f"{TEMPLATE_DIR}/visitor_open_event.html")

    link_match = EVENT_LINK_PATTERN.search(raw)
    slug = link_match.group(1) if link_match else raw.strip("/")

    if Event.objects.filter(slug=slug).exists():
        return redirect("events:event_entry", slug=slug)

    messages.error(
        request,
        "We could not find an event with that code or link. "
        "Please check it and try again."
    )

    return render(
        request,
        f"{TEMPLATE_DIR}/visitor_open_event.html",
        {"code": raw},
    )