// indicator_semantic.js — the decisive indicator test.
// A colour is a CLAIM. This reads the LIVE system and flags any element
// whose TEXT means one thing and whose COLOUR says the opposite: a
// bad-news word (halt, fail, RED, drift, orphan, broken, collapsed,
// dead, attention) painted green (up), or a good-news word (pass, calm,
// GREEN, healthy, aligned) painted red (dn). Needs no sick bridge — it
// catches a hardcoded green light the moment the real data underneath
// it is anything but green. Runs on the live bridge (8787).
"use strict";
const path = require("path");
const { chromium } = require(path.join(__dirname, "..", "node_modules", "playwright-core"));
const LIVE = "http://127.0.0.1:8787";
const PAGES = ["home", "crew", "work", "gaps", "strat", "settings",
  "sharia", "analytics", "data", "look", "edge", "money", "rules",
  "feed", "calendar", "ops", "parts"];

const GREEN = "rgb(76, 190, 133)";          // --up
const RED = "rgb(226, 96, 82)";             // --dn (approx; matched loosely)
const BAD = /\b(halt|fail|failed|red|drift|drifted|orphan|broken|collapse|collapsed|dead|breach|breached|stale|missing|refused|unresolved|overdue|late|attention|danger|critical)\b/i;
const GOOD = /\b(calm|pass|passing|passed|green|healthy|aligned|clean|on[- ]track|resolved|current|fine|nominal)\b/i;

function isGreen(c) { return c === GREEN; }
function isRed(c) { const m = c.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/); if (!m) return false; const [r, g, b] = [+m[1], +m[2], +m[3]]; return r > 180 && g < 130 && b < 130; }

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto(LIVE + "/", { waitUntil: "load" });
  await page.waitForTimeout(2500);
  const lies = [];
  for (const pg of PAGES) {
    await page.evaluate(n => nav(n), pg);
    await page.waitForTimeout(500);
    const rows = await page.evaluate(() => {
      const out = [];
      document.querySelectorAll("span,b,i").forEach(e => {
        if (e.children.length) return;
        const t = (e.textContent || "").trim();
        if (!t || t.length > 44) return;
        out.push([t, getComputedStyle(e).color]);
      });
      return out;
    });
    const NEG = /^(nothing|none|no|zero|0|all|every)\b|\b(resolved|caught|cleared)\b/i;
    for (const [t, c] of rows) {
      if (NEG.test(t)) continue;   // 'nothing broken', 'resolved', '0 red' are GOOD news
      if (BAD.test(t) && !GOOD.test(t) && isGreen(c))
        lies.push({ page: pg, text: t, verdict: "BAD word painted GREEN" });
      else if (GOOD.test(t) && !BAD.test(t) && isRed(c))
        lies.push({ page: pg, text: t, verdict: "GOOD word painted RED" });
    }
  }
  const seen = new Set(), out = [];
  for (const l of lies) { const k = l.page + "|" + l.text; if (!seen.has(k)) { seen.add(k); out.push(l); } }
  console.log(JSON.stringify(out, null, 1));
  console.log(out.length === 0
    ? "SEMANTIC INDICATOR AUDIT GREEN — no colour contradicts its own text"
    : `SEMANTIC INDICATOR AUDIT RED — ${out.length} indicator(s) whose colour contradicts its text`);
  process.exit(out.length ? 1 : 0);
})().catch(e => { console.error("FAILED:", e); process.exit(2); });
