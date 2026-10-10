from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear, Batch, Department, Semester, Subject, StudentSemester
from students.models import Student
from .models import Faculty, FacultyLifecycleHistory
from .services import activate_faculty, deactivate_faculty, relieve_faculty


class FacultyLifecycleTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username="faculty-admin",
            password="admin-password-123",
        )
        self.department = Department.objects.create(department_name="Faculty Lifecycle CS")
        self.faculty = Faculty.objects.create(
            faculty_id="FL001",
            first_name="Faculty",
            last_name="Lifecycle",
            email="faculty.lifecycle@example.com",
            phone="1234567890",
            department=self.department,
            designation="Lecturer",
        )

    def test_default_active_and_supported_transitions(self):
        self.assertEqual(self.faculty.status, Faculty.ACTIVE)
        deactivate_faculty(self.faculty, reason="Study leave", changed_by=self.admin)
        self.faculty.refresh_from_db()
        self.assertEqual(self.faculty.status, Faculty.INACTIVE)
        activate_faculty(self.faculty, reason="Returned", changed_by=self.admin)
        relieve_faculty(self.faculty, reason="Relieved", changed_by=self.admin)
        self.faculty.refresh_from_db()
        self.assertEqual(self.faculty.status, Faculty.RELIEVED)
        self.assertEqual(FacultyLifecycleHistory.objects.filter(faculty=self.faculty).count(), 3)

    def test_invalid_relieved_reactivation_rejected(self):
        relieve_faculty(self.faculty, reason="Left college", changed_by=self.admin)
        with self.assertRaises(ValidationError):
            activate_faculty(self.faculty, reason="Not allowed", changed_by=self.admin)

    def test_admin_transition_preserves_history_and_reason(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("transition_faculty_lifecycle", args=[self.faculty.id, "deactivate"]),
            {"reason": "Study leave"},
        )
        self.assertRedirects(response, reverse("manage_faculty"))
        self.assertTrue(any("status updated" in str(message) for message in get_messages(response.wsgi_request)))
        history = FacultyLifecycleHistory.objects.get(faculty=self.faculty)
        self.assertEqual(history.reason, "Study leave")

    def test_protected_faculty_delete_is_handled(self):
        year = AcademicYear.objects.create(
            year_name="2045-2046",
            start_date=date(2045, 8, 1),
            end_date=date(2046, 7, 31),
        )
        semester = Semester.objects.create(academic_year=year, semester_number=1)
        Subject.objects.create(
            subject_code="FL101",
            subject_name="Faculty Subject",
            department=self.department,
            semester=semester,
            faculty=self.faculty,
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse("delete_faculty", args=[self.faculty.id]))
        self.assertRedirects(response, reverse("manage_faculty"))
        self.assertTrue(Faculty.objects.filter(pk=self.faculty.pk).exists())
        self.assertTrue(any("cannot be permanently deleted" in str(message) for message in get_messages(response.wsgi_request)))

    def test_faculty_get_only_renders_confirmation(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("delete_faculty", args=[self.faculty.id]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Faculty.objects.filter(pk=self.faculty.pk).exists())

    def test_history_free_faculty_can_be_deleted(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("delete_faculty", args=[self.faculty.id]))
        self.assertRedirects(response, reverse("manage_faculty"))
        self.assertFalse(Faculty.objects.filter(pk=self.faculty.pk).exists())

    def test_inactive_faculty_cannot_use_normal_login_path(self):
        user = get_user_model().objects.create_user(
            username=self.faculty.faculty_id,
            password="faculty-password",
            role="FACULTY",
        )
        self.faculty.user = user
        self.faculty.save(update_fields=["user"])
        deactivate_faculty(self.faculty, reason="Inactive", changed_by=self.admin)
        response = self.client.post(
            reverse("login"),
            {"username": self.faculty.faculty_id, "password": "faculty-password"},
        )
        self.assertContains(response, "Invalid Password")

    def test_inactive_faculty_session_cannot_access_dashboard(self):
        user = get_user_model().objects.create_user(username="inactive-session", password="password", role="FACULTY")
        self.faculty.user = user
        self.faculty.save(update_fields=["user"])
        deactivate_faculty(self.faculty, reason="Inactive", changed_by=self.admin)
        self.client.force_login(user)
        session = self.client.session
        session["faculty_id"] = self.faculty.faculty_id
        session.save()
        response = self.client.get(reverse("faculty_dashboard"))
        self.assertRedirects(response, reverse("login"))

    def test_relieved_faculty_session_cannot_access_dashboard(self):
        user = get_user_model().objects.create_user(username="relieved-session", password="password", role="FACULTY")
        self.faculty.user = user
        self.faculty.save(update_fields=["user"])
        relieve_faculty(self.faculty, reason="Relieved", changed_by=self.admin)
        self.client.force_login(user)
        session = self.client.session
        session["faculty_id"] = self.faculty.faculty_id
        session.save()
        response = self.client.get(reverse("faculty_dashboard"))
        self.assertRedirects(response, reverse("login"))

    def test_active_faculty_session_can_access_dashboard(self):
        user = get_user_model().objects.create_user(username="active-session", password="password", role="FACULTY")
        self.faculty.user = user
        self.faculty.save(update_fields=["user"])
        self.client.force_login(user)
        session = self.client.session
        session["faculty_id"] = self.faculty.faculty_id
        session.save()
        response = self.client.get(reverse("faculty_dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_inactive_faculty_cannot_submit_marks_or_attendance(self):
        user = get_user_model().objects.create_user(username="inactive-operations", password="password", role="FACULTY")
        self.faculty.user = user
        self.faculty.save(update_fields=["user"])
        deactivate_faculty(self.faculty, reason="Inactive", changed_by=self.admin)
        self.client.force_login(user)
        session = self.client.session
        session["faculty_id"] = self.faculty.faculty_id
        session.save()
        self.assertRedirects(self.client.post(reverse("enter_marks", args=[1, 1])), reverse("login"))
        self.assertRedirects(self.client.post(reverse("take_attendance", args=[1])), reverse("login"))

    def test_relieved_faculty_cannot_submit_marks_or_attendance(self):
        user = get_user_model().objects.create_user(username="relieved-operations", password="password", role="FACULTY")
        self.faculty.user = user
        self.faculty.save(update_fields=["user"])
        relieve_faculty(self.faculty, reason="Relieved", changed_by=self.admin)
        self.client.force_login(user)
        session = self.client.session
        session["faculty_id"] = self.faculty.faculty_id
        session.save()
        self.assertRedirects(self.client.post(reverse("enter_marks", args=[1, 1])), reverse("login"))
        self.assertRedirects(self.client.post(reverse("take_attendance", args=[1])), reverse("login"))

    def test_transition_is_atomic(self):
        with patch.object(
            FacultyLifecycleHistory.objects,
            "create",
            side_effect=RuntimeError("controlled failure"),
        ):
            with self.assertRaises(RuntimeError):
                deactivate_faculty(self.faculty, reason="Failure", changed_by=self.admin)
        self.faculty.refresh_from_db()
        self.assertEqual(self.faculty.status, Faculty.ACTIVE)
