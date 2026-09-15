// Phase 4 (GAP CLOSURE): the decay lane — slope, not mood.
// Long-running soak against the REAL bridge (8787): cycles all twenty
// pages; per interval forces GC (HeapProfiler.collectGarbage), samples JS
// heap, DOM nodes, listener count via Memory.getDOMCounters. Samples land
// in verify/soak-runs/ for soak_analyze.py (OLS slope; alarm only on
// positive slope with t>2 in >=3 independent runs — never a bare
// threshold).
// MC context: at the modelled leak/noise parameters the slope-t rule
// scored 0.00% false alarms / 100% power (design-side MC, seeds
// 20260915/16). Non-blocking lane: findings become inbox owner items.
// Named residual: canvas/GPU-side retention is INVISIBLE to heap
// sampling — watched via Phase 3 frame degradation once CR-024 lands.
const { test } = require("@playwright/test");
const fs = require("fs");
const path = require("path");

const PAGES = ["home", "chart", "trade", "strat", "look", "crew", "work",
  "parts", "rules", "analytics", "data", "edge", "gaps", "calendar",
  "feed", "sharia", "settings", "ops", "shadow", "home"];
const CYCLES = parseInt(process.env.SOAK_CYCLES || "3", 10);
const OUT = path.join(__dirname, "soak-runs");

test("soak: heap/DOM/listener samples across page cycles", async ({ page }) => {
  test.setTimeout(3600000);
  fs.mkdirSync(OUT, { recursive: true });
  const cdp = await page.context().newCDPSession(page);
  await page.goto(process.env.SOAK_BASE || "http://127.0.0.1:8787/");
  await page.waitForTimeout(3000);
  const samples = [];
  for (let c = 0; c < CYCLES; c++) {
    for (const p of PAGES) {
      await page.evaluate(t => window.nav && window.nav(t), p);
      await page.waitForTimeout(400);
    }
    await cdp.send("HeapProfiler.collectGarbage");
    await page.waitForTimeout(300);
    const dom = await cdp.send("Memory.getDOMCounters");
    const heap = await page.evaluate(
      "performance.memory ? performance.memory.usedJSHeapSize : null");
    samples.push({ cycle: c, heap, nodes: dom.nodes,
                   listeners: dom.jsEventListeners });
    console.log(`cycle ${c}: heap=${heap} nodes=${dom.nodes} ` +
                `listeners=${dom.jsEventListeners}`);
  }
  const run = { at: new Date().toISOString(), cycles: CYCLES, samples };
  fs.writeFileSync(path.join(OUT, `run-${Date.now()}.json`),
                   JSON.stringify(run, null, 1));
});
