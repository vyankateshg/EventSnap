<!-- # ASSUMPTIONS.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform  
**Document Purpose:** Documents every requirement gap, architectural boundary, user role, privacy control, and technical decision assumed during design and implementation, along with the rationale for each choice.

---

## 1. Core Requirement Interpretation & Scope Boundaries

### 1.1 Multi-Event & Multi-User Operational Scope
* **Requirement Gap:** The prompt describes visitors submitting their name and photos for display on a smart TV or computer screen, without specifying how multiple events, organizers, and returning users relate to one another.
* **Assumption:**
  * A single **Organizer (`Photo Moderator / Event Organizer`)** can create and manage **multiple events**, each with its own unique event slug/QR link and settings.
  * A single **Visitor (Attendee)** or **Photographer** can attend and participate in **multiple events** using the same account (`User`), rather than locking an account to a single event.
  * One **Event** holds **multiple photos** uploaded across its contributors.
* **Why Chosen:** Reflects real-world usage where organizers run multiple events over time and attendees or photographers return across different events without creating duplicate accounts.

### 1.2 Upload Publishing & Hybrid Approval Workflow
* **Requirement Gap:** The prompt states that photos should play on the slideshow as soon as an upload completes, without distinguishing between trusted event photographers and open public visitors.
* **Assumption:** The system enforces a **role-based hybrid approval workflow**:
  1. **Authorized Photographer Uploads (Auto-Approved):** Photos uploaded by verified event photographers bypass manual review after passing automated file validation and EXIF stripping. They are marked `APPROVED` immediately and enter the live slideshow queue right away.
  2. **Visitor Uploads (Moderator Review Required):** Photos uploaded by general event visitors pass automated validation and EXIF stripping, then enter a `PENDING` review queue. Once a **Photo Moderator / Event Organizer** clicks **Approve**, the photo moves to `APPROVED` and plays on the slideshow immediately.
* **Why Chosen:** Ensures instant live playback for trusted photographers while protecting the public TV/home screen from accidental, off-topic, or inappropriate visitor uploads.

### 1.3 Slideshow Duration & Playback Behavior
* **Requirement Gap:** "Plays in a slideshow for a specific duration" does not specify slide timing, ordering, or whether new photos interrupt the current slide.
* **Assumption:**
  * Each slide displays for a configurable duration (**default: 6 seconds** per photo).
  * Newly approved photos are placed into a **priority "new arrivals" queue** so they appear on the very next slide transition rather than waiting at the end of a long loop.
  * When no new photos are arriving, the slideshow cycles continuously through approved event photos (plus eligible returning-user history) in weighted rotation.
  * The slideshow screen polls a lightweight JSON feed every **3 seconds** (with local browser image preloading) instead of requiring complex WebSocket infrastructure.
* **Why Chosen:** Gives contributors near-instant gratification on the big screen without jarring mid-slide cutoffs, and polling + preloading survives unstable venue Wi-Fi far better than persistent socket connections.

---

## 2. User Roles & Responsibilities

* **Requirement Gap:** The prompt mentions only "each visitor" and implies someone operates the review and event workflow.
* **Assumption:** Strictly **three** roles are defined on the unified `User` model (`AbstractBaseUser` + `UserManager` in `manager.py`):
  1. **Visitor (Attendee):** Opens the event link or QR code, enters/uses their account details (display name and email/phone), checks required public-display consent, uploads photos (which enter the `PENDING` review queue), and views/downloads permitted event photos.
  2. **Photographer:** Authorized event contributor whose validated uploads are automatically approved (`APPROVED`) and queued directly for the live slideshow and gallery.
  3. **Photo Moderator / Event Organizer:** Creates and configures events (slide duration, file/batch limits, retention period), reviews `PENDING` visitor uploads (`Approve` or `Reject/Hide`), and hides/deletes any published photo at any time.
* **Why Chosen:** Separates trusted media contributors from open crowd uploads, gives a dedicated human reviewer control over what appears on public screens, and keeps role management unified on one custom user model.

---

## 3. Identifying a Returning Visitor

