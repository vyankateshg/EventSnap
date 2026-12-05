
# DEVELOPMENT.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform

**Purpose:** Phase-by-phase, step-by-step implementation guide showing each Django app's responsibilities and how to build, test, and ship the complete project using standard Django models, views, and templates.

---

# 1. App Responsibilities Overview

EventSnap uses four focused Django apps so each domain stays clean and modular.

## 1.1 `accounts` — Custom User, Authentication, Consent & Global Roles

Responsibilities:

- Implements a custom `User` model inheriting strictly from `AbstractBaseUser`.
- Does not use `PermissionsMixin`.
- Does not define custom validator classes in `models.py`.
- Uses `phone_number` as `USERNAME_FIELD`.
- Stores `email`, `full_name`, global `role`, `consent_public_display`, and `allow_return_replay`.
- Implements `CustomUserManager` in `accounts/manager.py`.
- Overrides `create_user()` and `create_superuser()`.
- Explicitly sets `objects = CustomUserManager()` on the User model.
- Supports account registration, login, logout, and profile management.
- Handles authenticated returning-user identification without facial recognition.
- Does not store a single event on the user account.

**Global roles:**

- `VISITOR`
- `MODERATOR_ORGANIZER`

There is no global `PHOTOGRAPHER` role. Photographer privileges are assigned separately for each event through the `EventPhotographer` model.

## 1.2 `events` — Event Configuration, Venue Entry & Photographer Assignment

Responsibilities:

- Manages event records.
- Allows one organizer to manage multiple events.
- Allows users to participate in multiple events.
- Generates event-specific slug URLs and QR/link entry points.
- Provides public event landing pages.
- Assigns existing registered users as photographers for individual events.
- Supports photographer assignment and removal.
- Provides event-specific permission checks.
- Manages active and inactive event states.

The `EventPhotographer` relationship connects an existing User to an Event without changing the user's global role.

## 1.3 `photos` — Upload Validation, EXIF Stripping, Single Image Storage & Hybrid Approval

Responsibilities:

- Accepts multiple image uploads using standard HTML forms, Django views, and templates.
- Supports up to 5 images per batch by default.
- Supports a maximum file size of 10 MB per image by default.
- Supports JPEG, PNG, and WebP.
- Validates file extension, MIME type, and actual image integrity using Pillow.
- Strips EXIF/GPS metadata.
- Stores one sanitized UUID-named image per Photo record.
- Maintains uploader, event, upload time, status, and expiration information.
- Implements hybrid photo approval.
- Provides public galleries and photo downloads.
- Provides organizer moderation controls.

**Approval workflow:**

| Uploader | Initial Status |
|---|---|
| Event Organizer | `APPROVED` |
| Assigned Event Photographer | `APPROVED` |
| Regular Visitor | `PENDING` |

Automatic approval happens only after successful server-side validation and required consent checks.

## 1.4 `slideshow` — Queue Ordering, Independent Playback, Polling Feed & TV Display

Responsibilities:

- Creates and updates slideshow queue entries for approved photos.
- Prioritizes newly approved photos on the next suitable slide transition.
- Supports returning-user replay within the same event only.
- Interleaves photos fairly across uploaders during burst uploads.
- Uses one shared approved-photo pool per event.
- Maintains independent playback progress for each display.
- Serves event-specific JSON polling endpoints.
- Provides a full-screen display interface.
- Stops slideshow playback when an event becomes inactive.

**Important multiple-display rule:**

All displays for an event use the same event-approved photo pool, but each display has its own independent playback state.

For example, if Event A has three connected displays:

- Display 1 can currently show Photo 5.
- Display 2 can currently show Photo 12.
- Display 3 can currently show Photo 8.

Advancing Display 1 must not advance or remove the current photo for Display 2 or Display 3.

Custom per-screen playlists are not part of the MVP.

---

# 2. Phase-by-Phase Step-by-Step Build Plan

