"""Base user model for the Campus Learning Management System."""

from abc import ABC, abstractmethod
import hashlib
import secrets


class User(ABC):
    """Abstract base class shared by every CLMS user."""

    def __init__(self, user_id, name, email, password=None, password_hash=None):
        self.user_id = str(user_id)
        self._name = name.strip()                 # Protected attribute
        self.__email = email.strip().lower()      # Private attribute
        self.__password_hash = password_hash or self._hash_password(password or "")
        self._active = True                       # Protected account status

    @staticmethod
    def _hash_password(password):
        """Hash a password with a random salt (no plain-text password is stored)."""
        salt = secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000
        ).hex()
        return f"{salt}${digest}"

    def verify_password(self, password):
        """Check a password against the stored salted hash."""
        try:
            salt, expected = self.__password_hash.split("$", 1)
            actual = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000
            ).hex()
            return secrets.compare_digest(actual, expected)
        except (ValueError, AttributeError):
            return False

    @property
    def email(self):
        """Read-only access to the private email attribute."""
        return self.__email

    @property
    def is_active(self):
        return self._active

    def change_password(self, old_password, new_password):
        if not self.verify_password(old_password):
            return False
        if len(new_password) < 6:
            raise ValueError("New password must contain at least 6 characters.")
        self.__password_hash = self._hash_password(new_password)
        return True

    def deactivate(self):
        self._active = False

    def activate(self):
        self._active = True

    def display_profile(self):
        """Concrete method common to all user types."""
        print("\n" + "-" * 45)
        print(f"User ID : {self.user_id}")
        print(f"Name    : {self._name}")
        print(f"Email   : {self.__email}")
        print(f"Role    : {self.get_role()}")
        print(f"Status  : {'Active' if self._active else 'Inactive'}")
        print("-" * 45)

    @abstractmethod
    def get_role(self):
        """Return the user's role. Each subclass must implement this."""
        raise NotImplementedError

    @abstractmethod
    def display_dashboard(self):
        """Display role-specific dashboard information."""
        raise NotImplementedError

    def _base_dict(self):
        return {
            "user_id": self.user_id,
            "name": self._name,
            "email": self.__email,
            "password_hash": self.__password_hash,
            "active": self._active,
            "role": self.get_role(),
        }
