
# ARCHITECTURE.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform  
**Version:** 2.0  
**Purpose:** Documents the technical stack, Django app structure and responsibilities, global roles and event-specific permissions, modules, relational data model, privacy boundaries, and system workflows.

---

## 1. Stack Choice & Reasons

EventSnap uses a unified Django application to support multi-event participation, authenticated uploads, event-specific photographer permissions, hybrid photo moderation, returning-user replay, and live slideshow playback.

| Layer | Chosen Technology | Why This Choice Was Made |
|---|---|---|
| Backend & Web Framework | Python 3.12+ and Django | Provides routing, ORM, authentication, sessions, CSRF protection, database transactions, and server-rendered templates in one application. |
| Frontend | HTML5, CSS3, Bootstrap 5, Vanilla JavaScript | Supports responsive event pages, dashboards, upload interfaces, and full-screen slideshow displays without requiring a separate frontend application. |
| Image Processing | Pillow (`PIL`) | Validates image integrity, corrects image orientation, removes EXIF/GPS metadata, and supports image resizing. |
| Database | SQLite (development) / PostgreSQL (production) | SQLite provides simple local development; PostgreSQL supports production workloads and concurrent database operations. |
| File Storage | Local filesystem (development) / S3-compatible storage (production) | Keeps uploaded media separate from application logic and allows storage to scale independently. |
| Live Slideshow Updates | Vanilla JavaScript `fetch()` polling | A lightweight polling approach avoids WebSocket infrastructure for the initial version. |

### 1.1 Frontend Architecture

- Django Templates render pages on the server.
- Bootstrap 5 provides responsive layouts and reusable UI styling.
- Vanilla JavaScript handles interactive behavior such as upload progress, photographer autocomplete, slideshow polling, and image preloading.
- No separate React or frontend application is required for the initial version.
- The slideshow uses a minimal full-screen interface without dashboard navigation.

### 1.2 Slideshow Communication

- The display browser requests updates from an event-specific JSON feed.
- The initial polling interval is 3 seconds.
- The browser preloads upcoming images to reduce visible loading delays.
- The current slide should finish its configured display duration before the next slide is presented.
- Multiple displays must maintain independent playback progress.

---

## 2. Django Apps & App Responsibilities

EventSnap uses four Django applications. Each application owns a separate business responsibility.

### 2.1 `accounts` App — User Accounts, Authentication & Consent

Responsibilities:

- Implements the custom `User` model using `AbstractBaseUser`.
- Implements `CustomUserManager` in `accounts/manager.py`.
- Uses `phone_number` as `USERNAME_FIELD`.
- Manages user registration, login, logout, and profile updates.
- Stores the two global account roles:
  - `VISITOR`
  - `MODERATOR_ORGANIZER`
- Stores public-display consent and returning-user replay preferences.
- Provides authenticated account identity for event participation.
- Does not store a global Photographer role.

### 2.2 `events` App — Event Management & Photographer Assignment

Responsibilities:

- Creates and manages multiple events for an organizer.
- Stores event configuration and lifecycle status.
- Generates event-specific slug URLs and QR entry links.
- Provides public event landing pages.
- Assigns existing registered users as photographers for individual events.
- Removes photographer assignments without deleting accounts or historical photos.
- Provides event-specific permission checks.
- Provides organizer dashboards and event management interfaces.

Photographer authorization is event-specific.

A user can remain a `VISITOR` globally while being assigned as a photographer for one or more events.

### 2.3 `photos` App — Upload Validation, Image Processing & Moderation

Responsibilities:

- Accepts multiple image uploads according to event limits.
- Validates actual image content and integrity using Pillow.
- Supports JPEG, PNG, and WebP.
- Corrects image orientation and strips EXIF/GPS metadata.
- Stores uploaded images using UUID-based filenames.
- Maintains photo ownership, event association, upload time, expiry, and moderation status.
- Implements the hybrid approval workflow.
- Provides the public event gallery and permitted photo downloads.
- Provides organizer moderation actions.

