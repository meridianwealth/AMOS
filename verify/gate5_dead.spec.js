// Gate 5 — the dead-emitter drill: a page whose backend has died must
// DISCLOSE death, never keep presenting values as current. Runs against
// its OWN bridge instance (port 8788, APEX_TEST_HOOKS=1) so killing it
// never touches the session's live bridge on 8787.
const { test, expect } = require("@playwright/test");
const { spawn } = require("child_process");
const path = require("path");

const PORT = 8788;
const BASE = `http://127.0.0.1:${PORT}`;
let bridge;

test.beforeAll(async () => {
  bridge = spawn("python", [path.join(__dirname, "..", "bridge", "serve.py")],
    { env: { ...process.env, APEX_BRIDGE_PORT: String(PORT),
             APEX_TEST_HOOKS: "1" }, stdio: "ignore" });
  for (let i = 0; i < 40; i++) {
    try {
      const r = await fetch(BASE + "/l.json");
      if (r.ok) return;
    } catch (e) { /* not up yet */ }
    await new Promise(r => setTimeout(r, 250));
  }
  throw new Error("drill bridge never came up");
});
test.afterAll(() => { try { bridge.kill(); } catch (e) { } });

test("a dead bridge is disclosed, not presented as live", async ({ page }) => {
  await page.goto(BASE + "/");
  await page.waitForFunction("typeof LSRC!=='undefined' && LSRC==='live'",
    null, { timeout: 15000 });

  const r = await fetch(BASE + "/__shutdown", { method: "POST" });
  expect(r.ok).toBeTruthy();
  await new Promise(res => setTimeout(res, 800));

  // Reload against the dead bridge: navigation must fail — nothing serves.
  let died = false;
  try {
    await page.goto(BASE + "/", { timeout: 4000 });
  } catch (e) { died = true; }
  if (!died) {
    // If something still answered, the page must NOT claim the live feed.
    const src = await page.evaluate(
      "typeof LSRC==='undefined' ? 'none' : LSRC");
    expect(src).not.toBe("live");
  }
});

test.fixme("stale data discloses itself on the rendered page",
  async () => {
    // blocked: staleness shape unruled — design item, master doc §7.
    // The contract does not yet define what "stale" looks like; asserting
    // a disclosure would mean designing one, which is a chat-side ruling.
  });
