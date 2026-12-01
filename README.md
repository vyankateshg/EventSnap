EventSnap – Interactive Event Photo Upload & Live Slideshow Platform

EventSnap is a web application where event visitors enter their name and upload photos to a live slideshow displayed on a smart TV or computer screen. When a visitor returns, the slideshow also includes their eligible previous photos alongside new uploads.

---

## What the App Does

* **Visitor Photo Upload:** Visitors enter their name (and contact/session identifier for return recognition), confirm public display and privacy consent, and upload photos (`JPEG`, `PNG`, `WebP`).
* **Live Venue Slideshow:** Displays uploaded/approved photos on a smart TV or computer browser for a configurable slide duration, prioritizing new arrivals while cycling continuously through active and returning-visitor photos.
* **Returning Visitor Recognition:** Recognizes returning visitors via their visitor profile/identifier and session token (without facial recognition) so their eligible past photos can appear again on return visits.
* **Organizer & Privacy Controls:** Validates file types, sizes, and batch limits, strips sensitive EXIF/GPS metadata on the server, and supports organizer moderation/removal controls.

---

## Tech Stack

* **Backend & Web Framework:** Python 3.12+ and Django (server-rendered templates + lightweight vanilla JavaScript polling for live slideshow updates)
* **Image Processing:** `Pillow` (format/integrity validation, EXIF/GPS stripping, resizing for slideshow/thumbnails)
* **Frontend Styling:** Bootstrap 5 or Tailwind CSS + HTML5/CSS3
* **Database:** SQLite (local development) / PostgreSQL (production deployment)

---
3. User Roles
Visitor (Attendee): Opens the event link or QR code, enters their display name and email/phone, checks required public-display consent, uploads photos (entering the review queue), and views/downloads permitted event photos.

Photographer: Authorized event contributor whose validated uploads are automatically approved (APPROVED) and enter the live slideshow queue right away.

Photo Moderator / Event Organizer: Reviews PENDING visitor uploads (Approve or Reject/Hide), configures event settings (slide duration, file/batch limits, retention period), and hides/deletes any published photo at any time.

## Setup and Run Instructions

### 1. Clone the Repository and Enter the Project Directory
```bash
git clone <your-repository-url>
cd eventsnap
2. Create and Activate a Virtual Environment
Windows (PowerShell):

PowerShell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
macOS / Linux:

Bash
python3 -m venv .venv
source .venv/bin/activate
3. Install Dependencies
Bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
(Ensure Django and Pillow are included in requirements.txt.)

4. Configure Environment & Apply Migrations
Bash
python -m manage makemigrations
python -m manage migrate
5. Create an Organizer / Admin Account (Optional)
Bash
python -m manage createsuperuser
6. Start the Development Server
Bash
python -m manage runserver
7. Open the App in Your Browser
Upload / Visitor View: http://127.0.0.1:8000/

Live Slideshow Display View: http://127.0.0.1:8000/slideshow/ (or your configured event slideshow route)

Admin / Moderation View: http://127.0.0.1:8000/admin/

(Note: On Windows environments where .exe launchers in virtual environments are restricted by application control, run python -m pip and python -m manage directly using your configured Python runtime.)


Deployed Link
Status: Not yet deployed (currently in local/build stage). Once hosted, add the live URL here:

Live Demo URL: Pending deployment

Documentation: See ASSUMPTIONS.md for all assumed requirements, roles, privacy rules, and concurrency decisions.
