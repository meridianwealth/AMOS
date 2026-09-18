# R-UIFIX — break-testing the 2026-09-18 UI fixes

Filed 2026-09-18 under Hussain's mandate: *"make sure we do proper graded
research before implementation… break testing the research and see if we can
double down and improvise… if we do have a solution proposal which we think
would be more superior we should put the solution into monte carlo… and then
also double check if it misses scenarios that the research covered. Only after
that we implement. We will keep everything modular."*

## The question

36 register entries were fixed in `ui/apex_v107.html` this session. The gates
that ran (sweep 304/2, charter_audit GREEN, check_contract GREEN, 20 pages in
Chromium with zero errors) prove **no regression on the current ledger**. They
prove nothing about **other ledgers** — and every fix I made is a projection of
`L`, so a fix that is correct for today's `L.json` can still lie, throw or go
insensitive on a different one.

**What architecture break-tests render-level projections outside the current
ledger, modularly, without a rewrite?**

## What already exists (checked before proposing — standing rule)

- `verify/research/mc_adapter.js` — the ruled MC V-gate from R-LIVENESS.
  Extracts the `/*==LIVE-ADAPTER==*/` block **by its markers** and runs the same
  bytes in Node. Properties **P1 TRACE / P2 ABSENCE / P3 SENSITIVITY**, seed
  20260916, N=300, with `--plant` proving it bites.
  **Run against this session's adapter edits (adPending, adOpsHistory, adApply):
  MC GREEN. Planted run: MC RED, 300 violations.** [S1: run in-repo, this session]
- `APEX_STATE_DIR` + `APEX_BRIDGE_PORT` — the bridge serves a **frozen scratch
  state dir**, already used by `gate4.spec.js`, `gate5_dead.spec.js` and
  `verify/replay.py` (CR-022). [S1: read in-repo]
- `scripts/sweep.js` — a hand-built fake DOM. 304 assertions.

**The gap, stated exactly:** `mc_adapter.js` covers the adapter block only.
**Of this session's 36 fixes, 4 are in that block** (adPending, adOpsHistory,
adApply ×2). The other **32 are render-site changes** — `statBand`, `partCard`,
`opHist`, `feed67`/`inboxBody`, `nbFind`, `necessity`/`gDo`, `roadPct`/
`goalLabel`/`nextVerdict`/`asOfDay`/`lrn*`/`stClass`, and inline template edits
that are not functions at all. **No existing harness can see any of them.**

## Alternatives (four), graded

- **U1 · Extend `mc_adapter.js` to extract helpers by name.**
  Rejected: the helpers are scattered across 590KB with no markers; extraction by
  name needs a JS parser, and the inline template edits (the `.sub` road line,
  the `stile` calls) are not named functions and would remain invisible. Solves
  part of the problem and hides the rest, which is worse than solving none.
- **U2 · Move the new helpers into a second marked block `/*==LIVE-HELPERS==*/`.**
  Mirrors the proven A4 pattern and would be Node-testable. Rejected on the
  break-test: the same inline-template blind spot as U1, **plus** it requires
  relocating ~15 functions inside a 590KB file under a no-regression bar — a
  large edit whose only purpose is testability. The risk is created by the fix.
- **U3 · Property-test the RENDERED PAGE against a mutated ledger (chosen).**
  Spin the bridge on a scratch `APEX_STATE_DIR` holding a generated `L.json`,
  drive the real page in Chromium, and assert properties over what is actually
  on screen. Covers helpers, inline templates and render sites alike, because it
  tests the output rather than the source. **It is also not an invention** — it
  is the mechanism gate4/gate5/replay already use, applied to a new question.
- **U4 · Extend `sweep.js`'s fake DOM.** Rejected: the shim is hand-built and
  already diverged from the real page once — its two red assertions encode a
  lifecycle the page deleted (B-001/B-002). Building new evidence on a surface
  with a known drift defect is the wrong foundation.

**Chosen: U3.** Superior because it is the only one that sees inline template
edits, and it reuses a ruled mechanism rather than adding one.

