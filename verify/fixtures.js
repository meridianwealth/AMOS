// Shared fixture: console/pageerror capture + animation freeze + live L.
// Any console error fails the test with the message in the report — except
// entries in KNOWN_ORACLE_DEFECTS, each of which is a design-side defect
// already reported back to chat (an allowlist is visible governance; a
// swallowed error is not).
const base = require("@playwright/test");
const fs = require("fs");
const path = require("path");

const KNOWN_ORACLE_DEFECTS = [
  // (populated on first run if the oracle itself throws; each entry needs
  // a chat-side defect report reference)
];

exports.test = base.test.extend({
  page: async ({ page }, use, testInfo) => {
    const errors = [];
    page.on("pageerror", e => errors.push("pageerror: " + e.message));
    page.on("console", msg => {
      if (msg.type() === "error") errors.push("console.error: " + msg.text());
    });
    // Freeze every animation/transition — flaky pixels are dishonest pixels.
    await page.addInitScript(() => {
      const s = document.createElement("style");
      s.textContent = "*,*::before,*::after{animation:none!important;" +
        "transition:none!important;caret-color:transparent!important}";
      document.addEventListener("DOMContentLoaded",
        () => document.head.appendChild(s));
    });
    await use(page);
    const real = errors.filter(e =>
      !KNOWN_ORACLE_DEFECTS.some(k => e.includes(k)));
    if (real.length) {
      throw new Error("console/page errors (zero tolerated):\n  " +
        real.join("\n  "));
    }
  },
});

exports.liveL = function () {
  // The emit the page is being served right now — assertions use EXACT
  // strings from it, never a looser pattern a stub would satisfy.
  // gate 4 asserts against the COMMITTED REFERENCE EMIT (updated only as
  // a signature event, CR-022 rule) — never the live churning state.
  const ref = path.join(__dirname, "reference-state", "L.json");
  const p = require("fs").existsSync(ref) ? ref
    : path.join(__dirname, "..", "state", "L.json");
  return JSON.parse(fs.readFileSync(p, "utf-8"));
};

exports.expect = base.expect;
