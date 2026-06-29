import http from "k6/http";
import { check, sleep } from "k6";
import { Rate, Trend } from "k6/metrics";

const BASE_URL = __ENV.API_URL || "http://localhost:8000/api";

const latencyTrend = new Trend("latency_ms");
const errorRate = new Rate("errors");

const LOCATIONS = [
  "Gate-A", "Gate-B", "Gate-C",
  "Warehouse-1", "Warehouse-2",
  "Production-Line-1", "Production-Line-2",
  "Quality-Control", "Shipping-Dock",
];

function randomEpc() {
  const hex = "0123456789ABCDEF";
  let epc = "E200";
  for (let i = 0; i < 20; i++) epc += hex[Math.floor(Math.random() * 16)];
  return epc;
}

export const options = {
  stages: [
    { duration: "30s", target: 10 },
    { duration: "1m", target: 50 },
    { duration: "30s", target: 100 },
    { duration: "1m", target: 100 },
    { duration: "30s", target: 0 },
  ],
  thresholds: {
    latency_ms: ["p(95)<500", "p(99)<1000"],
    errors: ["rate<0.05"],
    http_req_duration: ["p(95)<1000"],
  },
};

export default function () {
  const payload = JSON.stringify({
    tag_epc: randomEpc(),
    location: LOCATIONS[Math.floor(Math.random() * LOCATIONS.length)],
    timestamp: new Date().toISOString(),
  });

  const res = http.post(`${BASE_URL}/events`, payload, {
    headers: { "Content-Type": "application/json" },
  });

  const isSuccess = check(res, {
    "status is 200": (r) => r.status === 200,
    "has event_id": (r) => JSON.parse(r.body).event_id !== undefined,
  });

  if (isSuccess) {
    const body = JSON.parse(res.body);
    latencyTrend.add(body.processing_latency_ms);
  }

  errorRate.add(!isSuccess);

  sleep(Math.random() * 0.2);
}
