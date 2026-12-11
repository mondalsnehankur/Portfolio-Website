"""Entry point for the Campus Learning Management System."""

from user import User
from student import Student
from faculty import Faculty
from administrator import Administrator
from course import CourseManager
from academic import AcademicManager
from utilities import (
    DataStore, read_non_empty, read_int, read_email, read_password,
    confirm, pause,
)


USERS_FILE = "users.json"


def build_user(record):
    """Reconstruct the correct subclass from a saved JSON record."""
    common = {
        "user_id": record["user_id"],
        "name": record["name"],
        "email": record["email"],
        "password_hash": record.get("password_hash"),
        "active": record.get("active", True),
    }
    role = record.get("role", "").lower()
    if role == "student":
        return Student(**common,
                       program=record.get("program", "Undeclared"),
                       semester=record.get("semester", 1),
                       enrolled_courses=record.get("enrolled_courses", []))
    if role == "faculty":
        return Faculty(**common,
                       department=record.get("department", "General"),
                       assigned_courses=record.get("assigned_courses", []))
    if role == "administrator":
        return Administrator(**common,
                             access_level=record.get("access_level", "Full"))
    return None


def save_users(users):
    DataStore.save(USERS_FILE, [user.to_dict() for user in users.values()])


def load_users():
    records = DataStore.load(USERS_FILE, [])
    users = {}
    for record in records:
        try:
            user = build_user(record)
            if user:
                users[user.user_id] = user
        except (KeyError, TypeError, ValueError) as error:
            print(f"Skipping an invalid user record: {error}")
    return users


def next_user_id(users, prefix):
    numbers = []
    for user_id in users:
        if user_id.startswith(prefix):
            try:
                numbers.append(int(user_id[len(prefix):]))
            except ValueError:
                pass
    return f"{prefix}{max(numbers, default=0) + 1:03d}"


def create_default_admin(users):
    if not any(isinstance(user, Administrator) for user in users.values()):
        admin = Administrator(
            "ADM001", "System Administrator", "admin@clms.edu",
            password="Admin@123", access_level="Full"
        )
        users[admin.user_id] = admin
        save_users(users)
        print("\nDefault administrator created.")
        print("Login email: admin@clms.edu")
        print("Password: Admin@123")
        print("Please change this password after your first login.\n")


def polymorphic_dashboard(user):
    """One function, one method call, different subclass behaviour."""
    user.display_dashboard()


def find_user_by_email(users, email):
    return next((u for u in users.values() if u.email == email.lower()), None)


def show_courses(course_manager, users):
    print("\n" + "=" * 72)
    print(f"{'ID':<9}{'COURSE':<27}{'FACULTY':<22}{'ENROLLED':>10}")
    print("-" * 72)
    if not course_manager.courses:
        print("No courses have been created yet.")
    for course in course_manager.list_courses():
        faculty = users.get(course["faculty_id"])
        faculty_name = faculty._name if faculty else "Unassigned"
        print(f"{course['course_id']:<9}{course['title'][:25]:<27}"
              f"{faculty_name[:20]:<22}"
              f"{len(course['students'])}/{course['capacity']:>7}")
    print("=" * 72)


def save_student(users, student):
    users[student.user_id] = student
    save_users(users)