## Break-test of U3, before building (lie / die / drift)

- **Lie** — the page prints a figure no ledger supports. Caught by **PR1
  NO-FABRICATION**: for each fixed surface, the rendered value must equal the
  value computed from the served `L` (e.g. road % must equal
  `round(100*total/goal)` for every generated money shape, never a constant).
- **Die** — a key is absent or empty and the page throws mid-render, killing the
  whole template literal. Caught by **PR2 ABSENCE**: delete each consumed key one
  at a time, across all pages, asserting zero page errors and no fixture value.
- **Drift** — a later edit silently unbinds a surface; it keeps rendering a
  plausible constant. Caught by **PR3 SENSITIVITY**: change a key's value and
  require the rendered text to change.
- **Harness theatre** — a harness that cannot fail proves nothing. Caught by
  `--plant`, exactly as `mc_adapter.js` does: re-introduce one of the defects
  this session fixed (the `13420` constant) and require the run to go RED.

**Break-test found a real risk before any code was written:** `statBand()`
dereferences `L.money.total.toLocaleString()`, `L.status.replace(...)` and
`L.heartbeats.total` with no guard. My `stile()` helper is total, but its **call
site is not**. If `money`, `status` or `heartbeats` is absent, the landing page
throws. That is the **Die** class, it is pre-existing rather than introduced by
me, and PR2 is designed to catch it. **Prediction recorded before running: PR2
goes RED on at least `money`, `status`, `heartbeats`.** If it does not, the
harness is not working.

## Scenario cross-check — does U3 miss anything the research covered?