Commit each completed step incrementally in Git and update `AI_LOG.md` whenever a design choice or bug fix occurs.

---

# Phase 0: Environment & Project Skeleton

## Step 0.1 — Python & Package Setup

Set up:

- Python 3.12+
- Django version compatible with the project's installed dependencies
- Pillow for image processing
- SQLite for local development
- PostgreSQL for production

Run Django commands through:

```powershell
python -m manage
```

Check installed dependencies using:

```powershell
python -m pip freeze
```

Keep the actual installed versions recorded in `requirements.txt`. Do not assume a package version without checking the environment.

## Step 0.2 — Initialize Project & Four Apps

Create the Django project:

```powershell
django-admin startproject eventsnap_core .
```

Create the four applications:

```powershell
python manage.py startapp accounts
python manage.py startapp events
python manage.py startapp photos
python manage.py startapp slideshow
```

## Step 0.3 — Base Configuration

In `settings.py`:

1. Register all four apps in `INSTALLED_APPS`.
2. Configure the custom user model:

```python
AUTH_USER_MODEL = "accounts.User"
```

3. Configure `MEDIA_ROOT` and `MEDIA_URL`.
4. Configure the global project-level templates directory.
5. Keep app-specific namespaced template directories.
6. Configure static files and media handling.

Expected template structure:

```text
eventsnap/
│
├── templates/
│   ├── base.html
│   ├── dashboards/
│   │   ├── organizer_dashboard.html
│   │   └── visitor_dashboard.html
│   └── includes/
│       ├── organizer_nav.html
│       ├── visitor_nav.html
│       └── messages.html
│
├── accounts/
│   └── templates/accounts/
│
├── events/
│   └── templates/events/
│
├── photos/
│   └── templates/photos/
│
└── slideshow/
    └── templates/slideshow/
```

The shared `base.html` provides the common HTML structure, resources, and template blocks.

Do not force a common header, footer, or dashboard navigation onto every page. Include these components only where needed.

The slideshow must use a minimal display layout without dashboard navigation.

---

# Phase 1: `accounts` App — Custom User, Authentication, Consent & Global Roles

## Step 1.1 — Create `accounts/manager.py`

Implement:

```python
CustomUserManager(BaseUserManager)
```

Override:

```python
create_user(phone_number, password=None, **extra_fields)
create_superuser(phone_number, password=None, **extra_fields)
```

Responsibilities:

- Normalize the phone number where appropriate.
- Require a phone number for account creation.
- Hash passwords using Django's password-handling methods.
- Save users through the correct database manager.
- Set appropriate staff and superuser flags when creating a superuser.
- Validate the required superuser flags in `create_superuser()`.

## Step 1.2 — Create User Model (`accounts/models.py`)

Inherit strictly from:

```python
AbstractBaseUser
```

Do not use:

- `PermissionsMixin`
- Custom validator classes in `models.py`
- A username field

Define the required fields:

| Field | Purpose |
|---|---|
| `phone_number` | Unique login identifier and `USERNAME_FIELD` |
| `email` | Email address according to final uniqueness requirements |
| `full_name` | User's full name |
| `role` | `VISITOR` or `MODERATOR_ORGANIZER` |
| `consent_public_display` | Required public-display consent |
| `allow_return_replay` | Returning-user replay preference |
| `is_active` | Account activation state |
| `is_staff` | Staff access flag |
| `is_superuser` | Superuser flag, if supported by the chosen admin implementation |
| `date_joined` | Account creation timestamp |

Explicitly define:

```python
objects = CustomUserManager()
```

Configure:

```python
USERNAME_FIELD = "phone_number"
```

Important:

`AbstractBaseUser` alone does not provide Django's complete permission system. Because this project does not use `PermissionsMixin`, staff access, superuser behavior, and Django admin permission integration must be explicitly implemented and tested.

Do not assume that adding an `is_superuser` field automatically provides the complete Django permission API.

