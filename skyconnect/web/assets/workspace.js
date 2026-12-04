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
const routes = {
  passenger: "/api/v1/public/flights",
  crew: "/api/v1/crew/me/schedule",
  gate: "/api/v1/gate/flights",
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
  passenger: "Flight information refreshes automatically. Passenger alerts are planned.",
  crew: "Automated scheduling and rest alerts are planned. This view shows existing assignments.",
  gate: "Seat availability, connections and gate changes are planned. This view shows existing assignments.",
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
  if (loading) return;
  loading = true;
  refresh.disabled = true;
  logout.disabled = true;
  try {
    const payload = await request(routes[role]);
    render(isCrew ? payload.assignments : payload.flights);
    lastRetrieved = new Date();
    staffActive = isStaff;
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
      lastRetrieved = null;
      data.replaceChildren();
      board.hidden = true;
      loginPanel.hidden = false;
      logout.hidden = error.status === 401;
      if (!(quietSignIn && error.status === 401)) showNotice(error.message, true);
    } else {
      loginPanel.hidden = true;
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
  try {
    await request("/api/v1/auth/logout", { method: "POST" });
    staffActive = false;
    lastRetrieved = null;
    data.replaceChildren();
    board.hidden = true;
    loginPanel.hidden = false;
    showNotice("Signed out.");
  } catch (error) {
    showNotice(error.message, true);
  }
});
refresh.addEventListener("click", () => load());
load({ quietSignIn: true });
setInterval(() => {
  if (!isStaff || staffActive) load();
}, refreshMs);
