"""
Context processor that tells templates which dashboard they belong to.

Templates used by both roles (profile, upload, photographer page) can
write:   {% extends dashboard_base %}
and automatically get the organizer or visitor sidebar.
"""

ORGANIZER_ROLE = "MODERATOR_ORGANIZER"

ORGANIZER_BASE = "accounts/dashboard/organizer_base.html"
VISITOR_BASE = "accounts/dashboard/visitor_base.html"


def dashboard(request):
    user = getattr(request, "user", None)

    is_organizer = bool(
        user is not None
        and user.is_authenticated
        and getattr(user, "role", "") == ORGANIZER_ROLE
    )

    context = {
        "dashboard_base": ORGANIZER_BASE if is_organizer else VISITOR_BASE,
        "user_is_organizer": is_organizer,
    }

    if is_organizer:
        def organizer_pending_count():
            # Evaluated only if a template actually renders it.
            from photos.models import Photo

            return Photo.objects.filter(
                event__organizer=user,
                status=Photo.Status.PENDING,
            ).count()

        context["organizer_pending_count"] = organizer_pending_count

    return context
