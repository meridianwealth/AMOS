// controls.js — the control census (F40, R-F40 §3): every [onclick] classified by where its handler ENDS.
//
//   write     a ledger write - sign / opSign / opSignArgs / postSteer / a POST
//   navigate  nav(...)
//   inspect   a read-only inspector or a UI state change
//   toast     a toast and nothing else (the B-029 class: a button that reports an act it never performed)
//   nothing   no recognisable act
//
// The caller hands in the handler's EFFECTIVE source: the attribute plus the source of the functions it
// names, two deep, EXCLUDING presentation helpers (a toast's own body repaints, and a page that repaints a
// toast is not an inspector).
//
// `inspect` is decided by BEHAVIOUR, not by a list of names (measured 2026-09-22: a name list missed
// `quoteP`, `appSet`, `inspR`, `depSet`, `replyP` - five real inspectors that set page state or touch the
// DOM, and reported them as dead controls). A handler inspects when it assigns to the page's own state (the
// page's convention is an UPPERCASE identifier), calls a render function, or manipulates the DOM.
"use strict";

const WRITE = /\b(sign|opSign|opSignArgs|postSteer)\s*\(|\bfetch\s*\(|method\s*:\s*["']POST["']/;
const NAV = /\bnav\s*\(/;
const STATE_ASSIGN = /\b[A-Z][A-Z0-9_]{1,}\s*=(?!=)/;                    // QUOTE=, APP=, GIX=, PLAN_EDITED=
const RENDERS = /\brender\w*\s*\(|\bdraw\w*\s*\(|\bupd\w*\s*\(|\bdialDet\s*\(|\betaUpd\s*\(/;
const DOM = /classList\s*\.|innerHTML\s*=|insertAdjacentHTML\s*\(|\.remove\s*\(\)|\.focus\s*\(\)|\.style\s*\.|querySelector|appendChild|scrollIntoView|textContent\s*=/;
const NAMED_INSPECT = /(Inspect\s*\(|doss[A-Z]\w*\s*\(|[oO]pen\w*\s*\(|\w*Tog\s*\(|opCtx\w*\s*\(|labAct\s*\(|\bspk\s*\(|\bpk\s*\(|bell\w*\s*\(|learnRec\s*\(|\blrec\s*\(|changesOpen\s*\(|shadow(Enter|Exit)\s*\(|closeTop\s*\()/;
const TOAST = /\bmoment\s*\(/;

// Helpers that only format or repaint: their bodies are never evidence that a control acts. The collector
// skips them when resolving, and the name is exported so it has ONE definition.
const PRESENTATION = /^(moment|prbEsc|lrnEsc|esc|fmt|money|hc|hcw|GH|row|shelf|lchip|sref|habitChip|NOTE)$/;

// The attribute alone, stripped of ceremony, is a bare toast: `event.stopPropagation();moment('x')`.
function isBareToast(attr) {
  const s = String(attr || "").replace(/event\s*\.\s*stopPropagation\s*\(\s*\)\s*;?/g, "").trim();
  return TOAST.test(s) && !WRITE.test(s) && !NAV.test(s) && !NAMED_INSPECT.test(s) && !STATE_ASSIGN.test(s) && !RENDERS.test(s);
}

function classify(effective, attr) {
  const s = String(effective || "");
  if (isBareToast(attr === undefined ? s : attr)) return "toast";
  if (WRITE.test(s)) return "write";
  if (NAV.test(s)) return "navigate";
  if (NAMED_INSPECT.test(s) || STATE_ASSIGN.test(s) || RENDERS.test(s) || DOM.test(s)) return "inspect";
  if (TOAST.test(s)) return "toast";
  return "nothing";
}

module.exports = { classify, isBareToast, PRESENTATION };
