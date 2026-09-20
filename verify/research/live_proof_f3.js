// live_proof_f3.js — the planted SAMPLE PASS for the part-coverage row (F3 / Q2, CR-044), on the REAL estate.
//
// Drives the LIVE page (bridge on 8787, the emitter's own L): reads L.partCoverage as served (the three ladders,
// the per-crew counts, the unnamed sample), opens the parts page under the owner lens and reads what the coverage
// row rendered, and checks that every rendered count and name is one the emitter served — the page computes none.
// Nothing here posts anything. Usage: node verify/research/live_proof_f3.js
"use strict";
const { chromium } = require("playwright");
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await page.evaluate(() => LSRC === "live")) break; await sleep(500); }
  const boot = await page.evaluate(() => { const k = L.partCoverage; if (!k) return { lsrc: LSRC, seq: L.meta && L.meta.seq, partCoverage: "ABSENT" };
    return { lsrc: LSRC, seq: L.meta && L.meta.seq, total: k.total, tested: k.tested, named: k.named, receipted: k.receipted, unnamed: k.unnamed, day: k.day, per_crew: k.per_crew, sample: k.unnamed_sample }; });
  console.log("BOOT", JSON.stringify(boot));
  await page.evaluate(() => { try { setLens('owner'); nav('parts'); } catch (e) {} });
  await sleep(1000);
  const r = await page.evaluate(() => { const h = document.getElementById('main').innerHTML; const C = L.partCoverage; if (!C) return { absent: h.includes('L.partCoverage not emitted this tick') };
    const n = v => v == null ? 'not reporting' : String(v);
    return { head: h.includes('Measurement coverage — ' + C.total + ' parts'),
             counts: h.includes('tested ' + n(C.tested)) && h.includes('named by a graded capability ' + n(C.named)) && h.includes('receipted by module on ' + (C.day || '—') + ' ' + n(C.receipted)) && h.includes('named by none ' + n(C.unnamed)),
             crews: Object.entries(C.per_crew || {}).every(([k, v]) => h.includes(k + ' ' + (v[2] == null ? '?' : v[2]) + '/' + v[0])),
             sample: (C.unnamed_sample || []).every(s => h.includes(prbEsc(s))),
             sources: h.includes('data/health/capability_matrix.json') && h.includes('data/health/harness_ledger.jsonl'),
             noComputed: !h.includes('named by a graded capability ' + (C.total - C.tested)) || C.named === C.total - C.tested }; });
  console.log("RENDERED", JSON.stringify(r));
  const agree = r.head && r.counts && r.crews && r.sample && r.sources && r.noComputed;
  console.log("AGREE", JSON.stringify({ served_equals_rendered: !!agree }));
  await browser.close();
})().catch(e => { console.error("PROOF ERROR:", e.message); process.exit(1); });
