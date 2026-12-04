"use strict";

const role = document.body.dataset.role;
const loginPanel = document.querySelector("#login-panel");
const login = document.querySelector("#login");
const logout = document.querySelector("#logout");
const refresh = document.querySelector("#refresh");
const board = document.querySelector("#board");
const notice = document.querySelector("#notice");
const data = document.querySelector("#data");
const isStaff = role !== "passenger";
const isCrew = role === "crew";
const refreshMs = Number(document.body.dataset.refreshSeconds) * 1000;
let loading = false;
let staffActive = false;
let lastRetrieved = null;
let crewAssignments = new Map();
let reportRequest = null;
let reporting = false;
let gateSigningOut = false;
let notificationSigningOut = false;
const crewDetails = document.querySelector("#crew-details");
const crewReport = document.querySelector("#crew-report");
const crewFeedback = document.querySelector("#crew-feedback");
const routes = {
  passenger: "/api/v1/public/flights",
  crew: "/api/v1/crew/me/schedule",
  gate: "/api/v1/gate/operations",
};
const miamiTime = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York", month: "short", day: "numeric",
  hour: "numeric", minute: "2-digit", second: "2-digit", timeZoneName: "short",
});
const formatTime = (value) => value ? miamiTime.format(new Date(value)) : "—";
const text = (value) => value ? value.replaceAll("_", " ") : "—";

document.querySelectorAll("nav a").forEach((link) => {
  if (link.pathname === location.pathname) link.setAttribute("aria-current", "page");
});
document.querySelector("#board-title").textContent = isCrew ? "Assigned flights" : "Flight board";
document.querySelector("#board-detail").textContent = "Times shown in Miami local time.";
const placeholders = {
  passenger: "Flight information refreshes automatically. Notifications describe committed flight changes.",
  crew: "Rest warnings reflect fictional prototype policies.",
  gate: "Read-only workspace. Connection assessments use classroom demonstration policies.",
};
document.querySelector("#scope").append(" ", placeholders[role]);

function showNotice(message = "", error = false) {
  notice.textContent = message;
  notice.hidden = !message;
  notice.toggleAttribute("data-error", error);
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
  } catch {
    throw new Error("SkyConnect is unavailable. Check the connection and try again.");
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const message = typeof payload.detail === "string" ? payload.detail : "The request could not be completed.";
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return response.status === 204 ? null : response.json();
}

function render(rows) {
  const headings = isCrew
    ? ["Flight", "Route", "Duty start", "Duty end", "Role", "Estimated departure", "Status", "Last confirmed update"]
    : ["Flight", "Route", "Scheduled departure", "Estimated departure", "Gate", "Status", "Last confirmed update"];
  data.replaceChildren();
  const header = data.createTHead().insertRow();
  headings.forEach((title) => {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = title;
    header.append(cell);
  });
  const body = data.createTBody();
  for (const row of rows) {
    const route = `${row.origin_code} → ${row.destination_code}`;
    const values = isCrew
      ? [row.flight_number, route, formatTime(row.starts_at_utc), formatTime(row.ends_at_utc), text(row.crew_role), formatTime(row.estimated_departure_utc)]
      : [row.flight_number, route, formatTime(row.scheduled_departure_utc), formatTime(row.estimated_departure_utc), row.gate || "—"];
    const line = body.insertRow();
    values.forEach((value) => { line.insertCell().textContent = value; });
    const status = document.createElement("span");
    status.className = "status";
    status.dataset.status = row.status;
    status.textContent = text(row.status);
    line.insertCell().append(status);
    line.insertCell().textContent = formatTime(row.confirmed_at_utc);
  }
  if (rows.length === 0) {
    const cell = body.insertRow().insertCell();
    cell.colSpan = headings.length;
    cell.textContent = isCrew ? "No current assignments." : "No Miami flights found.";
  }
}

async function load({ quietSignIn = false } = {}) {
  if (loading || gateSigningOut) return;
  loading = true;
  refresh.disabled = true;
  logout.disabled = true;
  try {
    const payload = await request(routes[role]);
    render(isCrew ? payload.assignments : payload.flights);
    if (role === "gate") window.gateWorkspace?.update(payload.flights);
    if (isCrew) renderCrew(payload);
    lastRetrieved = new Date();
    staffActive = isStaff;
    if (!notificationSigningOut) window.notificationPanel?.activate();
    document.querySelector("#board-detail").textContent =
      `Miami local time · Last retrieved ${miamiTime.format(lastRetrieved)}`;
    board.hidden = false;
    loginPanel.hidden = true;
    logout.hidden = !isStaff;
    showNotice();
  } catch (error) {
    board.hidden = false;
    if (isStaff && [401, 403].includes(error.status)) {
      staffActive = false;
      window.notificationPanel?.clear();
      lastRetrieved = null;
      if (role === "gate") window.gateWorkspace?.clear(true);
      data.replaceChildren();
      crewDetails.hidden = true;
      board.hidden = true;
      loginPanel.hidden = false;
      logout.hidden = error.status === 401;
      if (!(quietSignIn && error.status === 401)) showNotice(error.message, true);
    } else {
      loginPanel.hidden = true;
      if (role === "gate") window.gateWorkspace?.clear(false);
      if (isCrew) crewReport.querySelector("button").disabled = true;
      showNotice(lastRetrieved ? `${error.message} Showing last retrieved information.` : error.message, true);
    }
  } finally {
    refresh.disabled = false;
    logout.disabled = false;
    loading = false;
  }
}

