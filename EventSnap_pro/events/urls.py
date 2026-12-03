
from django.urls import path

from . import views


app_name = "events"


urlpatterns = [

    # Organizer dashboard
    path(
        "organizer/events/",
        views.event_list,
        name="event_list"
    ),

    path(
        "organizer/events/create/",
        views.create_event,
        name="create_event"
    ),

    path(
        "organizer/events/<slug:slug>/",
        views.event_detail,
        name="event_detail"
    ),

    path(
        "organizer/events/<slug:slug>/edit/",
        views.update_event,
        name="update_event"
    ),

    path(
        "organizer/events/<slug:slug>/toggle/",
        views.toggle_event_status,
        name="toggle_event_status"
    ),

    # Photographer management
    path(
        "organizer/events/<slug:slug>/add-photographer/",
        views.add_photographer,
        name="add_photographer"
    ),

    path(
        "organizer/events/<slug:slug>/remove-photographer/<int:photographer_id>/",
        views.remove_photographer,
        name="remove_photographer"
    ),

    # Public event entry
    path(
        "e/<slug:slug>/",
        views.event_entry,
        name="event_entry"
    ),

    path(
        "e/<slug:slug>/photographer/",
        views.photographer_entry,
        name="photographer_entry"
    ),

    path(
        "e/<slug:slug>/display/",
        views.display_entry,
        name="display_entry"
    ),
    path(
        "organizer/events/<slug:slug>/",
        views.organizer_event_detail,
        name="organizer_event_detail"
    ),

    path(
        "organizer/events/<slug:slug>/add-photographer/",
        views.add_photographer,
        name="add_photographer"
    ),

    path(
        "organizer/events/<slug:slug>/search-photographers/",
        views.search_event_photographers,
        name="search_event_photographers"
    ),

    # Public event route
    path(
        "e/<slug:slug>/",
        views.event_entry,
        name="event_entry"
    ),

    # Photographer route
    path(
        "e/<slug:slug>/photographer/",
        views.photographer_entry,
        name="photographer_entry"
    ),
]