def admin_menu(user, users, course_manager, academic):
    while True:
        polymorphic_dashboard(user)
        print("\n1. View all users")
        print("2. Create faculty account")
        print("3. Create student account")
        print("4. View courses")
        print("5. Remove a course")
        print("6. Publish announcement")
        print("7. View announcements")
        print("8. View system summary")
        print("9. Change password")
        print("0. Logout")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            for item in users.values():
                print(f"{item.user_id:<8} {item._name:<25} {item.email:<30} {item.get_role()}")
        elif choice in ("2", "3"):
            name = read_non_empty("Full name: ")
            email = read_email()
            if find_user_by_email(users, email):
                print("An account with this email already exists.")
                continue
            password = read_password()
            if choice == "2":
                uid = next_user_id(users, "FAC")
                obj = Faculty(uid, name, email, password=password,
                              department=read_non_empty("Department: "))
            else:
                uid = next_user_id(users, "STU")
                obj = Student(uid, name, email, password=password,
                              program=read_non_empty("Program: "),
                              semester=read_int("Semester: ", 1, 12))
            users[uid] = obj
            save_users(users)
            print(f"{obj.get_role()} account created. User ID: {uid}")
        elif choice == "4":
            show_courses(course_manager, users)
        elif choice == "5":
            show_courses(course_manager, users)
            course_id = read_non_empty("Course ID to remove: ").upper()
            if confirm("Remove this course? (y/n): "):
                if course_manager.remove_course(course_id):
                    for item in users.values():
                        if isinstance(item, Student):
                            item.remove_course(course_id)
                        if isinstance(item, Faculty):
                            item.remove_course(course_id)
                    save_users(users)
                    print("Course removed.")
                else:
                    print("Course not found.")
        elif choice == "6":
            academic.publish_announcement(user.user_id, read_non_empty("Announcement: "))
            print("Announcement published.")
        elif choice == "7":
            display_announcements(academic, users)
        elif choice == "8":
            print(f"Total users: {len(users)}")
            print(f"Students: {sum(isinstance(u, Student) for u in users.values())}")
            print(f"Faculty: {sum(isinstance(u, Faculty) for u in users.values())}")
            print(f"Courses: {len(course_manager.courses)}")
        elif choice == "9":
            change_password(user)
            save_users(users)
        elif choice == "0":
            break
        else:
            print("Invalid choice.")
        pause()


def faculty_menu(user, users, course_manager, academic):
    while True:
        polymorphic_dashboard(user)
        print("\n1. Create course")
        print("2. View all courses")
        print("3. Mark student attendance")
        print("4. Create assignment")
        print("5. View assignment submissions")
        print("6. Grade a student")
        print("7. Publish announcement")
        print("8. View announcements")
        print("9. Change password")
        print("0. Logout")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            title = read_non_empty("Course title: ")
            capacity = read_int("Maximum enrollment: ", 1)
            description = input("Description (optional): ").strip()
            course_id = course_manager.add_course(title, user.user_id, capacity, description)
            user.assign_course(course_id)
            save_users(users)
            print(f"Course created successfully. Course ID: {course_id}")
        elif choice == "2":
            show_courses(course_manager, users)
        elif choice == "3":
            if not user.assigned_courses:
                print("You have not created any courses yet.")
            else:
                print("Your courses:", ", ".join(user.assigned_courses))
                course_id = read_non_empty("Course ID: ").upper()
                course = course_manager.get_course(course_id)
                if course and course_id in user.assigned_courses:
                    if not course["students"]:
                        print("No students are enrolled in this course.")
                    for student_id in course["students"]:
                        student = users.get(student_id)
                        name = student._name if student else student_id
                        status = input(f"{student_id} - {name} (P/A): ").strip().upper()
                        if status in ("P", "A"):
                            academic.mark_attendance(course_id, student_id,
                                                     "Present" if status == "P" else "Absent")
                        else:
                            print("Skipped: enter P or A.")
                else:
                    print("Course not found or not assigned to you.")
        elif choice == "4":
            print("Your courses:", ", ".join(user.assigned_courses) or "None")
            course_id = read_non_empty("Course ID: ").upper()
            course = course_manager.get_course(course_id)
            if not course or course_id not in user.assigned_courses:
                print("That course is not assigned to you.")
            else:
                title = read_non_empty("Assignment title: ")
                due_date = read_non_empty("Due date (YYYY-MM-DD): ")
                total = read_int("Maximum marks: ", 1)
                assignment_id = academic.create_assignment(course_id, title, due_date, total)
                print(f"Assignment created. ID: {assignment_id}")
        elif choice == "5":
            assignment_id = read_non_empty("Assignment ID: ").upper()
            assignment = next((a for a in academic.data["assignments"]
                               if a["assignment_id"] == assignment_id), None)
            if assignment and assignment["course_id"] in user.assigned_courses:
                submissions = academic.submissions_for_assignment(assignment_id)
                if not submissions:
                    print("No submissions yet.")
                for sub in submissions:
                    student = users.get(sub["student_id"])
                    print(f"\n{sub['student_id']} - {student._name if student else 'Unknown'}")
                    print(f"Submitted: {sub['submitted_at']}\nWork: {sub['submission_text']}")
            else:
                print("Assignment not found or not assigned to you.")
        elif choice == "6":
            assignment_id = read_non_empty("Assignment ID: ").upper()
            assignment = next((a for a in academic.data["assignments"]
                               if a["assignment_id"] == assignment_id), None)
            if not assignment or assignment["course_id"] not in user.assigned_courses:
                print("Assignment not found or not assigned to you.")
            else:
                student_id = read_non_empty("Student ID: ").upper()
                if student_id not in assignment_course_students(course_manager, assignment["course_id"]):
                    print("This student is not enrolled in the assignment's course.")
                else:
                    marks = read_int("Marks awarded: ", 0, int(assignment["total_marks"]))
                    feedback = input("Feedback (optional): ").strip()
                    ok, message = academic.record_grade(assignment_id, student_id, marks, feedback)
                    print(message)
        elif choice == "7":
            academic.publish_announcement(user.user_id, read_non_empty("Announcement: "))
            print("Announcement published.")
        elif choice == "8":
            display_announcements(academic, users)
        elif choice == "9":
            change_password(user)
            save_users(users)
        elif choice == "0":
            break
        else:
            print("Invalid choice.")
        pause()


