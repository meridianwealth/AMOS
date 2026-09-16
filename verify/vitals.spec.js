// CR-024 property test (the honest substitute for MC — vitals is a
// measurement, not a decision rule). Asserts: the black-box ring buffer
// captures errors, bounds at N, survives reload; a long task is counted;
// and vitals NEVER appears in the emitted L (law 1: page-measured stays
// page-side).
const { test, expect } = require("@playwright/test");

test("black-box captures errors, bounds at 20, survives reload", async ({ page }) => {
  await page.goto("/");
  await page.waitForFunction("typeof VIT!=='undefined'", null, { timeout: 15000 });
  await page.evaluate(() => {
    for (let i = 0; i < 30; i++) window.__apexRecord("error", "boom-" + i);
  });
  expect(await page.evaluate("VIT.blackbox.length")).toBe(20);   // bounded
  expect(await page.evaluate("VIT.blackbox[VIT.blackbox.length-1].msg"))
    .toBe("boom-29");                                            // newest kept
  await page.reload();
  await page.waitForFunction("typeof VIT!=='undefined'", null, { timeout: 15000 });
  expect(await page.evaluate("VIT.blackbox.length")).toBe(20);   // persisted
});

test("a long task is counted", async ({ page }) => {
  await page.goto("/");
  await page.waitForFunction("typeof VIT!=='undefined'", null, { timeout: 15000 });
  const before = await page.evaluate("VIT.longtasks");
  // schedule the block on the PAGE's own event loop so the longtask
  // observer attributes it (an evaluate-injected block is a separate
  // task the buffered observer may already have counted).
  await page.evaluate(() => new Promise(res => setTimeout(() => {
    const t = Date.now(); while (Date.now() - t < 200) {} res();
  }, 50)));
  await page.waitForTimeout(800);
  expect(await page.evaluate("VIT.longtasks")).toBeGreaterThan(before);
});

test("vitals never leak into the emitted L (law 1)", async ({ page }) => {
  await page.goto("/");
  await page.waitForFunction("typeof LSTATE!=='undefined'", null, { timeout: 15000 });
  // status stays a string; no vitals key on the emitted object
  expect(await page.evaluate("typeof L.status")).toBe("string");
  const leaked = await page.evaluate(
    "JSON.stringify(L).includes('longtasks') || JSON.stringify(L).includes('blackbox')");
  expect(leaked).toBe(false);
});