* **Requirement Gap:** The prompt requires playing a returning visitor's previous photos without specifying how returning visitors are recognized across devices or visits.
* **Assumption:**
  * **No facial recognition / biometric scanning** is used.
  * All accounts use a custom `User` model (`AbstractBaseUser` + `manager.py`) keyed by unique **Email Address or Mobile Number** alongside `display_name` and persistent session authentication.
  * When a returning user signs in or re-enters an event with their existing email/phone, the system matches their `User` record, retrieves their previously uploaded `APPROVED` photos (where `allow_return_replay` is enabled), and re-queues eligible past photos into the active slideshow alongside their new uploads.
  * Relying on **display name alone** was explicitly rejected because common names (e.g., "Rahul", "Priya") would cause collisions and show another person's photos.
* **Why Chosen:** Provides accurate, deterministic returning-user recognition across multiple events without privacy-invasive biometrics or separate duplicate visitor tables.

---

## 4. Privacy, Consent & Public Display Safeguards

* **Requirement Gap:** Photos of identifiable people are shown publicly on a smart TV/monitor, requiring explicit privacy and consent rules.
* **Assumption:**
  * **Mandatory Explicit Consent Checkbox:** Before uploading, the user must confirm explicit consent (`consent_public_display`) stating:
    1. They have permission to share the uploaded image(s) and permission from identifiable people in the photo.
    2. They consent to public display on the venue slideshow and event gallery.
  * **Separate Opt-In for Returning-Visit / Cross-Event Replay:** Users can toggle whether their approved photos may be replayed on future return visits (`allow_return_replay`, enabled upon consent and revocable at any time).
  * **Data Minimization on Display:** The public slideshow screen displays **only the photo and the uploader's display name**—email addresses, phone numbers, and internal IDs are never exposed publicly.
  * **EXIF & GPS Metadata Stripping:** Upon upload, server-side image processing (`Pillow`) strips GPS coordinates and sensitive camera EXIF metadata before saving display copies.
  * **Takedown & Retention Policy:** Moderators/organizers can immediately hide or delete any photo from the slideshow and gallery, and event photos expire automatically after a configurable retention period (default: **30 days**).
* **Why Chosen:** Prevents accidental location leaks (EXIF GPS), establishes clear user consent before public broadcast, and ensures rapid moderation if a bystander requests removal.

---

## 5. File Validation, Size Limits & Image Processing

* **Requirement Gap:** No supported formats, resolution rules, or file size thresholds are defined.
* **Assumption:**
  * **Allowed Formats:** `JPEG (.jpg, .jpeg)`, `PNG (.png)`, and `WebP (.webp)`. Raw camera files (`.raw`, `.cr2`), videos, and executable/document files are rejected.
  * **Multi-Layer File Validation:** Validation checks (1) file extension, (2) HTTP MIME type, and (3) actual image header/integrity verification via `Pillow` (`Image.verify()`) so renamed malicious files are blocked.
  * **Size & Batch Limits:**
    * Maximum single file size: **10 MB** per image.
    * Maximum files per upload batch: **5 images** at once (to prevent one user from flooding the live slideshow queue).
  * **Server-Side Image Variants:**
    * **Original File:** Stored privately for authorized download/archival.
    * **Slideshow/Web Optimized Version:** Resized to max **1920px** width/height at ~85% JPEG/WebP quality for fast loading on smart TVs.
    * **Thumbnail Version:** Resized to **400px** for fast grid browsing and moderator review.
* **Why Chosen:** Modern smartphone photos easily reach 5–8 MB; a 10 MB cap accommodates genuine phone photos without allowing oversized uploads to exhaust server storage or stall TV playback.

---

## 6. Concurrency: What Happens When Several People Upload at Once

* **Requirement Gap:** At a live event, dozens of attendees may scan the QR code and upload simultaneously right after an announcement or activity.
* **Assumption:**
  * **Stateless Concurrent HTTP Uploads:** Each upload request is processed independently with unique UUID filenames (`uuid4`) so concurrent uploads never overwrite one another or collide on disk.
  * **Atomic Database Queueing:** Photo records and slideshow queue entries are committed atomically (`transaction.atomic()`) in the database, ensuring every completed/approved upload is safely ordered by timestamp without race conditions.
  * **Decoupled Display Playback:** The smart TV slideshow never blocks on incoming upload connections. Instead, it reads only **already-approved** records via lightweight polling, smoothly advancing every 6 seconds regardless of how many uploads are currently in flight.
  * **Fair Queue Interleaving (Anti-Flooding):** If multiple contributors have photos approved simultaneously, the slideshow interleaves photos across uploaders (round-robin by user) rather than playing 15 photos from one person before showing anyone else's.
  * **Graceful Client Feedback:** If network congestion occurs on venue Wi-Fi, the upload interface shows per-file upload progress and clear retry states without losing already-uploaded photos in the batch.
