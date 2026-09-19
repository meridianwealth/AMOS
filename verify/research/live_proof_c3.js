// live_proof_c3.js — the planted SAMPLE PASS for the learner report cards (C3, CR-041), on the REAL estate.
//
// Drives the LIVE page (bridge on 8787, the emitter's own L): reads L.learnerCards as served (each card's day,
// word and five answer states), then WATCHES it until the creation card's day advances — the operator runs
// `python scripts/run_learner_measurement.py --run-on <today>` in OneClick meanwhile, which files that day's
// H32 receipts marked manual on the harness ledger; the next emit folds them. Nothing here asserts a state:
// it reads them and prints what changed. Usage: node verify/research/live_proof_c3.js [minutes=6]
"use strict";
const { chromium } = require("playwright");
const sleep = ms => new Promise(r => setTimeout(r, ms));
const minutes = +(process.argv[2] || 6);
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await page.evaluate(() => LSRC === "live")) break; await sleep(500); }
  const snap = () => page.evaluate(() => {
    const k = L.learnerCards; if (!k) return { lsrc: LSRC, seq: L.meta && L.meta.seq, learnerCards: "ABSENT" };
    return { lsrc: LSRC, seq: L.meta && L.meta.seq, day: k.day, badge: lrnBadge(), tone: lrnTone(),
             cards: k.cards.map(c => ({ key: c.key, day: c.day, word: c.word, measured: c.measured,
               st: Object.fromEntries(Object.entries(c.answers).map(([q, a]) => [q, a.st + (a.manual ? "*" : "")])) })),
             uncovered: (k.unmeasured_learners || []).map(u => u.name), binary: L.learners };
  });
  const boot = await snap();
  console.log("BOOT", JSON.stringify(boot));
  await page.evaluate(() => { try { nav('parts'); } catch (e) {} });
  await sleep(800);
  const grid = await page.evaluate(() => { const h = document.getElementById('main').innerHTML;
    let g = h.slice(h.indexOf('grid-template-columns:1fr repeat(5,30px)')); g = g.slice(0, g.indexOf('</div>'));
    const n = t => g.split(t).length - 1;
    return { ticks: n('>✓</span>'), warns: n('>⚠</span>'), crosses: n('>✗</span>'), dashes: n('>—</span>'), noAnalyzer: n('no analyzer') }; });
  console.log("GRID", JSON.stringify(grid));
  let last = JSON.stringify(boot.cards);
  const until = Date.now() + minutes * 60000;
  while (Date.now() < until) {
    await sleep(3000);
    const now = await snap();
    const k = JSON.stringify(now.cards);
    if (k !== last) { console.log("TICK", new Date().toISOString().slice(11, 19), JSON.stringify(now)); last = k; }
  }
  const fin = await snap();
  console.log("FINAL", JSON.stringify(fin));
  await browser.close();
})().catch(e => { console.error("PROOF ERROR:", e.message); process.exit(1); });
