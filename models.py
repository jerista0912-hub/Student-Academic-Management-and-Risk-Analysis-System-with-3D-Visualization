from django.core.exceptions import ValidationError
from django.db import models

from academics.models import AcademicYear, BatchSemester, Department, Semester, Subject

class DayOrder(models.Model):
    DAY_ORDER_CHOICES = [(number, f"Day Order {roman}") for number, roman in enumerate(
        ("I", "II", "III", "IV", "V", "VI"),
        start=1,
    )]

    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.PROTECT,
        related_name="day_orders",
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.PROTECT,
        related_name="day_orders",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="day_orders",
    )
    order_number = models.PositiveSmallIntegerField(choices=DAY_ORDER_CHOICES)
    period_count = models.PositiveSmallIntegerField(default=6)

    class Meta:
        ordering = ["order_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["academic_year", "semester", "department", "order_number"],
                name="unique_day_order_context",
            ),
        ]

    @property
    def display_name(self):
        return self.get_order_number_display()

    def clean(self):
        errors = {}
        if self.semester_id and self.academic_year_id:
            if self.semester.academic_year_id != self.academic_year_id:
                errors["semester"] = "Semester must belong to the selected academic year."
        if self.pk and self.semester_id and self.department_id:
            incompatible_subjects = self.periods.filter(
                subject__semester=self.semester,
            ).exclude(subject__department=self.department)
            if incompatible_subjects.exists():
                errors["department"] = "Department must match all assigned subjects."
        if self.period_count < 1:
            errors["period_count"] = "Period count must be at least 1."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.display_name} - {self.department} - {self.semester}"


class DayOrderPeriod(models.Model):
    day_order = models.ForeignKey(
        DayOrder,
        on_delete=models.CASCADE,
        related_name="periods",
    )
    period_number = models.PositiveSmallIntegerField()
    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="day_order_periods",
    )

    class Meta:
        ordering = ["period_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["day_order", "period_number"],
                name="unique_period_per_day_order",
            ),
        ]

    def clean(self):
        if not self.day_order_id or not self.subject_id:
            return
        errors = {}
        if self.subject.semester_id != self.day_order.semester_id:
            errors["subject"] = "Subject must belong to the selected semester."
        if self.subject.department_id != self.day_order.department_id:
            errors["subject"] = "Subject must belong to the selected department."
        if self.period_number < 1 or self.period_number > self.day_order.period_count:
            errors["period_number"] = (
                f"Period number must be between 1 and {self.day_order.period_count}."
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.day_order.display_name} - Period {self.period_number} - {self.subject}"


class DayOrderDate(models.Model):
    date = models.DateField()
    day_order = models.ForeignKey(
        DayOrder,
        on_delete=models.PROTECT,
        related_name="calendar_dates",
    )

    class Meta:
        ordering = ["-date", "day_order__department", "day_order__semester"]
        constraints = [
            models.UniqueConstraint(
                fields=["date", "day_order"],
                name="unique_day_order_date_mapping",
            ),
        ]

    def clean(self):
        if not self.date or not self.day_order_id:
            return
        duplicate_context = DayOrderDate.objects.filter(
            date=self.date,
            day_order__academic_year=self.day_order.academic_year,
            day_order__semester=self.day_order.semester,
            day_order__department=self.day_order.department,
        ).exclude(pk=self.pk)
        if duplicate_context.exists():
            raise ValidationError(
                {"date": "A Day Order is already configured for this date and academic context."}
            )
        academic_year = self.day_order.academic_year
        if not academic_year.start_date <= self.date <= academic_year.end_date:
            raise ValidationError(
                {"date": "Date must fall within the selected academic year."}
            )
        semester = self.day_order.semester
        if semester.start_date and self.date < semester.start_date:
            raise ValidationError({"date": "Date must fall within the selected semester."})
        if semester.end_date and self.date > semester.end_date:
            raise ValidationError({"date": "Date must fall within the selected semester."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    @property
    def academic_year(self):
        return self.day_order.academic_year

    @property
    def semester(self):
        return self.day_order.semester

    @property
    def department(self):
        return self.day_order.department

    def __str__(self):
        return f"{self.date} - {self.day_order.display_name} - {self.department}"



class ExamSchedule(models.Model):
    EXAM_TYPE_CHOICES = [
        ("internal_1", "Internal Exam 1"),
        ("internal_2", "Internal Exam 2"),
        ("external", "External Examination"),
    ]

    batch_semester = models.ForeignKey(
        "academics.BatchSemester",
        on_delete=models.PROTECT,
        related_name="exam_schedules",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="exam_schedules",
    )
    exam_type = models.CharField(
        max_length=20,
        choices=EXAM_TYPE_CHOICES,
    )
    exam_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    published = models.BooleanField(default=False)
    published_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    published_by = models.ForeignKey(
        "accounts.CustomUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="published_exam_schedules",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["exam_date", "start_time", "subject__subject_code"]
        constraints = [
            models.UniqueConstraint(
                fields=["batch_semester", "subject", "exam_type"],
                name="unique_exam_schedule_entry",
            ),
        ]
        indexes = [
            models.Index(
                fields=["batch_semester", "exam_date"],
                name="exam_batch_date_idx",
            ),
            models.Index(
                fields=["published", "exam_date"],
                name="exam_published_date_idx",
            ),
            models.Index(
                fields=["subject", "exam_date"],
                name="exam_subject_date_idx",
            ),
        ]

    def clean(self):
        errors = {}

        if not self.batch_semester_id or not self.subject_id:
            return

        batch_semester = self.batch_semester
        subject = self.subject

        if subject.semester_id != batch_semester.semester_id:
            errors["subject"] = (
                "Subject must belong to the selected batch semester."
            )

        if self.start_time and self.end_time:
            if self.start_time >= self.end_time:
                errors["end_time"] = (
                    "End time must be later than start time."
                )

        if self.exam_date:
            semester = batch_semester.semester
            academic_year = batch_semester.academic_year

            start_date = batch_semester.start_date or semester.start_date
            end_date = batch_semester.end_date or semester.end_date

            if start_date is None:
                start_date = academic_year.start_date

            if end_date is None:
                end_date = academic_year.end_date

            if start_date and self.exam_date < start_date:
                errors["exam_date"] = (
                    "Exam date must fall within the selected academic period."
                )

            if end_date and self.exam_date > end_date:
                errors["exam_date"] = (
                    "Exam date must fall within the selected academic period."
                )

        if errors:
            raise ValidationError(errors)
    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.subject.subject_code} - "
            f"{self.get_exam_type_display()} - "
            f"{self.exam_date}"
        )