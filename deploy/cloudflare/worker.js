// The online results board: the same API as apps/api, on Cloudflare Workers + D1.

import { admin, allowed } from "./admin.js";

const OUTCOMES = ["victory_full", "victory_bitter", "defeat_caught", "defeat_timeout"];
const MAX_BODY = 2000;

const json = (data, status = 200) =>
  Response.json(data, { status, headers: { "Cache-Control": "no-store" } });

// Everyone watching the board gets the same answer for a few seconds, so a whole
// class refreshing it does not use up the free daily database reads.
const CACHE_MS = 15000;
const boardCaches = new WeakMap();

const cacheFor = (db) => {
  if (!boardCaches.has(db)) boardCaches.set(db, new Map());
  return boardCaches.get(db);
};

async function cached(db, key, read) {
  const hit = cacheFor(db).get(key);
  if (hit && Date.now() < hit.until) return json(hit.data);
  const data = await read();
  cacheFor(db).set(key, { data, until: Date.now() + CACHE_MS });
  return json(data);
}

const isCount = (value, min, max) => Number.isInteger(value) && value >= min && value <= max;

/** The fields of MatchResultCreate in packages/contracts, or null when invalid. */
function parseMatch(text) {
  if (text.length > MAX_BODY) return null;
  let body;
  try {
    body = JSON.parse(text);
  } catch {
    return null;
  }
  const { player_alias, outcome, belief_voices, debunked_count, elapsed_sec } = body ?? {};
  const valid =
    typeof player_alias === "string" &&
    player_alias.length >= 1 &&
    player_alias.length <= 32 &&
    OUTCOMES.includes(outcome) &&
    isCount(belief_voices, 1, 3) &&
    isCount(debunked_count, 0, 3) &&
    typeof elapsed_sec === "number" &&
    elapsed_sec >= 0 &&
    elapsed_sec <= 300;
  return valid ? { player_alias, outcome, belief_voices, debunked_count, elapsed_sec } : null;
}

async function saveMatch(request, db) {
  const match = parseMatch(await request.text());
  if (!match) return json({ detail: "Invalid match result" }, 422);
  const created_at = new Date().toISOString();
  const { meta } = await db
    .prepare(
      "INSERT INTO matches (player_alias, outcome, belief_voices, debunked_count, elapsed_sec, created_at) VALUES (?, ?, ?, ?, ?, ?)",
    )
    .bind(
      match.player_alias,
      match.outcome,
      match.belief_voices,
      match.debunked_count,
      match.elapsed_sec,
      created_at,
    )
    .run();
  cacheFor(db).clear();
  return json({ ...match, id: meta.last_row_id, created_at }, 201);
}

async function listMatches(url, db) {
  const asked = Number.parseInt(url.searchParams.get("limit") ?? "20", 10);
  const limit = Math.max(1, Math.min(200, Number.isNaN(asked) ? 20 : asked));
  return cached(db, `matches:${limit}`, async () => {
    const { results } = await db
      .prepare("SELECT * FROM matches ORDER BY id DESC LIMIT ?")
      .bind(limit)
      .all();
    return results;
  });
}

function stats(db) {
  return cached(db, "stats", () => readStats(db));
}

async function readStats(db) {
  const row = await db
    .prepare(
      `SELECT
        COUNT(*) AS total_matches,
        COALESCE(SUM(outcome = 'victory_full'), 0) AS victory_full_count,
        COALESCE(SUM(outcome = 'victory_bitter'), 0) AS victory_bitter_count,
        COALESCE(SUM(outcome = 'defeat_caught'), 0) AS tiger_born_count,
        COALESCE(SUM(outcome = 'defeat_timeout'), 0) AS timeout_count,
        MIN(CASE WHEN outcome = 'victory_full' THEN elapsed_sec END) AS fastest_full_victory_sec
      FROM matches`,
    )
    .first();
  return { ...row };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const route = `${request.method} ${url.pathname}`;
    if (route === "POST /api/matches") return saveMatch(request, env.DB);
    if (route === "GET /api/matches" || route === "GET /api/stats") {
      // Player names and results are for the admin only.
      if (!(await allowed(request, env.ADMIN_PASSWORD))) {
        return json({ detail: "Admin password required" }, 401);
      }
      return url.pathname === "/api/stats" ? stats(env.DB) : listMatches(url, env.DB);
    }
    if (url.pathname === "/admin" || url.pathname.startsWith("/admin/")) {
      return admin(request, env, () => cacheFor(env.DB).clear());
    }
    if (route === "GET /health") return json({ status: "ok" });
    if (url.pathname.startsWith("/api/")) return json({ detail: "Not found" }, 404);
    return env.ASSETS.fetch(request);
  },
};
