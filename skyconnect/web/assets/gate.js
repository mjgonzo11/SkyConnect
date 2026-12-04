"use strict";

(() => {
  const tools = document.querySelector("#gate-tools");
  const flight = document.querySelector("#gate-flight");
  const detail = document.querySelector("#gate-detail");
  const seatForm = document.querySelector("#gate-seat-form");
  const bookingForm = document.querySelector("#gate-booking-form");
  const inventoryFlight = seatForm.elements.flight;
  const booking = bookingForm.elements.reference;
  const seats = document.querySelector("#gate-seat-result");
  const itinerary = document.querySelector("#gate-booking-result");
  const tabs = [...tools.querySelectorAll("[data-gate-tab]")];
  let selectedTab = "operations";
  let flights = new Map();
  let sequence = 0;
  let pending = false;

  const timeAt = (value, timeZone) => value
    ? new Intl.DateTimeFormat("en-US", {
      timeZone, month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short",
    }).format(new Date(value)) : "Unavailable";

  function element(tag, value) {
    const node = document.createElement(tag);
    if (value !== undefined) node.textContent = value;
    return node;
  }

  function facts(target, entries) {
    const list = element("dl");
    entries.forEach(([label, value]) => {
      const group = element("div");
      group.append(element("dt", label), element("dd", value));
      list.append(group);
    });
    target.append(list);
  }

  function table(target, heading, columns, rows) {
    const wrapper = element("div");
    wrapper.className = "table-scroll";
    wrapper.tabIndex = 0;
    wrapper.setAttribute("aria-label", heading);
    const grid = element("table");
    grid.createCaption().textContent = heading;
    const header = grid.createTHead().insertRow();
    columns.forEach((label) => {
      const cell = element("th", label);
      cell.scope = "col";
      header.append(cell);
    });
    const body = grid.createTBody();
    rows.forEach((values) => {
      const row = body.insertRow();
      values.forEach((value) => { row.insertCell().textContent = value; });
    });
    wrapper.append(grid);
    target.append(wrapper);
  }

  function renderOperations() {
    const found = flights.get(flight.value);
    detail.replaceChildren();
    if (!found) return;
    const total = found.required_slots;
    const filled = found.staffed_slots;
    const staffing = !total ? "No slots defined" : filled === total ? "Fully staffed" :
      filled ? "Partially staffed" : "Unstaffed";
    facts(detail, [
      ["Route", `${found.flight_number} · ${found.origin_code} → ${found.destination_code}`],
      ["Status", found.status],
      ["Gate", found.gate ? `${found.gate} · ${found.gate_airport}` : "Unassigned"],
      ["Scheduled departure", timeAt(found.scheduled_departure_utc, "America/New_York")],
      ["Estimated departure", timeAt(found.estimated_departure_utc, "America/New_York")],
      ["Crew staffing", `${staffing} · ${filled}/${total}`],
      ["Last confirmed update", timeAt(found.confirmed_at_utc, "America/New_York")],
      ...(found.delay_reason ? [["Delay reason", found.delay_reason]] : []),
    ]);
  }

  function invalidate() {
    sequence += 1;
    seats.replaceChildren();
    itinerary.replaceChildren();
  }

  function showTab(tab) {
    if (selectedTab !== tab) invalidate();
    selectedTab = tab;
    tabs.forEach((button) => {
      const active = button.dataset.gateTab === tab;
      button.setAttribute("aria-pressed", String(active));
      document.querySelector(`#gate-${button.dataset.gateTab}`).hidden = !active;
    });
    document.querySelector("#flight-table").hidden = tab !== "operations";
  }

  function syncOptions(select, rows) {
    const previous = select.value;
    const options = rows.map((row) => new Option(
      `${row.flight_number} · ${row.origin_code} → ${row.destination_code}`, row.id,
    ));
    if (options.length === select.options.length && options.every((option, index) =>
      option.value === select.options[index].value && option.text === select.options[index].text)) return false;
    select.replaceChildren(...options);
    if (flights.has(previous)) select.value = previous;
    return previous !== select.value;
  }

  function setButtons() {
    seatForm.querySelector("button").disabled = pending || !inventoryFlight.value;
    bookingForm.querySelector("button").disabled = pending;
  }

  async function lookup(target, path, options, render) {
    if (pending) return;
    pending = true;
    setButtons();
    const requestId = ++sequence;
    target.replaceChildren(element("p", "Retrieving information…"));
    try {
      const data = await request(path, options);
      if (requestId === sequence) {
        target.replaceChildren();
        render(data);
      }
    } catch (error) {
      if (requestId === sequence) {
        if ([401, 403].includes(error.status)) {
          window.gateWorkspace.clear(true);
          await load();
        } else {
          target.replaceChildren(element("p", error.message));
        }
      }
    } finally {
      pending = false;
      setButtons();
    }
  }

  tabs.forEach((button) => button.addEventListener("click", () => showTab(button.dataset.gateTab)));
  flight.addEventListener("change", renderOperations);
  inventoryFlight.addEventListener("change", invalidate);
  booking.addEventListener("input", invalidate);
  seatForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const chosen = flights.get(inventoryFlight.value);
    if (!chosen) return;
    lookup(seats, `/api/v1/gate/flights/${encodeURIComponent(chosen.id)}/inventory`, {}, (data) => {
      facts(seats, [
        ["Flight", chosen.flight_number], ["Capacity", data.capacity],
        ["Reserved inventory", data.reserved], ["Available seats", data.available],
        ["Source", "Legacy Reservations"], ["Retrieved", timeAt(data.retrieved_at, "America/New_York")],
      ]);
      if (data.available === 0) seats.append(element("p", "Sold out in the legacy inventory."));
      table(seats, "Cabin inventory", ["Cabin", "Capacity", "Reserved", "Available"],
        data.cabins.map((row) => [row.cabin, row.capacity, row.reserved, row.available]));
    });
  });
  bookingForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const reference = booking.value.trim().toUpperCase();
    if (!/^[A-Z0-9]{6}$/.test(reference)) {
      itinerary.replaceChildren(element("p", "Invalid booking reference. Enter six letters or digits."));
      return;
    }
    lookup(itinerary, "/api/v1/gate/itinerary", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({reference}),
    }, (data) => {
      itinerary.append(element("h4", `Booking ${data.reference}`));
      itinerary.append(element("p", `Retrieved ${timeAt(data.retrieved_at, "America/New_York")}. Segment times are local to each airport.`));
      const source = {
        skyconnect: "SkyConnect", legacy_schedule: "Legacy schedule only",
        operational_unavailable: "Legacy schedule · current status unavailable",
      };
      table(itinerary, "Itinerary segments",
        ["Flight", "Route", "Scheduled departure", "Scheduled arrival", "Estimated departure", "Estimated arrival", "Status", "Gate", "Source"],
        data.segments.map((leg) => [
          leg.flight_number, `${leg.origin} → ${leg.destination}`,
          timeAt(leg.scheduled_departure, leg.departure_zone), timeAt(leg.scheduled_arrival, leg.arrival_zone),
          leg.estimated_departure ? timeAt(leg.estimated_departure, leg.departure_zone) : "—",
          leg.estimated_arrival ? timeAt(leg.estimated_arrival, leg.arrival_zone) : "—",
          leg.status || "Unavailable", leg.gate ? `${leg.gate} · ${leg.gate_airport}` : "Unavailable",
          source[leg.source],
        ]));
      if (!data.connections.length) itinerary.append(element("p", "No connecting flights."));
      for (const connection of data.connections) {
        const prefix = connection.airport ? `${connection.airport} · ` : "";
        const gap = connection.minutes === null ? "" : ` (${connection.minutes} min)`;
        itinerary.append(element("p", `${prefix}${connection.detail}${gap}`));
      }
    });
  });

  window.gateWorkspace = {
    update(rows) {
      flights = new Map(rows.map((row) => [row.id, row]));
      tools.hidden = false;
      syncOptions(flight, rows);
      if (syncOptions(inventoryFlight, rows)) invalidate();
      setButtons();
      renderOperations();
    },
    clear(unauthorized) {
      invalidate();
      if (!unauthorized) return;
      bookingForm.reset();
      showTab("operations");
      tools.hidden = true;
      flights.clear();
      detail.replaceChildren();
      flight.replaceChildren();
      inventoryFlight.replaceChildren();
      setButtons();
    },
  };
})();
