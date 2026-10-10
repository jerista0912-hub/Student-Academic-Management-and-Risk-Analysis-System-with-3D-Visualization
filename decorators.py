from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect

from .models import CustomUser


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, "Please sign in to access that page.")
                return redirect("login")

            if request.user.role != role:
                messages.error(request, "You are not authorized to access that page.")

                if request.user.role == CustomUser.STUDENT:
                    return redirect("student_dashboard")

                if request.user.role == CustomUser.FACULTY:
                    return redirect("faculty_dashboard")

                return redirect("admin_dashboard")

            # ==================================================
            # STUDENT LIFECYCLE ACCESS
            # ==================================================

            if role == CustomUser.STUDENT:
                from students.models import Student

                student = Student.objects.filter(
                    user=request.user
                ).first()

                if student is None:
                    logout(request)
                    messages.error(
                        request,
                        "Student profile is unavailable.",
                    )
                    return redirect("login")

                if student.status not in {
                    Student.ADMITTED,
                    Student.ACTIVE,
                }:
                    logout(request)

                    if student.status == Student.ALUMNI:
                        messages.error(
                            request,
                            "This account belongs to an alumni student. "
                            "Alumni access is not available yet.",
                        )
                    else:
                        messages.error(
                            request,
                            f"Student access is unavailable because the "
                            f"student status is {student.get_status_display()}.",
                        )

                    return redirect("login")

            # ==================================================
            # FACULTY LIFECYCLE ACCESS
            # ==================================================

            if role == CustomUser.FACULTY:
                from faculty.models import Faculty

                faculty = Faculty.objects.filter(
                    user=request.user
                ).first()

                if faculty is None or faculty.status != Faculty.ACTIVE:
                    logout(request)
                    messages.error(
                        request,
                        "Faculty access is unavailable because this faculty account is inactive or relieved.",
                    )
                    return redirect("login")

            return view(request, *args, **kwargs)

        return wrapped

    return decorator


student_required = role_required(CustomUser.STUDENT)
faculty_required = role_required(CustomUser.FACULTY)