Approval rules:

| Uploader | Initial Status | Reason |
|---|---|---|
| Event Organizer | `APPROVED` | Trusted event owner |
| Assigned Event Photographer | `APPROVED` | Trusted event contributor |
| Regular Visitor | `PENDING` | Requires organizer review |

Automatic approval happens only after successful server-side validation and required consent checks.

### 2.4 `slideshow` App — Queue Management & Display Playback

Responsibilities:

- Makes approved event photos available to the slideshow.
- Prioritizes newly approved photos.
- Supports returning-user replay within the same event.
- Maintains independent playback state for multiple displays.
- Provides event-specific JSON polling endpoints.
- Provides the full-screen slideshow interface.
- Excludes pending, hidden, deleted, and expired photos.
- Stops playback when an event becomes inactive.

The slideshow must never display photos belonging to another event.

---

## 3. Global User Roles & Event-Specific Permissions

EventSnap separates global account roles from event-specific permissions.

### 3.1 Global Account Roles

Only two global roles are defined.

#### 1. Visitor (`VISITOR`)

A regular registered user who can:

- Log in and manage their account.
- Open public event pages.
- View and download approved event photos.
- Upload photos after authentication and required consent.
- View their eligible event participation information.
- Act as a photographer for events where they have been assigned.

A visitor's global role does not change when they become a photographer for an event.

#### 2. Moderator / Organizer (`MODERATOR_ORGANIZER`)

An organizer who can:

- Create and manage multiple events.
- Configure event settings.
- Assign and remove event photographers.
- Review visitor-uploaded photos.
- Approve, hide, or delete photos belonging to their events.
- View event-specific upload and moderation information.
- Manage event lifecycle status.

Organizer uploads are automatically approved after validation and consent checks.

### 3.2 Event-Specific Photographer Assignment

Photographer access is represented through an event-specific relationship.

Proposed model:

`EventPhotographer`

| Field | Purpose |
|---|---|
| `id` | Assignment identifier |
| `event` | Related event |
| `photographer` | Related registered user |
| `added_by` | Organizer who created the assignment |
| `created_at` | Assignment creation timestamp |

Database constraint:

`UNIQUE(event, photographer)`

Rules:

- Only an authorized organizer can manage photographer assignments for their event.
- Only active registered users can be assigned.
- A user can be assigned to multiple events.
- A user can remain a visitor in other events.
- Removing an assignment does not delete the user or their uploaded photos.
- Photographer upload privileges must be checked against the current event.

Example permission check:

```python
EventPhotographer.objects.filter(
    event=event,
    photographer=request.user
).exists()
```

Do not authorize photographer uploads using:

```python
request.user.role == "PHOTOGRAPHER"
```

There is no global `PHOTOGRAPHER` role.

### 3.3 Server-Side Authorization

Dashboard navigation and visible buttons are not security boundaries.

Every protected operation must verify permissions on the server.

This applies to:

- Event creation and modification.
- Photographer assignment and removal.
- Photo uploads.
- Photo approval and moderation.
- Private management pages.
- Event-specific slideshow administration.

---

## 4. Modules and Sub-Modules

### Module 1: User Accounts, Authentication & Consent (`accounts`)

- **1.1:** Custom User model and CustomUserManager.
- **1.2:** Phone-number-based authentication.
- **1.3:** Global account roles (`VISITOR`, `MODERATOR_ORGANIZER`).
- **1.4:** User profile and account management.
- **1.5:** Public-display consent.
- **1.6:** Returning-user replay preference.

### Module 2: Event Management & Photographer Assignment (`events`)

- **2.1:** Event creation and configuration.
- **2.2:** Multiple events per organizer.
- **2.3:** Unique event slug and QR entry links.
- **2.4:** Public event landing page.
- **2.5:** Event-specific photographer assignment.
- **2.6:** Photographer autocomplete using `full_name` and `phone_number`.
- **2.7:** Event activation and deactivation.
- **2.8:** Organizer event dashboard.