def assignment_course_students(course_manager, course_id):
    course = course_manager.get_course(course_id)
    return course["students"] if course else []


def student_menu(user, users, course_manager, academic):
    while True:
        polymorphic_dashboard(user)
        print("\n1. View available courses")
        print("2. Enroll in a course")
        print("3. Withdraw from a course")
        print("4. View my courses")
        print("5. View my attendance")
        print("6. View assignments")
        print("7. Submit assignment")
        print("8. View grades")
        print("9. View announcements")
        print("10. Change password")
        print("0. Logout")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            show_courses(course_manager, users)
        elif choice == "2":
            show_courses(course_manager, users)
            course_id = read_non_empty("Course ID to enroll: ").upper()
            ok, message = course_manager.enroll(course_id, user.user_id)
            if ok:
                user.add_course(course_id)
                save_users(users)
            print(message)
        elif choice == "3":
            course_id = read_non_empty("Course ID to withdraw: ").upper()
            if course_manager.withdraw(course_id, user.user_id):
                user.remove_course(course_id)
                save_users(users)
                print("You have withdrawn from the course.")
            else:
                print("You are not enrolled in that course.")
        elif choice == "4":
            if not user.enrolled_courses:
                print("You are not enrolled in any courses.")
            for course_id in user.enrolled_courses:
                course = course_manager.get_course(course_id)
                if course:
                    print(f"{course_id}: {course['title']}")
        elif choice == "5":
            if not user.enrolled_courses:
                print("Enroll in a course to view attendance.")
            for course_id in user.enrolled_courses:
                course = course_manager.get_course(course_id)
                if course:
                    total = len(academic.attendance_for_student(user.user_id, course_id))
                    percent = academic.attendance_percentage(user.user_id, course_id)
                    print(f"{course_id} - {course['title']}: {percent:.1f}% ({total} classes)")
        elif choice == "6":
            for course_id in user.enrolled_courses:
                course = course_manager.get_course(course_id)
                if course:
                    for assignment in academic.assignments_for_course(course_id):
                        print(f"{assignment['assignment_id']} | {course['title']} | "
                              f"{assignment['title']} | Due: {assignment['due_date']} | "
                              f"Marks: {assignment['total_marks']}")
        elif choice == "7":
            assignment_id = read_non_empty("Assignment ID: ").upper()
            assignment = next((a for a in academic.data["assignments"]
                               if a["assignment_id"] == assignment_id), None)
            if not assignment or assignment["course_id"] not in user.enrolled_courses:
                print("Assignment not found in your enrolled courses.")
            else:
                work = read_non_empty("Enter submission text or file reference: ")
                ok, message = academic.submit_assignment(assignment_id, user.user_id, work)
                print(message)
        elif choice == "8":
            grades = academic.grades_for_student(user.user_id)
            if not grades:
                print("No grades have been published yet.")
            for grade in grades:
                print(f"{grade['assignment_id']}: {grade['marks']}/{grade['total_marks']} "
                      f"({grade['percentage']}%) - Grade {grade['grade']}")
                if grade.get("feedback"):
                    print(f"Feedback: {grade['feedback']}")
        elif choice == "9":
            display_announcements(academic, users)
        elif choice == "10":
            change_password(user)
            save_users(users)
        elif choice == "0":
            break
        else:
            print("Invalid choice.")
        pause()


