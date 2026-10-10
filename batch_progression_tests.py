from datetime import date

from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from academics.models import (
    AcademicYear,
    AttendancePublication,
    Batch,
    BatchSemester,
    Department,
    Semester,
    StudentSemester,
    Subject,
)
from academics.services import BatchLifecycleError, generate_batch_semester_timeline, promote_batch
from attendance.models import Attendance
from faculty.models import Faculty
from marks.models import Marks
from results.models import Result
from students.models import Student


class BatchProgressionEligibilityTests(TestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_superuser(
            username="progression-admin",
            password="admin-password-123",
        )
        self.department = Department.objects.create(department_name="Progression CS")
        for start_year in range(2040, 2044):
            AcademicYear.objects.create(
                year_name=f"{start_year}-{start_year + 1}",
                start_date=date(start_year, 6, 1),
                end_date=date(start_year + 1, 5, 31),
            )
        self.batch_a = Batch.objects.create(
            batch_name="2040-2043",
            admission_year=2040,
            graduation_year=2043,
        )
        self.batch_b = Batch.objects.create(
            batch_name="2041-2044",
            admission_year=2041,
            graduation_year=2044,
        )
        generate_batch_semester_timeline(self.batch_a)
        generate_batch_semester_timeline(self.batch_b)
        self.a_one = BatchSemester.objects.get(batch=self.batch_a, semester__semester_number=1)
        self.a_two = BatchSemester.objects.get(batch=self.batch_a, semester__semester_number=2)
        self.b_one = BatchSemester.objects.get(batch=self.batch_b, semester__semester_number=1)
        self.faculty = Faculty.objects.create(
            faculty_id="PROGFAC",
            first_name="Progression",
            last_name="Faculty",
            email="progression.faculty@example.com",
            phone="1234567890",
            department=self.department,
            designation="Lecturer",
        )
        self.subject = Subject.objects.create(
            subject_code="PROG101",
            subject_name="Progression Subject",
            department=self.department,
            semester=self.a_one.semester,
            faculty=self.faculty,
        )

    def _student(self, register_number, batch, status):
        student = Student.objects.create(
            register_number=register_number,
            first_name="Progression",
            last_name=register_number,
            email=f"{register_number.lower()}@example.com",
            phone="1234567890",
            date_of_birth=date(2005, 1, 1),
            admission_year=batch.admission_year,
            department=self.department,
            batch=batch,
            status=status,
        )
        record = StudentSemester.objects.create(
            student=student,
            academic_year=self.a_one.academic_year if batch == self.batch_a else self.b_one.academic_year,
            semester=self.a_one.semester if batch == self.batch_a else self.b_one.semester,
            batch_semester=self.a_one if batch == self.batch_a else self.b_one,
            status="active",
            is_current=True,
        )
        return student, record

    def test_only_active_students_progress_and_other_batch_is_unchanged(self):
        active, active_record = self._student("ACTIVE001", self.batch_a, Student.ACTIVE)
        withdrawn, withdrawn_record = self._student("WITHDRAWN001", self.batch_a, Student.WITHDRAWN)
        transferred, transferred_record = self._student("TRANSFERRED001", self.batch_a, Student.TRANSFERRED)
        discontinued, discontinued_record = self._student("DISCONTINUED001", self.batch_a, Student.DISCONTINUED)
        completed, completed_record = self._student("COMPLETED001", self.batch_a, Student.COMPLETED)
        alumni, alumni_record = self._student("ALUMNI001", self.batch_a, Student.ALUMNI)
        other, other_record = self._student("OTHER001", self.batch_b, Student.ACTIVE)
        attendance = Attendance.objects.create(
            student_semester=active_record,
            subject=self.subject,
            faculty=self.faculty,
            date=date(2040, 9, 1),
        )
        marks = Marks.objects.create(student_semester=active_record, subject=self.subject)
        result = Result.objects.get(student_semester=active_record, subject=self.subject)

        promote_batch(self.batch_a, promoted_by=self.admin, target_batch_semester=self.a_two)

        self.a_one.refresh_from_db()
        self.a_two.refresh_from_db()
        self.b_one.refresh_from_db()
        other_record.refresh_from_db()
        self.assertEqual(self.a_one.status, "completed")
        self.assertFalse(self.a_one.is_current)
        self.assertEqual(self.a_two.status, "active")
        self.assertTrue(self.a_two.is_current)
        self.assertEqual(self.b_one.status, "active")
        self.assertTrue(self.b_one.is_current)
        self.assertTrue(StudentSemester.objects.filter(student=active, is_current=True, semester=self.a_two.semester).exists())
        for record in (withdrawn_record, transferred_record, discontinued_record, completed_record, alumni_record, other_record):
            record.refresh_from_db()
            self.assertTrue(record.is_current)
            self.assertEqual(record.semester_id, self.a_one.semester_id if record.student_id != other.id else self.b_one.semester_id)
        self.assertTrue(Attendance.objects.filter(pk=attendance.pk).exists())
        self.assertTrue(Marks.objects.filter(pk=marks.pk).exists())
        self.assertTrue(Result.objects.filter(pk=result.pk).exists())

    def test_promotion_is_atomic_when_an_active_student_has_no_current_record(self):
        self._student("ACTIVE001", self.batch_a, Student.ACTIVE)
        invalid = Student.objects.create(
            register_number="ACTIVE002",
            first_name="Missing",
            last_name="Current",
            email="active002@example.com",
            phone="1234567890",
            date_of_birth=date(2005, 1, 1),
            admission_year=self.batch_a.admission_year,
            department=self.department,
            batch=self.batch_a,
            status=Student.ACTIVE,
        )
        with self.assertRaises(BatchLifecycleError):
            promote_batch(self.batch_a, promoted_by=self.admin, target_batch_semester=self.a_two)
        self.a_one.refresh_from_db()
        self.assertTrue(self.a_one.is_current)
        self.assertFalse(StudentSemester.objects.filter(student=invalid).exists())

    def test_legacy_global_activation_is_disabled(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("activate_semester", args=[self.a_one.semester_id]))
        self.assertEqual(response.status_code, 410)