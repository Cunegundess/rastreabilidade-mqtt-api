/* global Chart, fetch */

const COLORS = {
  http: "#3b82f6",
  httpBg: "rgba(59, 130, 246, 0.12)",
  httpBgSolid: "rgba(59, 130, 246, 0.6)",
  mqtt: "#f59e0b",
  mqttBg: "rgba(245, 158, 11, 0.12)",
  mqttBgSolid: "rgba(245, 158, 11, 0.6)",
  duplicate: "#ef4444",
  duplicateBg: "rgba(239, 68, 68, 0.7)",
  latencyP50: "rgba(16, 185, 129, 0.7)",
  latencyP95: "rgba(245, 158, 11, 0.7)",
  latencyP99: "rgba(239, 68, 68, 0.7)",
  grid: "rgba(0, 0, 0, 0.06)",
  text: "#64748b",
  title: "#1e293b",
};

Chart.defaults.color = COLORS.text;
Chart.defaults.borderColor = COLORS.grid;
Chart.defaults.font.family = "'Inter', -apple-system, sans-serif";

/* ─── State ─── */
const state = {
  page: 1,
  pageSize: 20,
  protocol: "",
  isDuplicate: "",
  location: "",
  total: 0,
  totalPages: 1,
  locations: [],
};

/* ─── Utils ─── */
async function fetchJSON(url) {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  return resp.json();
}

function buildRecentUrl() {
  const params = new URLSearchParams();
  params.set("page", state.page);
  params.set("page_size", state.pageSize);
  if (state.protocol) params.set("protocol", state.protocol);
  if (state.isDuplicate) params.set("is_duplicate", state.isDuplicate);
  if (state.location) params.set("location", state.location);
  return `/dashboard/api/recent/?${params.toString()}`;
}

/* ─── Sync filter UI ← state ─── */
function syncFilterUI() {
  document.getElementById("filterProtocol").value = state.protocol;
  document.getElementById("filterDuplicate").value = state.isDuplicate;
  document.getElementById("filterLocation").value = state.location;
  document.getElementById("filterPageSize").value = state.pageSize;
}

function readFilterUI() {
  state.protocol = document.getElementById("filterProtocol").value;
  state.isDuplicate = document.getElementById("filterDuplicate").value;
  state.location = document.getElementById("filterLocation").value;
  state.pageSize = parseInt(document.getElementById("filterPageSize").value, 10);
  state.page = 1;
}

/* ─── Pagination controls ─── */
function renderPagination() {
  const bar = document.getElementById("paginationBar");
  const currentSpan = document.getElementById("currentPage");
  const totalSpan = document.getElementById("totalPages");
  const totalLabel = document.getElementById("totalEventsLabel");
  const prevBtn = document.getElementById("prevPageBtn");
  const nextBtn = document.getElementById("nextPageBtn");
  const container = document.getElementById("pageNumbers");

  const { page, totalPages, total } = state;

  if (total === 0) {
    bar.style.display = "none";
    return;
  }
  bar.style.display = "flex";

  currentSpan.textContent = page;
  totalSpan.textContent = totalPages;
  totalLabel.textContent = total;
  document.getElementById("eventCount").textContent = `${total} eventos`;

  prevBtn.disabled = page <= 1;
  nextBtn.disabled = page >= totalPages;

  /* Generate page numbers */
  let pages = [];
  const range = 2;
  let start = Math.max(1, page - range);
  let end = Math.min(totalPages, page + range);

  if (start > 1) {
    pages.push(1);
    if (start > 2) pages.push("…");
  }
  for (let i = start; i <= end; i++) pages.push(i);
  if (end < totalPages) {
    if (end < totalPages - 1) pages.push("…");
    pages.push(totalPages);
  }

  container.innerHTML = pages
    .map((p) =>
      p === "…"
        ? '<span class="page-ellipsis">…</span>'
        : `<button class="page-num ${p === page ? "active" : ""}" data-page="${p}">${p}</button>`
    )
    .join("");

  container.querySelectorAll(".page-num").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.page = parseInt(btn.dataset.page, 10);
      loadRecentEvents();
    });
  });
}

