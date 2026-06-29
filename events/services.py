import time
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from .logger import logger
from .models import Event, RFIDTag, Location, ProcessingMetrics


class ProcessingService:
    """Regra de negócio única compartilhada por HTTP e MQTT."""

    @staticmethod
    def _resolve_tag(epc: str) -> RFIDTag:
        tag, created = RFIDTag.objects.get_or_create(epc=epc)
        if created:
            logger.info("New RFID tag created", extra={"epc": epc})
        return tag

    @staticmethod
    def _resolve_location(name: str) -> Location:
        loc, created = Location.objects.get_or_create(name=name)
        if created:
            logger.info("New location created", extra={"loc_name": name})
        return loc

    @staticmethod
    def _check_duplicate(tag: RFIDTag, timestamp: datetime) -> tuple[bool, Event | None]:
        dupes = Event.objects.filter(
            tag=tag, timestamp=timestamp
        ).select_related("metrics")
        if dupes.exists():
            logger.warning(
                "Duplicate event detected",
                extra={"tag_epc": tag.epc, "timestamp": str(timestamp)},
            )
            return True, dupes.first()
        return False, None

    @classmethod
    def process_event(
        cls,
        tag_epc: str,
        location_name: str,
        timestamp: str | datetime,
        protocol: str,
        raw_payload: dict | None = None,
    ) -> dict:
        start_total = time.monotonic()
        processing_start_dt = timezone.now()

        logger.info(
            "Processing event",
            extra={
                "tag_epc": tag_epc,
                "loc_name": location_name,
                "protocol": protocol,
            },
        )

        # Resolve objects
        t0 = time.monotonic()
        tag = cls._resolve_tag(tag_epc)
        location = cls._resolve_location(location_name)
        resolve_time = (time.monotonic() - t0) * 1000

        # Parse timestamp
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)
            if timezone.is_naive(timestamp):
                timestamp = timezone.make_aware(timestamp)

        # Duplicate check
        t1 = time.monotonic()
        is_duplicate, duplicate_of = cls._check_duplicate(tag, timestamp)
        duplicate_check_ms = (time.monotonic() - t1) * 1000

        # Persist
        t2 = time.monotonic()
        with transaction.atomic():
            event = Event.objects.create(
                tag=tag,
                location=location,
                timestamp=timestamp,
                protocol=protocol,
                is_duplicate=is_duplicate,
                duplicate_of=duplicate_of,
                raw_payload=raw_payload,
            )
            total_ms = (time.monotonic() - start_total) * 1000
            event.processing_latency_ms = total_ms
            event.save(update_fields=["processing_latency_ms"])

            ProcessingMetrics.objects.create(
                event=event,
                processing_start=processing_start_dt,
                processing_end=timezone.now(),
                duplicate_check_time_ms=duplicate_check_ms,
                storage_time_ms=(time.monotonic() - t2) * 1000,
                total_time_ms=total_ms,
            )

        logger.info(
            "Event processed",
            extra={
                "event_id": event.pk,
                "tag_epc": tag_epc,
                "protocol": protocol,
                "total_time_ms": round(total_ms, 2),
                "is_duplicate": is_duplicate,
            },
        )

        return {
            "event_id": event.pk,
            "tag_epc": tag_epc,
            "location": location_name,
            "protocol": protocol,
            "processing_latency_ms": round(total_ms, 2),
            "is_duplicate": is_duplicate,
        }
