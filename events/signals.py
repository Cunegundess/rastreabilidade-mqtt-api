from django.db.models.signals import post_save
from django.dispatch import receiver

from .logger import logger
from .models import Event


@receiver(post_save, sender=Event)
def event_post_save(sender, instance, created, **kwargs):
    if created:
        logger.debug(
            "Signal: Event saved",
            extra={"event_id": instance.pk, "protocol": instance.protocol},
        )