/* ─── Filters ─── */
function initFilters() {
  document.getElementById("filterApplyBtn").addEventListener("click", () => {
    readFilterUI();
    loadRecentEvents();
  });

  document.getElementById("filterClearBtn").addEventListener("click", () => {
    state.protocol = "";
    state.isDuplicate = "";
    state.location = "";
    state.pageSize = 20;
    state.page = 1;
    syncFilterUI();
    loadRecentEvents();
  });

  /* Enter key on selects triggers apply */
  document.querySelectorAll(".filter-select").forEach((sel) => {
    sel.addEventListener("change", () => {
      readFilterUI();
      loadRecentEvents();
    });
  });

  document.getElementById("prevPageBtn").addEventListener("click", () => {
    if (state.page > 1) {
      state.page--;
      loadRecentEvents();
    }
  });

  document.getElementById("nextPageBtn").addEventListener("click", () => {
    if (state.page < state.totalPages) {
      state.page++;
      loadRecentEvents();
    }
  });
}

/* ─── Chart instances ─── */
let protocolChartInstance = null;
let latencyChartInstance = null;
let duplicateChartInstance = null;
let timelineChartInstance = null;

function renderProtocolChart(data) {
  const ctx = document.getElementById("protocolChart");
  if (!ctx) return;
  if (protocolChartInstance) {
    protocolChartInstance.data.datasets[0].data = [data.http_events, data.http_24h];
    protocolChartInstance.data.datasets[1].data = [data.mqtt_events, data.mqtt_24h];
    protocolChartInstance.update("none");
    return;
  }
  protocolChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: ["Total", "\u00daltimas 24h"],
      datasets: [
        {
          label: "HTTP/REST",
          data: [data.http_events, data.http_24h],
          backgroundColor: COLORS.httpBg,
          borderColor: COLORS.http,
          borderWidth: 2,
          borderRadius: 4,
        },
        {
          label: "MQTT/Event-Driven",
          data: [data.mqtt_events, data.mqtt_24h],
          backgroundColor: COLORS.mqttBg,
          borderColor: COLORS.mqtt,
          borderWidth: 2,
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: "bottom",
          labels: { padding: 16, usePointStyle: true, pointStyle: "circle" },
        },
      },
      scales: {
        x: { grid: { display: false } },
        y: { beginAtZero: true, grid: { color: COLORS.grid } },
      },
    },
  });
}

function renderLatencyChart(data) {
  const ctx = document.getElementById("latencyChart");
  if (!ctx) return;
  if (latencyChartInstance) {
    latencyChartInstance.data.datasets[0].data = [
      data.p50_latency_ms, data.p95_latency_ms, data.p99_latency_ms,
    ];
    latencyChartInstance.update("none");
    return;
  }
  latencyChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels: ["p50", "p95", "p99"],
      datasets: [
        {
          label: "Lat\u00eancia (ms)",
          data: [data.p50_latency_ms, data.p95_latency_ms, data.p99_latency_ms],
          backgroundColor: [COLORS.latencyP50, COLORS.latencyP95, COLORS.latencyP99],
          borderColor: ["#10b981", "#f59e0b", "#ef4444"],
          borderWidth: 2,
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { display: false } },
        y: { beginAtZero: true, grid: { color: COLORS.grid } },
      },
    },
  });
}

function renderDuplicateChart(data) {
  const ctx = document.getElementById("duplicateChart");
  if (!ctx) return;
  const uniqueCount = data.total_events - data.duplicate_count;
  if (duplicateChartInstance) {
    duplicateChartInstance.data.datasets[0].data = [uniqueCount, data.duplicate_count];
    duplicateChartInstance.update("none");
    return;
  }
  duplicateChartInstance = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: ["\u00danicos", "Duplicatas"],
      datasets: [
        {
          data: [uniqueCount, data.duplicate_count],
          backgroundColor: [COLORS.httpBgSolid, COLORS.duplicateBg],
          borderColor: [COLORS.http, COLORS.duplicate],
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "65%",
      plugins: {
        legend: {
          position: "bottom",
          labels: { padding: 12, usePointStyle: true, pointStyle: "circle" },
        },
      },
    },
  });
}