### Module 3: Photo Upload & Image Processing (`photos`)

- **3.1:** Event-specific photo upload.
- **3.2:** Multiple image upload with configurable limits.
- **3.3:** JPEG, PNG, and WebP validation.
- **3.4:** Image integrity and actual-content verification.
- **3.5:** EXIF/GPS metadata removal.
- **3.6:** UUID-based image storage.
- **3.7:** Photo ownership and retention management.

### Module 4: Hybrid Photo Moderation (`photos`)

- **4.1:** Automatic approval for organizer uploads.
- **4.2:** Automatic approval for assigned photographer uploads.
- **4.3:** Pending moderation for visitor uploads.
- **4.4:** Organizer approval and hide/reject actions.
- **4.5:** Photo deletion and takedown.
- **4.6:** Retention and expired-photo cleanup.

### Module 5: Public Event Gallery (`photos`)

- **5.1:** Public event-specific gallery.
- **5.2:** Display only approved and non-expired photos.
- **5.3:** Public download of permitted approved photos.
- **5.4:** Exclusion of pending, hidden, deleted, and expired photos.
- **5.5:** Read-only access after event deactivation.

### Module 6: Live Slideshow (`slideshow`)

- **6.1:** Approved-photo availability and queue management.
- **6.2:** Priority for newly approved photos.
- **6.3:** Same-event returning-user replay.
- **6.4:** Fair contributor interleaving.
- **6.5:** Independent playback state for multiple screens.
- **6.6:** Event-specific JSON polling feed.
- **6.7:** Full-screen slideshow display.
- **6.8:** Automatic playback stop for inactive events.

### Module 7: Shared Templates & Dashboards (Project-Level Templates)

- **7.1:** Global `base.html`.
- **7.2:** Organizer dashboard.
- **7.3:** Visitor dashboard.
- **7.4:** Role- and event-aware navigation.
- **7.5:** Reusable template includes.
- **7.6:** Minimal independent slideshow layout.

---

## 5. Project Template Architecture

The project uses a global templates directory for shared layouts and dashboards.

Proposed structure:

```text
eventsnap/
│
├── templates/
│   ├── base.html
│   │
│   ├── dashboards/
│   │   ├── organizer_dashboard.html
│   │   └── visitor_dashboard.html
│   │
│   └── includes/
│       ├── organizer_nav.html
│       ├── visitor_nav.html
│       ├── event_cards.html
│       └── messages.html
│
├── accounts/
│   └── templates/
│       └── accounts/
│
├── events/
│   └── templates/
│       └── events/
│
├── photos/
│   └── templates/
│       └── photos/
│
└── slideshow/
    └── templates/
        └── slideshow/
```

### Template Rules

- The project-level `templates/` directory contains the shared base and dashboard templates.
- App-specific pages remain inside their respective app template directories.
- App pages extend the global base where appropriate.
- The shared base provides common HTML structure, resource loading, and template blocks.
- A universal header or footer is not forced onto every page.
- Navigation, headers, and footers are included only where required.
- Visitor dashboards can show event participation and event-specific photographer assignments.
- Organizer dashboards show events managed by the organizer.
- The slideshow uses a minimal layout without dashboard navigation.

---

## 6. System & Workflow Diagrams

### 6.1 High-Level Component Architecture

