from django.db import models
from .logger import logger


class Asset(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class Location(models.Model):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class RFIDTag(models.Model):
    epc = models.CharField("EPC", max_length=50, unique=True, db_index=True)
    asset = models.ForeignKey(
        Asset, on_delete=models.SET_NULL, null=True, blank=True, related_name="tags"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        asset_name = self.asset.name if self.asset else "sem ativo"
        return f"{self.epc} ({asset_name})"


class Event(models.Model):
    class ProtocolChoices(models.TextChoices):
        HTTP = "HTTP", "HTTP/REST"
        MQTT = "MQTT", "MQTT/Event-Driven"

    tag = models.ForeignKey(
        RFIDTag, on_delete=models.CASCADE, related_name="events"
    )
    location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name="events"
    )
    timestamp = models.DateTimeField(db_index=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)
    protocol = models.CharField(
        max_length=10, choices=ProtocolChoices.choices, db_index=True
    )
    processing_latency_ms = models.FloatField(null=True, blank=True)
    is_duplicate = models.BooleanField(default=False, db_index=True)
    duplicate_of = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True
    )
    raw_payload = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["-received_at"]
        indexes = [
            models.Index(fields=["tag", "timestamp"]),
            models.Index(fields=["protocol", "received_at"]),
        ]

    def __str__(self):
        return (
            f"Event({self.tag.epc} @ {self.location.name} "
            f"[{self.protocol}])"
        )

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            logger.debug("Event created", extra={
                "event_id": self.pk,
                "tag_epc": self.tag.epc,
                "location": self.location.name,
                "protocol": self.protocol,
                "latency_ms": self.processing_latency_ms,
                "is_duplicate": self.is_duplicate,
            })


class ProcessingMetrics(models.Model):
    event = models.OneToOneField(
        Event, on_delete=models.CASCADE, related_name="metrics"
    )
    processing_start = models.DateTimeField()
    processing_end = models.DateTimeField()
    duplicate_check_time_ms = models.FloatField(default=0.0)
    storage_time_ms = models.FloatField(default=0.0)
    total_time_ms = models.FloatField()

    class Meta:
        ordering = ["-event__received_at"]
        verbose_name_plural = "Processing metrics"

    def __str__(self):
        return f"Metrics for Event #{self.event_id} — {self.total_time_ms}ms"
