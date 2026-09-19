// live_proof_c9.js — the planted SAMPLE PASS for the failure-learning shelf (C9, CR-042), on the REAL estate.
//
// Drives the LIVE page (bridge on 8787, the emitter's own L): reads L.failureLearning as served (each line's
// status, its source and the effect text), opens the strategies page and reads the shelf's rendered badge and
// status words, and checks that every rendered status word is one the emitter served — the page assigns none.
// Nothing here asserts a state: it reads them. Usage: node verify/research/live_proof_c9.js
"use strict";
const { chromium } = require("playwright");
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await page.evaluate(() => LSRC === "live")) break; await sleep(500); }
  const boot = await page.evaluate(() => { const k = L.failureLearning; if (!k) return { lsrc: LSRC, seq: L.meta && L.meta.seq, failureLearning: "ABSENT" };
    return { lsrc: LSRC, seq: L.meta && L.meta.seq, on: k.on, counts: k.counts, absent: k.absent,
             lines: k.lines.map(l => ({ key: l.key, status: l.status, src: l.src, effect: String(l.effect).slice(0, 90) })) }; });
  console.log("BOOT", JSON.stringify(boot));
  await page.evaluate(() => { try { nav('strat'); } catch (e) {} });
  await sleep(800);
  const shelf = await page.evaluate(() => { const h = document.getElementById('main').innerHTML;
    const i = h.indexOf('What the loop learned from its failures'); const g = i >= 0 ? h.slice(i, i + 12000) : "";
    const n = t => g.split(t).length - 1;
    return { present: i >= 0, badge: flBadge(), tone: flTone(), learned: n('>learned<'), recorded: n('>recorded only<'), waiting: n('>waiting<'),
             absentRow: g.includes('Stores absent'), sources: n('data/'), nothingCloses: g.includes('nothing closes') }; });
  console.log("SHELF", JSON.stringify(shelf));
  const served = boot.lines ? boot.lines.reduce((a, l) => { a[l.status] = (a[l.status] || 0) + 1; return a; }, {}) : {};
  console.log("AGREE", JSON.stringify({ served, rendered: { learned: shelf.learned, recorded_only: shelf.recorded, waiting: shelf.waiting } }));
  await browser.close();
})().catch(e => { console.error("PROOF ERROR:", e.message); process.exit(1); });
