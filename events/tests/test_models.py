import pytest
from django.utils import timezone

from events.models import Asset, Location, RFIDTag, Event, ProcessingMetrics


@pytest.mark.django_db
class TestModels:
    def test_create_asset(self):
        asset = Asset.objects.create(name="Cadeira")
        assert asset.name == "Cadeira"
        assert str(asset) == "Cadeira"

    def test_create_location(self):
        loc = Location.objects.create(name="Gate-A")
        assert loc.name == "Gate-A"
        assert str(loc) == "Gate-A"

    def test_create_rfid_tag(self):
        asset = Asset.objects.create(name="Mesa")
        tag = RFIDTag.objects.create(epc="E2001234567890ABCDEF", asset=asset)
        assert tag.epc == "E2001234567890ABCDEF"
        assert str(tag) == "E2001234567890ABCDEF (Mesa)"

    def test_create_event(self):
        asset = Asset.objects.create(name="TV")
        tag = RFIDTag.objects.create(epc="E200000000000000001", asset=asset)
        loc = Location.objects.create(name="Sala-A")
        event = Event.objects.create(
            tag=tag,
            location=loc,
            timestamp=timezone.now(),
            protocol=Event.ProtocolChoices.HTTP,
            processing_latency_ms=12.5,
        )
        assert event.protocol == "HTTP"
        assert event.processing_latency_ms == 12.5
        assert event.is_duplicate is False
        assert "Event(E200000000000000001" in str(event)

    def test_create_processing_metrics(self):
        asset = Asset.objects.create(name="Monitor")
        tag = RFIDTag.objects.create(epc="E200999999999999999", asset=asset)
        loc = Location.objects.create(name="Lab-1")
        event = Event.objects.create(
            tag=tag,
            location=loc,
            timestamp=timezone.now(),
            protocol=Event.ProtocolChoices.MQTT,
        )
        metrics = ProcessingMetrics.objects.create(
            event=event,
            processing_start=timezone.now(),
            processing_end=timezone.now(),
            duplicate_check_time_ms=1.0,
            storage_time_ms=2.0,
            total_time_ms=5.0,
        )
        assert metrics.total_time_ms == 5.0
        assert "Metrics for Event" in str(metrics)

    def test_event_duplicate_detection(self):
        asset = Asset.objects.create(name="Notebook")
        tag = RFIDTag.objects.create(epc="E200DUP", asset=asset)
        loc = Location.objects.create(name="Portaria")
        ts = timezone.now()

        e1 = Event.objects.create(
            tag=tag, location=loc, timestamp=ts, protocol="HTTP",
        )
        e2 = Event.objects.create(
            tag=tag, location=loc, timestamp=ts, protocol="HTTP",
            is_duplicate=True, duplicate_of=e1,
        )
        assert e2.is_duplicate is True
        assert e2.duplicate_of == e1
