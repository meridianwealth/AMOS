// live_proof_c10.js — the planted SAMPLE PASS for the crew activity surface (C10, CR-043), on the REAL estate.
//
// Drives the LIVE page (bridge on 8787, the emitter's own L): reads L.crewActivity as served (per crew the figures,
// the newest log stamp, the activity counts; the incident, the drill, the quarantine, the boundaries), opens the
// crew page under the owner lens and reads what the rows rendered, and checks that every rendered figure, stamp
// and count is one the emitter served — the page assigns none and computes none. Nothing here posts anything.
// Usage: node verify/research/live_proof_c10.js
"use strict";
const { chromium } = require("playwright");
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await page.evaluate(() => LSRC === "live")) break; await sleep(500); }
  const boot = await page.evaluate(() => { const k = L.crewActivity; if (!k) return { lsrc: LSRC, seq: L.meta && L.meta.seq, crewActivity: "ABSENT" };
    const crews = {}; for (const c in k.crews) { const v = k.crews[c]; crews[c] = { stats: v.stats.map(s => s[0] + " " + s[1]), log0: v.log[0] && [v.log[0][0], v.log[0][3]], counts: v.activity && v.activity.counts, newest: v.activity && v.activity.newest, absent: v.absent }; }
    return { lsrc: LSRC, seq: L.meta && L.meta.seq, on: k.on, absent: k.absent, crews, incident: k.incident && { last: String(k.incident.last).slice(0, 90), alarms: k.incident.alarms },
             drill: k.drill && { on: k.drill.on, outcome: k.drill.outcome, count: k.drill.count }, quarantine: k.quarantine && { suites: k.quarantine.suites, quarantined: k.quarantine.quarantined }, boundaries: k.boundaries.map(b => b[0] + " " + b[2]) }; });
  console.log("BOOT", JSON.stringify(boot));
  await page.evaluate(() => { try { setLens('owner'); nav('crew'); } catch (e) {} });
  await sleep(1200);
  const rendered = await page.evaluate(() => { const h = document.getElementById('main').innerHTML; const n = t => h.split(t).length - 1;
    const out = { statsRendered: {}, logStampRendered: {}, sparkLabels: {}, incident: null, drill: null, quarantine: null, boundaries: {} };
    for (const c in L.crewActivity.crews) { const v = L.crewActivity.crews[c];
      out.statsRendered[c] = v.stats.every(s => h.includes('<b>' + prbEsc(s[0]) + '</b><small>' + prbEsc(s[1]) + '</small>'));
      out.logStampRendered[c] = !v.log.length || h.includes('<b>' + prbEsc(v.log[0][0]) + '</b><span>' + prbEsc(v.log[0][1]).slice(0, 40));
      const a = v.activity; out.sparkLabels[c] = !a || h.includes('newest day ' + a.counts[a.counts.length - 1] + ' row(s)'); }
    const I = L.crewActivity.incident; out.incident = I && h.includes(prbEsc(String(I.last)).slice(0, 60)) && h.includes(I.alarms + ' alarm(s) on the ledger');
    const D = L.crewActivity.drill; out.drill = D && h.includes(prbEsc(D.detail)) && h.includes(D.count + ' drill receipt(s)') && !h.includes('caught in 41');
    const Q = L.crewActivity.quarantine; out.quarantine = Q && h.includes(Q.suites + ' suite(s) on the ladder');
    L.crewActivity.boundaries.forEach(b => { out.boundaries[b[0]] = h.includes('<b>' + b[2] + '</b><span>next: ' + prbEsc(b[1])); });
    out.forbidden = { beat8: n('beat 8 s'), demo: n('demo cadence'), yesterday1410: n('14:10, RESOLVED'), okay: n('Everything is okay'), median640: n('6 m 40 s') };
    out.alive = !!(L.alive && h.includes(prbEsc(L.alive.median)));
    out.statusWord = null; return out; });
  console.log("RENDERED", JSON.stringify(rendered));
  await page.evaluate(() => { try { setLens('family'); nav('crew'); } catch (e) {} });
  await sleep(600);
  const fam = await page.evaluate(() => ({ status: L.status, printed: document.getElementById('main').innerHTML.includes('<b>' + prbEsc(L.status) + '</b>') }));
  console.log("FAMILY", JSON.stringify(fam));
  const agree = Object.values(rendered.statsRendered).every(Boolean) && Object.values(rendered.logStampRendered).every(Boolean) && Object.values(rendered.sparkLabels).every(Boolean)
    && rendered.incident && rendered.drill && rendered.quarantine && Object.values(rendered.boundaries).every(Boolean) && Object.values(rendered.forbidden).every(v => v === 0) && rendered.alive && fam.printed;
  console.log("AGREE", JSON.stringify({ served_equals_rendered: agree }));
  await browser.close();
})().catch(e => { console.error("PROOF ERROR:", e.message); process.exit(1); });