After implementing the model:

```powershell
python manage.py makemigrations accounts
python manage.py migrate
```

## Step 1.3 — Views & Templates (No `forms.py`)

Build standard GET/POST views and HTML templates for:

- Visitor registration.
- Login.
- Logout.
- Profile updates.
- Consent updates.
- Returning-user replay preference updates.

Store templates in:

```text
accounts/templates/accounts/
```

Do not introduce `forms.py` for this implementation.

Enforce the two global roles:

- `VISITOR`
- `MODERATOR_ORGANIZER`

Do not implement a global Photographer role or a global Photographer decorator.

Event-specific photographer authorization will be handled by the `events` app.

## Step 1.4 — Authentication & Consent Testing

Verify:

- Registration using phone number.
- Login using phone number.
- Password hashing.
- Logout.
- Profile updates.
- Inactive account behavior.
- Public-display consent.
- Returning-user replay preference.
- Superuser creation and the chosen admin integration.

---

# Phase 2: `events` App — Multi-Event Setup, Entry Flow & Photographer Assignment

## Step 2.1 — Create Event Model (`events/models.py`)

Define the Event model with:

| Field | Purpose |
|---|---|
| `organizer` | ForeignKey to User |
| `title` | Event title |
| `slug` | Unique event URL identifier |
| `slide_duration_seconds` | Slide duration, default 6 |
| `max_file_size_mb` | Maximum file size, default 10 MB |
| `max_batch_size` | Maximum number of images per batch, default 5 |
| `retention_days` | Photo retention period, default 30 |
| `is_active` | Event active/inactive status |
| `created_at` | Event creation timestamp |

One `MODERATOR_ORGANIZER` user can manage multiple events.

Every event belongs to one organizer.

Run migrations:

```powershell
python manage.py makemigrations events
python manage.py migrate
```

## Step 2.2 — Organizer Event Views & Templates

Build organizer event management pages in:

```text
events/templates/events/
```

Required operations:

- Create an event.
- View organizer-owned events.
- Open event details.
- Update event settings.
- Activate or deactivate an event.
- Manage photographers for an event.
- Access event-specific moderation and slideshow controls.

Every organizer operation must verify that the requested event belongs to the logged-in organizer.

Do not rely only on hidden buttons or dashboard navigation for authorization.

## Step 2.3 — Event Entry View

Build the public event entry route:

```text
/e/<slug>/
```

This route resolves the event using its slug and displays the event landing page.

The event page is publicly accessible.

It can be opened by:

- Visitors.
- Assigned event photographers.
- Organizers.
- Slideshow display browsers.

The page must resolve the event context server-side.

When an event is inactive:

- Landing page remains accessible.
- New uploads are blocked.
- Public approved-photo gallery remains accessible in read-only mode.
- Slideshow playback stops.

## Step 2.4 — Create EventPhotographer Model

Create:

```python
EventPhotographer
```

Suggested fields:

| Field | Purpose |
|---|---|
| `event` | ForeignKey to Event |
| `photographer` | ForeignKey to User |
| `added_by` | Organizer who assigned the photographer |
| `created_at` | Assignment timestamp |

Add a unique constraint:

```text
UNIQUE(event, photographer)
```

Rules:

- Only active registered users can be assigned.
- Only the event's authorized organizer can add or remove photographers.
- A user can be assigned to multiple events.
- Removing an assignment must not delete the user or their photos.
- A user's global role remains unchanged.

## Step 2.5 — Photographer Autocomplete

Build the organizer's photographer search interface.

Search fields:

- `full_name`
- `phone_number`

Do not add a username field.

Search behavior:

- Search only active registered users.
- Exclude users already assigned to the selected event.
- Return a limited number of results, such as 8.
- Display the user's full name and phone number to the authorized organizer.
- Verify the selected user again on the server before saving the assignment.

## Step 2.6 — Event-Specific Photographer Permission

