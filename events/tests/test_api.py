import pytest
from django.utils import timezone
from ninja.testing import TestClient

from api.endpoints import api


@pytest.mark.django_db
class TestAPIEndpoints:
    def setup_method(self):
        self.client = TestClient(api)

    def test_create_event(self):
        payload = {
            "tag_epc": "E200APITEST",
            "location": "Gate-Test",
            "timestamp": timezone.now().isoformat(),
        }
        resp = self.client.post("/events", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["tag_epc"] == "E200APITEST"
        assert data["protocol"] == "HTTP"
        assert data["event_id"] > 0
        assert "processing_latency_ms" in data

    def test_list_events(self):
        # Create test events
        from events.models import Event, RFIDTag, Location, Asset

        asset = Asset.objects.create(name="Test")
        tag = RFIDTag.objects.create(epc="E200LIST", asset=asset)
        loc = Location.objects.create(name="List-Loc")
        for i in range(5):
            Event.objects.create(
                tag=tag, location=loc,
                timestamp=timezone.now(),
                protocol="HTTP",
            )
        resp = self.client.get("/events?limit=3")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) <= 3

    def test_get_metrics(self):
        resp = self.client.get("/metrics")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_events" in data
        assert "http_events" in data
        assert "mqtt_events" in data
        assert "avg_latency_ms" in data

    def test_filter_by_protocol(self):
        from events.models import Event, RFIDTag, Location, Asset

        asset = Asset.objects.create(name="Filter")
        tag = RFIDTag.objects.create(epc="E200FILTER", asset=asset)
        loc = Location.objects.create(name="Filter-Loc")
        Event.objects.create(tag=tag, location=loc, timestamp=timezone.now(), protocol="HTTP")
        Event.objects.create(tag=tag, location=loc, timestamp=timezone.now(), protocol="MQTT")

        resp_http = self.client.get("/events?protocol=http")
        assert resp_http.status_code == 200
        assert all(e["protocol"] == "HTTP" for e in resp_http.json())

        resp_mqtt = self.client.get("/events?protocol=mqtt")
        assert resp_mqtt.status_code == 200
        assert all(e["protocol"] == "MQTT" for e in resp_mqtt.json())
