Markdown
# ARCHITECTURE.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform  
**Version:** 1.1  
**Purpose:** Documents the chosen technical stack and rationale, Django app count and responsibilities, user roles, modules and sub-modules, relational data model, and system/request flows.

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

## 2. Number of Django Apps & App Responsibilities

EventSnap uses **3 focused Django apps** (kept intentionally lean so there is no over-fragmentation, while keeping concerns clean):

1. **`events` App (Events, Visitors & Consent)**
   * Manages active event configuration (`slug`, `slide_duration_seconds`, `max_file_size_mb`, `max_batch_size`, `requires_moderation`, `retention_days`, active/archive state).
   * Handles visitor registration/identification via display name + email/phone and `visitor_token` cookie for returning visitors (without facial recognition).
   * Captures and enforces explicit public-display consent and returning-visitor replay opt-in/opt-out preferences.

2. **`photos` App (Upload Validation, Image Processing & Moderation)**
   * Handles multi-file upload requests (up to 5 photos per batch, up to 10 MB each, `JPEG`/`PNG`/`WebP`).
   * Runs multi-layer validation (extension, MIME type, and `Pillow` `Image.verify()`).
   * Strips EXIF/GPS metadata and generates UUID-named original, slideshow/web-optimized (max 1920px), and thumbnail (400px) files.
   * Supports instant auto-publish mode or organizer moderation queue (`PENDING`, `APPROVED`, `HIDDEN`, `DELETED`), takedowns, and retention expiration.

3. **`slideshow` App (Live Display Queue & TV Playback)**
   * Builds and serves the active slideshow queue for a smart TV or computer browser.
   * Prioritizes newly eligible photos on the next slide transition, re-queues eligible past photos when a returning visitor comes back, and uses fair round-robin interleaving across contributors during burst uploads.
   * Exposes a lightweight JSON polling endpoint (every 3 seconds) and full-screen display view with slide duration timing and browser preloading.

---

## 3. User Roles

1. **Visitor (Attendee):** Opens the event link/QR code, provides display name and email/phone, checks required consent, uploads photos, and views/downloads permitted event photos.
2. **Event Organizer / Moderator:** Configures event settings (slide duration, file/batch limits, moderation toggle, retention days), reviews/hides/deletes photos, and opens the slideshow display screen.
3. **Display Client (Public Screen Mode):** Read-only browser screen on a smart TV or computer showing approved photos and display names—no login and no personal contact data exposed.

---

## 4. Modules and Sub-Modules

* **Module 1: Event & Access Management (`events`)**
  * *Sub-module 1.1:* Event creation & configuration (slide duration, moderation mode, retention period).
  * *Sub-module 1.2:* Event URL / QR entry & active/archived status control.
* **Module 2: Visitor Identity & Consent (`events`)**
  * *Sub-module 2.1:* Visitor profile capture (display name, email/phone) & `visitor_token` session/cookie persistence.
  * *Sub-module 2.2:* Returning-visitor lookup & eligible past-photo retrieval (no facial recognition).
  * *Sub-module 2.3:* Mandatory public-display consent & toggleable returning-visit replay preference.
* **Module 3: Photo Ingestion & Sanitization (`photos`)**
  * *Sub-module 3.1:* Multi-file upload handler (batch cap of 5, single file cap of 10 MB) with progress/error feedback.
  * *Sub-module 3.2:* File type, MIME, and `Pillow` integrity validation (`JPEG`, `PNG`, `WebP`).
  * *Sub-module 3.3:* EXIF/GPS metadata stripping & UUID filename generation for concurrent safety.
  * *Sub-module 3.4:* Image variant generation (original, slideshow/web version, thumbnail).
* **Module 4: Moderation & Retention (`photos`)**
  * *Sub-module 4.1:* Auto-publish vs. moderation queue routing (`PENDING` / `APPROVED` / `HIDDEN` / `DELETED`).
  * *Sub-module 4.2:* Instant hide/remove takedown & retention expiration handling.
* **Module 5: Live Slideshow Engine (`slideshow`)**
  * *Sub-module 5.1:* Queue builder with priority for new uploads & returning-visitor history + fair contributor interleaving.
  * *Sub-module 5.2:* 3-second polling feed & full-screen TV/display view with configurable slide duration and preloading.

