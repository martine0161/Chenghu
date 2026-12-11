import assert from "node:assert/strict";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
// Install with `npm install` at the repo root (then `npx playwright install chromium`).
const playwright = require("playwright");

const WEB_DIR = path.resolve(import.meta.dirname, "..");
const WEB_PORT = 8198;
const RELEASE = "https://github.com/martine0161/Chenghu/releases/latest/download/";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
};

const webServer = http.createServer((req, res) => {
  const urlPath = (req.url || "/").split("?")[0];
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

async function run() {
  await new Promise((resolve) => webServer.listen(WEB_PORT, "127.0.0.1", resolve));
  const browser = await playwright.chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });

  const consoleErrors = [];
  const failedRequests = [];
  const apiRequests = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => consoleErrors.push(String(err)));
  page.on("request", (req) => {
    if (req.url().includes("/api/")) apiRequests.push(req.url());
  });
  page.on("response", (res) => {
    if (res.status() >= 400) failedRequests.push(`${res.status()} ${res.url()}`);
  });

  await page.goto(`http://127.0.0.1:${WEB_PORT}/`, { waitUntil: "networkidle" });

  // Both downloads are offered on the first screen.
  for (const name of ["Chenghu-Setup.exe", "Chenghu-Windows.zip"]) {
    assert.ok(await page.locator(`header a[href="${RELEASE}${name}"]`).isVisible(), name);
  }
  assert.ok(await page.locator('header a[href="/admin"]').isVisible(), "admin button");
  // Every in-page link points at something that exists.
  const broken = await page.$$eval('a[href^="#"]', (links) =>
    links.map((a) => a.getAttribute("href")).filter((h) => !document.querySelector(h)),
  );
  assert.deepEqual(broken, [], "broken anchors");
  // Results are private: the public page neither shows nor requests them.
  assert.deepEqual(apiRequests, []);
  assert.deepEqual(consoleErrors, [], `Console errors: ${consoleErrors.join("; ")}`);
  assert.deepEqual(failedRequests, [], `Failed requests: ${failedRequests.join("; ")}`);

  console.log("Playwright E2E passed: downloads, admin button and anchors verified.");
  await browser.close();
}

try {
  await run();
} finally {
  webServer.close();
}
