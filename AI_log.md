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
### Prompts  ###
## prompt 1 ##
You are a Senior Django Full-Stack Developer with 10+ years of experience, senior-level knowledge of Bootstrap 5, and a background in system design at product-based companies.

**Project Context:**\
Use the following documentation to understand the project requirements and architecture:

**Task:**\
Develop the complete code for the `accounts` app, focusing strictly on user-related features:

1. **Models & Managers:** Use `AbstractBaseUser` for the user model. Include `phone_number` as the `USERNAME_FIELD`, along with [list any other fields like `email`, `full_name`]. Create a `manager.py` with a `CustomUserManager` class overriding `create_user` and `create_superuser`. Ensure `objects = CustomUserManager()` is explicitly defined in `models.py`. Do not add custom validator classes in `models.py`.
2. **Views :** Create views for Registration, Login, Logout, and Update Profile. Include proper backend validation for fields and passwords, alongside clean error handling.
3. **Templates:** Create responsive Bootstrap 5 templates for all views with proper frontend validation.
4. **Configuration:** Do not write the full `settings.py` file; instead, provide a clear checklist of what I need to add or update in `settings.py` and the main `urls.py` to make this app work.

**Scope:**\
Work *only* on the `accounts` app. Do not generate code for any other apps or attempt to build the rest of the project in this response.

**Expected Output:**\
Production-ready, well-commented code organized clearly by file name (`models.py`, `manager.py`, `views.py`, `urls.py`, and HTML templates).

## prompt 2 ##

let's start building the photos App — Single-Image Upload, EXIF Stripping & Hybrid Approval

Task:

1 Link event (ForeignKey -> Event) and uploader (ForeignKey -> User), plus a single image (ImageField using UUID file paths), file_size_bytes, mime_type, status (PENDING, APPROVED, HIDDEN, DELETED), uploaded_at, and expires_at (no custom validator classes in models.py).



2 Build Upload View & Image Processing Helper (No forms.py):\
\
In the upload view (request.FILES.getlist("images")), enforce event.max_batch_size (default 5) and event.max_file_size_mb (default 10 mb or other size is suitable for our project ), and&#x20;

require consent_public_display to be checked if user wants to display the image in public display.

2.1\
Validate file extension (.jpg, .jpeg, .png, .webp), MIME type, and run Pillow Image.verify() to reject corrupt or renamed files.

2.2&#x20;

&#x20;the single image file under a UUID filename (plus an optional resize helper if needed for display). and read development.md for working with meta data of the img&#x20;



- 3 Enforce Hybrid Approval Rules (main)&#x20;

{development.md file is not updated as we have changed the user.role (removed PHOTOGRAPHER due to we have chosen the event based photographer ) so work as the prompt not development.md for the approval rules ok}

&#x20;

if the user is allocated as the photographer of that particular event, the set status = "APPROVED" immediately after processing.&#x20;

else  set status = "PENDING" so a MODERATOR_ORGANIZER reviews it first. and approve or reject it for public display&#x20;

4 Moderation Queue & Takedown Views:&#x20;

Build views and templates (photos/templates/photos/) for MODERATOR_ORGANIZER users to review PENDING visitor uploads (Approve or Reject/Hide), hide/delete any published photo, and clean up expired photos past retention_days


## prompt 3 ##

you did it wrong i am sending you an demo of implementing the manager.py approach from django.db import models
# Create your models here.

from django.contrib.auth.models import AbstractUser
from django.db import models
from .manager import CustomUserManager


class User(AbstractUser):

    username = None  # We don't need username anymore

    phone = models.CharField(
        max_length=15,
        unique=True,
        error_messages={
            "unique": "A user with this phone number already exists."
        }
    )

    ROLE_CHOICES = [
        ("Admin", "Admin"),
        ("Customer", "Customer"),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="Customer"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Use phone as the authentication field
    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []

    # Custom user manager
    objects = CustomUserManager()

    def __str__(self):
        return f"{self.phone} ({self.role})"

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout

from .models import User


# =========================
# CUSTOMER REGISTRATION
# =========================

def register_page(request):

    if request.method == "POST":

        phone = request.POST.get("phone", "").strip()
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")

        if not phone or not password:
            messages.error(request, "Phone number and password are required.")
            return redirect("register_page")

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect("register_page")

        if User.objects.filter(phone=phone).exists():
            messages.error(request, "This phone number is already registered.")
            return redirect("register_page")

        user = User.objects.create_user(
            phone=phone,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role="Customer"
        )

        messages.success(request, "Registration successful! Please login.")
        return redirect("login_page")

    return render(request, "accounts/register.html")


# =========================
# CUSTOMER LOGIN
# =========================
def _is_admin(user):
    if user.is_superuser:
        return True
    role = getattr(user, "role", "")
    return isinstance(role, str) and role.strip().lower() in {"admin", "administrator"}


def login_page(request):
    if request.user.is_authenticated:
        if _is_admin(request.user):
            return redirect("admin_dashboard")
        return redirect("customer_dashboard")

    if request.method == "POST":
        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password")

        user = authenticate(
            request,
            phone=phone,
            password=password
        )

        if user is not None:
            auth_login(request, user)

            messages.success(
                request,
                "Welcome back! You have logged in successfully."
            )

            # If the customer scanned a QR code before logging in, send them back to claim it
            pending_token = request.session.get("pending_qr_token")
            if pending_token and not _is_admin(user):
                return redirect("claim_qr")

            # Role-based dashboard redirect
            if _is_admin(user):
                return redirect("admin_dashboard")
            return redirect("customer_dashboard")

        else:
            messages.error(request, "Invalid phone number or password.")
            return redirect("login_page")

    return render(request, "accounts/login.html")


# =========================
# CUSTOMER LOGOUT
# =========================

def logout_page(request):

    if request.method == "POST":

        auth_logout(request)

        messages.success(
            request,
            "You have been successfully logged out."
        )

    return redirect("login_page")


# =========================
# UPDATE CUSTOMER PROFILE
# =========================

def update_profile(request):

    if not request.user.is_authenticated:
        messages.error(request, "Please login to update your profile.")
        return redirect("login_page")

    if request.method == "POST":

        phone = request.POST.get("phone", "").strip()
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()

        if not phone:
            messages.error(request, "Phone number is required.")
            return redirect("update_profile")

        # Check whether another user already has this phone number
        if User.objects.filter(phone=phone).exclude(
            id=request.user.id
        ).exists():

            messages.error(
                request,
                "This phone number is already registered."
            )

            return redirect("update_profile")

        user = request.user

        user.phone = phone
        user.first_name = first_name
        user.last_name = last_name

        user.save()

        messages.success(request, "Profile updated successfully!")

        return redirect("update_profile")

    return render(request, "accounts/update_profile.html")


from django.contrib.auth.models import BaseUserManager


class CustomUserManager(BaseUserManager):

    def create_user(self, phone, password=None, **extra_fields):

        if not phone:
            raise ValueError("Phone number is required.")

        phone = phone.strip()

        extra_fields.setdefault("role", "Customer")
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)

        user = self.model(
            phone=phone,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, phone, password=None, **extra_fields):

        extra_fields["role"] = "Admin"
        extra_fields["is_staff"] = True
        extra_fields["is_superuser"] = True
        extra_fields["is_active"] = True

        if not password:
            raise ValueError("Superuser must have a password.")

        return self.create_user(
            phone=phone,
            password=password,
            **extra_fields
        )

    def get_by_natural_key(self, phone):

        return self.get(phone=phone)