* **Why Chosen:** Guarantees stability under bursty event traffic, prevents one user from monopolizing the TV screen, and keeps the slideshow smooth even during peak upload spikes.

---

## 7. Technical Stack Assumptions (Rapid Delivery)

* **Backend & Frontend:** Django (Python 3.12+) with server-rendered templates (shared `base.html` + per-app namespaced templates) + Bootstrap 5/Tailwind CSS and lightweight vanilla JavaScript (`fetch()` polling for the slideshow and multi-file upload progress).
* **Authentication & User Model:** Custom `User` (`AbstractBaseUser` + `PermissionsMixin`) with `UserManager` in `manager.py`.
* **Image Processing:** `Pillow` for image verification, EXIF/GPS stripping, and thumbnail/slideshow resizing.
* **Database:** SQLite for local development; PostgreSQL for deployment.
* **Why Chosen:** A unified Django codebase eliminates separate frontend/backend deployment overhead, keeps user roles and multi-event participation clean, and handles multipart image uploads reliably within a short development timeline. -->

# ASSUMPTIONS.md

**Project:** EventSnap -- Interactive Event Photo Upload & Live
Slideshow Platform\
**Document Purpose:** Documents requirement interpretations,
architectural boundaries, user roles, privacy controls, and finalized
technical assumptions, including the reasoning behind each decision.

------------------------------------------------------------------------

## 1. Core Requirement Interpretation & Scope Boundaries

### 1.1 Multi-Event & Multi-User Operational Scope

-   **Requirement Gap:** The original requirement describes visitors
    submitting their names and photos for display on a smart TV or
    computer screen, without fully defining how multiple events,
    organizers, photographers, and returning users relate to one
    another.
-   **Finalized Assumptions:**
    -   A **Moderator / Organizer** can create and manage multiple
        events. Each event has its own unique slug/QR link and
        configuration.
    -   A registered user can participate in multiple events using the
        same account. An account is not permanently tied to one event.
    -   A user can remain a global **Visitor** while being assigned as a
        photographer for one or more specific events.
    -   One event can contain photos uploaded by its organizer, its
        assigned photographers, and its visitors.
    -   Photographer authorization belongs to the event, not to the
        user's global account role.
-   **Why Chosen:** Organizers may run multiple events, and the same
    person may attend one event while working as a photographer at
    another. Event-specific assignment supports this without changing
    the user's account identity or global role.

### 1.2 Upload Publishing & Hybrid Approval Workflow

-   **Requirement Gap:** The system needs to distinguish trusted event
    contributors from general visitors before photos are published to a
    public gallery and slideshow.
-   **Finalized Assumption:** The system uses the following hybrid
    approval workflow:
    1.  **Organizer uploads --- Auto-approved:** Photos uploaded by the
        organizer of that event are marked `APPROVED` after successful
        server-side validation and required consent checks. The
        organizer does not need to approve their own uploads.
    2.  **Assigned photographer uploads --- Auto-approved:** Photos
        uploaded by a user assigned as a photographer for that specific
        event are marked `APPROVED` after successful validation and
        required consent checks.
    3.  **Visitor uploads --- Manual approval:** Photos uploaded by
        regular visitors are marked `PENDING`. The event organizer
        reviews them and can approve, hide/reject, or delete them.
    4.  **Publishing:** A photo enters the public approved-photo gallery
        and the event slideshow only when its status is `APPROVED`.
-   **Why Chosen:** Trusted event contributors can publish without
    delaying the event, while visitor uploads remain subject to
    organizer moderation before public display.
-   **Authorization Boundary:** A user's photographer assignment must be
    checked against the current event. A global account role named
    `PHOTOGRAPHER` is not used.

### 1.3 Slideshow Duration & Playback Behavior

-   **Requirement Gap:** The original requirement does not fully define
    slide ordering, new-photo priority, or how multiple display screens
    should behave.
