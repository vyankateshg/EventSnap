
# EventSnap – Interactive Event Photo Upload & Live Slideshow Platform

EventSnap is a Django-based multi-event photo-sharing platform that allows event visitors and assigned photographers to upload photos for display on live slideshow screens.

The platform provides event management, authenticated photo uploads, hybrid photo moderation, public galleries, returning-user photo replay, and independent slideshow playback across multiple displays.

EventSnap is designed for real-world events where organizers want to collect participant photos and display approved pictures on smart TVs or computer screens.

---

## What the Application Does

### 1. Multi-Event Management

- Organizers can create and manage multiple events.
- Each event has a unique public URL and QR/link entry point.
- Visitors can participate in multiple events using one account.
- Every event maintains its own photos, photographers, moderation, and slideshow.
- Events can be activated or deactivated independently.

### 2. User Accounts & Event-Specific Photographer Assignment

EventSnap uses a custom Django User model based on `AbstractBaseUser`.

- Phone number is used as the login identifier.
- `CustomUserManager` handles user creation.
- Users have one of two global roles:
  - `VISITOR`
  - `MODERATOR_ORGANIZER`
- Organizers can assign existing registered users as photographers for individual events.
- Photographer privileges are event-specific, not global.
- A user can be a visitor at one event and a photographer at another.
- No facial recognition is used for user identification.

### 3. Hybrid Photo Upload & Approval

EventSnap uses a hybrid moderation workflow.

| Uploader | Initial Approval Status |
|---|---|
| Event Organizer | `APPROVED` |
| Assigned Event Photographer | `APPROVED` |
| Regular Visitor | `PENDING` |

Upload features:

- JPEG, PNG, and WebP support.
- Maximum 10 MB per image by default.
- Maximum 5 images per upload batch by default.
- Server-side image validation using Pillow.
- EXIF/GPS metadata removal.
- UUID-based image storage.
- Explicit public-display consent.

Organizers can approve visitor uploads, hide published photos, and delete photos.

### 4. Public Event Gallery & Downloads

- Event landing pages are publicly accessible.
- Approved event photos are publicly viewable.
- Approved photos can be downloaded.
- Pending, hidden, deleted, and expired photos are excluded.
- Inactive events retain read-only access to their approved-photo galleries, subject to retention rules.

### 5. Live Venue Slideshow

EventSnap displays eligible approved photos on smart TVs and computer browsers.

Features:

- Configurable slide duration (default: 6 seconds).
- Priority for newly approved photos.
- Returning-user photo replay within the same event.
- Fair interleaving of photos across uploaders.
- Lightweight JavaScript polling.
- Browser image preloading.

**Multiple display support:**

All slideshow screens connected to the same event use the same approved-photo pool, but each screen maintains its own independent playback position.

For example, two screens can display different photos at the same time without advancing or consuming each other's playback progress.

Custom per-screen playlists are not included in the MVP.

### 6. Returning-User Photo Replay

- Returning users are identified through their authenticated accounts.
- Users can control replay through the `allow_return_replay` preference.
- Only eligible approved photos from the same event can be replayed.
- Photos from one event are never replayed in another event.
- Pending, hidden, deleted, and expired photos are excluded.

### 7. Event Lifecycle

When an event is deactivated:

- Its public landing page remains accessible.
- Its approved-photo gallery remains accessible in read-only mode.
- Existing eligible photos remain downloadable, subject to retention.
- New uploads are blocked.
- Slideshow playback stops.
- Authorized organizers can still manage the event.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Django |
| Frontend | HTML5, CSS3, Bootstrap 5 |
| Client-side interactions | Vanilla JavaScript |
| Database | SQLite (development), PostgreSQL (production) |
| Image Processing | Pillow |
| Media Storage | Local filesystem (development), S3-compatible storage (production) |
| Live Slideshow Updates | JavaScript Fetch API and JSON polling |

### Architecture Approach

