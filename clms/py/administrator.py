"""Administrator model."""

from user import User


class Administrator(User):
    def __init__(self, user_id, name, email, password=None, password_hash=None,
                 access_level="Full", active=True):
        super().__init__(user_id, name, email, password, password_hash)
        self.access_level = access_level
        self._active = bool(active)

    def get_role(self):
        return "Administrator"

    def display_dashboard(self):
        # Overridden method: Administrator-specific dashboard.
        print(f"\nWelcome, {self._name}!")
        print("ADMINISTRATOR DASHBOARD")
        print(f"Access level: {self.access_level}")
        print("You can manage users, courses and campus announcements.")

    def can_manage_users(self):
        return self.access_level.lower() == "full"

    def to_dict(self):
        data = self._base_dict()
        data["access_level"] = self.access_level
        return data