| Scenario class from R-LIVENESS | Covered by U3? |
|---|---|
| P1 trace (cross-wired / hardcoded scalar) | Yes — PR1, per surface, stronger than P1 for the surfaces it names (it checks the *rendered* value, not the adapter's return) |
| P2 absence (key deleted) | Yes — PR2, and over **all pages**, not just adapter outputs |
| P3 sensitivity (silent unbind) | Yes — PR3 |
| Adapter-internal correctness | **No — and not needed.** `mc_adapter.js` already owns it and is GREEN. U3 does not replace it; the two run together. |
| Pixel-level regression | No — `gate4` owns it, and is knowingly stale-baselined (2 diffs, both from intended text changes) |

**One gap U3 does not close, stated rather than papered over:** PR1 can only
assert surfaces it names. A *new* fabricated value on an unnamed surface is not
caught. That is the same limit `check_invariants.py`'s own docstring concedes
("shallow-lie coverage only"), and it is why the register, not the harness, is
the record of what was checked.

## Decision

Build `verify/research/mc_render.js`: seeded generator → scratch state dir →
bridge on a spare port → Chromium → PR1/PR2/PR3, with `--plant`. Modular: it
imports nothing from the UI and asserts only through the served page, so it
cannot rot when the UI is refactored.

---

## ADDENDUM 1 — the break-test found a defect bigger than the ones it was testing

The harness was built to check my 36 fixes. On its first honest run it produced
a result that made no sense: **PR2 ABSENCE passed on every key**, including the
ones my recorded prediction said must fail (`money`, `status`, `heartbeats`,
where `statBand()` dereferences without a guard).

A passing test that contradicts a written prediction is a broken test, so I
checked the mechanism rather than banking the pass. `pullL()`:

```js
Object.assign(L, j);  adApply();
```

**It is a MERGE, not a replace.** Deleting a key from the served `L.json` never
produces absence at the page — the in-file fixture backfills it. PR2 was
vacuous, and so is any absence reasoning based on the page's current behaviour.

**Measured directly** (bridge on a scratch state dir, `money` removed from the
emit, page loaded):

```
served L has money key?   no
page L.money after merge: {"total":13420,"goal":100000,"month":980,"pace":18}
IN THE BOOK reads       : £13,420
road line reads         : 13%
```

**If the backend stops emitting a key, the page shows the 2026 fixture as live.**
No `[SIM]` badge, no stale marker, no indication anything is missing — and the
two numbers it produces are exactly the fabrications removed this session
([B-006]/[B-034]). Filed as **B-067**.

This is the *die → shows fixture* class R-LIVENESS's P2 was written to prevent.
P2 does not catch it because P2 runs the **adapter** in Node against a freshly
built `L`; it never exercises the **page's** merge. Two harnesses, one blind
spot between them — which is the argument for U3 stated in the original
research, now demonstrated rather than asserted.

### Graded options for the fix

- **M1 · Prune on live (chosen).** When `LSRC==='live'`, delete own keys of `L`
  not present in the payload. Consumers see `undefined` and their guards render
  the absence. The offline fixture path (`LSTATE==='fixture'`, a designed
  feature) is untouched because pruning only applies to a successful fetch.
- **M2 · Mark, don't prune.** Keep the stale value and tag it; every surface
  checks the tag. Rejected: it is opt-in at ~50 call sites, so forgetting one
  fails **silently** — the same defect class, moved.
- **M3 · Replace wholesale** (`L = j`). Rejected: `L` is a `const`, and clearing
  it destroys the offline fixture fallback the charter relies on when the bridge
  is down.

### Break-test of M1, before building

- **Lie**: could pruning make a surface render a *wrong* value rather than an
  absent one? Only if a consumer treats `undefined` as data. Guards prevent it;
  PR1b checks the computed surfaces still match.
- **Die**: **this is the real risk, and it is the point.** Pruning exposes every
  unguarded consumer — `statBand()` dereferences `L.money.total.toLocaleString()`,
  `L.status.replace(...)` and `L.heartbeats.total` with no guard. The merge has
  been masking them. Expected: PR2 goes RED on the first run after M1 lands,
  naming each unguarded site. **That is the prediction; if PR2 stays green, M1
  did not work.**
- **Drift**: a new unguarded consumer added later. PR2 now catches it, because
  after M1 the deletion trials produce real absence.

### Scenario cross-check

M1 changes nothing the earlier research covered — adapter correctness stays with
`mc_adapter.js` (GREEN), pixels stay with gate4. It adds a scenario **neither**
covered: *the emit stops providing a key*. That scenario is the one that was
about to put £13,420 back on the landing page.

### M1 break-tested against itself — revised to M1b

**The prediction held.** With M1 (prune-by-delete) in place, PR2 went RED with
**27 distinct violations**, each naming the render site and the property it
dereferenced:

```
crew67   workorders.some            gaps67   escal.chart · envelopes.map · appgrid.rows
rules67  trials.eff · effects.map   vData    remedy.map
vWork    runbooks.map               (home)   dataNeeds.status · parts.length
```

27 render sites throw if their key stops being emitted. Pre-existing; the merge
has been masking them.

**But that verdict condemns M1, not just the sites.** Shipping prune-by-delete
without guarding all 27 trades a *silent wrong number* for a *dead page*. Loud
beats silent, but a blank page is not an acceptable resting state, and fixing 27
call sites by hand is 27 chances to miss one — the same opt-in fragility that
rejected M2.

- **M1b · Prune to a TYPED EMPTY (chosen).** For each key absent from the live
  payload, replace the fixture value with an empty of its own declared type
  (array → `[]`, object → `{}`, string → `''`), and record the key in
  `LGONE`. Nothing throws (`[].map`, `[].some`, `{}` are all safe), nothing
  renders the fixture, and the honest-absence work at each site becomes an
  improvement rather than a prerequisite. The type comes from the file's own
  fixture — a **declared constant**, not invented data, so law 1 holds.
- **Residual risk, stated:** `{}` has no `.eff`, so a site can render the string
  `"undefined"`. Not a lie, but poor. Caught by a new assertion **PR2b: no page
  may render "undefined"**, which converts each occurrence into a named, fixable
  item instead of a surprise.

This is the improvisation the mandate asked for: the first fix was correct about
the defect and wrong about the remedy, and the harness is what said so.
