import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import test from "node:test";
import vm from "node:vm";

const workspace = readFileSync(new URL("../skyconnect/web/assets/workspace.js", import.meta.url), "utf8");
const settle = () => new Promise((resolve) => setImmediate(resolve));
const success = (payload) => ({ok: true, status: 200, json: async () => payload});

function fixture(role, storage = new Map()) {
  const nodes = new Map();
  function element() {
    return {
      hidden: false, children: [], events: {}, textContent: "",
      append(...values) { this.children.push(...values); },
      replaceChildren(...values) { this.children = values; },
      addEventListener(name, listener) { this.events[name] = listener; },
      setAttribute() {}, toggleAttribute() {}, reset() {},
      createTHead() { return element(); }, createTBody() { return element(); },
      insertRow() { return element(); }, insertCell() { return element(); },
      querySelector() { return this.button ??= element(); },
    };
  }
  const node = (key) => {
    if (!nodes.has(key)) nodes.set(key, element());
    return nodes.get(key);
  };
  node("#crew-report").elements = {slot: element(), reason: {value: ""}};
  node("#login").elements = {password: {value: ""}};
  const requests = [], timers = [], gate = {cleared: false, rows: []};
  const environment = vm.createContext({
    document: {body: {dataset: {role, refreshSeconds: "5"}}, querySelector: node,
      querySelectorAll: () => [], createElement: element},
    location: {}, Intl, AbortSignal, FormData: class { *[Symbol.iterator]() {} }, Option: class {},
    sessionStorage: {getItem: (key) => storage.get(key), setItem: (key, value) => storage.set(key, value),
      removeItem: (key) => storage.delete(key)},
    window: {gateWorkspace: {clear() { gate.cleared = true; gate.rows = []; }, update(rows) { gate.rows = rows; }},
      notificationPanel: {clear() {}, activate() {}}},
    setInterval: (callback) => timers.push(callback),
    fetch: (path) => new Promise((resolve, reject) => requests.push({path, resolve, reject})),
  });
  vm.runInContext(workspace, environment);
  return {requests, timers, node, gate, storage, environment};
}

const crewData = {assignments: [], availability: [], warnings: [], issues: []};
for (const role of ["crew", "gate"]) {
  const payload = role === "crew" ? crewData : {flights: []};

  test(`${role}: failed logout clears the workspace and ignores late polling`, async () => {
    const f = fixture(role);
    f.requests.shift().resolve(success(payload));
    await settle();
    assert.equal(f.node("#board").hidden, false);
    f.timers[0]();
    const late = f.requests.shift();
    const leaving = f.node("#logout").events.click();
    const signOut = f.requests.shift();
    assert.match(signOut.path, /\/logout$/);
    assert.equal(f.node("#board").hidden, true);
    assert.equal(f.node("#data").children.length, 0);
    if (role === "gate") assert.equal(f.gate.cleared, true);
    late.resolve(success(payload));
    signOut.reject(new Error("network down"));
    await leaving;
    await settle();
    f.timers[0]();
    f.node("#refresh").events.click();
    assert.equal(f.requests.length, 0);
    assert.equal(f.node("#board").hidden, true);
    assert.match(f.node("#notice").textContent, /could not be confirmed/);
    assert.equal(fixture(role, f.storage).requests.length, 0);

    const signingIn = f.node("#login").events.submit({preventDefault() {}});
    assert.match(f.requests[0].path, /\/login$/);
    f.requests.shift().resolve(success({}));
    await settle();
    f.requests.shift().resolve(success(payload));
    await signingIn;
    assert.equal(f.node("#board").hidden, false);
    assert.equal(f.storage.size, 0);
  });

  test(`${role}: successful logout and expired session clear protected state`, async () => {
    const f = fixture(role);
    f.requests.shift().resolve(success(payload));
    await settle();
    const leaving = f.node("#logout").events.click();
    f.requests.shift().resolve({ok: true, status: 204});
    await leaving;
    assert.equal(f.node("#notice").textContent, "Signed out.");
    assert.equal(f.node("#board").hidden, true);

    const expired = fixture(role);
    expired.requests.shift().resolve(success(payload));
    await settle();
    expired.timers[0]();
    expired.requests.shift().resolve({ok: false, status: 401, json: async () => ({detail: "Sign in again"})});
    await settle();
    assert.equal(expired.node("#board").hidden, true);
    assert.equal(expired.node("#data").children.length, 0);
    expired.timers[0]();
    assert.equal(expired.requests.length, 0);
  });
}


test("crew: proposed duty review keeps confirmed warnings distinct without repeating reasons", async () => {
  const f = fixture("crew");
  const reason = "Rest between separate duty periods is below the prototype minimum.";
  const duty = ["2026-12-10T18:30:00Z", "2026-12-10T21:45:00Z"];
  const slot_id = "demo-245-captain";
  f.requests.shift().resolve(success({
    ...crewData,
    warnings: [{slot_id, detail: reason}],
    revised_warnings: [{slot_id, duty, reasons: [reason, "Availability does not cover the entire duty interval."]}],
  }));
  await settle();
  const items = f.node("#crew-issues").children.map((item) => item.textContent);
  assert.match(items[0], /Operations review required for proposed duty/);
  assert.match(items[0], /Availability does not cover/);
  assert.match(items[1], /Confirmed and proposed duty/);
  assert.equal(items.filter((item) => item.includes(reason)).length, 1);
  f.timers[0]();
  f.requests.shift().resolve(success(crewData));
  await settle();
  assert.equal(f.node("#crew-issues").children[0].textContent, "No scheduling issues or rest warnings.");
});
