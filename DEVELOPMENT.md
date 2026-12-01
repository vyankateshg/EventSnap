DEVELOPMENT.md

Project: EventSnap – Interactive Event Photo Upload & Live Slideshow Platform

Purpose: Phase-by-phase, step-by-step implementation guide showing each Django app's actual responsibilities and how to build, test, and ship the complete project using standard Django models, views, and templates.

1. App Responsibilities Overview

EventSnap uses 4 focused Django apps so each domain stays clean and modular:

accounts (Custom User via AbstractBaseUser + manager.py, Consent & Roles)

Implements a custom User model inheriting from AbstractBaseUser only (no PermissionsMixin, no custom validator classes in models.py), with phone_number as USERNAME_FIELD, email, full_name, role (VISITOR, PHOTOGRAPHER, MODERATOR_ORGANIZER), consent_public_display, and allow_return_replay.

Implements CustomUserManager in accounts/manager.py overriding create_user and create_superuser, with objects = CustomUserManager() explicitly set on User.

Handles authentication and returning-user lookup across multiple events (without facial recognition and without storing a single event on the user account).

events (Event Configuration & Venue Entry)

Manages Event records (organizer FK to User, title, slug, slide_duration_seconds, max_file_size_mb, max_batch_size, retention_days, is_active, created_at), allowing one organizer to manage multiple events and users to attend multiple events.

Provides event landing/upload entry routes and QR/link access.

photos (Upload Validation, EXIF Stripping, Single Image Storage & Hybrid Approval)

Accepts multi-file uploads (up to 5 files/batch, max 10 MB each, JPEG/PNG/WebP) using normal HTML forms, Django views, and templates (no Django forms.py or custom models.py validators).

Validates extension, MIME type, and image integrity via Pillow (Image.verify()), strips EXIF/GPS metadata, and stores a single UUID-named image field per Photo record (with display sizing handled via view/template/helper logic).

Sets APPROVED immediately for authorized Photographer uploads and PENDING for Visitor (Attendee) uploads, giving Photo Moderator / Event Organizer users Approve, Reject/Hide, and Delete controls plus retention cleanup.

slideshow (Queue Ordering, Polling Feed & TV Display UI)

Builds and updates SlideshowQueueItem entries for approved photos, prioritizing newly approved/uploaded photos on the next transition, re-queuing eligible returning-user past photos, and interleaving uploaders fairly.

Serves the full-screen TV/browser display view and a lightweight JSON polling endpoint (every 3 seconds) with browser image preloading and configurable slide duration.

2. Phase-by-Phase Step-by-Step Build Plan

Commit each completed step incrementally in Git and update AI_LOG.md whenever a design choice or bug fix occurs.

Phase 0: Environment & Project Skeleton

Step 0.1 — Python & Package Setup: Set up Python 3.12+ with Django (6.1.x) and Pillow (13.x). Run Django commands via python -m manage on Windows PowerShell.

Step 0.2 — Initialize Project & 4 Apps:

python -m manage startproject eventsnap_core .
python -m manage startapp accounts
python -m manage startapp events
python -m manage startapp photos
python -m manage startapp slideshow


Step 0.3 — Base Configuration: Register all 4 apps in INSTALLED_APPS, set AUTH_USER_MODEL = "accounts.User", configure MEDIA_ROOT and MEDIA_URL, and create a shared templates/base.html alongside per-app namespaced template folders (<app>/templates/<app>/).

Phase 1: accounts App — Custom User, Consent & Roles

Step 1.1 — Create accounts/manager.py: Implement CustomUserManager(BaseUserManager) overriding create_user(phone_number, password=None, **extra_fields) and create_superuser(phone_number, password=None, **extra_fields).

Step 1.2 — Create User Model (accounts/models.py):

Inherit strictly from AbstractBaseUser (no PermissionsMixin, no custom validator classes).

Define phone_number (unique, USERNAME_FIELD), email (unique/nullable), full_name, role (VISITOR, PHOTOGRAPHER, MODERATOR_ORGANIZER), consent_public_display, allow_return_replay, is_active, is_staff, is_superuser, and date_joined.

Explicitly set objects = CustomUserManager().

Run python -m manage makemigrations and python -m manage migrate.

Step 1.3 — Views & Templates (No forms.py):

