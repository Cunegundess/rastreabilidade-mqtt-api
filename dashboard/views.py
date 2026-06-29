import math
import logging
from datetime import timedelta

from django.db.models import Avg, Count
from django.db.models.functions import TruncMinute
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone

from events.models import Event, ProcessingMetrics, Location

logger = logging.getLogger(__name__)


def dashboard_index(request):
    return render(request, "dashboard/index.html")


def dashboard_metrics_api(request):
    total = Event.objects.count()
    http_count = Event.objects.filter(protocol="HTTP").count()
    mqtt_count = Event.objects.filter(protocol="MQTT").count()
    dup_count = Event.objects.filter(is_duplicate=True).count()
    dup_rate = round((dup_count / total * 100), 2) if total > 0 else 0.0

    agg = ProcessingMetrics.objects.aggregate(
        avg_lat=Avg("total_time_ms"),
    )
    avg_latency = round(agg["avg_lat"] or 0.0, 2)

    latencies = list(
        ProcessingMetrics.objects.order_by("total_time_ms")
        .values_list("total_time_ms", flat=True)
    )
    n = len(latencies)
    p50 = round(latencies[int(n * 0.5)] if n else 0.0, 2)
    p95 = round(latencies[int(n * 0.95)] if n else 0.0, 2)
    p99 = round(latencies[int(n * 0.99)] if n else 0.0, 2)

    last_24h = timezone.now() - timedelta(hours=24)
    http_24h = Event.objects.filter(protocol="HTTP", received_at__gte=last_24h).count()
    mqtt_24h = Event.objects.filter(protocol="MQTT", received_at__gte=last_24h).count()

    data = {
        "total_events": total,
        "http_events": http_count,
        "mqtt_events": mqtt_count,
        "http_24h": http_24h,
        "mqtt_24h": mqtt_24h,
        "duplicate_count": dup_count,
        "duplicate_rate": dup_rate,
        "avg_latency_ms": avg_latency,
        "p50_latency_ms": p50,
        "p95_latency_ms": p95,
        "p99_latency_ms": p99,
    }
    return JsonResponse(data)


def dashboard_timeline_api(request):
    minutes = int(request.GET.get("minutes", 30))
    since = timezone.now() - timedelta(minutes=minutes)

    qs = (
        Event.objects
        .filter(received_at__gte=since)
        .annotate(minute=TruncMinute("received_at"))
        .values("minute", "protocol")
        .annotate(count=Count("id"))
        .order_by("minute")
    )
    timeline = []
    for entry in qs:
        timeline.append({
            "minute": entry["minute"].isoformat() if entry["minute"] else "",
            "protocol": entry["protocol"],
            "count": entry["count"],
        })
    return JsonResponse({"timeline": timeline})


def dashboard_recent_api(request):
    page = max(1, int(request.GET.get("page", 1)))
    page_size = min(100, max(5, int(request.GET.get("page_size", 20))))
    protocol = request.GET.get("protocol") or None
    is_duplicate = request.GET.get("is_duplicate") or None
    location = request.GET.get("location") or None

    qs = Event.objects.select_related("tag", "tag__asset", "location")

    if protocol:
        qs = qs.filter(protocol=protocol.upper())
    if is_duplicate is not None:
        val = is_duplicate.lower()
        if val == "true" or val == "1" or val == "sim":
            qs = qs.filter(is_duplicate=True)
        elif val == "false" or val == "0" or val == "nao":
            qs = qs.filter(is_duplicate=False)
    if location:
        qs = qs.filter(location__name__icontains=location)

    total = qs.count()
    total_pages = max(1, math.ceil(total / page_size))
    page = min(page, total_pages)

    offset = (page - 1) * page_size
    events_qs = qs.order_by("-received_at")[offset:offset + page_size]

    events_data = [
        {
            "id": e.id,
            "tag_epc": e.tag.epc,
            "asset": e.tag.asset.name if e.tag.asset else "-",
            "location": e.location.name,
            "protocol": e.protocol,
            "latency_ms": e.processing_latency_ms,
            "is_duplicate": e.is_duplicate,
            "received_at": e.received_at.isoformat(),
        }
        for e in events_qs
    ]

    locations = list(
        Location.objects.values_list("name", flat=True).order_by("name")
    )

    return JsonResponse({
        "events": events_data,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
        "locations": locations,
    })
