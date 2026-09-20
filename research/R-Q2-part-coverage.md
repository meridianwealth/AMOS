# R-Q2 — how many of the registry's parts the health estate measures

*2026-09-20, sixth session. Addendum 21 row F3 (Q2, B-031): a MEASUREMENT.
Research → break-test → MC → build.*

## 1. What exists (measured, not recalled)

**The registry.** `L.components` (closed contract shape, `additionalProperties:
false`) is the full census of modules under `adaptive_apex/` — 388 on
2026-09-20 — each graded REALLY by the emitter: *fine* when a test imports it,
*watch* when none does (280 / 107 today). Crew is the module's own subpackage.
That is the one ladder the register already had.

**What "measured by the health estate" can mean, from the records:**

- **Named by a capability.** `data/health/capability_matrix.json` (H46, v9)
  carries 70 rows, every one `status: current`, each with
  `implementation_refs` (118 distinct paths, 112 of them census modules; the
  six outside are `__init__` files and harness `scenarios/`). The CAPABILITY
  checker grades these rows (441 receipts on 2026-09-20, keyed
  `CAP.G<class>.<capability name>`). A module named by no row is graded by no
  capability. **Measured: 112 of 388** — Health 54 of 91, Look 35 of 61, Make
  11 of 116, Prove 12 of 120.
- **Receipted by module.** Five of today's CAPABILITY receipts are keyed by a
  module path (`CAP.G8.adaptive_apex/…`: an implementation with no
  requirement ref, AMBER); three of the five are census modules. **Measured:
  3 of 388.**
- **Component-graded.** The harness ledger's fifty spec components all carry a
  graded receipt today, but the spec's `COMPONENTS` map names no module, so a
  module cannot be joined to a component receipt from any record. Not a
  ladder; stated.

**What the page did.** B-031's `PARTREP` fallback is gone (2026-09-19) and
`partCard` with it; the parts page shows the census totals and a four-row
sample ("Components & the lab — 4-row sample … B-051"); `adParts()` still
builds a measured map off `L.parts` (six daemons) that nothing reads (dead
since C2 — recorded). Nothing on any page says how many parts the health
estate measures.

## 2. The gap, named

The register asked *"how many of the parts are measured?"* and answered
*"not measured"*. In its absence the parts page could say "388 parts, 107
watch" and nothing about the 276 parts (71 %) that no graded capability names
— including all but eleven of the creation loop's and all but twelve of the
tester's — so the census read as coverage.

## 3. Alternatives weighed

1. **Count "measured" as "tested".** Already emitted; says nothing about the
   health estate. **Rejected** — three ladders, each from its own record.
2. **Match modules to capabilities by NAME** (`health.ledger` ↔
   `health/ledger.py`). A name match is not a reference; the matrix carries
   explicit `implementation_refs`. **Rejected** — the MC plant is exactly this
   alternative (a stem match names `x1_extra.py` from `x1.py`).
3. **Join modules to spec components** through the fifty component receipts.
   No record maps a module to a component. **Rejected** — stated as not a
   ladder.
4. **Put the counts inside `components`.** The shape is closed. **Rejected**
   — an additive key, CR-044.
5. **Grade the coverage** ("poor" under some threshold). No estate rule sets
   one. **Rejected** — counts and names only.

## 4. Proposal (built)

**OneClick `adaptive_apex/reporting/part_coverage.py`** — `named_by_matrix`,
`receipted_modules` (the ledger's NEWEST day only; module-keyed CAPABILITY
receipts only), `coverage(registry, matrix, ledger)` → `{total, tested,
named, receipted, unnamed, unnamed_sample[12], per_crew: {crew: [total,
tested, named, receipted]}, matrix_rows, day, src, note}`; an absent matrix
or ledger reads **None** on its ladder, never 0; `project(root, registry)`
takes the census the emitter already computed (one scan). Emitted as
`L.partCoverage` (**CR-044 PROPOSED**). Pins +5; MC gate
`scripts/mc_part_coverage.py` (I1 partition, I2 exact ref, I3 newest-day
module receipts, I4 absent is None; 300 GREEN; `--plant-substring` RED).

**Charter:** one line at the head of the parts page's components shelf —
the three counts with their sources, per crew, the unnamed sample; absent
key stated. Sweep +3; mc_render PR24 + `--plant-cov` (the page printing
`total - watch` as the named count — a computed coverage instead of the
served one); CR-044; `verify/research/live_proof_f3.js`.

## 5. What the mechanism does that no check requires (R3)

The parts page now says, per crew, how much of the code the health estate's
graded capabilities actually name — today one part in nine of the creation
loop and one in ten of the tester — with the twelve first unnamed parts by
name, so the coverage gap is a list someone can work, not a percentage.

## 6. Recorded, not built

- `adParts()` and `APARTS` are dead since C2 (nothing reads the map) — a
  deletion for a later small slot, with a source check.
- A module ↔ component map would let the fifty component receipts count as
  a fourth ladder; the spec's `COMPONENTS` carries none (the backend track's).
- The six matrix refs outside the census (`__init__`, `scenarios/`) are the
  matrix's own scope, not a defect.
