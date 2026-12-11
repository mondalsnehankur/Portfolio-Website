"""Course model and course-management operations."""

from utilities import DataStore


class Course:
    def __init__(self, course_id, title, faculty_id, capacity=60,
                 description="", students=None):
        self.course_id = course_id
        self.title = title
        self.faculty_id = faculty_id
        self.capacity = int(capacity)
        self.description = description
        self.students = list(students or [])

    def to_dict(self):
        return {
            "course_id": self.course_id,
            "title": self.title,
            "faculty_id": self.faculty_id,
            "capacity": self.capacity,
            "description": self.description,
            "students": self.students,
        }


class CourseManager:
    def __init__(self, filename="courses.json"):
        self.filename = filename
        self.courses = DataStore.load(filename, [])

    def _save(self):
        DataStore.save(self.filename, self.courses)

    def generate_course_id(self):
        numbers = []
        for course in self.courses:
            try:
                numbers.append(int(course["course_id"].replace("CRS", "")))
            except (ValueError, KeyError):
                continue
        return f"CRS{max(numbers, default=0) + 1:03d}"

    def add_course(self, title, faculty_id, capacity=60, description=""):
        course = Course(self.generate_course_id(), title, faculty_id,
                        capacity, description)
        self.courses.append(course.to_dict())
        self._save()
        return course.course_id

    def get_course(self, course_id):
        return next((c for c in self.courses
                     if c["course_id"].upper() == course_id.upper()), None)

    def list_courses(self):
        return self.courses

    def update_course(self, course_id, title=None, capacity=None, description=None):
        course = self.get_course(course_id)
        if not course:
            return False
        if title:
            course["title"] = title
        if capacity is not None:
            if int(capacity) < 1:
                raise ValueError("Capacity must be at least 1.")
            course["capacity"] = int(capacity)
        if description is not None:
            course["description"] = description
        self._save()
        return True

    def remove_course(self, course_id):
        course = self.get_course(course_id)
        if not course:
            return False
        self.courses.remove(course)
        self._save()
        return True

    def enroll(self, course_id, student_id):
        course = self.get_course(course_id)
        if not course:
            return False, "Course not found."
        if student_id in course["students"]:
            return False, "You are already enrolled in this course."
        if len(course["students"]) >= int(course["capacity"]):
            return False, "This course has reached its enrollment capacity."
        course["students"].append(student_id)
        self._save()
        return True, "Enrollment successful."

    def withdraw(self, course_id, student_id):
        course = self.get_course(course_id)
        if not course or student_id not in course["students"]:
            return False
        course["students"].remove(student_id)
        self._save()
        return True
