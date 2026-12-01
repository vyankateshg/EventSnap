# ASSUMPTIONS.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform  
**Document Purpose:** Documents every requirement gap, architectural boundary, user role, privacy control, and technical decision assumed during design and implementation, along with the rationale for each choice.

---

## 1. Core Requirement Interpretation & Scope Boundaries

### 1.1 Single-Event & Multi-Event Operational Scope
* **Requirement Gap:** The prompt describes visitors submitting their name and photos for display on a smart TV or computer screen, without specifying whether the system manages one event or multiple organizations/events.
* **Assumption:** The core application is scoped around **event-scoped sessions** (supporting one active event out of the box, with database support for multiple events managed by an organizer). Visitors access the upload page via a shared event URL or venue QR code, while the display screen opens a dedicated event slideshow URL.
* **Why Chosen:** Keeps the first release lean and buildable on a tight timeline while preventing photos from separate events from leaking onto the wrong venue display.

### 1.2 "As Soon As an Upload Completes" vs. Public Display Moderation
* **Requirement Gap:** The prompt states that photos should play on the slideshow as soon as an upload completes, which conflicts in real public venues with the need to prevent inappropriate or accidental uploads on a public TV.
* **Assumption:** The system supports **configurable event publishing modes**:
  1. **Instant Auto-Publish Mode (Default for trusted/small venues):** Validated uploads enter the live slideshow queue immediately upon completion, while organizers retain one-click hide/delete control.
  2. **Moderated Queue Mode (Recommended for open public events):** Uploads enter a `pending` state and appear on the slideshow immediately after organizer approval.
* **Why Chosen:** Satisfies the literal "as soon as an upload completes" behavior for demos and trusted gatherings while giving organizers a realistic safety switch for open public events.

### 1.3 Slideshow Duration & Playback Behavior
* **Requirement Gap:** "Plays in a slideshow for a specific duration" does not specify slide timing, ordering, or whether new photos interrupt the current slide.
* **Assumption:**
  * Each slide displays for a configurable duration (**default: 6 seconds** per photo).
  * Newly eligible photos are placed into a **priority "new arrivals" queue** so they appear on the very next slide transition rather than waiting at the end of a long loop.
  * When no new photos are arriving, the slideshow cycles continuously through approved event photos (plus eligible returning-visitor history) in reverse-chronological / weighted rotation.
  * The slideshow client polls a lightweight JSON feed every **3 seconds** (with local browser image preloading) instead of requiring complex WebSocket infrastructure.
* **Why Chosen:** Gives uploaders near-instant gratification on the big screen without jarring mid-slide cutoffs, and polling + preloading survives unstable venue Wi-Fi far better than persistent socket connections.

---

## 2. User Roles & Responsibilities

* **Requirement Gap:** The prompt mentions only "each visitor" and implies someone operates the display/system.
* **Assumption:** Three clear roles are defined:
  1. **Visitor (Attendee):** Scans the event QR code or opens the link, enters their name and identifier, grants consent, uploads photos, and views/downloads permitted event photos.
  2. **Event Organizer / Moderator:** Creates/configures the event (slide duration, moderation mode, file limits, retention period), monitors incoming uploads, hides/removes inappropriate photos, and launches the slideshow display URL.
  3. **Display Client (Public Screen Mode):** A read-only, full-screen browser view opened on a smart TV or venue computer—requires no visitor login and exposes no personal contact details.
* **Why Chosen:** Separates public display hardware from administrative controls and keeps visitor onboarding friction as low as possible.

---

## 3. Identifying a Returning Visitor

* **Requirement Gap:** The prompt requires playing a returning visitor's previous photos without specifying how returning visitors are recognized across devices or visits.
* **Assumption:**
  * **No facial recognition / biometric scanning** is used.
  * Each visitor is identified using a **combination of Display Name + verified Email Address or Mobile Number**, paired with a persistent browser session/cookie (`visitor_token`) for seamless same-device convenience.
  * On a return visit (same event or a subsequent visit using the same email/phone), the system matches their existing visitor record, retrieves their previously uploaded, non-deleted photos, and re-queues eligible past photos into the active slideshow alongside their new uploads.
  * Relying on **name alone** was explicitly rejected because common names (e.g., "Rahul", "Priya") would cause collisions and show another person's photos.
* **Why Chosen:** Provides accurate, deterministic returning-visitor recognition without privacy-invasive biometrics or heavy password flows.

---

## 4. Privacy, Consent & Public Display Safeguards

