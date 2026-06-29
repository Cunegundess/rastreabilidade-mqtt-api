#!/usr/bin/env python3
"""
MQTT Load Simulator — publica eventos RFID via MQTT para teste de carga.

Uso:
    python k6/mqtt-simulator.py --broker localhost --count 1000 --rate 50

Métricas coletadas:
    - Total de mensagens publicadas
    - Latência por mensagem (ms)
    - Taxa de erro
"""

import argparse
import json
import random
import time
import uuid
from datetime import datetime

import paho.mqtt.client as mqtt

LOCATIONS = [
    "Gate-A", "Gate-B", "Gate-C",
    "Warehouse-1", "Warehouse-2",
    "Production-Line-1", "Production-Line-2",
    "Quality-Control", "Shipping-Dock",
]


def generate_tag_epc() -> str:
    return f"E200{uuid.uuid4().hex[:20].upper()}"


def generate_event() -> dict:
    return {
        "tag_epc": generate_tag_epc(),
        "location": random.choice(LOCATIONS),
        "timestamp": datetime.now().isoformat(),
        "simulator_id": "mqtt-load-simulator",
    }


def main():
    parser = argparse.ArgumentParser(description="MQTT Load Simulator")
    parser.add_argument("--broker", default="localhost")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--topic", default="rfid/events")
    parser.add_argument("--count", type=int, default=500, help="Total messages")
    parser.add_argument("--rate", type=int, default=50, help="Messages per second")
    parser.add_argument("--qos", type=int, default=1, choices=[0, 1, 2])
    args = parser.parse_args()

    client = mqtt.Client(client_id=f"k6-simulator-{uuid.uuid4().hex[:8]}")
    client.connect(args.broker, args.port, keepalive=60)
    client.loop_start()

    print(f"MQTT Simulator — broker={args.broker}:{args.port} "
          f"topic={args.topic} count={args.count} rate={args.rate}/s")

    interval = 1.0 / args.rate
    sent = 0
    errors = 0
    latencies = []
    start_time = time.time()

    for i in range(args.count):
        event = generate_event()
        payload = json.dumps(event)
        t0 = time.monotonic()
        try:
            info = client.publish(args.topic, payload, qos=args.qos)
            info.wait_for_publish()
            elapsed = (time.monotonic() - t0) * 1000
            latencies.append(elapsed)
            sent += 1
        except Exception as e:
            errors += 1
            print(f"Error: {e}")

        # Rate limiting
        elapsed_total = time.time() - start_time
        expected = (i + 1) * interval
        if elapsed_total < expected:
            time.sleep(expected - elapsed_total)

    elapsed = time.time() - start_time
    client.loop_stop()
    client.disconnect()

    latencies.sort()
    n = len(latencies)
    p50 = latencies[int(n * 0.5)] if n else 0
    p95 = latencies[int(n * 0.95)] if n else 0
    p99 = latencies[int(n * 0.99)] if n else 0

    print(f"\n{'='*50}")
    print(f"Resultados MQTT Load Test")
    print(f"{'='*50}")
    print(f"Total enviados:  {sent}")
    print(f"Total erros:     {errors}")
    print(f"Tempo total:     {elapsed:.2f}s")
    print(f"Throughput:      {sent/elapsed:.2f} msg/s")
    print(f"Latência p50:    {p50:.2f} ms")
    print(f"Latência p95:    {p95:.2f} ms")
    print(f"Latência p99:    {p99:.2f} ms")
    print(f"Latência média:  {sum(latencies)/n:.2f} ms" if n else "N/A")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
