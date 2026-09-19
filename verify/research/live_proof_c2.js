// live_proof_c2.js — the planted SAMPLE PASS for the component check runner (C2, CMD-007), on the REAL estate.
//
// Drives the LIVE page (bridge on 8787, the emitter's own L, the executor daemon under daemon_manager)
// exactly as the owner would: open the crew page, stage the context packet for ONE component's check
// (the argument and the executor's rule on it), SIGN there, then watch L.runs until the executor's
// terminal state arrives — and read the card's own "last check" words. Nothing here asserts a state:
// it reads them. Usage: node verify/research/live_proof_c2.js [component=34] [crew=PR]
"use strict";
const { chromium } = require("playwright");
const NO = process.argv[2] || "34";
const CREW = process.argv[3] || "PR";
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await page.evaluate(() => LSRC === "live")) break; await sleep(500); }
  const boot = await page.evaluate(({ no, crew }) => {
    const cs = (L.probes && L.probes.components && L.probes.components[crew]) || [];
    const c = cs.find(x => String(x[0]) === no) || null;
    return { lsrc: LSRC, seq: L.meta && L.meta.seq, day: L.probes && L.probes.day, card: c,
             map7: L.runs && L.runs.map && L.runs.map["CMD-007"] ? L.runs.map["CMD-007"].args : "CMD-007 not in L.runs.map (daemon not yet on the new map)" };
  }, { no: NO, crew: CREW });
  console.log("BOOT", JSON.stringify(boot));
  const staged = await page.evaluate(({ no, crew }) => {
    nav("crew");
    const n0 = RCP.length;
    const cs = (L.probes && L.probes.components && L.probes.components[crew]) || [];
    const c = cs.find(x => String(x[0]) === no);
    opCtxArgs("CMD-007", { component: no }, c ? c[1] : "component " + no);
    return { filed_on_staging: RCP.length - n0, ctx: document.getElementById("srco").innerText };
  }, { no: NO, crew: CREW });
  console.log("STAGED filed_on_staging:", staged.filed_on_staging);
  console.log("CONTEXT PACKET:\n" + staged.ctx);
  const signed = await page.evaluate(({ no, crew }) => {
    const cs = (L.probes && L.probes.components && L.probes.components[crew]) || [];
    const c = cs.find(x => String(x[0]) === no);
    opSignArgs("CMD-007", { component: no }, c ? c[1] : "component " + no);
    const key = opArgKey("CMD-007", { component: no });
    return { rcp0: JSON.parse(JSON.stringify(RCP[0])), opsig: OPSIG[key], key };
  }, { no: NO, crew: CREW });
  console.log("SIGNED", JSON.stringify(signed));
  await sleep(1500);
  const acked = await page.evaluate((key) => ({ id: RCP[0].id, st: RCP[0].st, ledger_id: !!RCP[0].ledger_id, opsig: OPSIG[key] }), signed.key);
  console.log("BRIDGE ACK", JSON.stringify(acked));
  let last = null;
  for (let i = 0; i < 150; i++) {
    await sleep(2000);
    const now = await page.evaluate(({ key, no }) => {
      const iid = OPSIG[key];
      const r = (L.runs && L.runs.recent || []).find(x => x.input_id === iid) || null;
      return { t: new Date().toISOString().slice(11, 19), seq: L.meta && L.meta.seq,
               run: r && { id: r.id, state: r.state, args: r.args, detail: r.detail, dur_s: r.dur_s, rc: r.rc, receipt: r.receipt, artefact: r.artefact } };
    }, { key: signed.key, no: NO });
    const k = JSON.stringify([now.run && now.run.state]);
    if (k !== last) { console.log("TICK", JSON.stringify(now)); last = k; }
    if (now.run && ["verified", "executed", "failed", "expired"].includes(now.run.state)) break;
  }
  const card = await page.evaluate(({ no, crew }) => {
    nav("crew"); const h = document.getElementById("main").innerHTML;
    const i = h.indexOf(no + " · "); return h.slice(i, i + 900).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
  }, { no: NO, crew: CREW });
  console.log("CARD:", card);
  await browser.close();
})().catch(e => { console.error("PROOF ERROR:", e.message); process.exit(1); });
