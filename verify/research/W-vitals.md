# W-vitals · CR-024 · the page measures its own life — graded research

## R · Research, graded
- **A** (published web-perf APIs) — `PerformanceObserver({type:'longtask'})`
  reports tasks >50ms (the standard jank signal); frame timing via
  `requestAnimationFrame` delta; `performance.memory.usedJSHeapSize`
  (Chrome-only, non-standard). Long Animation Frames (LoAF) is the newer,
  better-attributed successor to longtask.
- **A** — black-box recorder pattern (aviation/SRE): a bounded ring buffer
  of the last N anomalies, persisted so a crashed session still testifies;
  `window.onerror` + wrapped `console.error` are the capture points.

## B · Break the research
Two textbook signals break in THIS environment, proven by our own Phase-4
soak data, not assumed:
1. `performance.memory` is QUANTIZED — the soak logged `heap=10000000`
   flat across every cycle while nodes/listeners moved freely. A frozen
   number is not a measurement; a vitals card built on it would lie.
2. `longtask` (>50ms only) misses the sub-50ms jank that actually
   accumulates on re-render — the soak's growth was structural (nodes/
   listeners), invisible to a 50ms task threshold.

## P · Propose (adopt + one improvisation)
Adopt the black-box ring buffer verbatim. For frame health, DON'T lead
with `performance.memory` (quantised) or longtask alone (blind <50ms):
lead with the **rAF-delta p95** — a continuous signal that sees small
jank — with longtask COUNT as a secondary corroborator. Vitals is
page-self-measurement; it is NOT emitted into L (the break-test forced
this: `status` is a string in contract 1.9.0 and hanging an object off it
breaks every consumer). It lives in a page global + localStorage,
rendered on the Settings posture card, lineage marked `page-measured`.

## MC · not applicable — property test instead
Vitals is a measurement, not a decision rule, so Monte Carlo has no
metric to optimise (same call the repair order made for the databank
rebind). The honest substitute is a property test
(verify/vitals.spec.js): inject synthetic long tasks and assert the
counter sees them; overflow the ring buffer and assert it bounds at N and
survives a reload via localStorage; assert vitals never appears in the
emitted L (law 1 — page-measured stays page-side).

## X · Coverage cross-check
The research's scenarios walked: a genuine long task (counted), a page
error (ring-buffered + persisted), a reload (buffer restored), and a
quiet session (p95 small, count 0 — reads healthy honestly). No named
scenario missed. Residual, stated: rAF-delta cannot see GPU/compositor
jank (same blind spot as the decay lane's heap sampling) — carried,
unclosed, until LoAF ships in our Chromium pin.

## Budget discipline (order §3.3)
NO threshold shipped. Vitals COLLECTS and DISPLAYS; the frame budget is
proposed as numbers-from-distribution after ≥10 ordinary sessions, for a
chat ruling. The card shows the distribution, never a pass/fail it has
not earned.
