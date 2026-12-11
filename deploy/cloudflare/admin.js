// The private panel at /admin: every result, a delete button and a spreadsheet export.
// The browser asks for the password with its own login box (HTTP Basic).

const OUTCOME_LABELS = {
  victory_full: "Victoria plena",
  victory_bitter: "Victoria amarga",
  defeat_caught: "Se lo comió el tigre",
  defeat_timeout: "Se quedó sin tiempo",
};

const PRIVATE = { "Cache-Control": "no-store" };

async function digest(text) {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
}

/** Compares digests in full, so the answer time says nothing about the password. */
export async function allowed(request, password) {
  const [scheme, encoded] = (request.headers.get("Authorization") ?? "").split(" ");
  if (!password || scheme !== "Basic" || !encoded) return false;
  let typed;
  try {
    const bytes = Uint8Array.from(atob(encoded), (char) => char.charCodeAt(0));
    typed = new TextDecoder().decode(bytes).split(":").slice(1).join(":");
  } catch {
    return false;
  }
  const [a, b] = await Promise.all([digest(typed), digest(password)]);
  return a.reduce((diff, byte, i) => diff | (byte ^ b[i]), 0) === 0;
}

const escapeHtml = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char],
  );

const formatTime = (seconds) => {
  const whole = Math.round(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
};

const formatDate = (iso) =>
  new Date(iso).toLocaleString("es-PE", {
    timeZone: "America/Lima",
    dateStyle: "short",
    timeStyle: "short",
  });

/** A quoted cell; a leading quote stops spreadsheets from running it as a formula. */
const csvCell = (value) => {
  const text = String(value);
  return `"${(/^[=+\-@\t\r]/.test(text) ? `'${text}` : text).replaceAll('"', '""')}"`;
};

async function allMatches(db) {
  const { results } = await db.prepare("SELECT * FROM matches ORDER BY id DESC LIMIT 2000").all();
  return results;
}

function page(matches) {
  const players = new Set(matches.map((m) => m.player_alias.trim().toLowerCase())).size;
  const count = (test) => matches.filter(test).length;
  const rows = matches
    .map(
      (m) => `<tr>
<td>${escapeHtml(formatDate(m.created_at))}</td>
<td class="name">${escapeHtml(m.player_alias)}</td>
<td>${escapeHtml(OUTCOME_LABELS[m.outcome] ?? m.outcome)}</td>
<td>${m.debunked_count} de 3</td>
<td>${formatTime(m.elapsed_sec)}</td>
<td><form method="post" action="/admin/delete" onsubmit="return confirm('¿Borrar este resultado?')">
<input type="hidden" name="id" value="${m.id}"><button>Borrar</button></form></td>
</tr>`,
    )
    .join("");
  return `<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Chenghu · Administrador</title>
<style>
body{margin:0;padding:1.5rem;font-family:system-ui,sans-serif;background:#0b0d17;color:#eef0f7}
h1{color:#f5b942;margin:0 0 .3rem}
.totals{display:flex;flex-wrap:wrap;gap:1.5rem;margin:1rem 0}
.totals b{display:block;font-size:1.8rem;color:#3fd2e8}
a{color:#f5b942}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;margin-top:1rem}
th,td{text-align:left;padding:.5rem .7rem;border-bottom:1px solid #262c44;white-space:nowrap}
td.name{white-space:normal;overflow-wrap:anywhere;font-weight:600}
button{background:none;border:1px solid #e04f5f;color:#e04f5f;border-radius:6px;padding:.25rem .6rem;cursor:pointer}
</style></head><body>
<h1>Resultados de Chenghu</h1>
<a href="/admin/results.csv">Descargar en Excel (CSV)</a> &nbsp; <a href="/admin">Actualizar</a> &nbsp; <a href="/">Volver a la página</a>
<div class="totals">
<div><b>${players}</b>jugadores</div>
<div><b>${matches.length}</b>partidas</div>
<div><b>${count((m) => m.outcome.startsWith("victory_"))}</b>frenaron el rumor</div>
<div><b>${count((m) => m.outcome === "defeat_caught")}</b>comidos por el tigre</div>
<div><b>${count((m) => m.outcome === "defeat_timeout")}</b>sin tiempo</div>
</div>
<div class="scroll"><table>
<tr><th>Fecha</th><th>Jugador</th><th>Resultado</th><th>Verdades</th><th>Tiempo</th><th></th></tr>
${rows || '<tr><td colspan="6">Todavía no hay partidas.</td></tr>'}
</table></div>
</body></html>`;
}

function csv(matches) {
  const header = ["Fecha", "Jugador", "Resultado", "Verdades", "Segundos"];
  const lines = matches.map((m) => [
    formatDate(m.created_at),
    m.player_alias,
    OUTCOME_LABELS[m.outcome] ?? m.outcome,
    m.debunked_count,
    Math.round(m.elapsed_sec),
  ]);
  // The byte order mark makes Excel read the accents correctly.
  return `﻿${[header, ...lines].map((line) => line.map(csvCell).join(",")).join("\r\n")}\r\n`;
}

/** Handles every /admin request. `onChange` runs after a result is deleted. */
export async function admin(request, env, onChange) {
  if (!(await allowed(request, env.ADMIN_PASSWORD))) {
    return new Response("Necesitas la contraseña de administrador.", {
      status: 401,
      headers: { ...PRIVATE, "WWW-Authenticate": 'Basic realm="Chenghu", charset="UTF-8"' },
    });
  }
  const url = new URL(request.url);
  const route = `${request.method} ${url.pathname.replace(/\/$/, "")}`;
  if (route === "GET /admin") {
    return new Response(page(await allMatches(env.DB)), {
      headers: { ...PRIVATE, "Content-Type": "text/html; charset=utf-8" },
    });
  }
  if (route === "GET /admin/results.csv") {
    return new Response(csv(await allMatches(env.DB)), {
      headers: {
        ...PRIVATE,
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": 'attachment; filename="chenghu-resultados.csv"',
      },
    });
  }
  if (route === "POST /admin/delete") {
    // The browser sends the password on its own, so refuse forms from other sites.
    if (request.headers.get("Origin") !== url.origin) {
      return new Response("Forbidden", { status: 403 });
    }
    const id = Number((await request.formData()).get("id"));
    if (Number.isInteger(id)) {
      await env.DB.prepare("DELETE FROM matches WHERE id = ?").bind(id).run();
      onChange();
    }
    return new Response(null, { status: 303, headers: { Location: "/admin" } });
  }
  return new Response("Not found", { status: 404 });
}
