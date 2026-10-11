from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import ExamSchedule


def _validate_batch_semester_for_create(batch_semester):
    if batch_semester.status == "completed":
        raise ValidationError(
            "Exam schedules cannot be created for a completed batch semester."
        )


def _validate_batch_semester_for_publish(batch_semester):
    if batch_semester.status == "completed":
        raise ValidationError(
            "Exam schedules cannot be published for a completed batch semester."
        )


def _validate_overlap(
    *,
    batch_semester,
    exam_date,
    start_time,
    end_time,
    exclude_schedule_id=None,
):
    overlapping = ExamSchedule.objects.filter(
        batch_semester=batch_semester,
        exam_date=exam_date,
        start_time__lt=end_time,
        end_time__gt=start_time,
    )

    if exclude_schedule_id is not None:
        overlapping = overlapping.exclude(pk=exclude_schedule_id)

    if overlapping.exists():
        raise ValidationError(
            "Exam schedule overlaps with another exam in the same batch semester."
        )


@transaction.atomic
def create_exam_schedule(
    *,
    batch_semester,
    subject,
    exam_type,
    exam_date,
    start_time,
    end_time,
):
    _validate_batch_semester_for_create(batch_semester)

    _validate_overlap(
        batch_semester=batch_semester,
        exam_date=exam_date,
        start_time=start_time,
        end_time=end_time,
    )

    schedule = ExamSchedule(
        batch_semester=batch_semester,
        subject=subject,
        exam_type=exam_type,
        exam_date=exam_date,
        start_time=start_time,
        end_time=end_time,
    )

    schedule.save()
    return schedule


@transaction.atomic
def update_exam_schedule(
    *,
    schedule,
    batch_semester,
    subject,
    exam_type,
    exam_date,
    start_time,
    end_time,
):
    if schedule.published:
        raise ValidationError(
            "Published exam schedules must be unpublished before editing."
        )

    _validate_batch_semester_for_create(batch_semester)

    _validate_overlap(
        batch_semester=batch_semester,
        exam_date=exam_date,
        start_time=start_time,
        end_time=end_time,
        exclude_schedule_id=schedule.pk,
    )

    schedule.batch_semester = batch_semester
    schedule.subject = subject
    schedule.exam_type = exam_type
    schedule.exam_date = exam_date
    schedule.start_time = start_time
    schedule.end_time = end_time
    schedule.save()

    return schedule


@transaction.atomic
def publish_exam_schedule(*, schedule, user):
    _validate_batch_semester_for_publish(schedule.batch_semester)

    if schedule.published:
        return schedule

    schedule.published = True
    schedule.published_at = timezone.now()
    schedule.published_by = user
    schedule.save(
        update_fields=[
            "published",
            "published_at",
            "published_by",
            "updated_at",
        ]
    )

    return schedule


@transaction.atomic
def unpublish_exam_schedule(schedule):
    if not schedule.published:
        return schedule

    schedule.published = False
    schedule.published_at = None
    schedule.published_by = None
    schedule.save(
        update_fields=[
            "published",
            "published_at",
            "published_by",
            "updated_at",
        ]
    )

    return schedule


@transaction.atomic
def delete_exam_schedule(schedule):
    if schedule.published:
        raise ValidationError(
            "Published exam schedules must be unpublished before deletion."
        )

    schedule.delete()