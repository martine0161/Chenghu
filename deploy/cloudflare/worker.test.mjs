// Run with: node --test deploy/cloudflare/worker.test.mjs
import assert from "node:assert/strict";
import fs from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";

import worker from "./worker.js";

/** The part of Cloudflare D1 the worker uses, backed by an in-memory SQLite. */
function fakeD1() {
  const db = new DatabaseSync(":memory:");
  db.exec(fs.readFileSync(new URL("./schema.sql", import.meta.url), "utf-8"));
  const statement = (sql, args = []) => ({
    bind: (...values) => statement(sql, values),
    run: async () => ({ meta: { last_row_id: Number(db.prepare(sql).run(...args).lastInsertRowid) } }),
    all: async () => ({ results: db.prepare(sql).all(...args) }),
    first: async () => db.prepare(sql).get(...args) ?? null,
  });
  return { prepare: (sql) => statement(sql) };
}

const env = () => ({
  DB: fakeD1(),
  ASSETS: { fetch: async () => new Response("page") },
  ADMIN_PASSWORD: "tigre-secreto",
});
const call = (e, path, init) => worker.fetch(new Request(`https://x.test${path}`, init), e);
const post = (e, body) =>
  call(e, "/api/matches", {
    method: "POST",
    body: typeof body === "string" ? body : JSON.stringify(body),
  });
const basic = (password) => ({ Authorization: `Basic ${btoa(`admin:${password}`)}` });
const read = (e, path) => call(e, path, { headers: basic("tigre-secreto") });
const match = {
  player_alias: "Ana",
  outcome: "victory_full",
  belief_voices: 1,
  debunked_count: 3,
  elapsed_sec: 184.5,
};

test("a result is stored and listed newest first", async () => {
  const e = env();
  const created = await post(e, match);
  assert.equal(created.status, 201);
  const saved = await created.json();
  assert.equal(saved.id, 1);
  assert.ok(!Number.isNaN(Date.parse(saved.created_at)));
  await post(e, { ...match, player_alias: "Luis", outcome: "defeat_caught" });
  const list = await (await read(e, "/api/matches?limit=5")).json();
  assert.deepEqual(list.map((m) => m.player_alias), ["Luis", "Ana"]);
});

test("stats count each ending and keep the fastest full victory", async () => {
  const e = env();
  assert.equal((await (await read(e, "/api/stats")).json()).total_matches, 0);
  await post(e, match);
  await post(e, { ...match, elapsed_sec: 120 });
  await post(e, { ...match, outcome: "defeat_caught", elapsed_sec: 60 });
  await post(e, { ...match, outcome: "defeat_timeout", elapsed_sec: 300 });
  assert.deepEqual(await (await read(e, "/api/stats")).json(), {
    total_matches: 4,
    victory_full_count: 2,
    victory_bitter_count: 0,
    tiger_born_count: 1,
    timeout_count: 1,
    fastest_full_victory_sec: 120,
  });
});

test("invalid results are rejected and nothing is stored", async () => {
  const e = env();
  const bad = [
    "not json",
    "null",
    { ...match, outcome: "cheated" },
    { ...match, player_alias: "" },
    { ...match, player_alias: "x".repeat(33) },
    { ...match, belief_voices: 4 },
    { ...match, debunked_count: -1 },
    { ...match, elapsed_sec: 301 },
    { ...match, elapsed_sec: "10" },
    "x".repeat(5000),
  ];
  for (const body of bad) assert.equal((await post(e, body)).status, 422, JSON.stringify(body));
  assert.equal((await (await read(e, "/api/stats")).json()).total_matches, 0);
});

test("unknown API routes are 404 and everything else is the web page", async () => {
  const e = env();
  assert.equal((await call(e, "/api/nope")).status, 404);
  assert.equal(await (await call(e, "/")).text(), "page");
  assert.deepEqual(await (await call(e, "/health")).json(), { status: "ok" });
});

const remove = (e, id, headers) =>
  call(e, "/admin/delete", {
    method: "POST",
    headers: { ...basic("tigre-secreto"), Origin: "https://x.test", ...headers },
    body: new URLSearchParams({ id: String(id) }),
  });

test("the admin panel needs the password", async () => {
  const e = env();
  for (const headers of [{}, basic("wrong"), { Authorization: "Basic %%%" }]) {
    const res = await call(e, "/admin", { headers });
    assert.equal(res.status, 401);
    assert.match(res.headers.get("WWW-Authenticate"), /^Basic/);
  }
  assert.equal((await call(e, "/admin", { headers: basic("tigre-secreto") })).status, 200);
});

test("without a configured password the panel stays closed", async () => {
  const e = { ...env(), ADMIN_PASSWORD: undefined };
  assert.equal((await call(e, "/admin", { headers: basic("") })).status, 401);
});

test("the panel lists every result and escapes player names", async () => {
  const e = env();
  await post(e, { ...match, player_alias: "<script>x</script>" });
  await post(e, match);
  const html = await (await call(e, "/admin", { headers: basic("tigre-secreto") })).text();
  assert.ok(html.includes("Ana"));
  assert.ok(html.includes("&lt;script&gt;x&lt;/script&gt;"));
  assert.ok(!html.includes("<script>x"));
});

test("the admin can delete a fake result, but another site cannot", async () => {
  const e = env();
  await post(e, match);
  assert.equal((await remove(e, 1, { Origin: "https://evil.test" })).status, 403);
  assert.equal((await (await read(e, "/api/stats")).json()).total_matches, 1);
  assert.equal((await remove(e, 1)).status, 303);
  assert.equal((await (await read(e, "/api/stats")).json()).total_matches, 0);
});

test("results download as a spreadsheet that cannot run formulas", async () => {
  const e = env();
  await post(e, { ...match, player_alias: '=1+1,"x"' });
  const res = await call(e, "/admin/results.csv", { headers: basic("tigre-secreto") });
  assert.match(res.headers.get("Content-Type"), /text\/csv/);
  assert.ok((await res.text()).includes(`"'=1+1,""x"""`));
});

test("many viewers share one database read", async () => {
  const e = env();
  await post(e, match);
  let reads = 0;
  const { prepare } = e.DB;
  e.DB.prepare = (sql) => {
    reads += 1;
    return prepare(sql);
  };
  for (let i = 0; i < 20; i++) await read(e, "/api/stats");
  assert.equal(reads, 1);
  await post(e, match);
  assert.equal((await (await read(e, "/api/stats")).json()).total_matches, 2);
});

test("only the admin can read results; anyone's game can still send them", async () => {
  const e = env();
  assert.equal((await post(e, match)).status, 201);
  for (const path of ["/api/matches", "/api/stats"]) {
    assert.equal((await call(e, path)).status, 401, path);
    assert.equal((await call(e, path, { headers: basic("wrong") })).status, 401, path);
    assert.equal((await read(e, path)).status, 200, path);
    // A cached answer must not leak to someone without the password.
    assert.equal((await call(e, path)).status, 401, path);
  }
});
