from django.urls import path

from . import dashboard_views as views

# Mounted at /dashboard/ in the project urls.py.
app_name = "dashboard"

urlpatterns = [
    # /dashboard/  -> sends each user to their own dashboard
    path("", views.dashboard_home, name="home"),

    # Organizer
    path("organizer/", views.organizer_dashboard, name="organizer"),
    path("organizer/moderation/", views.organizer_moderation, name="organizer_moderation"),

    # Visitor
    path("visitor/", views.visitor_dashboard, name="visitor"),
    path("visitor/uploads/", views.visitor_uploads, name="visitor_uploads"),
    path("visitor/open-event/", views.open_event, name="open_event"),
]