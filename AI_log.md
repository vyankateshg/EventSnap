# AI_LOG.md

**Project:** EventSnap – Interactive Event Photo Upload & Live Slideshow Platform  
**Purpose:** Tracks key AI prompts and interactions during planning, documentation, and development—including places where AI suggestions or assumptions needed correction, how they were caught, and how they were resolved. Updated incrementally as development progresses.

---

## Logged Interactions

### 1. Project Idea & Requirement Feasibility Review
* **Summary of Prompt:** Shared the EventSnap discovery document and asked for a review of real-world usefulness and whether the requirements realistically support viewing and getting event photos.
* **AI Output & Value:** Confirmed the real-world value for multi-contributor events (tech fests, gatherings) and flagged practical caveats: most attendees browse/download rather than upload, wide MVP scope needs trimming, and finding "my photos" without facial recognition requires strong album/filter/download workflows.
* **Status:** Accepted as baseline product guidance.

### 2. Tech Stack Selection Under Time Constraints (Django vs. React)
* **Summary of Prompt:** Asked whether to choose Django or React when development time is limited.
* **AI Output & Value:** Recommended a single unified Django app (Django templates + Bootstrap/Tailwind + lightweight JS polling + `Pillow`) rather than splitting into a React frontend + backend API, saving setup and integration time.
* **Status:** Adopted for rapid build.

### 3. Drafting `ASSUMPTIONS.md` Against Explicit Requirements
* **Summary of Prompt:** Requested `ASSUMPTIONS.md` covering roles, scope, returning-visitor identification, privacy/consent, file validation/size limits, and concurrent uploads.
* **AI Output & Value:** Produced a structured `ASSUMPTIONS.md` with concrete defaults (e.g., 10 MB max file size, 5-file batch limit, 6-second slide duration, EXIF/GPS stripping, visitor email/phone + session token instead of facial recognition).
* **Correction / Refinement #1 (Literal "Immediate Upload" vs. Real Venue Risk):**
  * *Where the AI needed adjustment:* A naive reading of "as soon as an upload completes, the photo plays in a slideshow" would push raw or unmoderated uploads straight to a public screen with no guardrails.
  * *How it was noticed:* Reviewing real public-display risks (inappropriate/accidental uploads, queue flooding, and spotty Wi-Fi) against the literal prompt wording.
  * *How it was fixed:* Defined configurable publishing modes (instant auto-publish for trusted/small setups vs. moderation queue for open public events), priority next-slide queueing, and round-robin/interleaved playback so single-batch uploads do not monopolize the display.

### 4. Drafting `README.md`
* **Summary of Prompt:** Requested `README.md` with app overview, tech stack, setup/run instructions, and deployment link status.
* **AI Output & Value:** Created `README.md` including virtual environment setup, `python -m manage` usage notes, route entry points, and current pre-deployment status.
* **Status:** Ready to update with the live URL once deployed.

### 5. Drafting `ARCHITECTURE.md`
* **Summary of Prompt:** Requested `ARCHITECTURE.md` with stack reasons, data model, and at least one diagram.
* **AI Output & Value:** Created `ARCHITECTURE.md` with a stack-rationale table, ASCII component and data-flow diagrams, and models (`Event`, `Visitor`, `Photo`, `SlideshowQueueItem`).
* **Correction / Refinement #2 (Real-Time Slideshow Transport: WebSockets vs. Polling):**
  * *Where the AI/initial discovery note leaned toward real-time push/WebSockets:* Earlier discovery text mentioned WebSockets/Django Channels for live slideshow updates.
  * *How it was noticed:* Under a tight build timeline and unreliable event-venue Wi-Fi, WebSocket infrastructure adds complexity and reconnection edge cases without improving basic slideshow reliability.
  * *How it was fixed:* Standardized `ARCHITECTURE.md` and `ASSUMPTIONS.md` on lightweight `fetch()` polling (every 3 seconds) paired with browser image preloading and slide-duration timing.

### 6. Project Naming Check
* **Summary of Prompt:** Asked what the final name of the project would be.
* **AI Output & Value:** Confirmed **EventSnap** as the primary name across all docs, with optional display-focused variants (**EventSnap Live**, **SnapWall**, **LiveFrame**, **CrowdSnap**) if a separate sub-brand is desired.
* **Status:** Confirmed **EventSnap**.

---
### 7. Removing Django App Count & User-Related Work from `ARCHITECTURE.md`
* **Summary of Prompt:** Asked to update `ARCHITECTURE.md` with the number of Django apps, user roles, modules/sub-modules, and app responsibilities while keeping complexity low and retaining all features from `ASSUMPTIONS.md`.
* **AI Output & Value:** Produced an updated `ARCHITECTURE.md` version that broke down 3 Django apps (`events`, `photos`, `slideshow`), user roles, and modules/sub-modules.
* **Correction / Refinement #3 (Over-Specifying App Count & User-Related Sections in Architecture):**
  * *Where the AI went wrong:* Added explicit Django app count and user-role / user-workflow breakdowns into `ARCHITECTURE.md` even though the project needs a leaner architecture focused on stack choice, data model, and system diagrams rather than user-related work and app-count decomposition.
  * *How it was noticed:* You flagged that the architecture should not include the number of apps or user-related work (`"ai don't add the no. of app and user related work in artichecture"`).
  * *How it was fixed:* Keep `ARCHITECTURE.md` focused on the core technical stack and rationale, data model, and architecture/data-flow diagrams without app-count splits or user-role/user-module sections, while keeping visitor/consent/returning-visitor rules documented in `ASSUMPTIONS.md`.