def display_announcements(academic, users):
    items = academic.announcements()
    if not items:
        print("No announcements available.")
    for item in reversed(items[-20:]):
        author = users.get(item["author_id"])
        name = author._name if author else item["author_id"]
        print(f"\n[{item['created_at']}] {name}: {item['message']}")


def change_password(user):
    old = read_non_empty("Current password: ")
    new = read_password("New password (minimum 6 characters): ")
    if user.change_password(old, new):
        print("Password changed successfully.")
    else:
        print("Current password is incorrect.")


def register_student(users):
    print("\nSTUDENT REGISTRATION")
    name = read_non_empty("Full name: ")
    email = read_email()
    if find_user_by_email(users, email):
        print("An account with this email already exists.")
        return
    password = read_password()
    program = read_non_empty("Program / Department: ")
    semester = read_int("Current semester: ", 1, 12)
    uid = next_user_id(users, "STU")
    users[uid] = Student(uid, name, email, password=password,
                         program=program, semester=semester)
    save_users(users)
    print(f"Registration successful. Your Student ID is {uid}.")


def login(users, course_manager, academic):
    email = read_email("Email: ")
    password = read_non_empty("Password: ")
    user = find_user_by_email(users, email)
    if not user or not user.verify_password(password):
        print("Invalid email or password.")
        return
    if not user.is_active:
        print("This account is inactive. Contact the administrator.")
        return
    if isinstance(user, Administrator):
        admin_menu(user, users, course_manager, academic)
    elif isinstance(user, Faculty):
        faculty_menu(user, users, course_manager, academic)
    elif isinstance(user, Student):
        student_menu(user, users, course_manager, academic)


def demonstrate_polymorphism(users):
    """Demonstrate one function working with multiple User subclasses."""
    print("\nPOLYMORPHISM DEMONSTRATION")
    sample_users = [u for u in users.values()
                    if isinstance(u, (Student, Faculty, Administrator))]
    if not sample_users:
        print("Create users first to demonstrate polymorphism.")
        return
    for user in sample_users[:3]:
        print(f"\nCalling the same function for {user.get_role()}:")
        polymorphic_dashboard(user)


def main():
    print("=" * 62)
    print("        CAMPUS LEARNING MANAGEMENT SYSTEM")
    print("=" * 62)
    users = load_users()
    create_default_admin(users)
    course_manager = CourseManager()
    academic = AcademicManager()

    while True:
        print("\nMAIN MENU")
        print("1. Login")
        print("2. Student registration")
        print("3. View course catalogue")
        print("4. Demonstrate OOP polymorphism")
        print("0. Exit")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            login(users, course_manager, academic)
        elif choice == "2":
            register_student(users)
        elif choice == "3":
            show_courses(course_manager, users)
            pause()
        elif choice == "4":
            demonstrate_polymorphism(users)
            pause()
        elif choice == "0":
            print("Thank you for using CLMS. Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nApplication interrupted. Goodbye!")
