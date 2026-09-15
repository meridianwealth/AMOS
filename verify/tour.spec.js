// UI tour — exhaustive walkthrough for a design review (not a gate).
const { test } = require("@playwright/test");
const path = require("path");
const OUT = process.env.TOUR_OUT || path.join(__dirname, "tour-shots");

test("full tour", async ({ page }) => {
  test.setTimeout(300000);
  await page.goto("http://127.0.0.1:8787/");
  await page.waitForFunction("typeof LSRC!=='undefined' && LSRC==='live'",
    null, { timeout: 15000 });
  await page.waitForTimeout(2500);
  const shot = n => page.screenshot(
    { path: path.join(OUT, n + ".png"), fullPage: false });
  const nav = async t => {
    await page.evaluate(x => window.nav && window.nav(x), t);
    await page.waitForTimeout(1000);
  };
  await shot("01-home");
  // the drawer — the whole nav surface
  await page.evaluate("typeof drawer==='function'&&drawer(true)");
  await page.waitForTimeout(800);
  await shot("02-drawer");
  await page.evaluate("typeof drawer==='function'&&drawer(false)");
  for (const [i, p] of [["03", "chart"], ["04", "trade"], ["05", "strat"],
    ["06", "look"], ["07", "crew"], ["08", "work"], ["09", "parts"],
    ["10", "rules"], ["11", "analytics"], ["12", "data"], ["13", "edge"],
    ["14", "gaps"], ["15", "calendar"], ["16", "feed"], ["17", "sharia"],
    ["18", "settings"], ["19", "ops"], ["20", "home"]]) {
    await nav(p);
    await shot(`${i}-${p}`);
  }
  // interactions on trade: order-book tabs + ticket type tabs
  await nav("trade");
  for (const [n, expr] of [
    ["21-trade-depth", "obTab('depth')"],
    ["22-trade-recurring", "tqtab('recurring')"],
  ]) {
    await page.evaluate(e => { try { eval(e); } catch (x) { } }, expr);
    await page.waitForTimeout(700);
    await shot(n);
  }
  // scroll depth on two content-heavy pages
  await nav("strat");
  await page.mouse.wheel(0, 1600); await page.waitForTimeout(600);
  await shot("23-strat-scrolled");
  await nav("sharia");
  await page.mouse.wheel(0, 1600); await page.waitForTimeout(600);
  await shot("24-sharia-scrolled");
  await nav("crew");
  await page.mouse.wheel(0, 1400); await page.waitForTimeout(600);
  await shot("25-crew-scrolled");
});
