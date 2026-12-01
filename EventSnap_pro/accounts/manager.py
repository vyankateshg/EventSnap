from django.contrib.auth.base_user import BaseUserManager


class CustomUserManager(BaseUserManager):
    """Create EventSnap users using phone_number as the login identifier."""

    use_in_migrations = True

    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError("Phone number is required.")

        phone_number = phone_number.strip()
        extra_fields.setdefault("role", "VISITOR")
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)

        user = self.model(phone_number=phone_number, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, password=None, **extra_fields):
        if not password:
            raise ValueError("Superuser must have a password.")

        extra_fields.setdefault("full_name", "EventSnap Administrator")
        extra_fields["role"] = "MODERATOR_ORGANIZER"
        extra_fields["is_staff"] = True
        extra_fields["is_superuser"] = True
        extra_fields["is_active"] = True

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            phone_number=phone_number,
            password=password,
            **extra_fields,
        )

    def get_by_natural_key(self, phone_number):
        return self.get(phone_number=phone_number)