```text
+--------------------------------------------------------------+
|                         CLIENT LAYER                         |
|                                                              |
|  Visitor | Organizer | Event Photographer | Display Browser |
+----------------------------+---------------------------------+
                             |
                             | HTTPS / Forms / JSON Polling
                             |
                             v
+--------------------------------------------------------------+
|                    DJANGO APPLICATION                        |
|                                                              |
|  +------------+  +------------+  +-----------+  +-----------+ |
|  | accounts   |  | events     |  | photos    |  | slideshow | |
|  |            |  |            |  |           |  |           | |
|  | User       |  | Event      |  | Upload    |  | Queue     | |
|  | Auth       |  | Assignment |  | Validate  |  | Playback  | |
|  | Consent    |  | QR / Slug  |  | Moderate  |  | JSON Feed | |
|  +------------+  +------------+  +-----------+  +-----------+ |
|                                                              |
+---------------------------+----------------------------------+
                            |
                 ORM / Database Transactions
                            |
             +--------------+---------------+
             |                              |
             v                              v
+---------------------------+  +-----------------------------+
|     RELATIONAL DATABASE   |  |        MEDIA STORAGE        |
|                           |  |                             |
| Users                     |  | Uploaded Images             |
| Events                    |  | Sanitized Images            |
| EventPhotographer         |  | Optional Thumbnails         |
| Photos                    |  | UUID Filenames              |
| SlideshowQueueItem        |  |                             |
| Display Playback State    |  |                             |
+---------------------------+  +-----------------------------+
```

### 6.2 Photo Upload & Approval Workflow

```text
User opens public event link / QR
                |
                v
       Resolve event by slug
                |
                v
       Is the event active?
          /           \
        No             Yes
        |               |
        v               v
   Block upload     Authenticate user
                        |
                        v
                 Check event permissions
                        |
            +-----------+-----------+
            |           |           |
            v           v           v
         Organizer  Assigned     Visitor
                    Photographer
            |           |           |
            v           v           v
        Validate    Validate     Validate
        & Consent   & Consent    & Consent
            |           |           |
            v           v           v
         APPROVED   APPROVED     PENDING
            |           |           |
            v           v           v
       Slideshow    Slideshow   Organizer Review
       Available    Available       |
                                   |
                            +------+------+
                            |             |
                            v             v
                         APPROVE       REJECT/HIDE
                            |
                            v
                         APPROVED
                            |
                            v
                      Slideshow Available
```

### 6.3 Inactive Event Workflow

```text
Organizer deactivates event
             |
             v
      Event is inactive
             |
     +-------+--------+----------------+
     |                |                |
     v                v                v
Public Landing    Public Gallery   New Uploads
  Accessible       Read-only         Blocked
     |                |
     |                v
     |          Approved photos
     |          remain accessible
     |          subject to retention
     |
     v
Slideshow Playback
       |
       v
      STOP
```

### 6.4 Returning-User Replay Workflow

```text
Authenticated user opens Event A
                |
                v
       Check replay preference
                |
          +-----+-----+
          |           |
         OFF          ON
          |           |
          v           v
      No replay   Find user's approved
                  photos from Event A
                         |
                         v
                  Check photo eligibility
                         |
                         v
                  Exclude expired,
                  hidden, deleted,
                  and pending photos
                         |
                         v
                  Avoid duplicate
                  replay entries
                         |
                         v
                  Make eligible photos
                  available for Event A
```

Important:

- Replay is limited to the same event.
- Event A photos must never be replayed in Event B.
- Replay must respect the user's preference and photo status.

---

## 7. Relational Data Model

The following entities describe the main application data and relationships.

### 7.1 User — `accounts`

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `phone_number` | Unique login identifier (`USERNAME_FIELD`) |
| `full_name` | User's display and profile name |
| `email` | Optional or unique email, according to final account requirements |
| `role` | `VISITOR` or `MODERATOR_ORGANIZER` |
| `consent_public_display` | Public-display consent state |
| `allow_return_replay` | Returning-photo replay preference |
| `is_active` | Account activation state |
| `is_staff` | Django staff access flag, if enabled |
| `is_superuser` | Superuser flag, if enabled |
| `date_joined` | Account creation timestamp |
| `last_login` | Last successful login timestamp |

The user model uses `AbstractBaseUser` and `CustomUserManager`.

Django admin and permission behavior must be explicitly configured and tested because `AbstractBaseUser` alone does not provide the complete permission API supplied by `PermissionsMixin`.

### 7.2 Event — `events`

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `organizer` | Foreign key to User |
| `title` | Event name |
| `slug` | Unique event URL identifier |
| `slide_duration_seconds` | Slide duration, default 6 |
| `max_file_size_mb` | Maximum image size, default 10 MB |
| `max_batch_size` | Maximum files per upload batch, default 5 |
| `retention_days` | Photo retention duration, default 30 |
| `is_active` | Event active/inactive state |
| `created_at` | Event creation timestamp |

