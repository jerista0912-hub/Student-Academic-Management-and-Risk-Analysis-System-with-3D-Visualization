from django.db import models


class Result(models.Model):

    RESULT_CHOICES = [
        ("PENDING", "Pending"),
        ("PASS", "Pass"),
        ("FAIL", "Fail"),
        ("REAPPEAR", "Reappear"),
    ]

    student_semester = models.ForeignKey(
        "academics.StudentSemester",
        on_delete=models.CASCADE,
        related_name="results"
    )

    subject = models.ForeignKey(
        "academics.Subject",
        on_delete=models.PROTECT,
        related_name="results"
    )

    internal_mark = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    external_mark = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    total_mark = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True
    )

    grade = models.CharField(
        max_length=3,
        blank=True
    )

    grade_point = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True
    )

    result = models.CharField(
        max_length=10,
        choices=RESULT_CHOICES,
        default="PENDING"
    )

    credits = models.PositiveSmallIntegerField(
        default=0
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "student_semester",
                    "subject"
                ],
                name="unique_result_per_student_semester_subject"
            )
        ]

    @property
    def is_pending(self):
        return self.result == "PENDING"

    def __str__(self):
        return (
            f"{self.student_semester.student.register_number} - "
            f"{self.subject.subject_name} - "
            f"{self.result}"
        )