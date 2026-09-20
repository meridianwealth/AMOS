const { chromium } = require("playwright");
(async () => { const b = await chromium.launch(); const p = await b.newPage();
  await p.goto("http://127.0.0.1:8787/", { waitUntil: "load" });
  for (let i = 0; i < 20; i++) { if (await p.evaluate(() => LSRC === "live")) break; await new Promise(r => setTimeout(r, 500)); }
  const r = await p.evaluate(() => { const m = L.runs && L.runs.map && L.runs.map["CMD-009"]; setLens('owner'); nav('parts'); const h = document.getElementById('main').innerHTML;
    return { seq: L.meta.seq, served: m && { runs: m.runs, artefact: m.artefact, timeout_s: m.timeout_s }, rendered: h.includes("Measure the learners now") && h.includes("runs python scripts/run_learner_measurement.py"), stagesNotToasts: /opCtx\('CMD-009'\)">Measure the learners now</.test(h), lastRun: /last run none on record|last run [A-Z]+ /.test(h) }; });
  console.log("LIVE", JSON.stringify(r)); await b.close(); })().catch(e => { console.error("ERR", e.message); process.exit(1); });
