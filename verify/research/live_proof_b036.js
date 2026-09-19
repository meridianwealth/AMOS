// live_proof_b036.js — the planted SAMPLE PASS for the signed plan (B-036, CR-033) on the REAL estate.
//
// Signs a plan on the LIVE page under an explicit sample-pass requester (never as the owner), watches
// L.plan read it back through the executor's ledger-watch emit, then REVOKES it and watches the
// revocation read back — so no plan signed by a session stays in force on the owner's ledger.
// Usage: node verify/research/live_proof_b036.js
"use strict";
const { chromium } = require("playwright");
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await page.evaluate(() => LSRC === "live")) break; await sleep(500); }
  const boot = await page.evaluate(() => { PREF.user = "sample-pass 2026-09-19 (Claude session, B-036)"; nav("gaps"); const p = L.plan || null; return { lsrc: LSRC, seq: L.meta.seq, plan: p && { state: p.state, id: p.id, note: p.note }, dep: DEP, app: APP, rowText: (document.body.innerText.match(/Plan on file[^\n]*\n[^\n]*/) || [""])[0] }; });
  console.log("BOOT", JSON.stringify(boot));
  const signed = await page.evaluate(() => { const b = document.querySelector('button[onclick="signDial(this)"]'); const t = b ? b.textContent : null; signDial(b); const r = RCP[0]; return { button: t, id: r.id, object: r.object, payload: r.payload, requester: r.requester }; });
  console.log("SIGNED", JSON.stringify(signed));
  await sleep(1500);
  console.log("ACK", JSON.stringify(await page.evaluate(() => ({ id: RCP[0].id, st: RCP[0].st }))));
  let last = null;
  for (let i = 0; i < 30; i++) {
    await sleep(2000);
    const now = await page.evaluate(() => { const p = L.plan || {}; return { t: new Date().toISOString().slice(11, 19), seq: L.meta.seq, state: p.state, id: p.id, dep: p.deposit_gbp_month, road: p.road_months_certain, note: p.note, dialDep: DEP, rowText: (document.body.innerText.match(/Plan on file[^\n]*/) || [""])[0], road_text: (document.body.innerText.match(/Certain[^\n]*\n?[^\n]*/) || [""])[0].slice(0, 120) }; });
    const key = JSON.stringify([now.state, now.id]);
    if (key !== last) { console.log("TICK", JSON.stringify(now)); last = key; }
    if (now.state === "signed") break;
  }
  const mine = await page.evaluate(() => (L.plan && L.plan.id) || null);
  if (mine) {
    const rev = await page.evaluate((id) => { revokePlan(id); return { rid: RCP[0].id, rev: RCP[0].rev, payload: RCP[0].payload }; }, mine);
    console.log("REVOKED", JSON.stringify(rev));
    last = null;
    for (let i = 0; i < 30; i++) {
      await sleep(2000);
      const now = await page.evaluate(() => { const p = L.plan || {}; return { t: new Date().toISOString().slice(11, 19), seq: L.meta.seq, state: p.state, id: p.id, note: p.note, rowText: (document.body.innerText.match(/Plan on file[^\n]*/) || [""])[0] }; });
      const key = JSON.stringify([now.state, now.id]);
      if (key !== last) { console.log("TICK", JSON.stringify(now)); last = key; }
      if (now.state !== "signed") break;
    }
  }
  await browser.close();
})().catch(e => { console.error("PROOF ERROR:", e.message); process.exit(1); });
