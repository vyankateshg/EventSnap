import re

from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from .models import User


# International format: optional + followed by 8–15 digits.
PHONE_PATTERN = re.compile(r"^\+?[1-9]\d{7,14}$")


def _clean_phone(value):
    """Allow spaces, hyphens and parentheses in input; store normalized digits."""
    value = (value or "").strip()
    if value.startswith("+"):
        return "+" + re.sub(r"\D", "", value[1:])
    return re.sub(r"\D", "", value)


def _valid_phone(phone_number):
    return bool(PHONE_PATTERN.fullmatch(phone_number))


def _is_moderator_or_organizer(user):
    return (
        user.is_authenticated
        and (
            user.is_superuser
            or user.role == User.Role.MODERATOR_ORGANIZER
        )
    )

def _safe_next_url(request):
    """Return ?next= only when it points back to this site."""
    target = request.POST.get("next") or request.GET.get("next") or ""

    if target and url_has_allowed_host_and_scheme(
        target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return target
    return ""


def register_page(request):
    if request.user.is_authenticated:
        return redirect("accounts:update_profile")

    if request.method == "POST":
        phone_number = _clean_phone(request.POST.get("phone_number"))
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip().lower() or None
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        errors = {}

        if not full_name:
            errors["full_name"] = "Full name is required."
        elif len(full_name) > 150:
            errors["full_name"] = "Full name cannot exceed 150 characters."

        if not phone_number:
            errors["phone_number"] = "Phone number is required."
        elif not _valid_phone(phone_number):
            errors["phone_number"] = "Enter a valid phone number (8–15 digits)."
        elif User.objects.filter(phone_number=phone_number).exists():
            errors["phone_number"] = "This phone number is already registered."

        if email:
            try:
                validate_email(email)
            except ValidationError:
                errors["email"] = "Enter a valid email address."
            if len(email) > 254:
                errors["email"] = "Email address is too long."
            elif User.objects.filter(email__iexact=email).exists():
                errors["email"] = "This email address is already registered."

        if not password:
            errors["password"] = "Password is required."
        elif password != confirm_password:
            errors["confirm_password"] = "Passwords do not match."

        candidate = User(
            phone_number=phone_number,
            full_name=full_name,
            email=email,
            role=User.Role.VISITOR,
        )
        if password:
            try:
                validate_password(password, user=candidate)
            except ValidationError as exc:
                errors["password"] = " ".join(exc.messages)

        if not errors:
            try:
                with transaction.atomic():
                    User.objects.create_user(
                        phone_number=phone_number,
                        password=password,
                        full_name=full_name,
                        email=email,
                        role=User.Role.VISITOR,
                        consent_public_display=False,
                        allow_return_replay=True,
                    )
                messages.success(
                    request,
                    "Registration successful! Please sign in.",
                )
                return redirect("accounts:login")
            except IntegrityError:
                errors["general"] = (
                    "An account with these details already exists. "
                    "Check the phone number and email."
                )

        return render(request, "accounts/register.html", {
            "errors": errors,
            "values": {
                "full_name": full_name,
                "phone_number": phone_number,
                "email": email or "",
            },
        })

    return render(request, "accounts/register.html")


def login_page(request):
    if request.user.is_authenticated:
        return redirect(_safe_next_url(request) or "accounts:update_profile")

    if request.method == "POST":
        phone_number = _clean_phone(request.POST.get("phone_number"))
        password = request.POST.get("password", "")

        if not phone_number or not password:
            messages.error(request, "Phone number and password are required.")
            return render(request, "accounts/login.html", {
                "phone_number": phone_number,
            })

        if not _valid_phone(phone_number):
            messages.error(request, "Enter a valid phone number.")
            return render(request, "accounts/login.html", {
                "phone_number": phone_number,
            })

        user = authenticate(
            request,
            phone_number=phone_number,
            password=password,
        )

        if user is not None and user.is_active:
            auth_login(request, user)
            messages.success(request, f"Welcome back, {user.full_name}!")

            # Keep the account app independent of event/dashboard URL names.
            return redirect(_safe_next_url(request) or "accounts:update_profile")

        messages.error(request, "Invalid phone number or password.")
        return render(request, "accounts/login.html", {
            "phone_number": phone_number,
        })

    return render(request, "accounts/login.html")


@login_required
@require_POST
def logout_page(request):
    auth_logout(request)
    messages.success(request, "You have been successfully logged out.")
    return redirect("accounts:login")


@login_required
def update_profile(request):
    user = request.user

    if request.method == "POST":
        action = request.POST.get("action", "profile")

        # Password change is kept in the same profile endpoint.
        if action == "password":
            current_password = request.POST.get("current_password", "")
            new_password = request.POST.get("new_password", "")
            confirm_password = request.POST.get("confirm_password", "")
            errors = {}

            if not user.check_password(current_password):
                errors["current_password"] = "Current password is incorrect."
            if not new_password:
                errors["new_password"] = "New password is required."
            elif new_password != confirm_password:
                errors["confirm_password"] = "Passwords do not match."

            if new_password:
                try:
                    validate_password(new_password, user=user)
                except ValidationError as exc:
                    errors["new_password"] = " ".join(exc.messages)

            if errors:
                return render(request, "accounts/update_profile.html", {
                    "errors": errors,
                    "active_section": "password",
                })

            user.set_password(new_password)
            user.save(update_fields=["password"])
            update_session_auth_hash(request, user)
            messages.success(request, "Password updated successfully.")
            return redirect("accounts:update_profile")

        phone_number = _clean_phone(request.POST.get("phone_number"))
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip().lower() or None
        errors = {}

        if not full_name:
            errors["full_name"] = "Full name is required."
        elif len(full_name) > 150:
            errors["full_name"] = "Full name cannot exceed 150 characters."

        if not phone_number:
            errors["phone_number"] = "Phone number is required."
        elif not _valid_phone(phone_number):
            errors["phone_number"] = "Enter a valid phone number."
        elif User.objects.filter(phone_number=phone_number).exclude(pk=user.pk).exists():
            errors["phone_number"] = "This phone number is already registered."

        if email:
            try:
                validate_email(email)
            except ValidationError:
                errors["email"] = "Enter a valid email address."
            if User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
                errors["email"] = "This email address is already registered."

        if errors:
            return render(request, "accounts/update_profile.html", {
                "errors": errors,
                "active_section": "profile",
            })

        try:
            user.phone_number = phone_number
            user.full_name = full_name
            user.email = email

            # Unchecked checkboxes are absent from POST, so they become False.
            user.consent_public_display = (
                request.POST.get("consent_public_display") == "on"
            )
            user.allow_return_replay = (
                request.POST.get("allow_return_replay") == "on"
            )
            user.save(update_fields=[
                "phone_number",
                "full_name",
                "email",
                "consent_public_display",
                "allow_return_replay",
            ])
            messages.success(request, "Profile updated successfully.")
            return redirect("accounts:update_profile")

        except IntegrityError:
            messages.error(
                request,
                "The phone number or email address is already in use.",
            )

    return render(request, "accounts/update_profile.html")


# Role-checking helper for use by future accounts views if required.
def moderator_or_organizer_required(view_func):
    from django.contrib.auth.decorators import user_passes_test

    return login_required(
        user_passes_test(_is_moderator_or_organizer)(view_func)
    )
