import json
import logging
import os
import random
import time
from datetime import datetime, timedelta
from urllib import request as http_request
from urllib.error import URLError

import paho.mqtt.publish as mqtt_publish
from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)

LOCATIONS = [
    "Gate-A", "Gate-B", "Gate-C",
    "Warehouse-1", "Warehouse-2",
    "Production-Line-1", "Production-Line-2",
    "Quality-Control", "Shipping-Dock",
]


def generate_tag_epc():
    prefix = "E200"
    suffix = "".join(random.choices("0123456789ABCDEF", k=20))
    return f"{prefix}{suffix}"


def generate_event():
    return {
        "tag_epc": generate_tag_epc(),
        "location": random.choice(LOCATIONS),
        "timestamp": datetime.now().isoformat(),
    }


class Command(BaseCommand):
    help = "Simulates RFID events via HTTP and/or MQTT"

    def add_arguments(self, parser):
        parser.add_argument(
            "--protocol",
            choices=["http", "mqtt", "both"],
            default="both",
            help="Protocol(s) to use for sending events",
        )
        parser.add_argument(
            "--count",
            type=int,
            default=10,
            help="Number of events to generate per cycle",
        )
        parser.add_argument(
            "--interval",
            type=float,
            default=1.0,
            help="Interval between event batches (seconds)",
        )
        parser.add_argument(
            "--api-url",
            default=os.environ.get("API_URL", "http://localhost:8000/api/events"),
            help="REST API URL for HTTP events",
        )
        parser.add_argument(
            "--mqtt-broker",
            default=os.environ.get("MQTT_BROKER", "localhost"),
            help="MQTT broker host",
        )
        parser.add_argument(
            "--mqtt-port",
            type=int,
            default=int(os.environ.get("MQTT_PORT", "1883")),
            help="MQTT broker port",
        )

    def handle(self, *args, **options):
        protocol = options["protocol"]
        count = options["count"]
        interval = options["interval"]
        api_url = options["api_url"]
        mqtt_broker = options["mqtt_broker"]
        mqtt_port = options["mqtt_port"]

        self.stdout.write(self.style.SUCCESS(
            f"Simulator started — protocol={protocol} count={count} "
            f"interval={interval}s"
        ))

        cycle = 0
        while True:
            cycle += 1
            self.stdout.write(f"\n--- Cycle {cycle} ---")

            for i in range(count):
                event = generate_event()

                if protocol in ("http", "both"):
                    self._send_http(event, api_url)
                if protocol in ("mqtt", "both"):
                    self._send_mqtt(event, mqtt_broker, mqtt_port)

                if i < count - 1:
                    time.sleep(interval / count)

            time.sleep(interval)

    def _send_http(self, event, api_url):
        try:
            data = json.dumps(event).encode("utf-8")
            req = http_request.Request(
                api_url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with http_request.urlopen(req, timeout=5) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                logger.info("HTTP event sent", extra={
                    "event_id": result.get("event_id"),
                    "latency_ms": result.get("processing_latency_ms"),
                })
        except URLError as e:
            logger.error("HTTP send failed", extra={"error": str(e)})
        except Exception as e:
            logger.exception("Unexpected HTTP error")

    def _send_mqtt(self, event, broker, port):
        try:
            mqtt_publish.single(
                topic="rfid/events",
                payload=json.dumps(event),
                qos=1,
                hostname=broker,
                port=port,
            )
            logger.debug("MQTT event published", extra={
                "tag_epc": event["tag_epc"],
            })
        except Exception as e:
            logger.error("MQTT publish failed", extra={"error": str(e)})
