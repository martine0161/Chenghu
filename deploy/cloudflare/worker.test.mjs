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

const env = () => ({ DB: fakeD1(), ASSETS: { fetch: async () => new Response("page") } });
const call = (e, path, init) => worker.fetch(new Request(`https://x.test${path}`, init), e);
const post = (e, body) =>
  call(e, "/api/matches", {
    method: "POST",
    body: typeof body === "string" ? body : JSON.stringify(body),
  });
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
  const list = await (await call(e, "/api/matches?limit=5")).json();
  assert.deepEqual(list.map((m) => m.player_alias), ["Luis", "Ana"]);
});

test("stats count each ending and keep the fastest full victory", async () => {
  const e = env();
  assert.equal((await (await call(e, "/api/stats")).json()).total_matches, 0);
  await post(e, match);
  await post(e, { ...match, elapsed_sec: 120 });
  await post(e, { ...match, outcome: "defeat_caught", elapsed_sec: 60 });
  await post(e, { ...match, outcome: "defeat_timeout", elapsed_sec: 300 });
  assert.deepEqual(await (await call(e, "/api/stats")).json(), {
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
  assert.equal((await (await call(e, "/api/stats")).json()).total_matches, 0);
});

test("unknown API routes are 404 and everything else is the web page", async () => {
  const e = env();
  assert.equal((await call(e, "/api/nope")).status, 404);
  assert.equal(await (await call(e, "/")).text(), "page");
  assert.deepEqual(await (await call(e, "/health")).json(), { status: "ok" });
});