-   **Finalized and Current Assumptions:**
    -   Each slide displays for a configurable duration (**default: 6
        seconds** per photo).
    -   Newly approved photos receive priority and should appear at the
        next suitable slide transition without interrupting the photo
        currently being displayed.
    -   When no new photos are waiting, the slideshow continues cycling
        through eligible approved photos belonging to that event.
    -   The slideshow browser polls a lightweight JSON feed every **3
        seconds** and preloads upcoming images.
    -   **Multiple screens have independent playback:** one screen's
        progress must not consume, remove, or advance another screen's
        playback state.
    -   Every display's playback position/state must therefore be
        tracked independently.
    -   **Still to confirm before implementation:** whether all screens
        use the same event-approved photo pool with independent
        positions (recommended MVP approach), or whether the organizer
        can configure a different playlist for each screen. Until
        confirmed, custom per-screen playlists are not treated as a
        finalized requirement.
-   **Why Chosen:** New arrivals receive timely visibility without
    cutting off the current slide. Independent playback prevents one
    display from affecting another. Polling and browser preloading keep
    the display implementation relatively simple and tolerant of venue
    Wi-Fi interruptions.

------------------------------------------------------------------------

## 2. User Roles & Responsibilities

-   **Requirement Gap:** The original role design treated Photographer
    as a global account role, even though photographer access is
    specific to an event.
-   **Finalized Assumption:** The custom `User` model has **two global
    roles**:
    1.  **Visitor (`VISITOR`):** The default account role. A visitor can
        open public event pages, view and download approved event
        photos, and upload photos after authentication and required
        consent. Visitor uploads enter the `PENDING` moderation queue.
    2.  **Moderator / Organizer (`MODERATOR_ORGANIZER`):** Can create
        and manage their own events, configure event settings, review
        visitor uploads for those events, and hide or delete photos
        according to event permissions. Their own uploads are
        automatically approved.
-   **Event-specific photographer assignment:**
    -   An organizer can assign an existing active user to act as a
        photographer for a particular event.
    -   The assigned user remains globally `VISITOR`; no global
        `PHOTOGRAPHER` role is added.
    -   The assignment grants photographer upload privileges only for
        the event to which the user is assigned.
    -   The same account can be a visitor at one event and a
        photographer at another.
    -   Removing an assignment removes photographer privileges for that
        event; it does not delete the user's account or previously
        uploaded photos.
    -   Assigned photographer uploads are automatically approved for
        that event.
-   **Why Chosen:** Global account identity remains stable while
    event-level permissions determine what a user can do at each event.
    This avoids role changes every time a user participates in a
    different capacity.

------------------------------------------------------------------------

## 3. Identifying a Returning Visitor

-   **Requirement Gap:** The requirement asks for returning visitors'
    previous photos to be shown again, but does not define recognition
    or the event scope of replay.
-   **Finalized Assumptions:**
    -   **No facial recognition or biometric scanning** is used.
    -   Returning visitors are recognized through their authenticated
        account, not by display name alone.
    -   A user may enable or disable returning-photo replay through the
        `allow_return_replay` preference.
    -   Replay is **limited to the same event**. When a user returns to
        Event A, only that user's eligible approved photos from Event A
        may be considered for replay.
    -   Photos from Event A must never be replayed in Event B merely
        because the same user participates in both events.
    -   Only photos that are still eligible and have status `APPROVED`
        may be replayed. Hidden, deleted, pending, or expired photos are
        excluded.
    -   Replayed photos must be associated with the event's slideshow
        behavior and must not create duplicate replay entries through
        repeated page visits or requests.
    -   Display name alone is not a reliable identity key because
        multiple people may share the same name.
-   **Why Chosen:** Account-based recognition avoids biometric
    processing and prevents one attendee's photos from being incorrectly
    associated with another person. Same-event replay respects event
    boundaries and avoids unexpected cross-event publication.

------------------------------------------------------------------------

## 4. Privacy, Consent & Public Access Safeguards

-   **Requirement Gap:** Photos of identifiable people may be displayed
    publicly on venue screens and galleries, so the system needs
    explicit consent, access, and takedown rules.
