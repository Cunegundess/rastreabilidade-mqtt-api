from datetime import datetime
from ninja import Schema


class EventIn(Schema):
    tag_epc: str
    location: str
    timestamp: str


class EventOut(Schema):
    event_id: int
    tag_epc: str
    location: str
    protocol: str
    processing_latency_ms: float
    is_duplicate: bool


class MetricSummary(Schema):
    total_events: int
    http_events: int
    mqtt_events: int
    duplicate_count: int
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