One organizer can manage multiple events.

### 7.3 EventPhotographer — `events`

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `event` | Foreign key to Event |
| `photographer` | Foreign key to User |
| `added_by` | Organizer who created the assignment |
| `created_at` | Assignment creation timestamp |

Database constraint:

`UNIQUE(event, photographer)`

This model grants photographer privileges for one event without changing the user's global role.

### 7.4 Photo — `photos`

| Field | Purpose |
|---|---|
| `id` | UUID or primary key |
| `event` | Foreign key to Event |
| `uploader` | Foreign key to User |
| `image` | UUID-named sanitized image |
| `file_size_bytes` | Actual uploaded file size |
| `mime_type` | Validated image MIME type |
| `status` | `PENDING`, `APPROVED`, `HIDDEN`, `DELETED` |
| `uploaded_at` | Upload timestamp |
| `expires_at` | Retention expiration timestamp |

Photo rules:

- Every photo belongs to exactly one event.
- Every photo has an uploader account.
- Only approved, non-expired photos are publicly displayed.
- Only eligible approved photos can enter the slideshow.
- Hidden and deleted photos must be excluded from public feeds and downloads.

### 7.5 SlideshowQueueItem — `slideshow`

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `event` | Foreign key to Event |
| `photo` | Foreign key to Photo |
| `is_priority_new` | Whether the item represents a new approved photo |
| `replay_source` | `NEW_UPLOAD`, `RETURNING_USER`, or `LOOP` |
| `times_shown` | Number of recorded displays |
| `last_shown_at` | Last playback timestamp |
| `queued_at` | Queue creation timestamp |

Queue entries must be event-scoped.

Duplicate queue entries for the same purpose and photo should be prevented or handled idempotently.

### 7.6 Display Playback State — `slideshow`

Multiple slideshow browsers must not share destructive playback progress.

A display playback state record or equivalent session-based mechanism is required.

Proposed conceptual fields:

| Field | Purpose |
|---|---|
| `id` | Display/session identifier |
| `event` | Related event |
| `display_token` | Unique display identity |
| `current_photo` | Current photo, if tracked |
| `last_position` | Playback cursor or equivalent state |
| `last_seen_at` | Last successful polling time |
| `created_at` | Display registration timestamp |

The exact implementation may use a database-backed display record or another reliable session mechanism.

The key invariant is that one display must not advance or consume another display's playback position.

The exact display registration and authentication mechanism remains an implementation detail to finalize before deployment.

---

## 8. Key Relationships & Data Integrity Rules

### 8.1 Organizer → Events

One organizer can create and manage multiple events.

Each event belongs to its organizer.

### 8.2 Event ↔ Photographer

An event can have multiple assigned photographers.

A user can be assigned as a photographer for multiple events.

The assignment is stored separately from the global user role.

### 8.3 Event → Photos

One event can contain multiple photos.

Every photo belongs to one event and one uploader.

### 8.4 User → Photos

One user can upload photos across multiple events.

The uploader relationship supports ownership, moderation, and same-event returning-user replay.

### 8.5 Event → Slideshow

Each event has its own slideshow.

A slideshow feed must return only eligible photos belonging to its event.

### 8.6 Atomic Approval & Queueing

When a photo becomes approved, the corresponding slideshow availability/queue record must be created consistently.

Use `transaction.atomic()` for database changes that must succeed together.

This applies to:

- Automatically approved organizer uploads.
- Automatically approved assigned-photographer uploads.
- Visitor photos approved by the organizer.

### 8.7 Event Isolation

The event resolved from the URL must be used to scope:

- Photo uploads.
- Photographer permissions.
- Photo moderation.
- Public galleries.
- Photo downloads.
- Returning-user replay.
- Slideshow feeds.

