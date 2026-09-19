// live_proof_c11.js — the planted SAMPLE PASS for the ledger-backed inbox state (C11, CR-040), on the REAL estate.
//
// Drives the LIVE page (bridge on 8787, the emitter's own L): marks the first inbox item 'saved' the way the
// owner would, prints the record the page signed, then watches L.inboxState until the ledger's fold reads the
// mark back — then marks it 'unread' again (the newest record wins) and watches once more. Nothing here asserts
// a state: it reads them. Usage: node verify/research/live_proof_c11.js
"use strict";
const { chromium } = require("playwright");
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await page.evaluate(() => LSRC === "live")) break; await sleep(500); }
  const boot = await page.evaluate(() => { const it = (L.inbox || [])[0]; return { lsrc: LSRC, seq: L.meta && L.meta.seq, key: it ? String(it.t).slice(0, 120) : null, before: it ? inboxState(it) : null, folded: L.inboxState ? { keys: L.inboxState.keys, count: L.inboxState.count } : "L.inboxState absent" }; });
  console.log("BOOT", JSON.stringify(boot));
  if (!boot.key) { console.log("no inbox item live — nothing to mark"); await browser.close(); return; }
  async function markAndWatch(st) {
    const signed = await page.evaluate((st) => { const it = (L.inbox || [])[0]; const n0 = RCP.length; inboxSet(it.t, st); return { filed: RCP.length - n0, id: RCP[0].id, object: RCP[0].object, payload: RCP[0].payload, device: inboxState(it) }; }, st);
    console.log("SIGNED", JSON.stringify(signed));
    let last = null;
    for (let i = 0; i < 40; i++) {
      await sleep(2000);
      const now = await page.evaluate((key) => { const s = L.inboxState && L.inboxState.states ? L.inboxState.states[key] : null; return { t: new Date().toISOString().slice(11, 19), seq: L.meta && L.meta.seq, folded: s, keys: L.inboxState ? L.inboxState.keys : null }; }, boot.key);
      const k = JSON.stringify(now.folded && now.folded.st);
      if (k !== last) { console.log("TICK", JSON.stringify(now)); last = k; }
      if (now.folded && now.folded.st === st) break;
    }
  }
  await markAndWatch("saved");
  await markAndWatch("unread");
  const final = await page.evaluate(() => { const it = (L.inbox || [])[0]; localStorage.clear(); return { cleared_device_memory_then_reads: inboxState(it) }; });
  console.log("FINAL", JSON.stringify(final));
  await browser.close();
})().catch(e => { console.error("PROOF ERROR:", e.message); process.exit(1); });