* **Requirement Gap:** Photos of identifiable people are shown publicly on a smart TV/monitor, requiring explicit privacy and consent rules.
* **Assumption:**
  * **Mandatory Explicit Consent Checkbox:** Before the upload button is enabled, the visitor must check an explicit consent confirmation stating:
    1. They have permission to share the uploaded image(s) and permission from identifiable people in the photo.
    2. They consent to public display on the venue slideshow and event gallery.
  * **Separate Opt-In for Returning-Visit / Cross-Event Replay:** Visitors can choose whether their approved photos may be replayed on future return visits (enabled by default upon explicit consent, revocable at any time).
  * **Data Minimization on Display:** The public slideshow displays **only the photo and the visitor's first/display name** (optional toggle)—email addresses, phone numbers, and internal IDs are never exposed publicly.
  * **EXIF & GPS Metadata Stripping:** Upon upload, server-side image processing (`Pillow`) strips GPS coordinates and sensitive camera EXIF metadata before storing display copies.
  * **Takedown & Retention Policy:** Organizers can immediately remove any photo from the slideshow and gallery, and event galleries automatically expire/archive after a configurable retention period (default: **30 days**).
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
    * **Thumbnail Version:** Resized to **400px** for fast grid browsing and organizer moderation.
* **Why Chosen:** Modern smartphone photos easily reach 5–8 MB; a 10 MB cap accommodates genuine phone photos without allowing oversized uploads to exhaust server storage or stall TV playback.

---

## 6. Concurrency: What Happens When Several People Upload at Once

* **Requirement Gap:** At a live event, dozens of visitors may scan the QR code and upload simultaneously right after an announcement or activity.
* **Assumption:**
  * **Stateless Concurrent HTTP Uploads:** Each upload request is processed independently with unique UUID filenames (`uuid4`) so concurrent uploads never overwrite one another or collide on disk.
  * **Atomic Database Queueing:** Photo records and slideshow queue entries are committed atomically in the database, ensuring every completed upload is safely ordered by timestamp without race conditions.
  * **Decoupled Display Playback:** The smart TV slideshow never blocks on incoming upload connections. Instead, it reads only **already-completed, validated** records via lightweight polling, smoothly advancing every 6 seconds regardless of how many uploads are currently in flight.
  * **Fair Queue Interleaving (Anti-Flooding):** If multiple visitors upload batches simultaneously, the slideshow interleaves photos across contributors (round-robin by visitor) rather than playing 15 photos from one person before showing anyone else's.
  * **Graceful Client Feedback:** If network congestion occurs on venue Wi-Fi, the upload interface shows per-file upload progress and clear retry states without losing already-uploaded photos in the batch.
* **Why Chosen:** Guarantees stability under bursty event traffic, prevents one user from monopolizing the TV screen, and keeps the slideshow smooth even during peak upload spikes.

---

## 7. Technical Stack Assumptions (Rapid Delivery)

* **Backend & Frontend:** Django (Python) with server-rendered templates + Bootstrap/Tailwind CSS and lightweight vanilla JavaScript (fetch polling for the slideshow and multi-file upload progress).
* **Image Processing:** `Pillow` for image verification, EXIF/GPS stripping, and thumbnail/slideshow resizing.
* **Database:** SQLite for local development; PostgreSQL for deployment.
* **Why Chosen:** A unified Django codebase eliminates separate frontend/backend deployment overhead, provides built-in authentication and organizer moderation tools out of the box, and handles multipart image uploads reliably within a short development timeline.
### 1.2 Upload Publishing & Hybrid Approval Workflow
* **Requirement Gap:** The prompt states that photos should play on the slideshow as soon as an upload completes, without distinguishing between trusted event photographers and open public visitors.
* **Assumption:** The system enforces a **role-based hybrid approval workflow**:
  1. **Authorized Photographer Uploads (Auto-Approved):** Photos uploaded by verified event photographers bypass manual review after passing automated file validation and EXIF stripping. They are marked `APPROVED` immediately and enter the live slideshow queue right away.
  2. **Visitor Uploads (Moderator Review Required):** Photos uploaded by general event visitors pass automated validation and EXIF stripping, then enter a `PENDING` review queue. Once a moderator/organizer clicks **Approve**, the photo moves to `APPROVED` and plays on the slideshow immediately.
* **Why Chosen:** Ensures instant live playback for trusted photographers while protecting the public TV/home screen from accidental, off-topic, or inappropriate visitor uploads.

---

## 2. User Roles & Responsibilities

* **Requirement Gap:** The prompt mentions only "each visitor" and implies someone operates the display and review workflow.
* **Assumption:** Four distinct roles are defined:
  1. **Visitor (Attendee):** Scans the event QR code or opens the link, enters their name and identifier, grants consent, uploads photos (which enter the review queue), and views/downloads permitted event photos.
  2. **Photographer:** Authorized contributor for the event whose validated uploads are automatically approved (`APPROVED`) and queued directly for the live slideshow and gallery.
  3. **Photo Moderator / Event Organizer:** Reviews `PENDING` visitor uploads in the moderation queue (`Approve` or `Reject/Hide`), manages event settings (slide duration, file/batch limits, retention period), and can remove any published photo at any time.
  4. **Display Client (Public Screen Mode):** A read-only, full-screen browser view opened on a smart TV or venue computer—requires no login and exposes no personal contact details.
* **Why Chosen:** Separates trusted media contributors from open crowd uploads and gives a dedicated human reviewer control over what appears on public screens.