## Upcoming Log Slots (To Be Updated During Development)

* **Interaction 7:** *(Add when implementing models, migrations, and upload validation in Django)*
* **Interaction 8:** *(Add when testing returning-visitor matching and EXIF stripping)*
* **Interaction 9:** *(Add when testing concurrent uploads and TV slideshow polling)*
* **Interaction 10:** *(Add when deploying and verifying end-to-end behavior)*

### 8. Refining Photo Approval Rules (Photographer Auto-Approval vs. Visitor Review)
* **Summary of Prompt:** Clarified that photos uploaded by photographers should be automatically approved, while photos uploaded by visitors must be reviewed before appearing on the home screen or TV display.
* **AI Output & Value:** Initially proposed an event-level toggle where either all uploads auto-published or all uploads waited in a manual queue, then suggested a single moderator role without splitting contributor trust levels.
* **Correction / Refinement #4 (Single Global Approval Mode vs. Contributor-Based Hybrid Approval):**
  * *Where the AI needed adjustment:* Treated all uploaders identically under a single auto-publish or manual-review switch instead of distinguishing trusted photographers from general visitors.
  * *How it was noticed:* You clarified that a human reviewer is needed specifically for visitor uploads, whereas photographer uploads should publish automatically.
  * *How it was fixed:* Updated `ASSUMPTIONS.md` with four roles (`Visitor`, `Photographer`, `Photo Moderator / Organizer`, `Display Client`) and a hybrid rule where photographer uploads set `status = APPROVED` immediately while visitor uploads enter `status = PENDING` until approved by a moderator.
  
  ## Entry to Add to `AI_LOG.md`

```markdown
### 9. Fixing Data Model & Role Scope in `ARCHITECTURE.md` (`AbstractBaseUser` + `manager.py` and Exact 3 Roles)
* **Summary of Prompt:** Pointed out that a single user can attend multiple events (so a single event should not be stored on the user account), questioned using a separate `Visitor` model instead of `AbstractBaseUser` with `manager.py`, and specified focusing strictly on three user roles (`Visitor (Attendee)`, `Photographer`, `Photo Moderator / Event Organizer`) with no extra roles.
* **AI Output & Value:** Acknowledged the modeling/scope errors and updated `ARCHITECTURE.md` to use a unified `User` model (`AbstractBaseUser` + `PermissionsMixin` with `UserManager` in `manager.py`), remove the separate `Visitor` model and single-event user coupling, and restrict roles strictly to the three specified roles.
* **Correction / Refinement #5 (Separate `Visitor` Model & Extra Fourth Role):**
  * *Where the AI went wrong:* Introduced a separate `Visitor` model with `visitor_token` fields instead of a custom `User` (`AbstractBaseUser` + `manager.py`) model shared across roles and multi-event participation, and included an extra fourth `Display Client` role.
  * *How it was noticed:* You questioned why a `Visitor` model's fields were listed when that model does not exist in your `AbstractBaseUser` + `manager.py` design, why an event would be tied to a single user account across multiple events, and restated the exact three roles ("no more no less").
  * *How it was fixed:* Replaced `Visitor` in `ARCHITECTURE.md` with `User` (`AbstractBaseUser` + `UserManager` in `manager.py`), linked multi-event participation through `Event` and `Photo` (`uploader` FK to `User`), and narrowed Section 3 strictly to `Visitor (Attendee)`, `Photographer`, and `Photo Moderator / Event Organizer`.



  ### 10. Over-Complicating `User` Auth & Image Storage Instead of `AbstractBaseUser` + `manager.py` and Single Image Handling
* **Summary of Prompt:** Requested updating `ARCHITECTURE.md` to use `AbstractBaseUser` (without `PermissionsMixin`), `phone_number` as `USERNAME_FIELD`, `CustomUserManager` in `manager.py` (`objects = CustomUserManager()`), no custom validators in `models.py`, no Django `forms.py` (using normal model, view, and template handling), and questioned storing three separate image fields (`original_file`, `display_file`, `thumbnail_file`) instead of a single image field handled directly by the developer.
* **AI Output & Value:** Explained why a single `ImageField` with view/template/helper sizing works cleanly and updated `ARCHITECTURE.md` to match the `AbstractBaseUser` + `manager.py` setup, single `image` field on `Photo`, and standard view/template workflow without `PermissionsMixin`, custom `models.py` validators, or `forms.py`.
* **Correction / Refinement #6 (`PermissionsMixin` / Extra Form-Validator Assumptions & Multi-File Image Fields):**
  * *Where the AI went wrong:* Included `PermissionsMixin` and assumed multi-variant `ImageField` columns (`original_file`, `display_file`, `thumbnail_file`) on `Photo` by default rather than sticking strictly to `AbstractBaseUser` + `CustomUserManager` (`manager.py`) and a single `image` field managed through normal views, templates, and custom helper logic.
  * *How it was noticed:* You explicitly ruled out `PermissionsMixin`, custom validators in `models.py`, and Django `forms.py` in favor of normal model/view/template code, and asked why three image fields were proposed when one image field can be handled directly.
  * *How it was fixed:* Updated `ARCHITECTURE.md` (v1.4) to specify `AbstractBaseUser` without `PermissionsMixin`, `phone_number` as `USERNAME_FIELD`, `CustomUserManager` in `manager.py` with `objects = CustomUserManager()`, no custom `models.py` validators or `forms.py`, and a single `image` field on `Photo` with developer-controlled sizing/display.