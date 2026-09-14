// Playwright verification gate (Session PW) — determinism is the whole point.
// One project, one engine, one machine (baselines are pinned to the owner's
// box; never "fix" cross-machine diffs by widening thresholds).
const { defineConfig } = require("@playwright/test");

module.exports = defineConfig({
  testDir: ".",
  retries: 0,                 // a gate that passes on retry is a gate that failed
  workers: 1,                 // one bridge, one page state — serialize
  timeout: 45000,
  use: {
    baseURL: "http://127.0.0.1:8787",
    viewport: { width: 1920, height: 1080 },   // no width recorded in the
    deviceScaleFactor: 1,                      // design YAML -> spec default
    contextOptions: { reducedMotion: "reduce" },
  },
  expect: {
    toHaveScreenshot: {
      maxDiffPixels: 0,       // loosen only with the reason in a code comment
      animations: "disabled",
      caret: "hide",
    },
  },
  projects: [{ name: "chromium", use: { browserName: "chromium" } }],
  webServer: {
    command: "python ../bridge/serve.py",
    url: "http://127.0.0.1:8787/l.json",
    reuseExistingServer: true,
    timeout: 20000,
  },
});
