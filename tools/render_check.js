#!/usr/bin/env node
/* Serves pub/ on a local port and loads the four views the refresh must check in headless Chromium.
     node tools/render_check.js [--updated "28 Nov 2026"]
   Fails (exit 1) if a view throws a script error, a local file fails to load, a view stays empty,
   or the overview has no "Updated" line (or not the date given with --updated).
   Needs Playwright (pre-installed in Claude's cloud sessions). Run `make pub` first. */
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const ROOT = path.join(__dirname, "..", "pub");
const want = process.argv.includes("--updated") ? process.argv[process.argv.indexOf("--updated") + 1] : null;
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".md": "text/markdown", ".txt": "text/plain" };

if (!fs.existsSync(path.join(ROOT, "index.html"))) { console.error("pub/index.html not found: run `make pub` first"); process.exit(1); }

const server = http.createServer((req, res) => {
  const f = path.join(ROOT, decodeURIComponent(req.url.split("?")[0].replace(/^\/$/, "/index.html")));
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": TYPES[path.extname(f)] || "application/octet-stream" });
  fs.createReadStream(f).pipe(res);
});

server.listen(0, "127.0.0.1", async () => {
  const base = "http://127.0.0.1:" + server.address().port;
  const browser = await chromium.launch();
  let bad = 0;
  for (const view of ["overview", "payouts", "timeline", "missing"]) {
    const page = await browser.newPage(), errs = [];
    page.on("pageerror", e => errs.push(e.message));
    page.on("response", r => { if (r.url().startsWith(base) && r.status() >= 400) errs.push(r.status() + " " + r.url()); });
    await page.goto(base + "/index.html#" + view, { waitUntil: "load" });
    await page.waitForSelector("#view:not([hidden])", { timeout: 30000 }).catch(() => errs.push("view never shown"));
    await page.waitForTimeout(1000);
    const text = await page.evaluate(() => document.getElementById("view").innerText);
    if (text.length < 500) errs.push("view almost empty (" + text.length + " characters)");
    let extra = "";
    if (view === "overview") {
      const m = text.match(/Updated[^\n]*/);
      if (!m) errs.push('no "Updated" line');
      else if (want && !m[0].includes(want)) errs.push('"' + m[0] + '" does not contain "' + want + '"');
      extra = m ? "  " + m[0] : "";
    }
    console.log((errs.length ? "FAIL " : "ok   ") + view + "  " + text.length + " characters" + extra);
    errs.forEach(e => console.log("       " + e));
    bad += errs.length ? 1 : 0;
    await page.close();
  }
  await browser.close(); server.close();
  console.log(bad ? "render check FAILED" : "render check passed");
  process.exit(bad ? 1 : 0);
});
