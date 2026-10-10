from django.db.models.signals import post_save
from django.dispatch import receiver

from results.services import sync_result_from_marks

from .models import Marks


@receiver(post_save, sender=Marks)
def update_result_after_marks_save(sender, instance, **kwargs):
    sync_result_from_marks(instance)