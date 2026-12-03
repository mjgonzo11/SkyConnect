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
const routes = {
  passenger: "/api/v1/public/flights",
  crew: "/api/v1/crew/me/schedule",
  gate: "/api/v1/gate/flights",
};
const miamiTime = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York", month: "short", day: "numeric",
  hour: "numeric", minute: "2-digit", timeZoneName: "short",
});
const formatTime = (value) => value ? miamiTime.format(new Date(value)) : "—";
const text = (value) => value ? value.replaceAll("_", " ") : "—";

document.querySelectorAll("nav a").forEach((link) => {
  if (link.pathname === location.pathname) link.setAttribute("aria-current", "page");
});
document.querySelector("#board-title").textContent = isCrew ? "Assigned flights" : "Flight board";
document.querySelector("#board-detail").textContent = "Times shown in Miami local time.";
const placeholders = {
  passenger: "Live updates and alerts are planned. Use Refresh to retrieve the latest stored flight information.",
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
    ? ["Flight", "Route", "Duty start", "Duty end", "Role", "Status"]
    : ["Flight", "Route", "Scheduled departure", "Estimated departure", "Gate", "Status"];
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
      ? [row.flight_number, route, formatTime(row.starts_at_utc), formatTime(row.ends_at_utc), text(row.crew_role)]
      : [row.flight_number, route, formatTime(row.scheduled_departure_utc), formatTime(row.estimated_departure_utc), row.gate || "—"];
    const line = body.insertRow();
    values.forEach((value) => { line.insertCell().textContent = value; });
    const status = document.createElement("span");
    status.className = "status";
    status.dataset.status = row.status;
    status.textContent = text(row.status);
    line.insertCell().append(status);
  }
  if (rows.length === 0) {
    const cell = body.insertRow().insertCell();
    cell.colSpan = headings.length;
    cell.textContent = isCrew ? "No current assignments." : "No Miami flights found.";
  }
}

async function load({ quietSignIn = false } = {}) {
  refresh.disabled = true;
  try {
    const payload = await request(routes[role]);
    render(isCrew ? payload.assignments : payload.flights);
    board.hidden = false;
    loginPanel.hidden = true;
    logout.hidden = !isStaff;
    showNotice();
  } catch (error) {
    data.replaceChildren();
    board.hidden = false;
    if (isStaff && [401, 403].includes(error.status)) {
      board.hidden = true;
      loginPanel.hidden = false;
      logout.hidden = error.status === 401;
      if (!(quietSignIn && error.status === 401)) showNotice(error.message, true);
    } else {
      loginPanel.hidden = true;
      showNotice(error.message, true);
    }
  } finally {
    refresh.disabled = false;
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
