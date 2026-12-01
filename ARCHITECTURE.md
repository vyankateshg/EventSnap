ARCHITECTURE.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform  
**Version:** 1.2  
**Purpose:** Documents the chosen technical stack and rationale, Django app structure and responsibilities, user roles, modules and sub-modules, relational data model, and system/request flows.

---

## 1. Stack Choice & Reasons

For a fast, reliable build that satisfies visitor uploads, returning-visitor recognition, privacy/EXIF controls, concurrent uploads, and live TV slideshow playback without over-engineering:

| Layer | Chosen Technology | Why This Choice Was Made |
| :--- | :--- | :--- |
| **Backend & Web Framework** | **Python 3.12 + Django** (Django Templates + lightweight Vanilla JS) | Keeps everything in one codebase with built-in routing, ORM transactions, session/cookie handling, CSRF/form protection, and Django Admin/moderation views. Avoids separate frontend/backend build and CORS overhead on a tight schedule. |
| **Frontend & Display UI** | **HTML5, CSS3 (Bootstrap 5 or Tailwind CSS), Vanilla JS** | Mobile-friendly upload form and clean full-screen slideshow view. Vanilla JS with `fetch()` polling (every 3s) + browser image preloading is simpler and more resilient on spotty venue Wi-Fi than WebSockets. |
| **Image Processing** | **Pillow (`PIL`)** | Validates actual image headers (`Image.verify()`), strips sensitive EXIF/GPS metadata, and generates slideshow-sized and thumbnail variants alongside the stored original. |
| **Database** | **SQLite (dev) / PostgreSQL (prod)** | SQLite allows zero-config local setup and rapid iteration; PostgreSQL handles concurrent writes, indexes, and relational integrity cleanly in production. |
| **File Storage** | **Local filesystem (`MEDIA_ROOT`) in dev / S3-compatible object storage in prod** | Stores UUID-named files cleanly without filename collisions; easy to swap to object storage as photo volume grows. |

---

## 2. Django Apps & App Responsibilities

EventSnap uses **4 focused Django apps** so each domain owns a clear responsibility without over-complicating setup:

1. **`accounts` App (Visitors, Consent & Staff Roles)**
   - Manages visitor records (`display_name`, `email`, `phone`, `visitor_token`), returning-visitor matching (without facial recognition), and consent/replay flags (`consent_public_display`, `allow_return_replay`).
   - Handles authentication and role/group checks for **Photographers** and **Photo Moderators / Organizers**.

2. **`events` App (Event Configuration & Venue Entry)**
   - Manages active event configuration (`slug`, `title`, `slide_duration_seconds`, `max_file_size_mb`, `max_batch_size`, `retention_days`, active/archived state).
   - Provides event entry routes and QR/link access so visitors, photographers, and the display client enter the right event context.

3. **`photos` App (Upload Validation, Image Processing & Moderation)**
   - Handles multi-file upload requests (up to 5 photos per batch, up to 10 MB each, `JPEG`/`PNG`/`WebP`).
   - Runs multi-layer validation (file extension, MIME type, and `Pillow` `Image.verify()`).
   - Strips EXIF/GPS metadata and generates UUID-named original, slideshow/web-optimized (max 1920px), and thumbnail (400px) files.
   - Applies hybrid approval: auto-approves (`APPROVED`) uploads from authorized **Photographers**, while placing **Visitor** uploads into `PENDING` review for moderators/organizers, plus hide/delete takedowns and retention expiration.

4. **`slideshow` App (Live Display Queue & TV Playback)**
   - Builds and updates `SlideshowQueueItem` records for approved photos.
   - Prioritizes newly approved/uploaded photos on the next slide transition, re-queues eligible past photos when a returning visitor comes back, and uses fair round-robin interleaving across contributors during burst uploads.
   - Exposes a lightweight JSON polling endpoint (every 3 seconds) and full-screen display view with configurable slide duration and browser image preloading.

---

## 3. User Roles