- Standard Django models, views, URLs, and templates.
- Server-rendered pages using Django Templates.
- No separate React frontend for the MVP.
- No Django `forms.py` for the specified account and upload workflows.
- No `PermissionsMixin` in the custom User model.
- Event-specific photographer permissions through `EventPhotographer`.

---

## Django Application Structure

EventSnap is divided into four Django apps.

| App | Responsibility |
|---|---|
| `accounts` | Custom User, authentication, consent, and account preferences |
| `events` | Event management, event entry, and photographer assignments |
| `photos` | Image uploads, validation, moderation, public gallery, and downloads |
| `slideshow` | Queue management, returning-user replay, independent playback, and display feed |

### Shared Templates

A project-level `templates/` directory contains:

- `base.html`
- Organizer dashboard
- Visitor dashboard
- Reusable template includes

Each Django app maintains its own namespaced templates.

The slideshow uses a minimal display layout without dashboard navigation.

---

## Project Setup & Installation

### 1. Clone the Repository

```bash
git clone https://github.com/vyankateshg/EventSnap.git
cd eventsnap
```

### 2. Create a Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Ensure the project's required Django and Pillow dependencies are included in `requirements.txt`.

### 4. Configure Environment & Database

Configure the required environment variables and database settings.

For local development, SQLite can be used.

For production, configure PostgreSQL and production media storage.

### 5. Apply Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create an Organizer / Superuser Account

```bash
python manage.py createsuperuser
```

The custom user manager must implement `create_superuser()`.

Django admin and superuser permission integration must be configured and tested because the custom User model does not use `PermissionsMixin`.

### 7. Start the Development Server

```bash
python manage.py runserver
```

### 8. Open EventSnap

Open:

```text
http://127.0.0.1:8000/
```

Example event routes:

| Feature | URL |
|---|---|
| Dashboard | `/dashboard/` |
| Organizer Events | `/organizer/events/` |
| Event Landing Page | `/e/<slug>/` |
| Event Upload | `/e/<slug>/upload/` |
| Event Gallery | `/e/<slug>/gallery/` |
| Slideshow Display | `/e/<slug>/slideshow/` |
| Slideshow JSON Feed | `/e/<slug>/slideshow/feed/` |

These are the planned application routes; actual URL names should match the implemented Django URL configuration.

---

## Development Guidelines

- Keep the four Django apps focused on their own responsibilities.
- Use event-specific permission checks for photographer access.
- Enforce all permissions on the server.
- Never trust event IDs supplied by untrusted POST data.
- Keep uploads, moderation, galleries, and slideshow feeds event-scoped.
- Use authenticated accounts for returning-user identification.
- Never use facial recognition.
- Keep returning-user replay restricted to the same event.
- Only approved, non-expired photos can appear publicly.
- Maintain independent playback state for every slideshow display.
- Use database transactions for operations that must succeed together.
- Update project documentation whenever a major requirement or architecture decision changes.

---

## Documentation

The project includes the following documentation files:

| File | Purpose |
|---|---|
| `README.md` | Project overview, features, technology stack, and setup |
| `ASSUMPTIONS.md` | Confirmed requirements, assumptions, and pending decisions |
| `ARCHITECTURE.md` | System architecture, app responsibilities, relationships, and workflows |
| `DEVELOPMENT.md` | Phase-by-phase implementation guide |
| `AI_LOG.md` | AI-assisted development history, prompts, mistakes, and corrections |

---

## Deployment Status

**Current Status:** Development / Build Stage

**Live Demo URL:** Pending deployment

Once deployed, update this section with the production URL and deployment details.

---

## Project Goal

EventSnap aims to make event photo sharing simple and interactive.

Instead of collecting photos manually and transferring them to a display device, organizers can create an event, share its QR code, allow participants to upload photos, moderate visitor contributions, and display approved photos across connected screens.

The goal is to provide a practical, reusable multi-event photo-sharing and live slideshow solution.

---

**End of README**
