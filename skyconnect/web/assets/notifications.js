"use strict";

(() => {
  const panel = document.querySelector("#notification-panel");
  const items = document.querySelector("#notification-items");
  const feedback = document.querySelector("#notification-feedback");
  const count = document.querySelector("#notification-count");
  const api = `/api/v1/${isStaff ? role : "public"}/notifications`;
  let active = false;
  let pending = false;
  let generation = 0;
  let last = null;

  function node(tag, text) {
    const element = document.createElement(tag);
    element.textContent = text;
    return element;
  }

  function clear() {
    generation += 1;
    active = false;
    last = null;
    panel.hidden = true;
    panel.open = false;
    items.replaceChildren();
    feedback.textContent = "";
    count.textContent = "";
  }

  function render(payload) {
    const records = payload.notifications;
    const unread = records.filter((row) => row.read === false).length;
    count.textContent = isStaff ? `(${unread} unread in latest ${records.length})` : "";
    const previous = document.activeElement?.dataset.notificationId;
    items.replaceChildren(...records.map((row) => {
      const item = node("li", "");
      const title = node("strong", row.read === false ? `Unread · ${row.title}` : row.title);
      item.append(title, node("p", row.message), node("p", `Event: ${formatTime(row.occurred_at_utc)}`));
      if (row.read === false) {
        const mark = node("button", "Mark as read");
        mark.className = "secondary";
        mark.type = "button";
        mark.dataset.notificationId = String(row.id);
        mark.addEventListener("click", () => update(row.id));
        item.append(mark);
      }
      return item;
    }));
    if (previous) items.querySelector(`[data-notification-id="${previous}"]`)?.focus();
    if (!records.length) items.append(node("li", "No notifications yet."));
    last = formatTime(payload.retrieved_at_utc);
    feedback.textContent = `Last retrieved ${last} · Latest 25 events`;
  }

  async function update(markId) {
    if (!active || pending) return;
    pending = true;
    items.querySelectorAll("button").forEach((button) => { button.disabled = true; });
    const stamp = generation;
    try {
      if (markId !== undefined) await request(`${api}/${markId}/read`, {method: "POST"});
      const payload = await request(api);
      if (stamp === generation) render(payload);
    } catch (error) {
      if (stamp !== generation) return;
      if (error.status === 401 || error.status === 403) clear();
      else feedback.textContent = last
        ? `Notifications unavailable. Showing results retrieved ${last}.`
        : "Notifications are temporarily unavailable.";
    } finally {
      pending = false;
      items.querySelectorAll("button").forEach((button) => { button.disabled = false; });
    }
  }

  function activate() {
    if (active) return;
    active = true;
    panel.hidden = false;
    update();
  }

  window.notificationPanel = {activate, clear};
  if (!isStaff || (staffActive && !notificationSigningOut)) activate();
  setInterval(() => update(), refreshMs);
})();
