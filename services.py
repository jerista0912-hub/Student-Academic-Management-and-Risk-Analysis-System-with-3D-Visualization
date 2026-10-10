from decimal import Decimal, ROUND_HALF_UP

from academics.models import Subject
from marks.models import Marks

from .models import Result


GRADE_BANDS = (
    (Decimal("90"), "O", Decimal("10")),
    (Decimal("80"), "A+", Decimal("9")),
    (Decimal("70"), "A", Decimal("8")),
    (Decimal("60"), "B+", Decimal("7")),
    (Decimal("50"), "B", Decimal("6")),
    (Decimal("40"), "C", Decimal("5")),
)

INTERNAL_MARK_FIELDS = (
    "internal_exam_1",
    "internal_exam_2",
    "quiz_1",
    "quiz_2",
    "assignment_mark",
    "seminar_mark",
)


def has_complete_internal_marks(marks):
    return bool(marks) and all(
        getattr(marks, field_name) is not None
        for field_name in INTERNAL_MARK_FIELDS
    )


def is_student_visible_mark(marks):
    return bool(
        marks
        and marks.internal_published
        and has_complete_internal_marks(marks)
        and marks.external_published
        and marks.is_complete
    )


def _round(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_grade(total_mark):
    total_mark = Decimal(total_mark)
    for minimum, grade, grade_point in GRADE_BANDS:
        if total_mark >= minimum:
            return grade, grade_point
    return "F", Decimal("0")


def calculate_result_from_marks(marks):
    if not marks or not marks.is_complete:
        return {
            "internal_mark": None,
            "external_mark": None,
            "total_mark": None,
            "grade": "",
            "grade_point": None,
            "result": "PENDING",
            "credits": marks.subject.credits if marks else 0,
        }

    total_mark = _round(Decimal(str(marks.semester_mark)))
    grade, grade_point = calculate_grade(total_mark)
    result = "PASS" if marks.is_pass else "REAPPEAR"

    return {
        "internal_mark": _round(Decimal(str(marks.internal_converted))),
        "external_mark": _round(Decimal(str(marks.external_converted))),
        "total_mark": total_mark,
        "grade": grade,
        "grade_point": grade_point,
        "result": result,
        "credits": marks.subject.credits,
    }


def sync_result_from_marks(marks):
    values = calculate_result_from_marks(marks)
    result, _ = Result.objects.update_or_create(
        student_semester=marks.student_semester,
        subject=marks.subject,
        defaults=values,
    )
    return result


def calculate_semester_gpa(student_semester, published_external_only=False):
    subjects = Subject.objects.filter(
        department=student_semester.student.department,
        semester=student_semester.semester,
    )
    marks_by_subject = {
        mark.subject_id: mark
        for mark in Marks.objects.filter(
            student_semester=student_semester,
            subject__in=subjects,
        ).select_related("subject")
    }

    if not subjects.exists() or any(
        subject.id not in marks_by_subject
        or not marks_by_subject[subject.id].is_complete
        or (
            published_external_only
            and not is_student_visible_mark(marks_by_subject[subject.id])
        )
        for subject in subjects
    ):
        return {"status": "PENDING", "gpa": None, "credits": 0}

    total_points = Decimal("0")
    total_credits = 0
    for subject in subjects:
        mark = marks_by_subject[subject.id]
        _, grade_point = calculate_grade(Decimal(str(mark.semester_mark)))
        total_points += grade_point * subject.credits
        total_credits += subject.credits

    return {
        "status": "COMPLETE",
        "gpa": _round(total_points / total_credits),
        "credits": total_credits,
    }


def get_semester_result_rows(student_semester, published_external_only=False):
    subjects = Subject.objects.filter(
        department=student_semester.student.department,
        semester=student_semester.semester,
    ).order_by("subject_code")
    marks_by_subject = {
        mark.subject_id: mark
        for mark in Marks.objects.filter(
            student_semester=student_semester,
            subject__in=subjects,
        ).select_related("subject")
    }
    results_by_subject = {
        result.subject_id: result
        for result in Result.objects.filter(
            student_semester=student_semester,
            subject__in=subjects,
        ).select_related("subject")
    }

    rows = []
    for subject in subjects:
        result = results_by_subject.get(subject.id)
        mark = marks_by_subject.get(subject.id)
        if published_external_only:
            pending_values = calculate_result_from_marks(None)
            pending_values["credits"] = subject.credits
            if is_student_visible_mark(mark):
                pending_values = calculate_result_from_marks(mark)
            result = Result(student_semester=student_semester, subject=subject, **pending_values)
        elif not result:
            result = Result(
                student_semester=student_semester, subject=subject,
                **calculate_result_from_marks(mark),
            )
        rows.append(result)
    return rows


def calculate_cgpa(student, published_external_only=False):
    completed_records = student.semester_records.filter(
        status="completed"
    ).select_related("student", "semester")
    total_points = Decimal("0")
    total_credits = 0
    included_semesters = 0

    for record in completed_records:
        semester_gpa = calculate_semester_gpa(
            record,
            published_external_only=published_external_only,
        )
        if semester_gpa["status"] != "COMPLETE":
            continue
        total_points += semester_gpa["gpa"] * semester_gpa["credits"]
        total_credits += semester_gpa["credits"]
        included_semesters += 1

    return {
        "status": "COMPLETE" if total_credits else "PENDING",
        "cgpa": _round(total_points / total_credits) if total_credits else None,
        "credits": total_credits,
        "semesters": included_semesters,
    }