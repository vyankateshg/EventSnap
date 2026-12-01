EventSnap – Interactive Event Photo Upload & Live Slideshow Platform

EventSnap is a Django web application where event visitors and authorized photographers upload photos for display on a slideshow screen, with hybrid approval (photographer uploads auto-approved; visitor uploads reviewed by a moderator), multi-event support, and returning-user photo replay.

What the App Does

Multi-Event & Account Flow: Supports multiple events managed by organizers and attended by returning visitors or photographers using a custom AbstractBaseUser model with phone_number as USERNAME_FIELD and CustomUserManager in manager.py (without facial recognition).

Hybrid Photo Upload & Approval: Validates image uploads (JPEG, PNG, WebP, up to 10 MB per file and 5 files per batch), strips EXIF/GPS metadata, auto-approves (APPROVED) authorized photographer uploads, and routes visitor uploads into a PENDING moderation queue.

Live Venue Slideshow: Displays approved photos on a smart TV or computer browser for a configurable slide duration (default 6 seconds), prioritizing new arrivals and eligible returning-user history via lightweight polling and browser image preloading.

Privacy & Moderation Controls: Requires explicit public-display consent, exposes only display names on the public screen (never phone numbers or emails), and lets moderators/organizers approve, reject/hide, or delete photos.

Tech Stack

Backend & Web Framework: Python 3.12+ and Django (standard models, views, and templates + lightweight vanilla JS polling for live slideshow updates; no Django forms.py or PermissionsMixin)

Image Processing: Pillow (format/integrity validation, EXIF/GPS stripping, UUID file storage)

Frontend Styling: Bootstrap 5 or Tailwind CSS + HTML5/CSS3

Database: SQLite (local development) / PostgreSQL (production deployment)

User Roles

Visitor (Attendee): Opens the event link or QR code, uses/creates their visitor account details (full name and phone/email), checks required public-display consent, uploads photos (entering the PENDING review queue), and views/downloads permitted event photos.

Photographer: Authorized event contributor whose validated uploads are automatically approved (APPROVED) and enter the live slideshow queue right away.

Photo Moderator / Event Organizer: Reviews PENDING visitor uploads (Approve or Reject/Hide), configures event settings (slide duration, file/batch limits, retention period), and hides/deletes any published photo at any time.

Setup and Run Instructions

1. Clone the Repository and Enter the Project Directory

git clone <your-repository-url>
cd eventsnap


2. Create and Activate a Virtual Environment

Windows (PowerShell):

python -m venv .venv
.\.venv\Scripts\Activate.ps1


macOS / Linux:

python3 -m venv .venv
source .venv/bin/activate


3. Install Dependencies

python -m pip install --upgrade pip
python -m pip install -r requirements.txt


(Ensure Django and Pillow are included in requirements.txt.)

4. Configure Environment & Apply Migrations

python -m manage makemigrations
python -m manage migrate


5. Create an Organizer / Superuser Account (Optional)

python -m manage createsuperuser


6. Start the Development Server

python -m manage runserver


7. Open the App in Your Browser

Event / Upload View: http://127.0.0.1:8000/ (or /e/<slug>/)

Live Slideshow Display View: http://127.0.0.1:8000/e/<slug>/slideshow/ (or your configured event slideshow route)

Admin / Moderation View: http://127.0.0.1:8000/admin/

Note: On Windows environments where .exe launchers in virtual environments are restricted by application control, run python -m pip and python -m manage directly using your configured Python runtime.

Deployed Link

Status: Not yet deployed (currently in local/build stage). Once hosted, add the live URL here:

Live Demo URL: Pending deployment

Documentation: See ASSUMPTIONS.md, ARCHITECTURE.md, DEVELOPMENT.md, and AI_LOG.md for full project details.