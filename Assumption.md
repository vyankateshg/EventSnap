# ASSUMPTIONS.md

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
* **Why Chosen:** A unified Django codebase eliminates separate frontend/backend deployment overhead, keeps user roles and multi-event participation clean, and handles multipart image uploads reliably within a short development timeline.