Check photographer access using the assignment relationship:

```python
EventPhotographer.objects.filter(
    event=event,
    photographer=request.user
).exists()
```

Do not check:

```python
request.user.role == "PHOTOGRAPHER"
```

A user can be:

- A visitor at Event A.
- A photographer at Event B.
- A photographer at Event C.

These permissions must be evaluated separately for every event.

## Step 2.7 — Event Routes

Implement event-specific routes following this structure:

```text
/dashboard/

/organizer/events/
/organizer/events/create/
/organizer/events/<slug>/
/organizer/events/<slug>/photographers/

/e/<slug>/
```

The exact URL names and view names should remain consistent across the project.

---

# Phase 3: `photos` App — Single-Image Upload, Validation, EXIF Stripping & Hybrid Approval

## Step 3.1 — Create Photo Model (`photos/models.py`)

Define the Photo model with:

| Field | Purpose |
|---|---|
| `id` | UUID or primary key |
| `event` | ForeignKey to Event |
| `uploader` | ForeignKey to User |
| `image` | Single ImageField using UUID-based file paths |
| `file_size_bytes` | Actual image size |
| `mime_type` | Validated image MIME type |
| `status` | Photo moderation status |
| `uploaded_at` | Upload timestamp |
| `expires_at` | Retention expiration timestamp |

Photo status choices:

```text
PENDING
APPROVED
HIDDEN
DELETED
```

Use one stored sanitized image per Photo record for the MVP.

Display sizing can be handled using image-processing helpers or view/template logic. Separate permanent original, display, and thumbnail image fields are not required for the initial implementation.

Do not add custom validator classes in `models.py`.

## Step 3.2 — Build Upload View & Image Processing Helper

Use standard Django views and HTML forms.

Retrieve multiple files using:

```python
request.FILES.getlist("images")
```

Enforce the event's configured limits:

- Maximum batch size: default 5 files.
- Maximum file size: default 10 MB per file.

Require:

```python
request.user.consent_public_display
```

before accepting uploads.

Validate:

1. File extension.
2. Actual MIME/content type.
3. Image integrity using Pillow `Image.verify()`.
4. Image dimensions and configured size limits.
5. Successful image decoding.

Supported formats:

```text
.jpg
.jpeg
.png
.webp
```

Do not trust the browser-provided file extension or MIME type alone.

## Step 3.3 — Image Processing

Use Pillow to:

- Verify image integrity.
- Correct orientation using `ImageOps.exif_transpose`.
- Remove EXIF/GPS metadata.
- Re-save sanitized image bytes.
- Store the image using a UUID-based filename.

Example orientation handling:

```python
ImageOps.exif_transpose(image)
```

The final stored image must not expose the original EXIF/GPS metadata.

An optional resizing helper can be used to prepare images for display without introducing additional permanent image fields.

## Step 3.4 — Enforce Hybrid Approval Rules

Determine the uploader's relationship to the current event.

Approval rules:

### Event Organizer

If the authenticated user owns the event:

```text
APPROVED
```

The organizer's validated uploads are automatically approved.

### Assigned Event Photographer

If the authenticated user has a matching `EventPhotographer` assignment:

```text
APPROVED
```

The assigned photographer's validated uploads are automatically approved.

### Regular Visitor

If the user is neither the event organizer nor an assigned photographer:

```text
PENDING
```

The photo must wait for organizer moderation.

All uploads must pass server-side validation and consent checks before the approval decision is applied.

## Step 3.5 — Event-Specific Upload Authorization

Build the event upload route:

```text
/e/<slug>/upload/
```

The server must:

1. Resolve the event using the URL slug.
2. Check that the event is active.
3. Require an authenticated account.
4. Check public-display consent.
5. Check whether the user owns the event.
6. Check whether the user has an `EventPhotographer` assignment.
7. Apply the correct approval status.
8. Store the photo against the resolved event.