-   **Finalized Assumptions:**
    -   **Required public-display consent:** A user must provide the
        required `consent_public_display` consent before uploading a
        photo for public display. The server must enforce this
        requirement; a browser checkbox alone is not sufficient.
    -   The consent wording must explain that the photo may appear on
        the event slideshow and public event gallery, and that the
        uploader is responsible for having permission to share the image
        and any identifiable people in it.
    -   **Separate replay preference:** `allow_return_replay` controls
        whether the user's eligible approved photos may be replayed when
        that same user returns to the same event. It does not permit
        cross-event replay.
    -   **Public event landing page:** The event landing page is
        publicly accessible.
    -   **Public gallery and downloads:** Approved event photos and
        their permitted downloads are publicly accessible. Public access
        does not include pending, hidden, deleted, or expired photos.
    -   **Authentication boundary:** Uploading photos and using
        account-specific functionality requires an authenticated
        account. Public event-page access does not grant upload
        privileges.
    -   **Data minimization:** Public slideshow and gallery interfaces
        may show the photo and the uploader's public display name, but
        must not expose email addresses, phone numbers, or internal
        database identifiers.
    -   **EXIF/GPS protection:** Server-side image processing removes
        GPS and other sensitive metadata from publicly served image
        files.
    -   **Takedown:** The event organizer can hide or delete published
        photos. A hidden or deleted photo must stop appearing in public
        gallery results and slideshow feeds.
    -   **Retention:** Event photos expire according to the event's
        configured retention period (default: **30 days**). Expired
        photos must no longer be publicly displayed or downloadable.
-   **Why Chosen:** Public event participation and gallery access should
    be simple, while uploads remain tied to an authenticated account and
    explicit consent. Server-side enforcement, metadata removal, and
    takedown controls reduce privacy and moderation risks.

------------------------------------------------------------------------

## 5. Event Lifecycle & Inactive Events

-   **Requirement Gap:** The original requirement includes an
    active/inactive event state but does not specify what visitors can
    do after an event becomes inactive.
-   **Finalized Assumption:** When an event is marked inactive:
    -   Its public event landing page remains accessible.
    -   Its approved-photo gallery remains accessible in read-only mode,
        and approved photos remain downloadable subject to the event's
        retention rules.
    -   New photo uploads are blocked.
    -   The event slideshow stops playback, and its slideshow feed must
        not continue serving photos for active playback.
    -   Event management remains available to the authorized organizer.
    -   Pending, hidden, deleted, and expired photos do not become
        publicly visible merely because the event is inactive.
-   **Why Chosen:** This preserves access to event memories after the
    event ends without allowing new uploads or continued live-screen
    playback.

------------------------------------------------------------------------

## 6. File Validation, Size Limits & Image Processing

-   **Requirement Gap:** The original requirement does not specify
    accepted formats, upload limits, or how uploaded image content is
    validated.
-   **Assumptions:**
    -   **Allowed formats:** `JPEG (.jpg, .jpeg)`, `PNG (.png)`, and
        `WebP (.webp)`. Raw camera formats, videos, executable files,
        and documents are rejected.
    -   **Multi-layer validation:** Check the file extension, treat the
        browser-provided MIME type as untrusted, and validate the actual
        image content and integrity using Pillow. `Image.verify()`
        should be followed by reopening and fully decoding the image
        before processing.
    -   **Size and batch limits:**
        -   Maximum single file size: **10 MB** per image by default,
            configurable per event.
        -   Maximum files per upload batch: **5 images** by default,
            configurable per event.
        -   Enforce limits on the server using the actual uploaded byte
            size and file count.
    -   **Image safety:** Apply reasonable image-dimension and
        decompression-bomb safeguards before processing untrusted
        uploads.
    -   **Orientation and metadata:** Correct image orientation before
        re-encoding, then remove EXIF/GPS metadata from the publicly
        served output.
    -   **Storage names:** Use UUID-based filenames to avoid filename
        collisions and avoid trusting user-supplied filenames as storage
        paths.
    -   **Image variants:** The implementation may create an optimized
        display image and thumbnail if required by the final
        storage/performance design. The exact storage strategy must
        remain consistent with `DEVELOPMENT.md` and `ARCHITECTURE.md`;
        this document does not independently require three permanent
        copies.
-   **Why Chosen:** Smartphone images can be large, and file extensions
    or browser MIME types can be spoofed. Server-side content
    validation, size enforcement, safe image processing, and unique
    filenames reduce upload and storage risks.

------------------------------------------------------------------------

## 7. Concurrency & Multiple Displays

-   **Requirement Gap:** Many visitors may upload at once, and multiple
    slideshow screens may be connected to the same event.