from django.urls import path
from .views import *

urlpatterns = [

    path("register/", register_page, name="register_page"),

    path("login/", login_page, name="login_page"),

    path("logout/", logout_page, name="logout_page"),

    path("update-profile/", update_profile, name="update_profile"),

]
now please give me updated code  use the role as our project not this demo code it is provided only for you understanding


### prompt 4 ###
so now lets' start the development of events App — Multi-Event Setup & Entry Flow 
requirements :
1 create event model event/models.py Define the organizer (fk tp user) and other field which are mentioned in development.md 
2 Organizer Event Views & Templates: Build views and HTML templates (events/templates/events/) allowing a MODERATOR_ORGANIZER user to create and manage multiple events
3 Event entries view : build e/<slug> so that the visitors , photographer and display screen  enter the active event context via link or QR code and allow the organizer to add the photographer for their praticular event and a organizer can add multiple event each with different screen , id and QR 


## prompt 5 ##
When I try to add a photographer to an event by phone number, I get the error: `No active photographer account found with this phone number.`&#x20;

We don't need a separate `photographer` role on the global `User` model. Since photographers are already assigned per event, any regular registered user should be able to be added as a photographer for a specific event—and still attend other events as a normal visitor without role conflicts.  and i want to update an feature for the organizer , when he add a&#x20;

##### Event Photographers    he should get a user recomendation list as per his posted phone no or username in the input box&#x20;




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


## Major AI Mistake: Referencing a Non-Existent Django View

**Category:** Django URL Configuration / AI-Generated Code Error  
**Severity:** High  
**Status:** Resolved

### 1. What AI Got Wrong

During the implementation of the EventSnap `events` app, AI generated a URL configuration in `events/urls.py` that referenced a view named `organizer_event_detail`.

However, the corresponding function did not exist in `events/views.py`.

The URL configuration contained a reference to a view that had never been implemented, creating an inconsistency between the URL and view layers.

### 2. How I Discovered the Error

While running Django's migration command:

```bash
python manage.py makemigrations  



### 3. How We Solved It
We identified two possible ways to resolve the inconsistency:
1. Implement the missing organizer_event_detail view.
2. Update the URL configuration to reference the correct existing view function.
We chose to make the URL and view definitions consistent by implementing the required organizer event-detail view.

The view needed to:
- Require the user to be authenticated.
- Verify that the user has the MODERATOR_ORGANIZER role.


## Major AI Mistake: Incorrect User Role Design and Photographer Assignment

**Category:** Database Design / Role Management  
**Severity:** High  
**Status:** Resolved

### What AI Got Wrong

Initially, AI suggested introducing a separate global `PHOTOGRAPHER` role alongside `VISITOR` and `MODERATOR_ORGANIZER`.

This created a design problem: a registered user assigned as a photographer for one event would become a photographer globally, even though the same person should still be able to participate as a regular visitor in another event.

### How We Identified and Solved It

After reviewing the real-world requirements, we realized that photographer permission should be **event-specific, not a global user role**.

We redesigned the role system:

- Global roles are now only `VISITOR` and `MODERATOR_ORGANIZER`.
- Any registered user can be assigned as a photographer for a particular event.
- Photographer assignments are managed through an `EventPhotographer` model.
- The same user can be a photographer at Event A and a visitor at Event B.
- Removing a photographer assignment does not delete the user's account or uploaded photos.

We also redefined the photographer search to use `full_name` and `phone_number`, without introducing a username field.

### What I Learned

AI initially focused on implementing roles rather than understanding the actual relationship between users and events. This mistake taught me that permissions should be designed around the application's real business rules.

**Key takeaway:** A photographer is not a separate type of user in EventSnap; it is an event-specific permission assigned to an existing user.