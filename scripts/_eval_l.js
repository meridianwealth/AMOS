// _eval_l.js — evaluate the oracle's scripts in a forgiving sandbox and print L.
// Used by scripts/extract_contract.py (spec step 1: "load the file's <script>,
// stub DOM, call render_pages()"). The sandbox: any unknown identifier resolves
// to a self-returning callable proxy, so DOM/browser calls are absorbed; real
// JS globals pass through; timers and fetch are inert so nothing loops or
// leaves the machine (charter law 7 applies to tooling too).
"use strict";
const fs = require("fs");
const vm = require("vm");

const scriptPath = process.argv[2];
const code = fs.readFileSync(scriptPath, "utf8");

function magic() {
  const fn = function () { return MAGIC; };
  return new Proxy(fn, {
    get(_, prop) {
      if (prop === Symbol.toPrimitive) return () => "";
      if (prop === "toString") return () => "";
      if (prop === Symbol.iterator)
        return function* () {};                 // iterating a stub yields nothing
      return MAGIC;
    },
    set() { return true; },
    apply() { return MAGIC; },
    construct() { return MAGIC; },
    has() { return true; },
  });
}
const MAGIC = magic();

const overrides = {
  document: MAGIC,
  window: undefined /* set below to the sandbox itself */,
  navigator: MAGIC,
  location: MAGIC,
  history: MAGIC,
  localStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
  sessionStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
  matchMedia: () => ({ matches: false, addEventListener: () => {}, addListener: () => {} }),
  fetch: () => new Promise(() => {}),           // pending forever; node exits anyway
  setTimeout: () => 0, setInterval: () => 0, clearTimeout: () => {},
  clearInterval: () => {}, requestAnimationFrame: () => 0,
  cancelAnimationFrame: () => {}, alert: () => {}, confirm: () => false,
  prompt: () => null, addEventListener: () => {}, removeEventListener: () => {},
  Audio: function () { return MAGIC; }, Image: function () { return MAGIC; },
  ResizeObserver: function () { return { observe() {}, disconnect() {} }; },
  IntersectionObserver: function () { return { observe() {}, disconnect() {} }; },
  MutationObserver: function () { return { observe() {}, disconnect() {} }; },
  getComputedStyle: () => MAGIC,
  scrollTo: () => {}, innerWidth: 1440, innerHeight: 900, devicePixelRatio: 1,
};

const backing = {};
const sandbox = new Proxy(backing, {
  get(t, prop) {
    if (prop in t) return t[prop];
    if (prop in overrides) return overrides[prop];
    if (prop in globalThis) return globalThis[prop];
    if (typeof prop === "symbol") return undefined;
    return MAGIC;
  },
  set(t, prop, v) { t[prop] = v; return true; },
  has() { return true; },                        // every identifier "exists"
});
overrides.window = sandbox;
overrides.globalThis = sandbox;

const ctx = vm.createContext(sandbox);
try {
  vm.runInContext(code, ctx, { filename: "oracle.js", timeout: 30000 });
} catch (e) {
  process.stderr.write("ORACLE SCRIPT ERROR: " + (e && e.stack || e) + "\n");
  process.exit(2);
}
let out;
try {
  out = vm.runInContext(
    "(function(){ if (typeof render_pages === 'function') render_pages();" +
    " return JSON.stringify(L); })()", ctx, { timeout: 10000 });
} catch (e) {
  process.stderr.write("L READBACK ERROR: " + (e && e.stack || e) + "\n");
  process.exit(3);
}
process.stdout.write(out);