Never trust an event ID supplied in the POST body to determine the event association.

A visitor must open the relevant event page before uploading.

## Step 3.6 — Moderation Queue & Takedown Views

Build moderation pages in:

```text
photos/templates/photos/
```

Authorized event organizers can:

- View pending visitor uploads.
- Approve pending photos.
- Hide published photos.
- Delete photos.
- Review photo ownership and upload details.
- Manage expired-photo cleanup.

Every moderation operation must verify that the photo belongs to an event managed by the current organizer.

When a photo is approved, its slideshow availability/queue entry must be created consistently.

Use:

```python
transaction.atomic()
```

for database operations that must succeed together.

## Step 3.7 — Public Gallery & Downloads

Build the public gallery:

```text
/e/<slug>/gallery/
```

Rules:

- Gallery access is public.
- Photo downloads are public.
- Only approved and non-expired photos are displayed.
- Pending photos are excluded.
- Hidden photos are excluded.
- Deleted photos are excluded.
- Expired photos are excluded.
- Inactive events retain read-only gallery access, subject to retention.

The public gallery and download views must always be scoped to the event resolved from the URL.

---

# Phase 4: `slideshow` App — Queue Engine, Returning-User Replay, Independent Displays & TV Playback

## Step 4.1 — Create SlideshowQueueItem Model (`slideshow/models.py`)

Create the queue model to represent photos available for slideshow playback.

Suggested fields:

| Field | Purpose |
|---|---|
| `event` | ForeignKey to Event |
| `photo` | ForeignKey to Photo |
| `is_priority_new` | Whether the item represents a newly approved photo |
| `replay_source` | `NEW_UPLOAD`, `RETURNING_USER`, or `LOOP` |
| `queued_at` | Queue creation timestamp |

The queue must be event-scoped.

Only approved and non-expired photos can be made available for playback.

Avoid treating the queue as a destructive shared list where one display removes an item for every other display.

## Step 4.2 — Add Independent Display Playback State

All displays for the same event use the same approved-photo pool.

Each display must maintain its own playback state.

Implement a suitable display identity and playback-state mechanism.

A conceptual playback-state record may contain:

| Field | Purpose |
|---|---|
| `event` | Related event |
| `display_token` | Unique display identity |
| `current_photo` | Currently displayed photo, if tracked |
| `last_position` | Playback cursor or equivalent state |
| `last_seen_at` | Last successful polling time |
| `created_at` | Display registration timestamp |

The exact model or session implementation can be selected during development.

Required behavior:

- Display 1 maintains its own position.
- Display 2 maintains its own position.
- Display 3 maintains its own position.
- Advancing one display must not advance another display.
- A photo must not disappear from the shared event pool because one display has shown it.
- Every display must be able to select the next eligible photo independently.

**MVP decision:** Use one shared event photo pool with independent display playback state.

Do not implement custom playlists per display in the MVP.

## Step 4.3 — Queue & Approval Integration

Whenever a Photo becomes `APPROVED`:

- Create or update its slideshow availability/queue entry.
- Give newly approved photos priority for the next suitable slide transition.
- Use `transaction.atomic()` to keep approval and queue creation consistent.

This applies to:

- Organizer uploads.
- Assigned photographer uploads.
- Visitor uploads approved by the organizer.

Prevent duplicate queue entries when the same photo is approved or processed more than once.

## Step 4.4 — New Photo Priority & Playback Ordering

Playback behavior:

1. The currently displayed slide completes its configured duration.
2. Newly approved photos receive priority for the next suitable transition.
3. The next eligible photo is selected.
4. If there are no new photos waiting, the display continues cycling through eligible approved photos.
5. Photos should be interleaved fairly across uploaders during burst uploads.

A new photo must not interrupt the slide currently being displayed.

The selection logic must exclude:

- Pending photos.
- Hidden photos.
- Deleted photos.
- Expired photos.
- Photos belonging to another event.

