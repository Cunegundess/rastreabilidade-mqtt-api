import json
import logging
import os
import signal
import sys
from datetime import datetime

import paho.mqtt.client as mqtt
from django.core.management.base import BaseCommand
from django.utils import timezone

from events.services import ProcessingService

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "MQTT consumer that subscribes to rfid/events and processes them"

    def add_arguments(self, parser):
        parser.add_argument(
            "--broker",
            default=os.environ.get("MQTT_BROKER", "localhost"),
            help="MQTT broker host",
        )
        parser.add_argument(
            "--port",
            type=int,
            default=int(os.environ.get("MQTT_PORT", "1883")),
            help="MQTT broker port",
        )
        parser.add_argument(
            "--topic",
            default=os.environ.get("MQTT_TOPIC", "rfid/events"),
            help="MQTT topic to subscribe to",
        )

    def handle(self, *args, **options):
        self.running = True
        signal.signal(signal.SIGINT, self._stop)
        signal.signal(signal.SIGTERM, self._stop)

        broker = options["broker"]
        port = options["port"]
        topic = options["topic"]

        self.stdout.write(self.style.SUCCESS(
            f"Starting MQTT consumer — {broker}:{port} topic={topic}"
        ))

        client = mqtt.Client(
            client_id="django-mqtt-consumer",
            protocol=mqtt.MQTTv311,
        )
        client.on_connect = self._on_connect
        client.on_message = self._on_message
        client.on_disconnect = self._on_disconnect

        try:
            logger.info("Connecting to MQTT broker", extra={
                "broker": broker, "port": port,
            })
            client.connect(broker, port, keepalive=60)
            client.loop_forever()
        except ConnectionRefusedError:
            self.stderr.write(self.style.ERROR(
                f"Could not connect to MQTT broker at {broker}:{port}"
            ))
            sys.exit(1)
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"MQTT error: {e}"))
            sys.exit(1)

    def _stop(self, signum, frame):
        self.stdout.write(self.style.WARNING("\nShutting down MQTT consumer..."))
        self.running = False
        sys.exit(0)

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info("Connected to MQTT broker")
            client.subscribe("rfid/events", qos=1)
            self.stdout.write(self.style.SUCCESS(
                "Subscribed to rfid/events (QoS 1)"
            ))
        else:
            logger.error("MQTT connection failed", extra={"rc": rc})

    def _on_disconnect(self, client, userdata, rc):
        logger.warning("Disconnected from MQTT broker", extra={"rc": rc})

    def _on_message(self, client, userdata, msg):
        logger.debug("MQTT message received", extra={
            "topic": msg.topic, "qos": msg.qos,
        })
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            tag_epc = payload.get("tag_epc")
            location = payload.get("location")
            timestamp = payload.get("timestamp")

            if not all([tag_epc, location, timestamp]):
                logger.error("Invalid MQTT payload", extra={"payload": payload})
                return

            result = ProcessingService.process_event(
                tag_epc=tag_epc,
                location_name=location,
                timestamp=timestamp,
                protocol="MQTT",
                raw_payload=payload,
            )
            logger.info("MQTT event processed", extra={
                "event_id": result["event_id"],
                "latency_ms": result["processing_latency_ms"],
            })

        except json.JSONDecodeError:
            logger.error("Invalid JSON in MQTT payload")
        except Exception as e:
            logger.exception("Error processing MQTT message")
