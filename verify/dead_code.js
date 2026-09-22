// verify/dead_code.js — the shadowed-definition gate (F16, 2026-09-22)
//
// WHAT IT ANSWERS. The page defines some functions more than once at top level. Most of those are
// DELIBERATE: the page decorates, with lines like
//
//     vStrat=(f=>function(){return f()+aisle(['exambar','scheduler']);})(vStrat);
//
// which read the current value and wrap it. Twenty-odd of those exist. But some redefinitions simply
// REPLACE, and when nothing reads the name in between, the earlier body can never run. That body then
// sits in the source forever, holding whatever literals it held on the day it was superseded, invisible
// to the render gate's rendered-text scan and misleading to the source scan.
//
// THE CRITERION, and why it is not "defined twice". A definition is DEAD only if the name is never read
// between the end of its body and the next plain replacement of the same name. Nothing can have captured
// it in that window, so removing it cannot change behaviour. Measured 2026-09-22: of fourteen shadowed
// definitions, NINE were load-bearing through exactly this decorator pattern and five were dead. The
// first version of this analysis did not make the distinction, deleted all fourteen, and the sweep
// refused to parse the file — which is how the rule was learned.
//
// A mention inside a comment is not a read. A fix note that names a function is prose about it.
//
// Usage:
//   node verify/dead_code.js            RED if any dead definition exists
//   node verify/dead_code.js --list     print every shadowed definition, dead or kept, and exit 0
"use strict";
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const UI = path.join(ROOT, "ui", "apex_v107.html");
const LIST = process.argv.includes("--list");
// --plant re-introduces the defect class this gate exists to catch: a second definition of a name that
// nothing reads in between, so the first body becomes unreachable. The run MUST go RED. A gate that
// cannot catch its own plant proves nothing.
const PLANT = process.argv.includes("--plant");
let src = fs.readFileSync(UI, "utf-8");
if (PLANT) {
  const anchor = "function closePk(){";
  if (src.indexOf(anchor) < 0) { console.error("FAIL: plant anchor absent"); process.exit(1); }
  const planted = ["function plantedDead(){return 1;}",
                   "plantedDead=function(){return 2;};", ""].join("\n");
  src = src.replace(anchor, planted + anchor);
  console.log("(planted: a shadowed definition nothing reads in between)");
}
const N = src.length;

// ---------------------------------------------------------------- lexer
// One function per lexical form, calling each other, so a template inside a placeholder inside a
// template is handled by construction. Counting braces alone gets this wrong: `${f({a:1})}` closes the
// placeholder one brace early and everything after it is mis-read.
function skipLineComment(i) { const j = src.indexOf("\n", i); return j < 0 ? N : j + 1; }
function skipBlockComment(i) { const j = src.indexOf("*/", i + 2); return j < 0 ? N : j + 2; }

function skipQuoted(i) {
  const q = src[i]; i++;
  while (i < N && src[i] !== q) i += (src[i] === "\\") ? 2 : 1;
  return i + 1;
}

function skipRegex(i) {
  i++; let inClass = false;
  while (i < N) {
    const c = src[i];
    if (c === "\\") { i += 2; continue; }
    if (c === "[") inClass = true;
    else if (c === "]") inClass = false;
    else if (c === "/" && !inClass) return i + 1;
    else if (c === "\n") return i;            // not a regex after all
    i++;
  }
  return i;
}

function skipTemplate(i) {
  i++;
  while (i < N) {
    const c = src[i];
    if (c === "\\") { i += 2; continue; }
    if (c === "`") return i + 1;
    if (c === "$" && src[i + 1] === "{") { i = skipBlock(i + 1); continue; }
    i++;
  }
  return i;
}

const REGEX_PREV = "(,=:[!&|?{};+-*%~^<>";
function skipBlock(i) {                        // i is at '{'; returns just past its matching '}'
  let depth = 0, prev = "";
  while (i < N) {
    const c = src[i];
    if (c === "/" && src[i + 1] === "/") { i = skipLineComment(i); continue; }
    if (c === "/" && src[i + 1] === "*") { i = skipBlockComment(i); continue; }
    if (c === "/" && (prev === "" || REGEX_PREV.indexOf(prev) >= 0)) {
      const j = skipRegex(i);
      if (j > i) { i = j; prev = "/"; continue; }
    }
    if (c === "'" || c === '"') { i = skipQuoted(i); prev = c; continue; }
    if (c === "`") { i = skipTemplate(i); prev = c; continue; }
    if (c === "{") depth++;
    else if (c === "}") { depth--; if (depth === 0) return i + 1; }
    if (!/\s/.test(c)) prev = c;
    i++;
  }
  throw new Error("unterminated block from " + i);
}

// ---------------------------------------------------------------- definitions
const defs = new Map();
const add = (name, start, brace, kind) => {
  if (!defs.has(name)) defs.set(name, []);
  defs.get(name).push({ start, brace, kind });
};
let m;
const DECL = /^function ([A-Za-z_$][\w$]*)\s*\(/gm;
while ((m = DECL.exec(src))) add(m[1], m.index, src.indexOf("{", m.index + m[0].length - 1), "declaration");
const ASSIGN = /^([A-Za-z_$][\w$]*)\s*=\s*function\s*\(/gm;
while ((m = ASSIGN.exec(src))) add(m[1], m.index, src.indexOf("{", m.index + m[0].length - 1), "assignment");

function spanEnd(brace) {
  let e = skipBlock(brace);
  while (e < N && src[e] === ";") e++;
  while (e < N && (src[e] === "\r" || src[e] === "\n")) e++;
  return e;
}
const lineOf = i => src.slice(0, i).split("\n").length;

const dead = [], kept = [];
for (const [name, occ] of [...defs.entries()].sort()) {
  if (occ.length < 2) continue;
  occ.sort((a, b) => a.start - b.start);
  for (let k = 0; k < occ.length - 1; k++) {
    const end = spanEnd(occ[k].brace);
    let win = src.slice(end, occ[k + 1].start)
      .replace(/\/\*[\s\S]*?\*\//g, " ")
      .replace(/(^|[^:])\/\/[^\n]*/g, "$1 ");
    const re = new RegExp("\\b" + name + "\\b", "g");
    let reads = 0, r;
    while ((r = re.exec(win))) if (!/^\s*=(?!=)/.test(win.slice(r.index + name.length))) reads++;
    const row = { name, kind: occ[k].kind, line: lineOf(occ[k].start), chars: end - occ[k].start, reads };
    (reads ? kept : dead).push(row);
  }
}

if (LIST) {
  console.log("shadowed definitions: " + (dead.length + kept.length)
            + "  (kept " + kept.length + ", dead " + dead.length + ")");
  for (const r of kept) console.log("  KEPT  " + r.name + " (" + r.kind + ") line " + r.line + " — " + r.reads + " read(s) before the next replacement");
  for (const r of dead) console.log("  DEAD  " + r.name + " (" + r.kind + ") line " + r.line + " — " + r.chars + " chars");
  process.exit(0);
}

if (dead.length) {
  console.error("DEAD-CODE RED — " + dead.length + " definition(s) can never run:");
  for (const r of dead) {
    console.error("  " + r.name + " (" + r.kind + ") at line " + r.line + ", " + r.chars
                + " chars — replaced later and never read in between");
  }
  console.error("A body that cannot run still holds its literals, and no rendered-text scan can see them.");
  process.exit(1);
}
console.log("DEAD-CODE GREEN — " + kept.length + " shadowed definition(s), every one of them read before "
          + "its next replacement (the page decorates on purpose); none is unreachable");