1. **Visitor (Attendee):** Opens the event link/QR code, provides display name and email/phone, checks required public-display consent, uploads photos (entering the review queue), and views/downloads permitted event photos.
2. **Photographer:** Authorized contributor for the event whose validated uploads are automatically approved (`APPROVED`) and queued directly for the live slideshow and gallery.
3. **Photo Moderator / Event Organizer:** Reviews `PENDING` visitor uploads (`Approve` or `Reject/Hide`), configures event settings (slide duration, file/batch limits, retention period), and removes any published photo when needed.
4. **Display Client (Public Screen Mode):** Read-only full-screen browser view on a smart TV or computer showing approved photos and contributor/visitor display names—no login and no personal contact details exposed.

---

## 4. Modules and Sub-Modules

- **Module 1: Visitor Identity, Consent & Roles (`accounts`)**
  - *Sub-module 1.1:* Visitor profile capture (display name, email/phone) & `visitor_token` cookie/session persistence.
  - *Sub-module 1.2:* Returning-visitor lookup & eligible past-photo retrieval (no facial recognition).
  - *Sub-module 1.3:* Mandatory public-display consent & toggleable returning-visit replay preference (`allow_return_replay`).
  - *Sub-module 1.4:* Photographer and Photo Moderator / Organizer role & permission handling.
- **Module 2: Event & Access Management (`events`)**
  - *Sub-module 2.1:* Event creation & configuration (slide duration, file/batch limits, retention period).
  - *Sub-module 2.2:* Event URL / QR entry & active/archived status control.
- **Module 3: Photo Ingestion & Sanitization (`photos`)**
  - *Sub-module 3.1:* Multi-file upload handler (batch cap of 5, single file cap of 10 MB) with progress/error feedback.
  - *Sub-module 3.2:* File type, MIME, and `Pillow` integrity validation (`JPEG`, `PNG`, `WebP`).
  - *Sub-module 3.3:* EXIF/GPS metadata stripping & UUID filename generation for concurrent safety.
  - *Sub-module 3.4:* Image variant generation (original, slideshow/web version, thumbnail).
- **Module 4: Hybrid Moderation & Retention (`photos`)**
  - *Sub-module 4.1:* Auto-publish (`APPROVED`) for photographers vs. review queue (`PENDING`) for visitors.
  - *Sub-module 4.2:* Moderator approve/reject actions, instant hide/delete takedown, and retention expiration handling.
- **Module 5: Live Slideshow Engine (`slideshow`)**
  - *Sub-module 5.1:* Queue builder with priority for new uploads & returning-visitor history + fair contributor interleaving.
  - *Sub-module 5.2:* 3-second polling feed & full-screen TV/display view with configurable slide duration and preloading.

---

## 5. System & Workflow Diagrams

### 5.1 High-Level Component Architecture (4 Django Apps)

