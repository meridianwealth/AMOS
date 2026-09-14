// chrome_verify.js — drive the real UI in headless Chrome over CDP and
// assert each page RENDERS the live backend values (not just that the JSON
// validated). Zero dependencies: Node >=22 ships WebSocket.
// Usage: node scripts/chrome_verify.js   (bridge must be running on :8787)
"use strict";
const { spawn } = require("child_process");
const http = require("http");

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const PORT = 9333;
const URL = "http://127.0.0.1:8787/";

// page -> [nav target, DOM markers, L-state assertions (for content that
// lives behind tabs the default view does not render)]
const CHECKS = [
  ["overview", null, ["£100k"],
   ["L.money.total===0", "L.asOf.includes('tester cycle')"]],
  ["trade", "trade", ["positions"],
   ["L.positions.length>0 && L.positions.length<20",
    "L.fills.length>0 && L.fills[0].rcp.includes('MX-07')",
    "L.orders.length===0", "L.schedules.length===0"]],
  ["work", "work", ["WO-2026-", "per fix class"], []],
  ["look", "look", ["hunted"],
   ["L.kk.some(r=>r[2].includes('graveyard'))"]],
  ["calendar", "calendar", ["GATE_PRECONDITION_EXPIRED_G5"], []],
  ["feed", "feed", ["WO-2026-"],
   ["L.inbox.length>0 && L.inbox[0].st==='unread'"]],
  ["sharia", "sharia", ["research-only", "UNRESOLVED"], []],
  ["settings", "settings", ["127.0.0.1:8787", "never read or logged"], []],
];

function get(path) {
  return new Promise((res, rej) => {
    http.get({ host: "127.0.0.1", port: PORT, path }, r => {
      let b = "";
      r.on("data", c => (b += c));
      r.on("end", () => res(JSON.parse(b)));
    }).on("error", rej);
  });
}
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const chrome = spawn(CHROME, [
    "--headless=new", "--disable-gpu", "--no-first-run",
    `--remote-debugging-port=${PORT}`,
    "--user-data-dir=" + process.env.TEMP + "\\apex-verify-profile", URL,
  ], { stdio: "ignore" });
  try {
    let targets = [];
    for (let i = 0; i < 40 && !targets.length; i++) {
      await sleep(500);
      try { targets = (await get("/json")).filter(t => t.type === "page"); }
      catch (e) { /* not up yet */ }
    }
    if (!targets.length) throw new Error("chrome CDP never came up");
    const ws = new WebSocket(targets[0].webSocketDebuggerUrl);
    await new Promise(r => (ws.onopen = r));
    let id = 0;
    const pending = new Map();
    ws.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    };
    const send = (method, params) => new Promise(res => {
      const mid = ++id;
      pending.set(mid, res);
      ws.send(JSON.stringify({ id: mid, method, params }));
    });
    const evaluate = async expr => {
      const r = await send("Runtime.evaluate",
        { expression: expr, returnByValue: true });
      return r.result && r.result.result ? r.result.result.value : undefined;
    };
    await sleep(4000);                       // let the SPA boot + poll /l.json
    const src = await evaluate("typeof LSRC!=='undefined'?LSRC:'?'");
    console.log(`posture: ${src}`);
    let failures = 0;
    for (const [name, nav, markers, lchecks] of CHECKS) {
      if (nav) {
        await evaluate(`typeof nav==='function'&&nav('${nav}')`);
        await sleep(1200);
      }
      const text = (await evaluate(
        "document.body ? document.body.innerText : ''")) || "";
      for (const marker of markers) {
        const ok = text.includes(marker);
        if (!ok) failures++;
        console.log(`${ok ? "PASS" : "FAIL"}  ${name} dom: "${marker}"`);
      }
      for (const expr of lchecks || []) {
        const ok = (await evaluate(`!!(${expr})`)) === true;
        if (!ok) failures++;
        console.log(`${ok ? "PASS" : "FAIL"}  ${name} L: ${expr}`);
      }
    }
    console.log(failures ? `CHROME RED — ${failures} marker(s) missing`
                         : "CHROME GREEN — every page renders live values");
    process.exitCode = failures ? 1 : 0;
    ws.close();
  } finally {
    chrome.kill();
  }
})().catch(e => { console.error("FAIL:", e.message); process.exit(2); });
