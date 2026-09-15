// Gate 5 — the dead-emitter drill, completed under CR-023 (signed
// 2026-09-15): a page whose feed dies, stales, or REGRESSES must disclose
// DEAD / STALE / INTEGRITY — never render as LIVE. Runs against its OWN
// bridge (port 8788) on a scratch APEX_STATE_DIR so nothing here touches
// the session's live state.
const { test, expect } = require("@playwright/test");
const { spawn } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const PORT = 8788;
const BASE = `http://127.0.0.1:${PORT}`;
let bridge, dir;

function writeL(mutate) {
  const src = path.join(__dirname, "..", "state", "L.json");
  const obj = JSON.parse(fs.readFileSync(src, "utf-8"));
  mutate(obj);
  fs.writeFileSync(path.join(dir, "L.json"), JSON.stringify(obj));
}
const nowIso = () => new Date().toISOString().slice(0, 19);

test.beforeAll(async () => {
  dir = fs.mkdtempSync(path.join(os.tmpdir(), "apex-gate5-"));
  writeL(o => { o.meta.seq = 100; o.meta.emitted_at = nowIso();
                o.meta.cadence_s = 3600; });
  bridge = spawn("python", [path.join(__dirname, "..", "bridge", "serve.py")],
    { env: { ...process.env, APEX_BRIDGE_PORT: String(PORT),
             APEX_TEST_HOOKS: "1", APEX_STATE_DIR: dir }, stdio: "ignore" });
  for (let i = 0; i < 40; i++) {
    try { if ((await fetch(BASE + "/l.json")).ok) return; } catch (e) { }
    await new Promise(r => setTimeout(r, 250));
  }
  throw new Error("drill bridge never came up");
});
test.afterAll(() => { try { bridge.kill(); } catch (e) { } });

test("INTEGRITY: a regressed seq is disclosed and never merged", async ({ page }) => {
  await page.goto(BASE + "/");
  await page.waitForFunction("typeof LSTATE!=='undefined' && LSTATE==='live'",
    null, { timeout: 15000 });
  const before = await page.evaluate("L.status");
  // the replay attack: an OLDER emit (lower seq) with a poisoned value
  writeL(o => { o.meta.seq = 50; o.meta.emitted_at = nowIso();
                o.status = "poisoned-by-replay"; });
  await page.waitForFunction("LSTATE==='integrity'", null, { timeout: 10000 });
  const after = await page.evaluate("L.status");
  expect(after).toBe(before);                      // replayed emit NOT merged
  const badge = await page.evaluate("LWORD()");
  expect(badge).toBe("INTEGRITY");
});

test("STALE: an emit older than 2x its own cadence is disclosed", async ({ page }) => {
  const old = new Date(Date.now() - 3 * 3600 * 1000).toISOString().slice(0, 19);
  writeL(o => { o.meta.seq = 200; o.meta.emitted_at = old;
                o.meta.cadence_s = 3600; });
  await page.goto(BASE + "/");
  await page.waitForFunction("typeof LSTATE!=='undefined' && LSTATE==='stale'",
    null, { timeout: 15000 });
  expect(await page.evaluate("LWORD()")).toBe("STALE");
});

test("DEAD: a dead bridge is disclosed, not presented as live", async ({ page }) => {
  writeL(o => { o.meta.seq = 300; o.meta.emitted_at = nowIso(); });
  await page.goto(BASE + "/");
  await page.waitForFunction("typeof LSTATE!=='undefined' && LSTATE==='live'",
    null, { timeout: 15000 });
  const r = await fetch(BASE + "/__shutdown", { method: "POST" });
  expect(r.ok).toBeTruthy();
  // 3 poll misses at the 2s cadence
  await page.waitForFunction("LSTATE==='dead'", null, { timeout: 20000 });
  expect(await page.evaluate("LWORD()")).toBe("DEAD");
});
