DEVELOPMENT.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform  
**Purpose:** Phase-by-phase, step-by-step implementation guide showing each Django app's actual responsibilities and how to build, test, and ship the complete project.

---

## 1. App Responsibilities Overview

EventSnap uses **4 focused Django apps** so each concern stays modular without over-engineering:

1. **`accounts` (Visitor Identity, Consent & Staff Roles)**
   * Manages visitor profiles (`display_name`, `email`, `phone`, `visitor_token`), returning-visitor lookup (without facial recognition), and consent/replay toggles (`consent_public_display`, `allow_return_replay`).
   * Handles organizer/moderator authentication and role/permission checks (`Photographer`, `Photo Moderator / Organizer`).
2. **`events` (Event Configuration & Venue Entry)**
   * Manages `Event` records (`title`, `slug`, `slide_duration_seconds`, `max_file_size_mb`, `max_batch_size`, `requires_moderation`, `retention_days`, active/archived status).
   * Provides event landing/upload entry routes and QR/link access.
3. **`photos` (Upload Validation, Sanitization, Variants & Moderation)**
   * Accepts multi-file uploads (up to 5 files/batch, max 10 MB each, `JPEG`/`PNG`/`WebP`).
   * Validates extension, MIME type, and image integrity via `Pillow` (`Image.verify()`), strips EXIF/GPS metadata, names files with `UUID`s for concurrent safety, and generates original, slideshow-sized, and thumbnail variants.
   * Sets `APPROVED` immediately for authorized **Photographer** uploads and `PENDING` for **Visitor** uploads, giving moderators/organizers **Approve**, **Reject/Hide**, and **Delete** controls plus retention cleanup.
4. **`slideshow` (Queue Ordering, Polling Feed & TV Display UI)**
   * Builds and updates `SlideshowQueueItem` entries for approved photos, prioritizing newly approved/uploaded photos on the next transition, re-queuing eligible returning-visitor past photos, and interleaving contributors fairly.
   * Serves the full-screen TV/browser display view and a lightweight JSON polling endpoint (every 3 seconds) with browser image preloading and configurable slide duration.

---

## 2. Phase-by-Phase Step-by-Step Build Plan

Commit each completed step incrementally in Git and update `AI_LOG.md` whenever a design choice or bug fix occurs.

### Phase 0: Environment & Project Skeleton
* **Step 0.1 — Python & Package Setup:** Set up Python 3.12+ with `Django` (6.1.x series) and `Pillow` (13.x series). Always run commands via `python -m manage` on Windows PowerShell.
* **Step 0.2 — Initialize Project & 4 Apps:**
  ```powershell
  python -m manage startproject eventsnap_core .
  python -m manage startapp accounts
  python -m manage startapp events
  python -m manage startapp photos
  python -m manage startapp slideshow
Step 0.3 — Base Configuration: Register all 4 apps in INSTALLED_APPS, configure MEDIA_ROOT and MEDIA_URL, and set up a shared base HTML template (base.html) with Bootstrap 5 or Tailwind CSS.

Phase 1: events App — Event Setup & Entry Flow
Step 1.1 — Create Event Model: Define fields for title, slug, slide_duration_seconds (default 6), max_file_size_mb (default 10), max_batch_size (default 5), retention_days (default 30), is_active, and created_at. Run makemigrations and migrate.

Step 1.2 — Organizer Event Management: Expose event creation and settings editing in Django Admin and/or a clean organizer view.

Step 1.3 — Event Entry View: Build the event page (/e/<slug>/) that loads the active event, displays event rules, and links to the upload form and slideshow screen.

Phase 2: accounts App — Visitor Recognition, Consent & Roles
Step 2.1 — Create Visitor Model: Add display_name, normalized email and phone (indexed), unique visitor_token (UUIDField), consent_public_display, allow_return_replay, created_at, and last_seen_at.

Step 2.2 — Returning-Visitor Resolution: Write a lookup helper that checks visitor_token cookie/session first, then matches normalized email or phone (never matching on display name alone). Create a new Visitor if none exists and refresh last_seen_at.

Step 2.3 — Consent & Replay Controls: Enforce consent_public_display before allowing uploads and provide a toggle for allow_return_replay so visitors can control whether their past photos replay on return visits.

Step 2.4 — Role Setup (Photographer & Photo Moderator): Create Django Groups or role flags (is_photographer, is_moderator) and staff login views so photographers and moderators have distinct permissions.

Phase 3: photos App — Validation, EXIF Stripping & Hybrid Approval
Step 3.1 — Create Photo Model: Link event and visitor (or uploader user for photographers), store original_file, display_file, and thumbnail_file using UUID paths, and track file_size_bytes, mime_type, status (PENDING, APPROVED, HIDDEN, DELETED), uploaded_at, and expires_at.

Step 3.2 — Build Upload & Validation Service (services.py):

Reject batches exceeding max_batch_size (default 5) or individual files exceeding max_file_size_mb (default 10 MB).

Check allowed extension (.jpg, .jpeg, .png, .webp), MIME type, and run Pillow Image.verify() to reject corrupt or spoofed files.

Transpose orientation (ImageOps.exif_transpose), strip EXIF/GPS metadata by re-saving clean image data, and write display_file (max 1920px) and thumbnail_file (400px) under UUID filenames.

Step 3.3 — Enforce Hybrid Approval Rules:

If uploaded by an authorized Photographer, set status = 'APPROVED' immediately after processing.

If uploaded by a Visitor, set status = 'PENDING' so a moderator reviews it first.

Step 3.4 — Moderation Queue & Takedown Views: Build a moderator queue view showing PENDING visitor photos with one-click Approve and Reject/Hide buttons, plus a Hide/Delete action for any already-published photo and a management command/helper for expired retention cleanup.

Phase 4: slideshow App — Queue Engine, Polling & TV Display
Step 4.1 — Create SlideshowQueueItem Model: Store event, photo, is_priority_new, replay_source (NEW_UPLOAD, RETURNING_VISITOR, LOOP), times_shown, last_shown_at, and queued_at.

Step 4.2 — Queue & Returning-Visitor Logic:

Whenever a Photo becomes APPROVED (either immediately for photographers or after moderator approval for visitors), insert a SlideshowQueueItem with is_priority_new = True inside transaction.atomic().

When a returning visitor is identified, enqueue eligible past APPROVED photos from that visitor (where allow_return_replay is True) with replay_source = 'RETURNING_VISITOR' if not already recently queued.

Order playback so priority items play first on the next transition, interleave across contributors during burst uploads, and cycle approved photos cleanly when no new items are waiting.

Step 4.3 — Polling Endpoint & Full-Screen Display View:

Build /e/<slug>/slideshow/ (full-screen display showing only the image and visitor/contributor display name—never email or phone) and /e/<slug>/slideshow/feed/ (JSON endpoint).

Use vanilla JavaScript on the display page to poll /feed/ every 3 seconds, preload upcoming images in memory, and advance slides on event.slide_duration_seconds (default 6s).

Phase 5: Testing, Hardening & Deployment
Step 5.1 — Functional & Edge-Case Testing: Test invalid file types, oversized files (> 10 MB), batch limit (> 5 files), EXIF GPS removal, concurrent multi-visitor uploads, photographer auto-approval vs. visitor pending queue, and returning-visitor replay.

Step 5.2 — Deployment & Documentation Sync: Deploy to your chosen hosting platform, configure production storage/database (PostgreSQL), update README.md with the live URL, and record final build notes in AI_LOG.md.