Build standard POST/GET views and HTML templates (accounts/templates/accounts/) for visitor quick-entry/registration, login, logout, and consent/replay preference updates (consent_public_display and allow_return_replay).

Enforce role-based access helpers (VISITOR, PHOTOGRAPHER, MODERATOR_ORGANIZER) in views/decorators.

Phase 2: events App — Multi-Event Setup & Entry Flow

Step 2.1 — Create Event Model (events/models.py): Define organizer (ForeignKey to User), title, slug, slide_duration_seconds (default 6), max_file_size_mb (default 10), max_batch_size (default 5), retention_days (default 30), is_active, and created_at. Run migrations.

Step 2.2 — Organizer Event Views & Templates: Build views and HTML templates (events/templates/events/) allowing a MODERATOR_ORGANIZER user to create and manage multiple events.

Step 2.3 — Event Entry View: Build /e/<slug>/ so visitors, photographers, and the display screen enter the active event context via link or QR code.

Phase 3: photos App — Single-Image Upload, EXIF Stripping & Hybrid Approval

Step 3.1 — Create Photo Model (photos/models.py):

Link event (ForeignKey -> Event) and uploader (ForeignKey -> User), plus a single image (ImageField using UUID file paths), file_size_bytes, mime_type, status (PENDING, APPROVED, HIDDEN, DELETED), uploaded_at, and expires_at (no custom validator classes in models.py).

Step 3.2 — Build Upload View & Image Processing Helper (No forms.py):

In the upload view (request.FILES.getlist("images")), enforce event.max_batch_size (default 5) and event.max_file_size_mb (default 10 MB), and require consent_public_display to be checked.

Validate file extension (.jpg, .jpeg, .png, .webp), MIME type, and run Pillow Image.verify() to reject corrupt or renamed files.

Auto-orient (ImageOps.exif_transpose), strip EXIF/GPS metadata by re-saving clean image bytes, and store the single image file under a UUID filename (plus an optional resize helper if needed for display).

Step 3.3 — Enforce Hybrid Approval Rules:

If request.user.role == "PHOTOGRAPHER", set status = "APPROVED" immediately after processing.

If request.user.role == "VISITOR", set status = "PENDING" so a MODERATOR_ORGANIZER reviews it first.

Step 3.4 — Moderation Queue & Takedown Views: Build views and templates (photos/templates/photos/) for MODERATOR_ORGANIZER users to review PENDING visitor uploads (Approve or Reject/Hide), hide/delete any published photo, and clean up expired photos past retention_days.

Phase 4: slideshow App — Queue Engine, Polling & TV Display

Step 4.1 — Create SlideshowQueueItem Model (slideshow/models.py): Store event, photo, is_priority_new, replay_source (NEW_UPLOAD, RETURNING_USER, LOOP), times_shown, last_shown_at, and queued_at.

Step 4.2 — Queue & Returning-User Replay Logic:

Whenever a Photo becomes APPROVED (immediately for photographers or upon moderator approval for visitors), insert a SlideshowQueueItem with is_priority_new = True inside transaction.atomic().

When a returning user signs in or joins an event, enqueue their eligible past APPROVED photos (where allow_return_replay is True) with replay_source = "RETURNING_USER" if not already recently queued.

Order playback so priority items appear on the next slide transition, interleave across uploaders during burst uploads, and loop approved photos smoothly when idle.

Step 4.3 — Polling Endpoint & Full-Screen Display View:

Build /e/<slug>/slideshow/ (slideshow/templates/slideshow/display.html, showing only the image and uploader's full_name—never phone_number or email) and /e/<slug>/slideshow/feed/ (JSON endpoint).

Use vanilla JavaScript to poll /feed/ every 3 seconds, preload upcoming images in memory, and advance slides on event.slide_duration_seconds (default 6s).

Phase 5: Testing, Hardening & Deployment

Step 5.1 — End-to-End Verification: Test invalid file types, oversized files (> 10 MB), batch cap (> 5 files), EXIF/GPS metadata removal, concurrent uploads, photographer auto-approval vs. visitor pending queue, multi-event organizer/visitor flows, and returning-user photo replay.

Step 5.2 — Deployment & Documentation Sync: Deploy the application, configure production database (PostgreSQL) and media storage, update README.md with the live link, and record final development notes in AI_LOG.md.