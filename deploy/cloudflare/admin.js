// The private panel at /admin: sign in, every result, a delete button, a spreadsheet
// export and sign out. The session is a signed cookie, so nothing is stored server side.

const OUTCOME_LABELS = {
  victory_full: "Victoria plena",
  victory_bitter: "Victoria amarga",
  defeat_caught: "Se lo comió el tigre",
  defeat_timeout: "Se quedó sin tiempo",
};

const PRIVATE = { "Cache-Control": "no-store" };
const COOKIE = "chenghu_admin";
const SESSION_SECONDS = 12 * 60 * 60;

const encode = (text) => new TextEncoder().encode(text);

/** Compares digests in full, so the answer time says nothing about the secret. */
async function same(a, b) {
  const [x, y] = await Promise.all(
    [a, b].map(async (text) => new Uint8Array(await crypto.subtle.digest("SHA-256", encode(text)))),
  );
  return x.reduce((diff, byte, i) => diff | (byte ^ y[i]), 0) === 0;
}

/** Signed with the password, so changing it closes every open session. */
async function sign(expires, password) {
  const key = await crypto.subtle.importKey(
    "raw",
    encode(password),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const bytes = new Uint8Array(await crypto.subtle.sign("HMAC", key, encode(`admin:${expires}`)));
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

const cookie = (value, maxAge) =>
  `${COOKIE}=${value}; Path=/; Max-Age=${maxAge}; HttpOnly; Secure; SameSite=Strict`;

export async function signedIn(request, password) {
  const value = (request.headers.get("Cookie") ?? "").match(
    new RegExp(`(?:^|;\\s*)${COOKIE}=(\\d+)\\.([0-9a-f]+)`),
  );
  if (!password || !value) return false;
  const [, expires, signature] = value;
  if (Number(expires) * 1000 < Date.now()) return false;
  return same(signature, await sign(expires, password));
}

const redirect = (headers = {}) =>
  new Response(null, { status: 303, headers: { ...PRIVATE, Location: "/admin", ...headers } });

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

const STYLE = `
@font-face{font-family:Shoulders;src:url(/fonts/big-shoulders-display-800.woff2) format("woff2");font-weight:800}
@font-face{font-family:Schibsted;src:url(/fonts/schibsted-grotesk-400.woff2) format("woff2");font-weight:400}
@font-face{font-family:Schibsted;src:url(/fonts/schibsted-grotesk-700.woff2) format("woff2");font-weight:700}
:root{color-scheme:dark;--night:#0b1028;--street:#151b3a;--paper:#f6efe2;--muted:#b3b6cc;--lantern:#ffb547;--red:#ff6a52}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--night);color:var(--paper);font:400 17px/1.5 Schibsted,system-ui,sans-serif;min-height:100vh}
h1{font:800 clamp(40px,7vw,56px)/1 Shoulders,Impact,sans-serif}
a{color:var(--lantern)}
:focus-visible{outline:3px solid var(--lantern);outline-offset:3px}
button,.btn{font:700 16px/1 Schibsted,system-ui,sans-serif;border:0;border-radius:6px;padding:12px 18px;cursor:pointer;text-decoration:none;display:inline-block;background:var(--lantern);color:var(--night)}
.ghost{background:transparent;color:var(--paper);box-shadow:inset 0 0 0 2px var(--paper)}
.login{display:grid;place-items:center;padding:24px;background:linear-gradient(rgb(11 16 40 / .72),rgb(11 16 40 / .88)),url(/img/hero.jpg) center / cover}
.box{width:100%;max-width:380px;background:var(--street);border-radius:12px;border-top:6px solid var(--lantern);padding:32px;box-shadow:0 20px 60px rgb(0 0 0 / .5)}
.box p{color:var(--muted);margin:8px 0 24px}
.box label{display:block;font-weight:700;margin-bottom:8px}
.box input{width:100%;font:inherit;padding:12px 14px;border-radius:6px;border:2px solid #3a4270;background:var(--night);color:var(--paper);margin-bottom:18px}
.box button{width:100%;padding:15px;font-size:18px}
.box .error{color:var(--red);font-weight:700;margin:0 0 16px}
.box .back{display:block;text-align:center;margin-top:20px}
.panel{max-width:1040px;margin:0 auto;padding:clamp(20px,4vw,40px)}
.bar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:16px}
.actions{display:flex;flex-wrap:wrap;gap:10px}
.totals{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin:28px 0}
.totals div{background:var(--street);border-radius:10px;padding:16px;color:var(--muted);font-size:15px}
.totals b{display:block;font:800 44px/1 Shoulders,Impact,sans-serif;color:var(--paper)}
.scroll{overflow-x:auto;background:var(--street);border-radius:10px;padding:6px 16px}
table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:12px 10px;border-bottom:1px solid #2a3260;white-space:nowrap}
tr:last-child td{border-bottom:0}
th{color:var(--muted);font-size:14px}
td.name{white-space:normal;overflow-wrap:anywhere;font-weight:700}
.delete{background:transparent;color:var(--red);box-shadow:inset 0 0 0 2px var(--red);padding:7px 12px;font-size:14px}
`;

const html = (body, bodyClass, status = 200) =>
  new Response(
    `<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Chenghu · Administrador</title>
<style>${STYLE}</style></head>
<body class="${bodyClass}">${body}</body></html>`,
    { status, headers: { ...PRIVATE, "Content-Type": "text/html; charset=utf-8" } },
  );

const loginPage = (failed) =>
  html(
    `<main class="box">
<h1>Administrador</h1>
<p>Entra para ver quién frenó el rumor y a quién se comió el tigre.</p>
<form method="post" action="/admin/login">
${failed ? '<p class="error" role="alert">Contraseña incorrecta. Inténtalo de nuevo.</p>' : ""}
<label for="password">Contraseña</label>
<input id="password" name="password" type="password" autocomplete="current-password" required autofocus>
<button>Entrar</button>
</form>
<a class="back" href="/">Volver al juego</a>
</main>`,
    "login",
    failed ? 401 : 200,
  );

function panel(matches) {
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
<input type="hidden" name="id" value="${m.id}"><button class="delete">Borrar</button></form></td>
</tr>`,
    )
    .join("");
  return html(
    `<main class="panel">
<div class="bar">
<h1>Resultados de Chenghu</h1>
<form method="post" action="/admin/logout"><button class="ghost">Cerrar sesión</button></form>
</div>
<div class="totals">
<div><b>${players}</b>jugadores</div>
<div><b>${matches.length}</b>partidas</div>
<div><b>${count((m) => m.outcome.startsWith("victory_"))}</b>frenaron el rumor</div>
<div><b>${count((m) => m.outcome === "defeat_caught")}</b>comidos por el tigre</div>
<div><b>${count((m) => m.outcome === "defeat_timeout")}</b>sin tiempo</div>
</div>
<div class="actions">
<a class="btn" href="/admin">Actualizar</a>
<a class="btn ghost" href="/admin/results.csv">Descargar en Excel</a>
<a class="btn ghost" href="/">Ir a la página</a>
</div>
<br>
<div class="scroll"><table>
<tr><th>Fecha</th><th>Jugador</th><th>Resultado</th><th>Verdades</th><th>Tiempo</th><th></th></tr>
${rows || '<tr><td colspan="6">Todavía no hay partidas.</td></tr>'}
</table></div>
</main>`,
    "",
  );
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
  const url = new URL(request.url);
  const route = `${request.method} ${url.pathname.replace(/\/$/, "")}`;
  // The browser sends the session cookie on its own, so refuse forms from other sites.
  if (request.method === "POST" && request.headers.get("Origin") !== url.origin) {
    return new Response("Forbidden", { status: 403 });
  }
  if (route === "POST /admin/login") {
    const typed = String((await request.formData()).get("password") ?? "");
    const password = env.ADMIN_PASSWORD;
    if (!password || !(await same(typed, password))) return loginPage(true);
    const expires = Math.floor(Date.now() / 1000) + SESSION_SECONDS;
    const value = `${expires}.${await sign(expires, password)}`;
    return redirect({ "Set-Cookie": cookie(value, SESSION_SECONDS) });
  }
  if (route === "POST /admin/logout") return redirect({ "Set-Cookie": cookie("", 0) });

  if (!(await signedIn(request, env.ADMIN_PASSWORD))) {
    if (route === "GET /admin") return loginPage(false);
    if (request.method === "GET") return redirect();
    return new Response("Sign in first", { status: 401, headers: PRIVATE });
  }
  if (route === "GET /admin") return panel(await allMatches(env.DB));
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
    const id = Number((await request.formData()).get("id"));
    if (Number.isInteger(id)) {
      await env.DB.prepare("DELETE FROM matches WHERE id = ?").bind(id).run();
      onChange();
    }
    return redirect();
  }
  return new Response("Not found", { status: 404 });
}