---

## 5. System & Workflow Diagrams

### 5.1 High-Level Component Architecture (3 Django Apps)

```text
+-------------------------------------------------------------------+
|                        CLIENT LAYER                               |
|  [Visitor Mobile/Browser]  [Organizer Browser]  [TV / Display UI] |
+------------+-----------------------+-----------------------+------+
             | HTTPS / Multipart     | HTTPS / Auth          | HTTPS / Poll (3s)
             v                       v                       v
+-------------------------------------------------------------------+
|                     DJANGO APPLICATION LAYER                      |
|  [events app]         [photos app]            [slideshow app]     |
|  - Event config       - Batch/size/MIME/PIL   - Priority queue    |
|  - Visitor & token    - Strip EXIF & UUID     - Fair interleaving  |
|  - Consent & replay   - Moderation & delete   - Poll JSON + TV UI |
+------------+-----------------------+-----------------------+------+
             | ORM (Atomic Tx)       | Pillow Image Ops      | Queue Read
             v                       v                       v
+------------------------+   +------------------------------------+
|   RELATIONAL DATABASE  |   |            MEDIA STORAGE           |
| (SQLite dev / Postgres)|   | Originals, Slideshow Web,          |
| Events, Visitors,      |   | Thumbnails, UUID Filenames         |
| Photos, SlideshowQueue |   |                                    |
+------------------------+   +------------------------------------+
5.2 Upload, Returning-Visitor & Slideshow Flow
Plaintext
Visitor opens Event Link/QR (events)
       |
       v
Enter Name + Email/Phone (or match visitor_token cookie)
       |
       +--> Existing Visitor? --> Load eligible past photos for replay
       +--> New Visitor?      --> Create Visitor record + consent flags
       |
       v
Submit Photos (<= 5 files, <= 10 MB each, JPEG/PNG/WebP) + Consent (photos)
       |
       v
Validate Type/Size/Integrity -> Strip EXIF/GPS -> Save UUID Variants
       |
       v
Atomic DB Insert: Photo + SlideshowQueueItem (instant or pending review)
       |
       v
TV Slideshow polls feed every 3s (slideshow) -> Preloads -> Plays for N seconds
6. Data Model
6.1 Core Entities & Fields
Event (events app)

id (UUID / Auto PK)

slug (Unique URL identifier / QR target)

title (CharField)

slide_duration_seconds (PositiveIntegerField, default 6)

max_file_size_mb (PositiveIntegerField, default 10)

max_batch_size (PositiveIntegerField, default 5)

requires_moderation (BooleanField, default False for instant auto-publish; True for moderated queue)

retention_days (PositiveIntegerField, default 30)

is_active (BooleanField, default True)

created_at (DateTimeField)

Visitor (events app)

id (UUID / Auto PK)

display_name (CharField)

email (EmailField, nullable/indexed for deterministic returning-visitor lookup)

phone (CharField, nullable/indexed as alternative contact identifier)

visitor_token (UUIDField, unique; stored in browser cookie/session for seamless return visits)

consent_public_display (BooleanField, default False — required before upload)

allow_return_replay (BooleanField, default True — controls replaying past photos on future visits)

created_at, last_seen_at (DateTimeField)

Photo (photos app)

id (UUID / Auto PK)

event (ForeignKey -> Event, on_delete=CASCADE)

visitor (ForeignKey -> Visitor, on_delete=CASCADE)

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

6.2 Key Relationships & Invariants
One-to-Many: One Event has many Photo records and SlideshowQueueItem entries.

One-to-Many: One Visitor can upload many Photo records across one or more events; matching by normalized email/phone or visitor_token links returning visits to existing Photo rows where status == 'APPROVED' and visitor.allow_return_replay == True.

One-to-Many: One Photo can have SlideshowQueueItem entries for active display ordering without mutating the core Photo upload record.

Concurrency & Integrity: Upload creation and initial SlideshowQueueItem insertion run inside transaction.atomic(); UUID filenames prevent disk collisions when multiple visitors upload concurrently.