from datetime import date

from django.test import TestCase

from academics.models import AcademicYear, Batch, Department, Semester, StudentSemester, Subject
from accounts.models import CustomUser
from students.models import Student
from marks.models import Marks

from .models import Result
from .services import (
    calculate_cgpa,
    calculate_grade,
    calculate_semester_gpa,
    get_semester_result_rows,
)


class ResultCalculationTests(TestCase):

    def setUp(self):
        self.department = Department.objects.create(department_name="Results CS")
        batch = Batch.objects.create(
            batch_name="2026-2029",
            admission_year=2026,
            graduation_year=2029,
        )
        self.year = AcademicYear.objects.create(
            year_name="2026-2027",
            start_date=date(2026, 8, 1),
            end_date=date(2027, 7, 31),
        )
        self.semester = Semester.objects.create(
            academic_year=self.year,
            semester_number=1,
        )
        self.student = Student.objects.create(
            register_number="RES001",
            first_name="Result",
            last_name="Student",
            email="results@example.com",
            phone="1234567890",
            date_of_birth=date(2005, 1, 1),
            gender="Female",
            admission_year=2026,
            department=self.department,
            batch=batch,
        )
        self.student_semester = StudentSemester.objects.create(
            student=self.student,
            academic_year=self.year,
            semester=self.semester,
            status="completed",
        )
        self.subject_one = Subject.objects.create(
            subject_code="RES101",
            subject_name="Results One",
            department=self.department,
            semester=self.semester,
            credits=3,
        )
        self.subject_two = Subject.objects.create(
            subject_code="RES102",
            subject_name="Results Two",
            department=self.department,
            semester=self.semester,
            credits=4,
        )

    def create_marks(self, subject, external_mark=80, complete=True):
        values = {
            "internal_exam_1": 40,
            "internal_exam_2": 40,
            "quiz_1": 5,
            "quiz_2": 5,
            "assignment_mark": 4,
            "seminar_mark": 4,
            "external_mark": external_mark,
        }
        if not complete:
            values["external_mark"] = None
        return Marks.objects.create(
            student_semester=self.student_semester,
            subject=subject,
            **values,
        )

    def test_grade_and_pass_status_are_deterministic(self):
        self.assertEqual(calculate_grade(95), ("O", 10))
        marks = self.create_marks(self.subject_one)
        result = Result.objects.get(
            student_semester=self.student_semester,
            subject=self.subject_one,
        )
        self.assertEqual(result.result, "PASS")
        self.assertEqual(result.grade, "A+")
        self.assertEqual(result.credits, 3)
        self.assertEqual(result.total_mark, round(marks.semester_mark, 2))

    def test_incomplete_marks_create_pending_result(self):
        self.create_marks(self.subject_one, complete=False)
        result = Result.objects.get(subject=self.subject_one)
        self.assertEqual(result.result, "PENDING")
        self.assertIsNone(result.total_mark)
        self.assertIsNone(result.grade_point)

    def test_semester_gpa_uses_subject_credits(self):
        self.create_marks(self.subject_one)
        self.create_marks(self.subject_two, external_mark=60)
        gpa = calculate_semester_gpa(self.student_semester)
        self.assertEqual(gpa["status"], "COMPLETE")
        self.assertEqual(gpa["credits"], 7)
        self.assertIsNotNone(gpa["gpa"])

    def test_semester_gpa_is_pending_when_any_subject_is_incomplete(self):
        self.create_marks(self.subject_one)
        self.assertEqual(
            calculate_semester_gpa(self.student_semester)["status"],
            "PENDING",
        )

    def test_student_results_and_gpa_are_pending_when_internal_marks_are_unpublished(self):
        marks = self.create_marks(self.subject_one)
        marks.external_published = True
        marks.save()

        rows = get_semester_result_rows(
            self.student_semester,
            published_external_only=True,
        )

        self.assertEqual(rows[0].result, "PENDING")
        self.assertIsNone(rows[0].total_mark)
        self.assertEqual(
            calculate_semester_gpa(
                self.student_semester,
                published_external_only=True,
            )["status"],
            "PENDING",
        )

    def test_cgpa_uses_completed_historical_semesters_and_credits(self):
        self.create_marks(self.subject_one)
        self.create_marks(self.subject_two, external_mark=60)

        second_semester = Semester.objects.create(
            academic_year=self.year,
            semester_number=2,
        )
        second_subject = Subject.objects.create(
            subject_code="RES103",
            subject_name="Results History",
            department=self.department,
            semester=second_semester,
            credits=3,
        )
        second_record = StudentSemester.objects.create(
            student=self.student,
            academic_year=self.year,
            semester=second_semester,
            status="completed",
        )
        Marks.objects.create(
            student_semester=second_record,
            subject=second_subject,
            internal_exam_1=40,
            internal_exam_2=40,
            quiz_1=5,
            quiz_2=5,
            assignment_mark=4,
            seminar_mark=4,
            external_mark=90,
        )

        cgpa = calculate_cgpa(self.student)

        self.assertEqual(cgpa["status"], "COMPLETE")
        self.assertEqual(cgpa["credits"], 10)
        self.assertEqual(cgpa["semesters"], 2)
        self.assertIsNotNone(cgpa["cgpa"])

    def test_student_results_view_is_read_only(self):
        user = CustomUser.objects.create_user(
            username="RES001",
            password="strong-password-123",
            role=CustomUser.STUDENT,
        )
        self.student.user = user
        self.student.save(update_fields=["user"])
        self.client.force_login(user)

        response = self.client.get("/student/results/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Results and GPA")

    def test_student_results_hide_unpublished_external_result(self):
        user = CustomUser.objects.create_user(
            username="unpublished-result",
            password="strong-password-123",
            role=CustomUser.STUDENT,
        )
        self.student.user = user
        self.student.save(update_fields=["user"])
        self.create_marks(self.subject_one, external_mark=80)
        self.client.force_login(user)
        response = self.client.get("/student/results/")
        self.assertContains(response, "Pending")
        self.assertNotContains(response, "80.00 / 100")
