
from django.urls import path

from . import views

app_name = "photos"

urlpatterns = [
    # Upload
    path(
        "e/<slug:slug>/upload/",
        views.upload_photos,
        name="upload_photos"
    ),

    # Organizer moderation
    path(
        "organizer/events/<slug:slug>/photos/",
        views.moderation_queue,
        name="moderation_queue"
    ),

    path(
        "organizer/events/<slug:slug>/photos/<int:photo_id>/approve/",
        views.approve_photo,
        name="approve_photo"
    ),

    path(
        "organizer/events/<slug:slug>/photos/<int:photo_id>/hide/",
        views.hide_photo,
        name="hide_photo"
    ),

    path(
        "organizer/events/<slug:slug>/photos/<int:photo_id>/delete/",
        views.delete_photo,
        name="delete_photo"
    ),

    path(
        "organizer/events/<slug:slug>/photos/cleanup-expired/",
        views.cleanup_expired_photos,
        name="cleanup_expired_photos"
    ),
]
