"""Attendance, assignments, grades and announcements."""

from datetime import datetime
from utilities import DataStore


class AcademicManager:
    def __init__(self, filename="academic_records.json"):
        self.filename = filename
        self.data = DataStore.load(filename, {
            "attendance": [],
            "assignments": [],
            "submissions": [],
            "grades": [],
            "announcements": [],
        })
        for key in ("attendance", "assignments", "submissions", "grades", "announcements"):
            self.data.setdefault(key, [])

    def _save(self):
        DataStore.save(self.filename, self.data)

    def mark_attendance(self, course_id, student_id, status):
        status = status.title()
        if status not in ("Present", "Absent"):
            raise ValueError("Attendance must be Present or Absent.")
        self.data["attendance"].append({
            "course_id": course_id,
            "student_id": student_id,
            "status": status,
            "date": datetime.now().strftime("%Y-%m-%d"),
        })
        self._save()

    def attendance_for_student(self, student_id, course_id=None):
        return [
            item for item in self.data["attendance"]
            if item["student_id"] == student_id
            and (course_id is None or item["course_id"] == course_id)
        ]

    def attendance_percentage(self, student_id, course_id):
        records = self.attendance_for_student(student_id, course_id)
        if not records:
            return 0.0
        present = sum(item["status"] == "Present" for item in records)
        return present / len(records) * 100

    def create_assignment(self, course_id, title, due_date, total_marks):
        assignment_id = f"ASM{len(self.data['assignments']) + 1:03d}"
        self.data["assignments"].append({
            "assignment_id": assignment_id,
            "course_id": course_id,
            "title": title,
            "due_date": due_date,
            "total_marks": int(total_marks),
        })
        self._save()
        return assignment_id

    def assignments_for_course(self, course_id):
        return [a for a in self.data["assignments"] if a["course_id"] == course_id]

    def submit_assignment(self, assignment_id, student_id, submission_text):
        assignment = next((a for a in self.data["assignments"]
                           if a["assignment_id"] == assignment_id), None)
        if not assignment:
            return False, "Assignment not found."
        existing = next((s for s in self.data["submissions"]
                         if s["assignment_id"] == assignment_id
                         and s["student_id"] == student_id), None)
        record = {
            "assignment_id": assignment_id,
            "student_id": student_id,
            "submission_text": submission_text,
            "submitted_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        if existing:
            existing.update(record)
        else:
            self.data["submissions"].append(record)
        self._save()
        return True, "Assignment submitted successfully."

    def submissions_for_assignment(self, assignment_id):
        return [s for s in self.data["submissions"]
                if s["assignment_id"] == assignment_id]

    @staticmethod
    def calculate_grade(marks, total):
        percentage = (marks / total) * 100 if total else 0
        if percentage >= 90:
            grade = "A+"
        elif percentage >= 80:
            grade = "A"
        elif percentage >= 70:
            grade = "B"
        elif percentage >= 60:
            grade = "C"
        elif percentage >= 50:
            grade = "D"
        else:
            grade = "F"
        return percentage, grade

    def record_grade(self, assignment_id, student_id, marks, feedback=""):
        assignment = next((a for a in self.data["assignments"]
                           if a["assignment_id"] == assignment_id), None)
        if not assignment:
            return False, "Assignment not found."
        total = int(assignment["total_marks"])
        if marks < 0 or marks > total:
            return False, f"Marks must be between 0 and {total}."
        percentage, grade = self.calculate_grade(marks, total)
        existing = next((g for g in self.data["grades"]
                         if g["assignment_id"] == assignment_id
                         and g["student_id"] == student_id), None)
        record = {
            "assignment_id": assignment_id,
            "student_id": student_id,
            "marks": marks,
            "total_marks": total,
            "percentage": round(percentage, 2),
            "grade": grade,
            "feedback": feedback,
        }
        if existing:
            existing.update(record)
        else:
            self.data["grades"].append(record)
        self._save()
        return True, f"Grade recorded: {grade} ({percentage:.1f}%)."

    def grades_for_student(self, student_id):
        return [g for g in self.data["grades"] if g["student_id"] == student_id]

    def publish_announcement(self, author_id, message):
        self.data["announcements"].append({
            "author_id": author_id,
            "message": message,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        self._save()

    def announcements(self):
        return self.data["announcements"]
