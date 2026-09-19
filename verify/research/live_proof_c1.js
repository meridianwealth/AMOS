// live_proof_c1.js — the planted SAMPLE PASS for the ops executor (C1, MX-04), on the REAL estate.
//
// Drives the LIVE page (bridge on 8787, the emitter's own L, the executor daemon under
// daemon_manager) exactly as the owner would: stage CMD-006, open its context packet, SIGN it
// there, then watch the chip until the executor's state arrives through L.runs. Prints what the
// page showed at every step, the ledger row the bridge wrote, and the run row the emit carries.
// Nothing here asserts a state: it reads them. Usage: node verify/research/live_proof_c1.js [CMD-006]
"use strict";
const { chromium } = require("playwright");
const CMD = process.argv[2] || "CMD-006";
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await page.evaluate(() => LSRC === "live")) break; await sleep(500); }
  const boot = await page.evaluate(() => ({ lsrc: LSRC, seq: L.meta && L.meta.seq, runs: L.runs ? { store: L.runs.store, count: L.runs.count, exec: L.runs.executor } : null }));
  console.log("BOOT", JSON.stringify(boot));
  const staged = await page.evaluate((cmd) => { nav("ops"); opRun(cmd); const chip = document.querySelector(`[data-opst="${cmd}"]`); opRun(cmd); const ctx = document.getElementById("srco").innerText; return { chip: chip ? chip.textContent : null, ctx }; }, CMD);
  console.log("STAGED chip:", staged.chip);
  console.log("CONTEXT PACKET:\n" + staged.ctx);
  const signed = await page.evaluate((cmd) => { opSign(cmd); return { rcp0: JSON.parse(JSON.stringify(RCP[0])), opsig: OPSIG[cmd], chip: (document.querySelector(`[data-opst="${cmd}"]`) || {}).textContent }; }, CMD);
  console.log("SIGNED", JSON.stringify(signed));
  await sleep(1500);
  const acked = await page.evaluate((cmd) => ({ id: RCP[0].id, st: RCP[0].st, ledger_id: !!RCP[0].ledger_id, opsig: OPSIG[cmd], chip: (document.querySelector(`[data-opst="${cmd}"]`) || {}).textContent }), CMD);
  console.log("BRIDGE ACK", JSON.stringify(acked));
  let last = null;
  for (let i = 0; i < 60; i++) {
    await sleep(2000);
    const now = await page.evaluate((cmd) => {
      const chip = document.querySelector(`[data-opst="${cmd}"]`);
      const iid = OPSIG[cmd];
      const r = (L.runs && L.runs.recent || []).find(x => x.input_id === iid) || null;
      return { t: new Date().toISOString().slice(11, 19), seq: L.meta && L.meta.seq, chip: chip ? chip.textContent : null, run: r && { id: r.id, state: r.state, detail: r.detail, dur_s: r.dur_s, rc: r.rc, receipt: r.receipt }, exec: L.runs && L.runs.executor && L.runs.executor.note };
    }, CMD);
    const key = JSON.stringify([now.chip, now.run && now.run.state]);
    if (key !== last) { console.log("TICK", JSON.stringify(now)); last = key; }
    if (now.run && ["verified", "executed", "failed", "expired"].includes(now.run.state)) break;
  }
  const hist = await page.evaluate(() => { nav("ops"); return document.getElementById("oph").innerText.slice(0, 600); });
  console.log("RUN HISTORY (top):\n" + hist);
  await browser.close();
})().catch(e => { console.error("PROOF ERROR:", e.message); process.exit(1); });