function renderTimelineChart(timeline) {
  const ctx = document.getElementById("timelineChart");
  if (!ctx) return;

  const labels = [...new Set(timeline.map((e) => e.minute))].sort();
  const httpData = labels.map(
    (l) => timeline.find((e) => e.minute === l && e.protocol === "HTTP")?.count || 0
  );
  const mqttData = labels.map(
    (l) => timeline.find((e) => e.minute === l && e.protocol === "MQTT")?.count || 0
  );

  if (timelineChartInstance) {
    timelineChartInstance.data.labels = labels;
    timelineChartInstance.data.datasets[0].data = httpData;
    timelineChartInstance.data.datasets[1].data = mqttData;
    timelineChartInstance.update("none");
    return;
  }

  timelineChartInstance = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "HTTP/REST",
          data: httpData,
          borderColor: COLORS.http,
          backgroundColor: COLORS.httpBg,
          fill: true,
          tension: 0.4,
          pointRadius: 3,
          pointHoverRadius: 5,
        },
        {
          label: "MQTT/Event-Driven",
          data: mqttData,
          borderColor: COLORS.mqtt,
          backgroundColor: COLORS.mqttBg,
          fill: true,
          tension: 0.4,
          pointRadius: 3,
          pointHoverRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 300 },
      plugins: {
        legend: {
          position: "bottom",
          labels: { padding: 16, usePointStyle: true, pointStyle: "circle" },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { maxRotation: 45, maxTicksLimit: 15 },
        },
        y: {
          beginAtZero: true,
          grid: { color: COLORS.grid },
          ticks: { precision: 0 },
        },
      },
    },
  });
}

function renderRecentTable(events) {
  const tbody = document.getElementById("recentTableBody");
  if (!tbody) return;
  if (!events.length) {
    tbody.innerHTML = `
      <tr><td colspan="8" class="text-center text-muted py-4">
        <i class="bi bi-inbox me-2"></i>Nenhum evento encontrado
      </td></tr>`;
    return;
  }
  tbody.innerHTML = events
    .map(
      (e) => `
      <tr class="${e.is_duplicate ? "duplicate" : ""}">
        <td class="fw-semibold">${e.id}</td>
        <td><code class="text-primary">${e.tag_epc}</code></td>
        <td>${e.asset || "-"}</td>
        <td>${e.location}</td>
        <td>
          <span class="badge-protocol ${e.protocol === "HTTP" ? "http" : "mqtt"}">
            ${e.protocol}
          </span>
        </td>
        <td class="fw-medium">${e.latency_ms != null ? e.latency_ms.toFixed(2) + " ms" : "-"}</td>
        <td>
          <span class="dup-badge ${e.is_duplicate ? "yes" : "no"}">
            ${e.is_duplicate ? "Sim" : "N\u00e3o"}
          </span>
        </td>
        <td class="text-secondary">${new Date(e.received_at).toLocaleTimeString("pt-BR")}</td>
      </tr>`
    )
    .join("");
}

/* ─── Load data ─── */
async function loadRecentEvents() {
  try {
    const data = await fetchJSON(buildRecentUrl());
    state.total = data.total;
    state.totalPages = data.total_pages;
    state.locations = data.locations || [];

    /* Populate location dropdown on first load */
    const locSelect = document.getElementById("filterLocation");
    const currentLoc = locSelect.value;
    locSelect.innerHTML = '<option value="">Todos</option>';
    state.locations.forEach((loc) => {
      const opt = document.createElement("option");
      opt.value = loc;
      opt.textContent = loc;
      if (loc === currentLoc) opt.selected = true;
      locSelect.appendChild(opt);
    });

    renderRecentTable(data.events);
    renderPagination();
  } catch (err) {
    console.error("Failed to load events:", err);
  }
}

async function refreshDashboard() {
  try {
    const [metrics, timelineResp] = await Promise.all([
      fetchJSON("/dashboard/api/metrics/"),
      fetchJSON("/dashboard/api/timeline/?minutes=30"),
    ]);

    document.getElementById("totalEvents").textContent = metrics.total_events;
    document.getElementById("httpEvents").textContent = metrics.http_events;
    document.getElementById("mqttEvents").textContent = metrics.mqtt_events;
    document.getElementById("avgLatency").textContent = metrics.avg_latency_ms + " ms";

    renderProtocolChart(metrics);
    renderLatencyChart(metrics);
    renderDuplicateChart(metrics);
    renderTimelineChart(timelineResp.timeline);
  } catch (err) {
    console.error("Dashboard refresh failed:", err);
  }
}

/* ─── Init ─── */
document.addEventListener("DOMContentLoaded", function () {
  initFilters();
  syncFilterUI();
  loadRecentEvents();
  refreshDashboard();
  setInterval(refreshDashboard, 5000);
});
