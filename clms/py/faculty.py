"""Faculty model."""

from user import User


class Faculty(User):
    def __init__(self, user_id, name, email, password=None, password_hash=None,
                 department="General", assigned_courses=None, active=True):
        super().__init__(user_id, name, email, password, password_hash)
        self.department = department
        self.assigned_courses = list(assigned_courses or [])
        self._active = bool(active)

    def get_role(self):
        return "Faculty"

    def display_dashboard(self):
        # Overridden method: Faculty-specific dashboard.
        print(f"\nWelcome, Prof. {self._name}!")
        print("FACULTY DASHBOARD")
        print(f"Department: {self.department}")
        print(f"Assigned courses: {len(self.assigned_courses)}")

    def assign_course(self, course_id):
        if course_id not in self.assigned_courses:
            self.assigned_courses.append(course_id)

    def remove_course(self, course_id):
        if course_id in self.assigned_courses:
            self.assigned_courses.remove(course_id)

    def to_dict(self):
        data = self._base_dict()
        data.update({
            "department": self.department,
            "assigned_courses": self.assigned_courses,
        })
        return data