login.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = login.querySelector("button");
  button.disabled = true;
  const form = new FormData(login);
  try {
    await request("/api/v1/auth/login", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(Object.fromEntries(form)),
    });
    await load();
  } catch (error) {
    showNotice(error.message, true);
  } finally {
    login.elements.password.value = "";
    button.disabled = false;
  }
});

logout.addEventListener("click", async () => {
  notificationSigningOut = true;
  window.notificationPanel?.clear();
  if (role === "gate") {
    gateSigningOut = true;
    logout.disabled = true;
    refresh.disabled = true;
    staffActive = false;
    lastRetrieved = null;
    window.gateWorkspace?.clear(true);
    data.replaceChildren();
    board.hidden = true;
  }
  try {
    await request("/api/v1/auth/logout", { method: "POST" });
    staffActive = false;
    lastRetrieved = null;
    data.replaceChildren();
    crewDetails.hidden = true;
    crewReport.reset();
    crewFeedback.textContent = "";
    reportRequest = null;
    board.hidden = true;
    loginPanel.hidden = false;
    showNotice("Signed out.");
  } catch (error) {
    if (role === "gate") loginPanel.hidden = false;
    showNotice(error.message, true);
  } finally {
    notificationSigningOut = false;
    if (role === "gate") {
      gateSigningOut = false;
      logout.disabled = false;
      refresh.disabled = false;
    }
  }
});
refresh.addEventListener("click", () => load());
load({ quietSignIn: true });
setInterval(() => {
  if (!isStaff || staffActive) load();
}, refreshMs);

function renderCrew(payload) {
  crewDetails.hidden = false;
  crewAssignments = new Map(payload.assignments.map((row) => [row.slot_id, row]));
  const select = crewReport.elements.slot;
  const previous = select.value;
  select.replaceChildren(...payload.assignments.map((row) => new Option(row.flight_number, row.slot_id)));
  if (crewAssignments.has(previous)) select.value = previous;
  crewReport.querySelector("button").disabled = reporting || !crewAssignments.size;
  function items(target, texts, empty) {
    document.querySelector(target).replaceChildren(...(texts.length ? texts : [empty]).map((value) => {
      const item = document.createElement("li");
      item.textContent = value;
      return item;
    }));
  }
  items("#crew-availability", payload.availability.map((window) =>
    `Available ${formatTime(window.starts_at_utc)} to ${formatTime(window.ends_at_utc)}`), "No availability recorded.");
  const warnings = payload.warnings.map((warning) => {
    const row = crewAssignments.get(warning.slot_id);
    return `${row?.flight_number || warning.slot_id}: ${warning.detail}`;
  });
  const issues = payload.issues.map((issue) =>
    `${text(issue.state)} · ${issue.detail}${issue.review_note ? ` (${issue.review_note})` : ""}`);
  items("#crew-issues", [...warnings, ...issues], "No scheduling issues or rest warnings.");
}

crewReport.addEventListener("submit", async (event) => {
  event.preventDefault();
  const row = crewAssignments.get(crewReport.elements.slot.value);
  const reason = crewReport.elements.reason.value.trim();
  if (!row || !reason || reporting) return;
  const key = JSON.stringify([row.flight_id, row.slot_id, reason]);
  if (reportRequest?.key !== key) reportRequest = {key, id: crypto.randomUUID()};
  reporting = true;
  crewReport.querySelector("button").disabled = true;
  try {
    const result = await request(`/api/v1/crew/me/flights/${encodeURIComponent(row.flight_id)}/issues`, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({request_id: reportRequest.id, slot_id: row.slot_id, reason}),
    });
    crewFeedback.textContent = result.message;
    crewReport.elements.reason.value = "";
    reportRequest = null;
  } catch (error) {
    crewFeedback.textContent = `${error.message} The concern was not confirmed.`;
  } finally {
    reporting = false;
    await load();
  }
});