A request must never be allowed to substitute another event ID from an untrusted POST body to bypass event scoping.

---

## 9. Event Lifecycle & Public Access

### 9.1 Active Event

When `is_active=True`:

- Public landing page is accessible.
- Approved-photo gallery is accessible.
- Public downloads of approved photos are accessible.
- Authenticated users can upload after required consent and permission checks.
- Visitor uploads enter moderation.
- Organizer and assigned-photographer uploads are automatically approved.
- Slideshow playback is enabled.

### 9.2 Inactive Event

When `is_active=False`:

- Public event landing page remains accessible.
- Approved-photo gallery remains accessible in read-only mode.
- Approved photos remain downloadable, subject to retention rules.
- New uploads are blocked.
- Slideshow playback stops.
- The slideshow feed must not continue serving photos for active playback.
- Authorized organizers retain event-management access.

Inactive status does not automatically approve or expose pending, hidden, deleted, or expired photos.

---

## 10. Privacy & Security Architecture

### 10.1 Authentication

- Uploading requires an authenticated user.
- Account-specific operations require authentication.
- Public landing pages and approved-photo galleries do not require login.

### 10.2 Consent

- `consent_public_display` must be checked before accepting public-display uploads.
- The server enforces consent; client-side validation is supplementary.
- Returning-user replay uses the separate `allow_return_replay` preference.

### 10.3 Public Data Exposure

The public slideshow and gallery may display:

- Photo.
- Uploader's public display name.

They must not expose:

- Phone number.
- Email address.
- Internal database IDs.
- Sensitive image metadata.

### 10.4 Image Security

- Validate actual image contents, not only filename extensions.
- Do not trust browser-provided MIME types.
- Verify and decode images using Pillow.
- Apply safe image dimension limits.
- Correct orientation before re-encoding.
- Remove EXIF/GPS metadata from publicly served images.
- Generate UUID-based storage filenames.

### 10.5 Photo Visibility

| Photo Status | Public Gallery | Slideshow | Public Download |
|---|---|---|---|
| `PENDING` | No | No | No |
| `APPROVED` | Yes, if not expired | Yes, if event active | Yes, if not expired |
| `HIDDEN` | No | No | No |
| `DELETED` | No | No | No |
| Expired | No | No | No |

---

## 11. Important Architecture Invariants

The following rules must remain true throughout implementation:

1. A user has only one global account role: `VISITOR` or `MODERATOR_ORGANIZER`.
2. Photographer privileges are event-specific.
3. Organizer uploads are automatically approved after validation and consent checks.
4. Assigned photographer uploads are automatically approved after validation and consent checks.
5. Visitor uploads require organizer approval.
6. Only approved, non-expired photos are publicly visible.
7. Every photo belongs to one event.
8. Every slideshow feed is scoped to one event.
9. Returning-user replay is restricted to the same event.
10. An inactive event blocks uploads and stops slideshow playback.
11. An inactive event's public landing page and approved gallery remain accessible in read-only mode.
12. Multiple displays maintain independent playback progress.
13. Dashboard visibility never replaces server-side permission checks.
14. Public interfaces never expose private account details or sensitive image metadata.

---

## 12. Architecture Decisions Still Pending

The following decisions must be finalized before implementing the related functionality.

### 12.1 Multiple Slideshow Screen Behavior

Two approaches are possible:

- **Option A — Shared Event Photo Pool:** All screens use the same approved event-photo pool, but each screen maintains its own independent playback position.
- **Option B — Custom Per-Screen Playlists:** Organizers can configure a separate photo playlist for each display.

**Recommended MVP:** Option A. It is simpler and provides independent playback without requiring playlist-management functionality.

Until confirmed, custom per-screen playlists are not considered part of the finalized requirements.

### 12.2 Display Registration

The implementation must decide how a display browser receives and maintains its unique identity.

Possible approaches include:

- A registered display with a unique token.
- A browser-session-based display identity.

The chosen approach must prevent one display from changing another display's playback state.

---

**End of Architecture Document**