## Step 4.5 — Returning-User Replay Logic

Returning-user replay must be restricted to the same event.

Example:

A user uploads photos at Event A and later returns to Event A.

If `allow_return_replay=True`, eligible photos from Event A may be added to Event A's slideshow availability.

If the same user joins Event B, Event A photos must not be replayed in Event B.

Replay requirements:

- User must be authenticated.
- `allow_return_replay` must be enabled.
- Photos must belong to the current event.
- Photos must be approved.
- Photos must not be expired.
- Hidden and deleted photos must be excluded.
- Repeated visits must not create duplicate replay entries.

Returning-user identity is based on the authenticated account, not facial recognition or display-name matching.

## Step 4.6 — Slideshow Routes

Build the event-specific display route:

```text
/e/<slug>/slideshow/
```

Build the JSON polling endpoint:

```text
/e/<slug>/slideshow/feed/
```

The display route must resolve the event by slug.

The feed must return only eligible photos belonging to that event.

Every display must maintain its own playback position/session.

## Step 4.7 — Full-Screen Display Interface

Create:

```text
slideshow/templates/slideshow/display.html
```

Display requirements:

- Full-screen photo.
- Uploader's `full_name`.
- Configured slide duration.
- Minimal interface.
- No dashboard navigation.
- No phone number.
- No email address.

Use the minimal template layout rather than forcing the shared dashboard layout.

## Step 4.8 — Polling & Image Preloading

Use Vanilla JavaScript to:

- Poll the event-specific feed every 3 seconds.
- Detect new eligible photos.
- Preload upcoming image URLs.
- Maintain the current slide until its display duration finishes.
- Advance to the next photo using the display's own playback state.
- Handle temporary network errors without corrupting playback state.

Use:

```text
event.slide_duration_seconds
```

with a default of 6 seconds.

## Step 4.9 — Inactive Event Playback

When an event becomes inactive:

- Stop slideshow playback.
- Stop returning new photos through the active playback feed.
- Prevent further uploads.
- Keep the public landing page accessible.
- Keep the approved-photo gallery accessible in read-only mode.

An inactive event must not continue serving photos as an active slideshow.

---

# Phase 5: Testing, Hardening & Deployment

## Step 5.1 — Accounts Testing

Test:

- User registration.
- Phone-number login.
- Password hashing.
- Logout.
- Profile updates.
- Consent handling.
- Replay preference.
- Active and inactive accounts.
- Superuser creation and admin integration.

## Step 5.2 — Event Management Testing

Test:

- Organizer event creation.
- Multiple events per organizer.
- Event updates.
- Event activation and deactivation.
- Public slug access.
- QR/link entry.
- Unauthorized organizer access attempts.

## Step 5.3 — Photographer Assignment Testing

Test:

- Assign an existing visitor to Event A.
- Assign the same user to Event B.
- Verify the user remains globally `VISITOR`.
- Verify photographer permissions in Event A.
- Verify photographer permissions in Event B.
- Verify the user remains a regular visitor in an event where they have no assignment.
- Remove an assignment.
- Verify removal does not delete the account or its historical photos.
- Reject inactive accounts and duplicate assignments.
- Verify autocomplete searches by `full_name` and `phone_number`.

## Step 5.4 — Photo Upload & Validation Testing

Test:

- Valid JPEG uploads.
- Valid PNG uploads.
- Valid WebP uploads.
- Invalid file extensions.
- Incorrect or spoofed MIME types.
- Corrupt image files.
- Renamed non-image files.
- Oversized files (over 10 MB by default).
- Batch uploads exceeding 5 files by default.
- Missing public-display consent.
- EXIF/GPS metadata removal.
- UUID-based storage filenames.
- Concurrent uploads.

## Step 5.5 — Hybrid Approval Testing

Test:

