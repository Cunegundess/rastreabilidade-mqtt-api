import logging
from datetime import timedelta
from collections import Counter

from django.db.models import Avg, Count
from django.db.models.functions import TruncMinute
from django.utils import timezone
from ninja import NinjaAPI

from events.models import Event, ProcessingMetrics
from events.services import ProcessingService
from .schemas import EventIn, EventOut, MetricSummary

logger = logging.getLogger("api.endpoints")

api = NinjaAPI(
    title="Traceability API",
    version="1.0.0",
    description="HTTP/REST API for the traceability system — "
                "part of the experimental comparison between "
                "Request-Response and Event-Driven architectures.",
)


@api.post("/events", response=EventOut, summary="Submit an RFID event")
def create_event(request, payload: EventIn):
    logger.info("REST request received", extra={
        "tag_epc": payload.tag_epc,
        "location": payload.location,
    })
    result = ProcessingService.process_event(
        tag_epc=payload.tag_epc,
        location_name=payload.location,
        timestamp=payload.timestamp,
        protocol="HTTP",
        raw_payload=payload.dict(),
    )
    return EventOut(**result)


@api.get("/events", response=list[EventOut], summary="List recent events")
def list_events(
    request,
    limit: int = 50,
    protocol: str | None = None,
    is_duplicate: bool | None = None,
):
    qs = Event.objects.select_related("tag", "location").order_by("-received_at")
    if protocol:
        qs = qs.filter(protocol=protocol.upper())
    if is_duplicate is not None:
        qs = qs.filter(is_duplicate=is_duplicate)
    events = qs[:limit]
    return [
        EventOut(
            event_id=e.id,
            tag_epc=e.tag.epc,
            location=e.location.name,
            protocol=e.protocol,
            processing_latency_ms=e.processing_latency_ms or 0.0,
            is_duplicate=e.is_duplicate,
        )
        for e in events
    ]


@api.get("/metrics", response=MetricSummary, summary="Aggregated metrics")
def get_metrics(request):
    total = Event.objects.count()
    http_count = Event.objects.filter(protocol="HTTP").count()
    mqtt_count = Event.objects.filter(protocol="MQTT").count()
    dup_count = Event.objects.filter(is_duplicate=True).count()

    agg = ProcessingMetrics.objects.aggregate(
        avg_lat=Avg("total_time_ms"),
    )

    latencies = list(
        ProcessingMetrics.objects.order_by("total_time_ms")
        .values_list("total_time_ms", flat=True)
    )
    n = len(latencies)
    p50 = latencies[int(n * 0.5)] if n else 0.0
    p95 = latencies[int(n * 0.95)] if n else 0.0
    p99 = latencies[int(n * 0.99)] if n else 0.0

    return MetricSummary(
        total_events=total,
        http_events=http_count,
        mqtt_events=mqtt_count,
        duplicate_count=dup_count,
        avg_latency_ms=round(agg["avg_lat"] or 0.0, 2),
        p50_latency_ms=round(p50, 2),
        p95_latency_ms=round(p95, 2),
        p99_latency_ms=round(p99, 2),
    )


@api.get("/events/timeline", summary="Events per minute for charts")
def event_timeline(request, minutes: int = 30):
    since = timezone.now() - timedelta(minutes=minutes)
    qs = (
        Event.objects
        .filter(received_at__gte=since)
        .annotate(minute=TruncMinute("received_at"))
        .values("minute", "protocol")
        .annotate(count=Count("id"))
        .order_by("minute")
    )
    return list(qs)
