import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
// Install with `npm install` at the repo root (then `npx playwright install chromium`).
const playwright = require("playwright");

const REPO_ROOT = path.resolve(import.meta.dirname, "..", "..", "..");
const WEB_DIR = path.join(REPO_ROOT, "apps", "web");
const PYTHON_EXE =
  process.platform === "win32"
    ? path.join(REPO_ROOT, ".venv", "Scripts", "python.exe")
    : path.join(REPO_ROOT, ".venv", "bin", "python");
const API_PORT = 8199;
const WEB_PORT = 8198;
const TMP_DB = path.join(os.tmpdir(), `chenghu-e2e-${Date.now()}.db`);

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
};

const apiProc = spawn(
  PYTHON_EXE,
  ["-m", "uvicorn", "apps.api.main:app", "--host", "127.0.0.1", "--port", String(API_PORT)],
  {
    cwd: REPO_ROOT,
    env: { ...process.env, CHENGHU_DB_PATH: TMP_DB },
    stdio: "ignore",
  }
);

const webServer = http.createServer(async (req, res) => {
  const urlPath = req.url || "/";
  if (urlPath.startsWith("/api/") || urlPath === "/health") {
    const upstream = await fetch(`http://127.0.0.1:${API_PORT}${urlPath}`);
    const body = await upstream.text();
    res.writeHead(upstream.status, { "Content-Type": "application/json" });
    res.end(body);
    return;
  }
  const rel = urlPath === "/" ? "index.html" : urlPath.replace(/^\/+/, "");
  const filePath = path.join(WEB_DIR, rel);
  if (!fs.existsSync(filePath)) {
    res.writeHead(404);
    res.end("Not found");
    return;
  }
  res.writeHead(200, { "Content-Type": MIME[path.extname(filePath)] || "application/octet-stream" });
  fs.createReadStream(filePath).pipe(res);
});

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function waitForApi() {
  for (let i = 0; i < 30; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${API_PORT}/health`);
      if (r.ok) return;
    } catch {
      // retry
    }
    await wait(250);
  }
  throw new Error("FastAPI did not start in time");
}

async function run() {
  await new Promise((resolve) => webServer.listen(WEB_PORT, "127.0.0.1", resolve));
  await waitForApi();

  // Seed one match into isolated temp DB
  const seed = await fetch(`http://127.0.0.1:${API_PORT}/api/matches`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      player_alias: "Martin",
      outcome: "victory_full",
      belief_voices: 1,
      debunked_count: 3,
      elapsed_sec: 184.5,
    }),
  });
  assert.equal(seed.status, 201, "Failed to seed test match");

  const browser = await playwright.chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });

  const consoleErrors = [];
  const failedRequests = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => consoleErrors.push(String(err)));
  page.on("response", (res) => {
    if (res.status() >= 400) failedRequests.push(`${res.status()} ${res.url()}`);
  });

  await page.goto(`http://127.0.0.1:${WEB_PORT}/`, { waitUntil: "networkidle" });
  await page.waitForFunction(() =>
    document.getElementById("stats-status")?.textContent?.includes("Conectado")
  );

  assert.equal(await page.locator("#stat-total").textContent(), "1");
  assert.equal(await page.locator("#stat-full").textContent(), "1");
  const recentText = await page.locator("#recent-matches").textContent();
  assert.ok(recentText?.includes("Martin"), `Expected Martin in recent matches, got: ${recentText}`);
  assert.ok(recentText?.includes("Victoria Plena"), `Expected Victoria Plena, got: ${recentText}`);
  const winners = await page.locator("#winners").textContent();
  assert.ok(winners?.includes("Martin") && winners.includes("3:05"), `Winners: ${winners}`);
  const eaten = await page.locator("#eaten").textContent();
  assert.ok(eaten?.includes("Todavía nadie"), `Eaten: ${eaten}`);
  assert.deepEqual(consoleErrors, [], `Console errors: ${consoleErrors.join("; ")}`);
  assert.deepEqual(failedRequests, [], `Failed requests: ${failedRequests.join("; ")}`);

  console.log("Playwright E2E passed: Portal + FastAPI live stats & recent matches verified.");
  await browser.close();
}

try {
  await run();
} finally {
  webServer.close();
  apiProc.kill();
  try {
    fs.unlinkSync(TMP_DB);
  } catch {
    // ignore cleanup error
  }
}
