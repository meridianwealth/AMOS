// Proves CR-025: under ?seed=N the tape/status/book are pixel-identical
// across renders (the MC-selected seed+freeze). Two fresh loads at the
// same seed must screenshot the trade canvas region identically; the
// three MASKS.md entries are deleted on the strength of this.
const { test, expect } = require("@playwright/test");

async function tradeCanvasShot(page, seed) {
  await page.goto(`/?seed=${seed}`);
  await page.waitForFunction("typeof LSTATE!=='undefined'",
    null, { timeout: 15000 });
  await page.evaluate("nav('trade')");
  await page.waitForTimeout(1500);
  return page.locator("#tgrid, .hlskin").first().screenshot();
}

test("seeded tape is byte-identical across two fresh loads", async ({ page }) => {
  const a = await tradeCanvasShot(page, 20260915);
  const b = await tradeCanvasShot(page, 20260915);
  expect(Buffer.compare(a, b)).toBe(0);   // seed+freeze => identical pixels
});

test("different seeds differ (the seed is actually driving the tape)", async ({ page }) => {
  const a = await tradeCanvasShot(page, 20260915);
  const c = await tradeCanvasShot(page, 99999999);
  expect(Buffer.compare(a, c)).not.toBe(0);
});
