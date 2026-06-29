import pytest
from django.utils import timezone

from events.models import Event, RFIDTag, Location, ProcessingMetrics
from events.services import ProcessingService


@pytest.mark.django_db
class TestProcessingService:
    def test_process_event_http_creates_objects(self):
        result = ProcessingService.process_event(
            tag_epc="E200TEST001",
            location_name="Gate-A",
            timestamp=timezone.now().isoformat(),
            protocol="HTTP",
        )
        assert result["tag_epc"] == "E200TEST001"
        assert result["location"] == "Gate-A"
        assert result["protocol"] == "HTTP"
        assert result["event_id"] > 0
        assert result["is_duplicate"] is False

        # Verify database state
        assert RFIDTag.objects.filter(epc="E200TEST001").exists()
        assert Location.objects.filter(name="Gate-A").exists()
        assert Event.objects.filter(id=result["event_id"]).exists()
        assert ProcessingMetrics.objects.filter(event_id=result["event_id"]).exists()

    def test_process_event_mqtt(self):
        result = ProcessingService.process_event(
            tag_epc="E200TEST002",
            location_name="Warehouse-1",
            timestamp=timezone.now().isoformat(),
            protocol="MQTT",
            raw_payload={"extra": "data"},
        )
        assert result["protocol"] == "MQTT"
        assert result["processing_latency_ms"] > 0

        event = Event.objects.get(id=result["event_id"])
        assert event.raw_payload == {"extra": "data"}

    def test_duplicate_detection(self):
        ts = timezone.now().isoformat()
        result1 = ProcessingService.process_event(
            tag_epc="E200DUP",
            location_name="Gate-B",
            timestamp=ts,
            protocol="HTTP",
        )
        result2 = ProcessingService.process_event(
            tag_epc="E200DUP",
            location_name="Gate-B",
            timestamp=ts,
            protocol="MQTT",
        )
        assert result1["is_duplicate"] is False
        assert result2["is_duplicate"] is True

    def test_latency_metrics_are_recorded(self):
        result = ProcessingService.process_event(
            tag_epc="E200LATENCY",
            location_name="Lab-X",
            timestamp=timezone.now().isoformat(),
            protocol="HTTP",
        )
        metrics = ProcessingMetrics.objects.get(event_id=result["event_id"])
        assert metrics.total_time_ms > 0
        assert metrics.duplicate_check_time_ms >= 0
        assert metrics.storage_time_ms >= 0

    def test_reuses_existing_tag_and_location(self):
        ts = timezone.now().isoformat()
        ProcessingService.process_event(
            tag_epc="E200REUSE", location_name="Reused-Loc", timestamp=ts, protocol="HTTP",
        )
        ProcessingService.process_event(
            tag_epc="E200REUSE", location_name="Reused-Loc", timestamp=ts, protocol="MQTT",
        )
        assert RFIDTag.objects.filter(epc="E200REUSE").count() == 1
        assert Location.objects.filter(name="Reused-Loc").count() == 1
