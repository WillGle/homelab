// Kepler dead-man switch: nodes POST /hb/:node every 5 minutes.
// A cron check every 10 minutes emails the operator when a node has been
// silent longer than ALERT_AFTER_MINUTES. State lives in D1.

const DEFAULT_NODES = ["pve-mini", "pve-hp-ryzen", "pve-lenovo-m920q"];

export function nodeNames(env) {
  const raw = (env && env.NODE_NAMES) || DEFAULT_NODES.join(",");
  return raw.split(",").map((s) => s.trim()).filter(Boolean);
}

export async function sha256hex(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function tokenEnvKey(node) {
  return "TOKEN_SHA256_" + node.toUpperCase().replace(/[^A-Z0-9]+/g, "_");
}

export function findStale(rows, names, nowMs, windowMs, repeatMs) {
  const byName = new Map((rows || []).map((r) => [r.node, r]));
  const stale = [];
  for (const node of names) {
    const row = byName.get(node);
    if (!row) {
      stale.push({ node, lastSeen: null, neverSeen: true });
      continue;
    }
    const silentMs = nowMs - row.last_seen * 1000;
    if (silentMs <= windowMs) continue;
    if (row.alerted_at && nowMs - row.alerted_at * 1000 < repeatMs) continue;
    stale.push({ node, lastSeen: row.last_seen, neverSeen: false });
  }
  return stale;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

async function sendAlertEmail(env, stale) {
  const names = stale.map(({ node }) => node);
  const extra = names.length > 3 ? ` (+${names.length - 3} more)` : "";
  const subject = `[Kepler] Heartbeat missed · ${names.slice(0, 3).join(", ")}${extra}`;
  const checkedAt = new Date().toISOString().replace("T", " ").replace(/\.\d+Z$/, " UTC");
  const nodes = stale.map(({ node, lastSeen, neverSeen }) => {
    const seen = neverSeen
      ? "No heartbeat recorded"
      : new Date(lastSeen * 1000).toISOString().replace("T", " ").replace(/\.\d+Z$/, " UTC");
    return { node, seen };
  });
  const text = [
    `HEARTBEAT MISSED · ${names.length} ${names.length === 1 ? "node" : "nodes"}`,
    `Checked at        ${checkedAt}`,
    ...nodes.map(({ node, seen }) => `${node}\n  Last heartbeat   ${seen}`),
    "Check the node's power, network and heartbeat timer.",
    "Kepler monitoring",
  ].join("\n\n");
  const html = `<!doctype html>
<html lang="en"><body style="margin:0;background:#eef2f6;color:#182333;font:15px Arial,sans-serif">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>
<td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"
       style="max-width:640px;background:#fff;border:1px solid #ccd6e2;border-radius:10px">
<tr><td style="padding:24px;background:#14243b;color:#fff">
  <div style="font-size:13px;color:#c5d3e6">Kepler monitoring</div>
  <h1 style="font-size:24px;margin:8px 0">Heartbeat missed</h1>
  <strong>${names.length} ${names.length === 1 ? "node" : "nodes"} affected</strong>
</td></tr>
<tr><td style="padding:16px 24px;border-bottom:1px solid #e3e9f0">
  <strong>Checked at</strong> · ${checkedAt}
</td></tr>
${nodes.map(({ node, seen }) => `<tr><td style="padding:16px 24px;border-bottom:1px solid #e3e9f0">
  <p style="margin:0 0 6px;font-size:17px;word-break:break-word"><strong>${escapeHtml(node)}</strong></p>
  <p style="margin:0"><strong>Last heartbeat</strong> · ${seen}</p>
</td></tr>`).join("")}
<tr><td style="padding:16px 24px">Check the node's power, network and heartbeat timer.</td></tr>
</table>
</td></tr></table>
</body></html>`;
  if (env.EMAIL && typeof env.EMAIL.send === "function") {
    if (!env.ALERT_TO || !env.ALERT_FROM) {
      console.log("plank-deadman: email env incomplete, skipping send", stale.map((s) => s.node).join(","));
      return false;
    }
    try {
      await env.EMAIL.send({ from: env.ALERT_FROM, to: [env.ALERT_TO], subject, text, html });
      return true;
    } catch (err) {
      console.log("plank-deadman: binding send failed", String(err));
      return false;
    }
  }
  if (!env.CF_API_TOKEN || !env.CF_ACCOUNT_ID || !env.ALERT_TO || !env.ALERT_FROM) {
    console.log("plank-deadman: email env incomplete, skipping send", stale.map((s) => s.node).join(","));
    return false;
  }
  const resp = await fetch(
    `https://api.cloudflare.com/accounts/${env.CF_ACCOUNT_ID}/email/sending/send`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.CF_API_TOKEN}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        to: [env.ALERT_TO],
        from: { address: env.ALERT_FROM },
        subject,
        text,
        html,
      }),
    },
  );
  if (!resp.ok) {
    console.log("plank-deadman: email send failed", resp.status, await resp.text());
    return false;
  }
  return true;
}

async function handleHeartbeat(request, env, node) {
  if (!nodeNames(env).includes(node)) {
    return Response.json({ error: "unknown node" }, { status: 404 });
  }
  const expected = env[tokenEnvKey(node)];
  if (!expected) {
    return Response.json({ error: "node token not configured" }, { status: 500 });
  }
  const header = request.headers.get("Authorization") || "";
  const presented = header.startsWith("Bearer ") ? header.slice(7).trim() : "";
  if (!presented || (await sha256hex(presented)) !== expected) {
    return Response.json({ error: "unauthorized" }, { status: 401 });
  }
  const nowSec = Math.floor(Date.now() / 1000);
  await env.DB.prepare(
    `INSERT INTO heartbeats (node, last_seen, alerted_at) VALUES (?1, ?2, NULL)
     ON CONFLICT(node) DO UPDATE SET last_seen = excluded.last_seen, alerted_at = NULL`,
  ).bind(node, nowSec).run();
  return Response.json({ ok: true, node });
}

export async function runDeadmanCheck(env, nowMs = Date.now()) {
  const windowMs = Number(env.ALERT_AFTER_MINUTES || 15) * 60 * 1000;
  const repeatMs = Number(env.ALERT_REPEAT_MINUTES || 60) * 60 * 1000;
  const { results } = await env.DB.prepare(
    "SELECT node, last_seen, alerted_at FROM heartbeats",
  ).all();
  const stale = findStale(results, nodeNames(env), nowMs, windowMs, repeatMs);
  if (stale.length === 0) return { stale: [], sent: false };
  const sent = await sendAlertEmail(env, stale);
  if (sent) {
    const nowSec = Math.floor(nowMs / 1000);
    for (const entry of stale) {
      if (!entry.neverSeen) {
        await env.DB.prepare("UPDATE heartbeats SET alerted_at = ?2 WHERE node = ?1")
          .bind(entry.node, nowSec).run();
      }
    }
  }
  return { stale: stale.map((s) => s.node), sent };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/healthz") {
      return Response.json({ ok: true, service: "plank-deadman" });
    }
    const match = url.pathname.match(/^\/hb\/([A-Za-z0-9-]+)$/);
    if (request.method === "POST" && match) {
      return handleHeartbeat(request, env, match[1]);
    }
    return Response.json({ error: "not found" }, { status: 404 });
  },

  async scheduled(_controller, env) {
    await runDeadmanCheck(env);
  },
};
