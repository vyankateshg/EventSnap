ARCHITECTURE.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform  
**Version:** 1.0  
**Purpose:** Documents the chosen technical stack and rationale, relational data model, and end-to-end architecture and request flows.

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

## 2. System & Workflow Diagrams

### 2.1 High-Level Component Architecture

```text
+-------------------------------------------------------------------+
|                        CLIENT LAYER                               |
|  [Visitor Mobile/Browser]  [Organizer Browser]  [TV / Display UI] |
+------------+-----------------------+-----------------------+------+
             | HTTPS / Multipart     | HTTPS / Auth          | HTTPS / Poll (3s)
             v                       v                       v
+-------------------------------------------------------------------+
|                     DJANGO APPLICATION LAYER                      |
|  - Event & Visitor Views   - Moderation & Admin   - Slideshow API |
|  - UUID File Naming        - Consent & Retention  - Queue Builder |
+------------+----------------------------------------+-------------+
             | ORM (Atomic Tx)                        | Pillow Validate,
             v                                        | Strip EXIF, Resize
+------------------------+                              v
|   RELATIONAL DATABASE  |              +----------------------------+
| (SQLite dev / Postgres)|              |       MEDIA STORAGE        |
| Events, Visitors,      |              | Originals, Slideshow Web,  |
| Photos, SlideshowQueue |              | Thumbnails, UUID Filenames |
+------------------------+              +----------------------------+
2.2 Upload, Returning-Visitor & Slideshow Flow
Plaintext
Visitor opens Event Link/QR
       |
       v
Enter Name + Email/Phone (or match visitor_token cookie)
       |
       +--> Existing Visitor? --> Load eligible past photos for replay
       +--> New Visitor?      --> Create Visitor record + consent flags
       |
       v
Submit Photos (<= 5 files, <= 10 MB each, JPEG/PNG/WebP) + Consent Check
       |
       v
Validate Type/Size/Integrity -> Strip EXIF/GPS -> Save UUID Variants
       |
       v
Atomic DB Insert: Photo + SlideshowQueue entry (instant or pending review)
       |
       v
TV Slideshow polls feed every 3s -> Preloads image -> Plays for N seconds
3. Data Model
3.1 Core Entities & Fields
Event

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

Visitor

id (UUID / Auto PK)

display_name (CharField)

email (EmailField, nullable/indexed for deterministic returning-visitor lookup)

phone (CharField, nullable/indexed as alternative contact identifier)

visitor_token (UUIDField, unique; stored in browser cookie/session for seamless return visits)

consent_public_display (BooleanField, default False — required before upload)

allow_return_replay (BooleanField, default True — controls replaying past photos on future visits)

created_at, last_seen_at (DateTimeField)

Photo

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

SlideshowQueueItem

id (Auto PK)

event (ForeignKey -> Event, on_delete=CASCADE)

photo (ForeignKey -> Photo, on_delete=CASCADE)

is_priority_new (BooleanField, default True — prioritized on next slide transition, then cleared after playback)

replay_source (CharField choices: NEW_UPLOAD, RETURNING_VISITOR, LOOP)

times_shown (PositiveIntegerField, default 0)

last_shown_at (DateTimeField, nullable)

queued_at (DateTimeField, auto_now_add=True)

3.2 Key Relationships & Invariants
One-to-Many: One Event has many Photo records and SlideshowQueueItem entries.

One-to-Many: One Visitor can upload many Photo records across one or more events; matching by normalized email/phone or visitor_token links returning visits to existing Photo rows where status == 'APPROVED' and visitor.allow_return_replay == True.

One-to-Many: One Photo can have SlideshowQueueItem entries for active display ordering without mutating the core Photo upload record.

Concurrency & Integrity: Upload creation and initial SlideshowQueueItem insertion run inside transaction.atomic(); UUID filenames prevent disk collisions when multiple visitors upload concurrently.