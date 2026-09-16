// indicator_audit.js — CELL-level indicator test (colour differential).
// My row-level text test missed hardcoded status colours/symbols: a row
// can be live in its text and lying in its green light. This renders the
// SAME pages against a HEALTHY bridge (8791) and a SICK one (8793:
// harmony RED, status halt, every checker fail, joints broken) and
// compares the COMPUTED COLOUR of every element whose text is a health/
// status token. A real indicator changes colour between healthy and
// sick; one that stays identical is hardcoded decoration that lies.
"use strict";
const path = require("path");
const { chromium } = require(path.join(__dirname, "..", "node_modules", "playwright-core"));
const HEALTHY = "http://127.0.0.1:8791", SICK = "http://127.0.0.1:8793";
const PAGES = ["home", "crew", "work", "gaps"];   // where health rows live

// health/status concepts whose colour MUST track the data
const HEALTH = /harmon|joint|drift|governance|verdict|recon|health|status|calm|halt|attention|green|red|amber|orphan|fail|pass|alive|spec|crew|check/i;

async function fingerprint(base) {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto(base + "/", { waitUntil: "load" });
  await page.waitForTimeout(2500);
  const out = {};
  for (const pg of PAGES) {
    await page.evaluate(n => nav(n), pg);
    await page.waitForTimeout(600);
    out[pg] = await page.evaluate(() => {
      const rows = [];
      // leaf elements carrying a short status-ish text + their colour
      document.querySelectorAll("span,b,i,div").forEach(e => {
        if (e.children.length) return;
        const t = (e.textContent || "").trim();
        if (!t || t.length > 40) return;
        const c = getComputedStyle(e).color;
        rows.push([t, c]);
      });
      return rows;
    });
  }
  await browser.close();
  return out;
}

(async () => {
  const H = await fingerprint(HEALTHY);
  const S = await fingerprint(SICK);
  const suspects = [];
  for (const pg of PAGES) {
    // index sick by text -> colour(s)
    const sick = {};
    for (const [t, c] of S[pg]) (sick[t] = sick[t] || []).push(c);
    for (const [t, c] of H[pg]) {
      if (!HEALTH.test(t)) continue;
      const sc = sick[t];
      if (!sc) continue;                       // text itself changed (live) - fine
      // text identical between healthy & sick AND colour identical =>
      // neither the word nor its colour reacts to a broken system
      if (sc.includes(c)) suspects.push({ page: pg, text: t, colour: c });
    }
  }
  // de-dup
  const seen = new Set(), lies = [];
  for (const s of suspects) {
    const k = s.page + "|" + s.text + "|" + s.colour;
    if (!seen.has(k)) { seen.add(k); lies.push(s); }
  }
  console.log(JSON.stringify(lies.slice(0, 40), null, 1));
  console.log(lies.length === 0
    ? "INDICATOR AUDIT GREEN — every health indicator's colour tracks the data"
    : `INDICATOR AUDIT RED — ${lies.length} health token(s) render identical text+colour on a HEALTHY and a SICK system (hardcoded indicators)`);
  process.exit(lies.length ? 1 : 0);
})().catch(e => { console.error("FAILED:", e); process.exit(2); });