| Scenario | Expected Result |
|---|---|
| Organizer uploads a valid photo | `APPROVED` |
| Assigned photographer uploads a valid photo | `APPROVED` |
| Regular visitor uploads a valid photo | `PENDING` |
| Organizer approves visitor photo | `APPROVED` |
| Organizer hides an approved photo | `HIDDEN` |
| Organizer deletes a photo | `DELETED` |

Also verify that only approved, non-expired photos appear in public gallery, download, and slideshow feeds.

## Step 5.6 — Multi-Event Isolation Testing

Test:

- One organizer managing multiple events.
- One visitor participating in multiple events.
- Photographer assignment limited to the correct event.
- Uploading to the correct event.
- Event-specific moderation.
- Event-specific galleries.
- Event-specific downloads.
- Event-specific slideshow feeds.
- Preventing Event A photos from appearing in Event B.
- Preventing unauthorized cross-event access.

## Step 5.7 — Returning-User Replay Testing

Test:

- Returning user with replay enabled.
- Returning user with replay disabled.
- Replay limited to the same event.
- No replay of photos from other events.
- Pending photos excluded.
- Hidden photos excluded.
- Deleted photos excluded.
- Expired photos excluded.
- Repeated event visits do not create duplicate replay entries.

## Step 5.8 — Multiple Display Testing

This is a critical EventSnap requirement.

Test with at least two separate browser sessions or devices connected to the same event.

Example:

- Display 1 opens Event A slideshow.
- Display 2 opens Event A slideshow.
- Both use the same approved event-photo pool.
- Display 1 advances to its next photo.
- Display 2 must retain its own current photo and playback position.
- Display 2 advances independently.
- New approved photos become available to both displays.
- One display must not consume or remove queue entries for another display.

Also test:

- Independent polling.
- Independent playback positions.
- Browser refresh behavior.
- Temporary network failures.
- Event deactivation while displays are connected.

## Step 5.9 — Inactive Event Testing

Test:

- Public landing page remains accessible.
- Public approved gallery remains accessible.
- Public downloads remain available subject to retention.
- New uploads are blocked.
- Slideshow playback stops.
- The feed does not continue serving photos for active playback.
- Organizer management access remains available.

## Step 5.10 — Deployment & Documentation Sync

Before deployment:

1. Verify all migrations.
2. Run the full test suite.
3. Configure PostgreSQL.
4. Configure production media storage.
5. Configure static files.
6. Configure environment variables and secrets.
7. Verify authentication and permissions.
8. Verify image processing and metadata stripping.
9. Verify multi-display playback.
10. Update `README.md` with setup instructions and deployment details.
11. Update `AI_LOG.md` with important design decisions and bug fixes.
12. Ensure `ASSUMPTIONS.md`, `ARCHITECTURE.md`, `DEVELOPMENT.md`, and `README.md` describe the same finalized behavior.

---

# 3. Important Development Rules

These rules apply across all four Django apps.

1. Use standard Django models, views, URLs, and templates.
2. Do not introduce a separate React frontend for the MVP.
3. Do not create a global `PHOTOGRAPHER` role.
4. Check photographer permissions through `EventPhotographer`.
5. Do not put custom validator classes in `models.py`.
6. Do not introduce `forms.py` for the specified upload and account workflows.
7. Resolve events server-side using their slugs.
8. Do not trust event IDs supplied by untrusted POST data.
9. Use database transactions for operations that must succeed together.
10. Keep photo data and slideshow feeds event-scoped.
11. Use authenticated accounts for returning-user identity.
12. Never use facial recognition.
13. Keep returning-user replay restricted to the same event.
14. Only approved, non-expired photos can be publicly displayed.
15. Maintain independent playback state for every slideshow display.
16. Do not allow one display to consume another display's playback progress.
17. Use the shared project-level templates directory for global layouts and dashboards.
18. Keep app-specific templates inside their respective apps.
19. Do not force dashboard navigation onto the slideshow display.
20. Enforce every permission check on the server.

---

**End of Development Document**