```text
+-------------------------------------------------------------------+
|                        CLIENT LAYER                               |
|  [Visitor Mobile/Browser]  [Organizer / TV Display Browser]       |
+------------+----------------------------------------+-------------+
             | HTTPS / Multipart & Forms            | HTTPS / Auth & Poll (3s)
             v                                        v
+-------------------------------------------------------------------+
|                     DJANGO APPLICATION LAYER                      |
|  [accounts]        [events]          [photos]         [slideshow] |
|  - Visitor & token - Event config    - Batch/size/PIL - Priority Q  |
|  - Consent/replay  - QR / slug entry - Strip EXIF/UUID- Interleave |
|  - Staff roles     - Retention rules - Hybrid review  - Poll + TV UI|
+------------+------------------------+----------------+------------+
             | ORM (Atomic Tx)        | Pillow Image Ops | Queue Read
             v                        v                v
+------------------------+    +------------------------------------+
|   RELATIONAL DATABASE  |    |            MEDIA STORAGE           |
| (SQLite dev / Postgres)|    | Originals, Slideshow Web,          |
| Visitors, Events,      |    | Thumbnails, UUID Filenames         |
| Photos, SlideshowQueue |    |                                    |
+------------------------+    +------------------------------------+
5.2 Upload, Returning-Visitor & Slideshow Flow
Plaintext
Visitor / Photographer opens Event Link or QR (events)
       |
       +--> Photographer? --> Auth check -> Auto-approve path
       |
       +--> Visitor?      --> Name + Email/Phone (or match visitor_token cookie)
                              +--> Existing Visitor? --> Load eligible past photos
                              +--> New Visitor?      --> Create Visitor + consent flags
       |
       v
Submit Photos (<= 5 files, <= 10 MB each, JPEG/PNG/WebP) + Consent (photos)
       |
       v
Validate Type/Size/Integrity -> Strip EXIF/GPS -> Save UUID Variants
       |
       +--> Photographer -> status = APPROVED -> Queue immediately (slideshow)
       +--> Visitor      -> status = PENDING  -> Moderator approves -> Queue (slideshow)
       |
       v
TV Slideshow polls feed every 3s (slideshow) -> Preloads -> Plays for N seconds
6. Data Model
6.1 Core Entities & Fields
Visitor (accounts app)

id (UUID / Auto PK)

display_name (CharField)

email (EmailField, nullable/indexed for deterministic returning-visitor lookup)

phone (CharField, nullable/indexed as alternative contact identifier)

visitor_token (UUIDField, unique; stored in browser cookie/session for seamless return visits)

consent_public_display (BooleanField, default False — required before upload)

allow_return_replay (BooleanField, default True — controls replaying past photos on future visits)

created_at, last_seen_at (DateTimeField)

Event (events app)

id (UUID / Auto PK)

slug (Unique URL identifier / QR target)

title (CharField)

slide_duration_seconds (PositiveIntegerField, default 6)

max_file_size_mb (PositiveIntegerField, default 10)

max_batch_size (PositiveIntegerField, default 5)

retention_days (PositiveIntegerField, default 30)

is_active (BooleanField, default True)

created_at (DateTimeField)

Photo (photos app)

id (UUID / Auto PK)

event (ForeignKey -> Event, on_delete=CASCADE)

visitor (ForeignKey -> Visitor, on_delete=SET_NULL, nullable for photographer uploads)

uploaded_by (ForeignKey -> settings.AUTH_USER_MODEL, on_delete=SET_NULL, nullable for visitor uploads)

original_file (FileField / ImageField with UUID path, EXIF GPS stripped)

display_file (ImageField — resized web/TV variant)

thumbnail_file (ImageField — small preview variant)

file_size_bytes (BigIntegerField)

mime_type (CharField)

status (CharField choices: PENDING, APPROVED, HIDDEN, DELETED)

uploaded_at (DateTimeField, indexed)

expires_at (DateTimeField, nullable — derived from Event.retention_days)

SlideshowQueueItem (slideshow app)

id (Auto PK)

event (ForeignKey -> Event, on_delete=CASCADE)

photo (ForeignKey -> Photo, on_delete=CASCADE)

is_priority_new (BooleanField, default True — prioritized on next slide transition, then cleared after playback)

replay_source (CharField choices: NEW_UPLOAD, RETURNING_VISITOR, LOOP)

times_shown (PositiveIntegerField, default 0)

last_shown_at (DateTimeField, nullable)

queued_at (DateTimeField, auto_now_add=True)


### 6.2 Key Relationships & Invariants

- **One-to-Many (Organizer -> Events):** A single `User` in the `MODERATOR_ORGANIZER` role can create and manage multiple `Event` records (via an `organizer` / `created_by` foreign key on `Event`), rather than locking one organizer to one event.
- **Many-to-Many Across Events (Visitors & Users):** A single `User` (such as a `VISITOR` or `PHOTOGRAPHER`) can attend, participate in, and upload across multiple `Event` records; `Event` is not stored as a single-event field on `User`.
- **One-to-Many (Event -> Photos):** One `Event` can have multiple `Photo` records and `SlideshowQueueItem` entries.
- **One-to-Many (User -> Photos & Returning Replay):** One `User` can upload many `Photo` records across one or more events; returning-user lookup uses the user account (`email`/`phone`/authenticated session) to retrieve existing `Photo` rows where `status == 'APPROVED'` and `uploader.allow_return_replay == True`.
- **Concurrency & Integrity:** Upload creation and initial `SlideshowQueueItem` insertion (for auto-approved photographer photos or moderator-approved visitor photos) run inside `transaction.atomic()`; UUID filenames prevent disk collisions when multiple users upload concurrently.