-   **Assumptions:**
    -   **Concurrent uploads:** Each upload request is processed
        independently. UUID filenames prevent separate uploads from
        overwriting each other's files.
    -   **Atomic approval and queueing:** When a photo becomes
        `APPROVED`, its corresponding slideshow availability/queue
        record must be created consistently with the photo status
        change. Database operations that must succeed together should
        use `transaction.atomic()`.
    -   **Only approved photos:** Slideshow feeds return only photos
        that are approved, not expired, and still eligible for public
        display.
    -   **Independent display state:** Each slideshow screen maintains
        its own playback progress. A screen must not destructively
        consume a shared queue item in a way that prevents another
        screen from displaying that photo.
    -   **Event isolation:** A display feed must be scoped to its event.
        Photos from another event must never appear in that feed.
    -   **Fairness:** When several contributors upload or receive
        approval in a short period, the playback strategy should avoid
        allowing one uploader to monopolize the slideshow. The precise
        scheduling algorithm should be selected during implementation
        and documented in `DEVELOPMENT.md`.
    -   **Network resilience:** The display uses lightweight polling and
        image preloading. Upload progress and retry feedback should not
        cause successfully uploaded files to be submitted again
        unintentionally.
-   **Why Chosen:** The database remains the source of truth for photo
    approval and event association. Independent playback state prevents
    screens from interfering with one another, while event scoping and
    fair scheduling support reliable live-event operation.

------------------------------------------------------------------------

## 8. Shared Templates & Dashboard Assumptions

-   **Requirement Gap:** The project needs a shared visual foundation
    while keeping dashboards and event-specific pages organized by
    responsibility.
-   **Finalized Assumptions:**
    -   A project-level `templates/` directory contains the shared
        `base.html` and global dashboard templates.
    -   App-specific templates remain inside their respective app
        template directories, such as `accounts/templates/accounts/`,
        `events/templates/events/`, `photos/templates/photos/`, and
        `slideshow/templates/slideshow/`.
    -   App pages extend the shared base template where appropriate.
    -   The shared base provides the common document structure, resource
        loading, and template blocks. It does not force a universal
        header or footer onto every page.
    -   Header, footer, and navigation sections are included only on
        pages that need them.
    -   Dashboard navigation and available actions depend on the user's
        global role and event-specific assignments/ownership.
    -   A visitor who is assigned as a photographer for an event remains
        a visitor globally, but should see the relevant photographer
        actions for that event.
    -   The full-screen slideshow uses a minimal display layout and
        should not inherit dashboard navigation or other unnecessary
        dashboard interface elements.
-   **Why Chosen:** A shared base reduces duplication without forcing
    every screen to use the same layout. Event-specific permissions can
    be reflected in navigation while still being enforced by server-side
    authorization checks.

------------------------------------------------------------------------

## 9. Technical Stack Assumptions

-   **Backend and frontend:** Django with server-rendered templates,
    standard models and views, HTML5, CSS3, Bootstrap 5 (or another
    styling choice confirmed for implementation), and lightweight
    vanilla JavaScript for upload feedback and slideshow polling.
-   **Authentication and user model:** Custom `User` based on
    `AbstractBaseUser`, with `phone_number` as `USERNAME_FIELD` and a
    custom user manager in `accounts/manager.py`. The finalized global
    roles are `VISITOR` and `MODERATOR_ORGANIZER`. Photographer
    privileges are event-specific.
-   **Database:** SQLite for local development and PostgreSQL for
    production.
-   **Image processing:** Pillow for image integrity checks, orientation
    correction, metadata removal, and any required image resizing.
-   **File storage:** Local media storage for development; production
    storage must be selected and configured before deployment.
-   **Forms approach:** Use standard Django views and HTML forms as
    currently scoped; do not introduce a `forms.py` layer or custom
    model validator classes unless the implementation requirements are
    deliberately revised.
-   **Permissions:** Dashboard visibility is not a security boundary.
    Every event, upload, moderation, gallery, download, and slideshow
    action must enforce its access rules on the server.
-   **Why Chosen:** A unified Django application keeps account, event,
    photo, and slideshow workflows in one maintainable codebase and
    avoids unnecessary frontend/backend separation for the initial
    version.

------------------------------------------------------------------------

## 10. Decisions That Must Be Confirmed Before Implementation

The following point is not yet finalized and must not be treated as a
settled requirement:

1.  **Per-screen slideshow playlists:** Should every display
    independently advance through the same event-approved photo pool
    using its own playback position (recommended MVP approach), or
    should organizers be able to configure a different playlist for each
    display?

All other decisions explicitly marked **Finalized** above reflect the
current agreed project requirements.
