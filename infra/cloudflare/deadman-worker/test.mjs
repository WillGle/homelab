import worker, { findStale, sha256hex } from "./src/index.js";

function assert(cond, msg) {
  if (!cond) throw new Error(`FAIL: ${msg}`);
  console.log(`ok - ${msg}`);
}

class FakeStmt {
  constructor(db, sql) { this.db = db; this.sql = sql; this.args = []; }
  bind(...args) { this.args = args; return this; }
  async run() {
    if (this.sql.includes("INSERT INTO heartbeats")) {
      const [node, ts] = this.args;
      this.db.rows.set(node, { node, last_seen: ts, alerted_at: null });
    } else if (this.sql.includes("UPDATE heartbeats")) {
      const [node, ts] = this.args;
      const row = this.db.rows.get(node);
      if (row) row.alerted_at = ts;
    }
    return { success: true };
  }
  async all() { return { results: [...this.db.rows.values()] }; }
}
class FakeDB {
  constructor() { this.rows = new Map(); }
  prepare(sql) { return new FakeStmt(this, sql); }
}

const tokens = {
  "pve-mini": "test-token-mini",
  "pve-hp-ryzen": "test-token-ryzen",
  "pve-lenovo-m920q": "test-token-lenovo",
};
const env = { DB: new FakeDB(), NODE_NAMES: Object.keys(tokens).join(",") };
for (const [node, tok] of Object.entries(tokens)) {
  env["TOKEN_SHA256_" + node.toUpperCase().replace(/[^A-Z0-9]+/g, "_")] = await sha256hex(tok);
}
const ctx = { waitUntil() {} };

let resp = await worker.fetch(new Request("http://x/healthz"), env, ctx);
assert(resp.status === 200, "healthz 200");

resp = await worker.fetch(new Request("http://x/hb/pve-mini", {
  method: "POST", headers: { Authorization: "Bearer test-token-mini" },
}), env, ctx);
assert(resp.status === 200, "valid heartbeat accepted");

resp = await worker.fetch(new Request("http://x/hb/pve-mini", {
  method: "POST", headers: { Authorization: "Bearer wrong" },
}), env, ctx);
assert(resp.status === 401, "wrong token rejected 401");

resp = await worker.fetch(new Request("http://x/hb/nope-1", {
  method: "POST", headers: { Authorization: "Bearer test-token-mini" },
}), env, ctx);
assert(resp.status === 404, "unknown node 404");

// Pure stale logic.
const now = Date.now();
const rows = [
  { node: "pve-mini", last_seen: Math.floor(now / 1000) - 3600, alerted_at: null },
  { node: "pve-hp-ryzen", last_seen: Math.floor(now / 1000) - 60, alerted_at: null },
];
let stale = findStale(rows, Object.keys(tokens), now, 15 * 60 * 1000, 60 * 60 * 1000);
assert(stale.length === 2 && stale.some((s) => s.node === "pve-mini") && stale.some((s) => s.neverSeen), "findStale flags silent + never-seen");

// Scheduled: sends one email, then dedupes for the repeat interval.
env.DB.rows.set("pve-mini", { node: "pve-mini", last_seen: Math.floor(now / 1000) - 3600, alerted_at: null });
env.DB.rows.set("pve-hp-ryzen", { node: "pve-hp-ryzen", last_seen: Math.floor(Date.now() / 1000) - 60, alerted_at: null });
env.DB.rows.set("pve-lenovo-m920q", { node: "pve-lenovo-m920q", last_seen: Math.floor(Date.now() / 1000) - 60, alerted_at: null });
env.CF_API_TOKEN = "test"; env.CF_ACCOUNT_ID = "acct"; env.ALERT_TO = "op@example.com"; env.ALERT_FROM = "dm@example.com";
const realFetch = globalThis.fetch;
let emailCalls = 0;
globalThis.fetch = async (url) => {
  if (String(url).includes("email/sending/send")) { emailCalls += 1; return new Response("{}", { status: 200 }); }
  return realFetch(url);
};
await worker.scheduled({ cron: "*/10 * * * *" }, env, ctx);
assert(emailCalls === 1, "scheduled sends one dead-man email");
await worker.scheduled({ cron: "*/10 * * * *" }, env, ctx);
assert(emailCalls === 1, "scheduled dedupes within repeat interval");
globalThis.fetch = realFetch;

// Workers send_email binding path (preferred when present).
{
  const db = new FakeDB();
  const nowSec = Math.floor(Date.now() / 1000);
  db.rows.set("pve-mini", { node: "pve-mini", last_seen: nowSec - 3600, alerted_at: null });
  db.rows.set("pve-hp-ryzen", { node: "pve-hp-ryzen", last_seen: nowSec - 60, alerted_at: null });
  db.rows.set("pve-lenovo-m920q", { node: "pve-lenovo-m920q", last_seen: nowSec - 60, alerted_at: null });
  let captured = null;
  const envB = {
    DB: db,
    NODE_NAMES: env.NODE_NAMES,
    ALERT_FROM: "deadman@mail.gleworks.io.vn",
    ALERT_TO: "op@example.com",
    EMAIL: { async send(msg) { captured = msg; } },
  };
  await worker.scheduled({ cron: "*/10 * * * *" }, envB, ctx);
  assert(captured && captured.from === "deadman@mail.gleworks.io.vn" && captured.to[0] === "op@example.com", "binding send used from/to");
  assert(captured.subject === "[Kepler] Heartbeat missed · pve-mini", "subject names the affected node");
  assert(captured.text.includes("Last heartbeat") && captured.text.includes(" UTC"), "body shows UTC heartbeat");
  assert(captured.html.includes("<h1") && captured.html.includes("pve-mini") && captured.html.includes("Last heartbeat"),
    "HTML body shows alert, affected node and heartbeat");
  assert(db.rows.get("pve-mini").alerted_at !== null, "binding path marks alerted_at");
}

console.log("ALL PASS");
