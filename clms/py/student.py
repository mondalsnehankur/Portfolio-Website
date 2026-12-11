"""Student model."""

from user import User


class Student(User):
    def __init__(self, user_id, name, email, password=None, password_hash=None,
                 program="Undeclared", semester=1, enrolled_courses=None,
                 active=True):
        super().__init__(user_id, name, email, password, password_hash)
        self.program = program
        self.semester = int(semester)
        self.enrolled_courses = list(enrolled_courses or [])
        self._active = bool(active)

    def get_role(self):
        return "Student"

    def display_dashboard(self):
        # Overridden method: Student-specific dashboard.
        print(f"\nWelcome, {self._name}!")
        print("STUDENT DASHBOARD")
        print(f"Program: {self.program} | Semester: {self.semester}")
        print(f"Enrolled courses: {len(self.enrolled_courses)}")

    def update_academic_details(self, program=None, semester=None):
        if program:
            self.program = program.strip()
        if semester is not None:
            if int(semester) < 1:
                raise ValueError("Semester must be 1 or greater.")
            self.semester = int(semester)

    def add_course(self, course_id):
        if course_id not in self.enrolled_courses:
            self.enrolled_courses.append(course_id)

    def remove_course(self, course_id):
        if course_id in self.enrolled_courses:
            self.enrolled_courses.remove(course_id)

    def to_dict(self):
        data = self._base_dict()
        data.update({
            "program": self.program,
            "semester": self.semester,
            "enrolled_courses": self.enrolled_courses,
        })
        return data
