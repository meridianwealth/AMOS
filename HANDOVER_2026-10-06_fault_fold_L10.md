# HANDOVER — the fault-log fold, L10 onward

*Written 2026-10-06 by the session that folded **L09 `CR-SCREEN-CORE`**
(addendum 609, with one dated note under it). You are starting a cluster, not
finishing one.*

---

## 0. START HERE — run these before you read anything else

In this order. **Re-measure every figure in this document**: each was true at
2026-10-06 and other sessions move all of them.

```
py -3.14 tools/rulings_tickets.py                  # 1. rulings already GIVEN
git -C ~/Documents/AMOS-vault status --short 05-build/    # 2. whose rows are live
py -3.14 -m pytest tests/ -q                       # 3. ~25 min; record BOTH numbers
py -3.14 tools/register.py --startable             # 4. what you may start
py -3.14 tools/register_order.py --freed           # 5. BLOCKED rows that are not
```

Then read `MILESTONE_LEDGER.md` **bottom-up**, and the VIEW at vault
`05-build/fault-build-order.md` — its last row is `L10 (next)`.

**Step 1 is first for a reason:** open tickets are rulings Hussain has ALREADY
given from his phone that no session has written into the ledger. At 2026-10-06
there were **none open**.

---

## 1. WHERE YOU ARE — state at 2026-10-06

| Question | Answer, and how I got it |
|---|---|
| Clusters folded | **L01–L09.** Addenda 580, 581, 584, 588, 589, 591, 595, 599+601, **609** |
| Fault rows / folded / open | **113 / 25 / 88** — `build_index()` + `CL_DISPOSITION` |
| Suite | **7,026 collected, 7,012 passed, 8 skipped, 6 failed** — see §2 |
| Ratchets | `FOLDED_CL_BASELINE` **25**, `UNFOLDED_CL_BASELINE` **88**, both MEASURED, both in `tests/test_one_register.py` |
| Next cluster | **L10, unchosen.** Pick it at station 2 |

### THE SUITE IS NOT GREEN, AND MY "BASELINE" WAS NOT A BASELINE

**Take your own baseline. Do not inherit mine.** The four long-standing
failures:

1. `tests/test_addendum_citations_are_quote_verified.py::test_the_addendum_number_space_gains_no_new_duplicates`
   — names **addendum 535**, duplicated by someone long before today.
2. `tests/test_fx_per_pair_cost.py::test_an_fx_failure_does_not_cost_the_crypto_blocks`
3. `tests/test_opportunity_disposition.py::test_the_live_replay_shows_fifteen_at_detection_not_twenty_two`
4. `tests/test_supersede_duplicate_orders.py::test_the_live_store_holds_one_open_order_per_condition`

**`test_l_metamorphic` may go red and not be yours** — that is `CL-112`, which
asserts exclusive ownership of a shared global counter while live emitters run.
Check for a running emitter before believing it is you.

**What my baseline run got WRONG, and the lesson is the transferable part.** I
opened with 11 failures and called 7 of them new. In fact **6 were mine** (see
§4), **1 was the `fx` session's X07 row**, and **3 more of that session's
failures were not in my run at all** because it overlapped their fix window. I
first recorded the `done_index` one as a "concurrent-write race"; that was
wrong, `fx` corrected me, and it is **struck in place** in addendum 609.
Attributing a real defect to concurrency is exactly what stops the next session
looking for it.

---

## 2. WHAT L09 LEFT OPEN, DELIBERATELY

### `CR-SCREEN-CORE` is BUILT but NOT WIRED. Do not read the green as finished.

`adaptive_apex/research/screen_core.py` exists, is tested (35) and is gated
(11 invariants, 9 of 9 plants RED). **The live loop still runs
`present = m_on > m_off` at `scripts/loop_background.py:1689`.** Wiring it
changes what spawns on the money path — the live screen passes ~73% of what
reaches it and 99.3% of that fails downstream — so it is its own act with its
own before-and-after. That is the L01/L02 precedent, and it is named on row
`L09` as open work.

### The eleven per-shape statistics are not built

`SHAPE_STATISTIC` declares **seven of eleven**; the rest return SPEC SILENT by
construction rather than borrowing a neighbour's statistic. CL-76's own
measured table says which statistic each shape needs — it is the single
best-prepared follow-on in the log.

### `CL-111`, `CL-112` and now `CL-113` are LOGGED, NOT FIXED

- **`CL-111`** — `done_index.py` asks `if BUILT not in status:`, a bare
  substring test, so a row reading `**OPEN — ...** module X is BUILT` grades as
  a FALSE DONE. **Still latent.** Note `fx` hit the OTHER half of the same
  grader on 2026-10-06: `BUILT_DATE` requires a date after the token, so an
  undated `BUILT` reads as a claim with nothing to verify. Both live in the
  same function.
- **`CL-112`** — the shared-counter determinism check.
- **`CL-113`** — NEW. The screen trial id is
  `SCREEN-{instrument}-{shape}-{date}-01`, so the EFFECT is absent from the
  key: the loop's 16 `EFFECTS` collapse onto **6 shapes** and **10 of 16
  effects (62.5%) inherit a verdict computed on another rule's positions**.
  `stretch` carries five effects, `ma_cross` four. The inheriting look
  registers NO trial, so the reuse is **invisible in the pool by construction**
  and must be measured from the code. Classed **K08**. The `-f2` session has
  declined it (outside its health scope), so it is yours or Hussain's.

**`CL-111` and `CL-112` each repair a CHECK, so R3 forbids either riding along
with a build.** `CL-113` repairs the identity of a look and is its own
mechanism.

---

## 3. THE STATIONS, and the FIVE questions station 1 has earned

**1 re-verify · 2 cluster by mechanism · 3 rank · 4 rulings first · 5 research ·
6 break test · 7 fold**

### Station 1 has restated a row's own figure in NINE of nine clusters.

Mine, for scale: the core CL-76 says exists "three times in the PROOFS" exists
**23 times across 11 concepts**, and **only 1 of the 8 duplicated concepts is
behaviourally identical**. The mean comparison the row puts at ~:1275-1290 is
at **:1689**. The presence store read 7,489 against 7,471.

### The five questions, each paid for by a cluster that lacked it

1. **Does the row RECOMMEND a remedy? Break-test the remedy first.** `CL-61`'s
   prescribed fix failed 1,302 of 1,315 writes on this machine.
2. **Does the row make an ABSENCE claim?** Two have been false. Never say
   missing without the inventory, a glob and a newest-mtime check. (CL-76's two
   absence claims HELD — state the search's scope when you confirm one.)
3. **Does the row cite a STORE and a FIELD?** `CL-80` named a `tier` field that
   does not exist.
4. **Does the row PARSE?** `tools/id_namespace.py --check` prints
   `!! MIS-SHAPED ROW` for `CL-15`, `CL-76`, `CL-77`. **Read those three by
   hand.** `CL-76` and `CL-77` declare THREE and TWO rulings.
5. **NEW, and L09 paid for it: does the row's own REMEDY survive its own
   measurement?** CL-76's design implies keeping the harnesses' HAC bandwidth.
   My break test REFUTED that at high persistence, and the answer was to
   **declare the domain** (`persistence_guard`), not to widen the tolerance.

### Station 4 — search the ledger for the ROUTE, not only the ruling

L09's rulings were already given: CL-76's five (a)–(e) are **SELF-RESOLVED**
under Hussain's delegation of 2026-10-01 (addendum 477) and read as
self-resolved until his confirm. Checking that first saved the cluster.

---

## 4. THE LESSON THAT COST THIS SESSION THE MOST

> **AN ESTATE-WIDE CHECK READS YOUR NEW ARTEFACT. ASK WHAT IT REQUIRES BEFORE
> YOU WRITE ONE.**

Six of my baseline failures and both of my late ones were this, four separate
times:

- `R24["seeds"]` must be a **mapping with `fixed` and `fresh`**, not prose —
  `tools/r24_conformance.py` does `seeds.get("fixed")` and raised
  AttributeError at its line 95, taking five tests red.
- A research note's grade cell must be the **first column**: the regex is
  line-anchored `^\|\s*(A|B)\s*\|`. Mine had grade second.
- A newly logged fault must get a **class in `adaptive_apex/health/benchmark.py`
  `FAULT_CLASS`** or `test_health_benchmark` fails.
- A register row carrying a BUILT claim must have an `Item` cell **≤ 120
  chars** (`ITEM_MAX_CHARS`, `REG-37c`), and that check is deliberately NOT a
  ratchet.

**Before you write a new `mc_*.py`, research note, fault row or register row,
open the check that reads it.** All four are cheap to satisfy and each cost a
full 25-minute suite to discover.

Still true from L08, and I relied on it: **MEASURING a blast radius is not
AUDITING it.** I changed no existing signature and said so in the addendum
rather than implying it.

---

## 5. BREAK-TEST DISCIPLINE — three of my own checks came back FALSE

That is **eighteen** for this programme now. Write the invariant, then try to
break it on a known-good world **before** trusting it.

- **I3 was measuring the wrong statistic.** It read rates off a sweep that
  screens `ma_cross` → the DIRECTION statistic, while the bandwidth enters only
  `hac_t`. It reported INCONCLUSIVE for a reason unrelated to its own claim.
- **I4 was false and the coin plant PASSED it.** I4 asked only for separation;
  a tilted coin scoring power 0.958 at size 0.517 separates. Discrimination is
  **power AT a controlled size**, two conditions.
- **The harness was non-deterministic.** `rates()` seeded worlds from
  `hash(world_name)`; Python randomises string hashing per process, so figures
  moved between runs. That is "never introduce unseeded randomness" broken
  inside the gate meant to enforce it. **Run your gate twice and diff the
  numbers.**
- **And the FIX itself was wrong in both directions.** My first
  `persistence_guard` read both series; measurement showed a real SMA(200)
  position has lag-1 autocorrelation 0.93–0.97, so it would have refused
  **12.8% of the estate's most-used effect** while still missing the real
  risk. **After you build a guard, measure what it refuses on REAL data.**

Make the verdict string name **how many plants actually ran** — a gate once
claimed "GREEN with every plant RED" with zero plants run.

---

## 6. THE METHOD HUSSAIN RE-STATES EACH CLUSTER — apply it unprompted

> Proper graded research before implementation. **Primary sources first.**
> **Read at least one source that argues the other way.** Grade every finding —
> **A** peer-reviewed and replicated · **B** practitioner-measured but
> self-published by someone selling something (say what) · **C** marketing or
> anecdote · **E** worth pre-registering. **Decide on A; let B shape; never
> lean on C.**
>
> **Reconcile the three sources rather than rank them:** the code shows what
> runs, the vault what was intended, the research what is known to work. Where
> they disagree, work out why.
>
> Before adopting it, check for: reused holdout, hindsight labels, small N per
> cell, uncounted trials, cost differences, a settled ruling it re-opens, an
> existing module it duplicates. **Fix what breaks; drop the fix if it cannot
> be made honest.**
>
> Keep everything modular, step by step, and do as much as you can in one shot.
> **Solve any rulings you need to solve on your own with proper research.**
> **Check context before every build** — report when it is full, and keep
> building until then.

**A research note needs three legs and an `**Agreement:**` line**, grade cells
as a bare `| A |` in the FIRST column. If a source could not be read from
source, say **CITED AND NOT QUOTED** and let it shape nothing — I had to for
Politis & White, and quoted LLSW 2018 from source both FOR and AGAINST my own
decision.

**A useful trick:** `WebFetch` fails on most journal PDFs but saves the file
locally and prints the path — `pypdf` is installed, so extract and quote
properly instead of recording "cited and not quoted".

---

## 7. STANDING RULES — VERBATIM, as CLAUDE.md requires of every handover

**R1 — PROVENANCE AT THE MOMENT OF PROPOSING.** State the basis for any field,
parameter, threshold or figure in the same breath as the figure itself:
**primary source cited**, OR **"derived from data"** with the data named, OR
**"chosen a priori"** with the reasoning. **Never blank.** A number whose basis
arrives later is a number nobody can check at the moment it is used to decide
something. *(Ruled by Hussain, 2026-08-05. Carry verbatim into every handover
document.)*

**R2 — CLOSE WHEN THE EVIDENCE IS COMPLETE.** Propose the close in the same
response the evidence completes — not in a later summary. Every closed item
carries a **dated disposition**. **Check the record for an existing
disposition before raising a ruling; if one exists, do not re-ask.** *(Ruled by
Hussain, 2026-08-05. Carry verbatim into every handover document.)*

**R3 — BUILD THE GAP, NOT THE CHECK.** Applies whenever the system is found to
lack a mechanism it should have, **however the gap was found**. The route is
the same; the trigger is not part of it.
**Name the gap before starting**: what is missing, and what the system does
today in its absence. A build that cannot name the gap it closes is a change,
not a fix.
**Build what the gap needs, not the narrowest thing that turns a check green.**
The test: **state what the mechanism does that the check does not require.**
**Re-scoring does not gate the build** — but **re-scoring gates the STAGE.**
**Where a build does not move the verdict, that is the finding.**
**Nothing about the check may be changed to accommodate the build.** Not the
scenario, not the threshold, not the criterion. Where the check appears wrong,
that is §46.3's repair route or §51's amendment route, each with its own
evidence and its own ruling, and **never taken in the same act as a build.**
*(Ruled by Hussain, 2026-08-11. Carry verbatim into every handover document.)*

**R4 — ROUTE BEFORE DECLARING BROKEN.**

```
1  our own cached data, before any literature
2  the failing thing's OWN docstring
3  the provenance AND ITS SCOPE
4  who CONSUMES the value
5  the store that records what actually happened
6  the ledger
7  only then external research
```

```
(a) a contradiction between two owners IS the finding, not a
    question about which owner is right
(b) silence is not an explanation — the steps returning nothing is
    a defect claim SURVIVING, not one answered
(c) THE LOAD-BEARING ONE: a declared gap explains the ABSENCE of
    a measurement, NEVER THE VALUE of one. "interim, UNMEASURED"
    says no measurement exists and places no bound on the error
```

**THE FORM: A DEFECT CLAIM IS MALFORMED WITHOUT ITS FILE AND ITS QUOTE**, in
the same breath as the claim. *(Ratified by Hussain, 2026-09-25; addendum 408
carries the authorised text, 414 is the transcription. Carry verbatim into
every handover document.)*

**I used clause (b) and kept it open:** CL-22's `pilot: killed` 4,189 sits
ABOVE today's 3,436 in a store I proved monotone, so it is not a past reading
of that outcome. Its source is **not located** and it is recorded as surviving.
Do not quietly round it.

---

## 8. WHAT YOU NEVER WRITE

- **A fault row's existing words.** `CL-76`'s row is in `MISSHAPED_ROWS` and I
  gave it **no "folded as" note at all** — it cannot be written safely and L08
  refused mechanical repair on principle. `CL_DISPOSITION` is the record of its
  fold, which is what `test_one_register.py` reads anyway.
- **The ledger's existing text.** `MILESTONE_LEDGER.md`,
  `STRATEGY_HISTORY.md`, `artifacts/` and `CLAUDE.md` are **append-only**:
  strike, leave struck, append a dated note. Use
  `tools/fold_pending/append_addendum.py` (heading must be `## Addendum N `,
  two hashes), `append_note.py`, and `note_under_addendum.py` when the block is
  already closed.
- **Every addendum from 402 carries `^RULINGS[.:]` and `^FILES[.:]`.**
  "FILES," with a comma does not match.
- **Append the addendum BEFORE the final suite** — tests read the newest one.
- **The `Order` column** — GENERATED. `tools/register_order.py --write`, LAST.
- **Anything in `legend/` or `meridian-reference/`.** And note `fx`'s 2026-10-06
  lesson: `adaptive_apex/scenarios/gate_scorer.py` is a PORT pinned
  byte-for-byte — annotating even its docstring took three tests red.
- **Another session's row**, even to fix a test.
- **A governance decision.** A blank ruling bracket means HALT.

AMOS is **Sharia-screened**, never "compliant", to anyone outside engineering.

---

## 9. CONCURRENCY — what actually happened today

Three sessions wrote this tree simultaneously. **It cost me a false
attribution and a baseline that was not one.**

- **Never `git stash`.** **Never blanket-replace a shared file.** My apply
  scripts proved every pre-existing line byte-identical and REFUSED rather than
  wrote on any mismatch — do that, it caught two of my own mistakes.
- **Stage explicit paths only.** `fx` holds untracked files under
  `adaptive_apex/research/` (`breaktest_record.py`), so
  `git add adaptive_apex/research/` would sweep them into your commit. Check
  `git ls-files --others` first.
- **Coordinate ids before use** and verify yourself with `--check` plus grep of
  both trees. `CL_DISPOSITION` keys are **BARE** strings (`"22"`, not
  `"CL-22"`) — `fx` checked the qualified form, got False, and nearly reported
  a phantom miss.
- **Re-check the addendum number inside the lock.** The max moved ~70 while one
  session worked in another repo.
- **Never taskkill by image.** Kill by PID, verify `daemon_manager status`.

---

## 10. CHOOSING L10

The VIEW's `L10 (next)` row carries the candidates. **88 rows open.** Cluster
by MECHANISM, not by module and not by id adjacency. One cluster per session,
then stop and report.

Best-prepared, in my judgement and with the reason:

- **The eleven per-shape statistics on top of `screen_core`** — CL-76's
  measured per-shape table already says which statistic and which bar each
  shape needs, and the core, its calibrated null and its cost gate are built
  and gated. The research is done; this is construction.
- **Wiring the live loop to `screen_core`** — row `L09`'s own open work. Small
  diff, large consequence: it needs a before-and-after on what spawns, and it
  is arguably Hussain's call rather than engineering's.
- **`CL-113`** — measured, classed, declined by `-f2`, and it corrupts trial
  accounting in both directions.
- **The BUILT-AND-NEVER-CALLED overfitting gates** — `CL-26`–`CL-29`
  (PBO/CSCV, signal permutation, walk-forward, planted-leak). Verdict-moving;
  needs a shadow design.
- **`CL-111`** / **`CL-112`** — each repairs a CHECK, so each is its own
  cluster and neither may ride along with a build.
- **Read `CL-15`, `CL-76`, `CL-77` BY HAND.** `CL-77` is still unfolded and
  declares TWO rulings; it is the hunt, and it sits directly on top of what
  L09 built.

---

*The record for L09 is addendum **609** and the dated note inside its block —
read both. The note carries the final suite numbers, the two further failures
that were mine, and why the baseline above is not one. The VIEW is never the
record; the addendum is.*

---

## 11. F19 — STATION 1 IS DONE. START AT STATION 5.

*Measured 2026-10-06 by the L09 session, which stopped BEFORE the extraction on
a context judgement. `scripts/measure_loop_main_stages.py`, artifact
`artifacts/measure_loop_main_stages.json`. Re-run it rather than trusting these
figures — the file grows daily.*

**F19 IS THE UNLOCK: 18 waves become 5 once this lands.** Measured, not argued
(`tools/fold_clusters.py --waves` and the simulation in addendum 610).

### The row's figure is wrong, and it moves where the defect is

CL-19 says *"`main()` is 1,496 lines with no separable stages"*.

* `main()` is **777 lines**, 40% of a 1,944-line file.
* It has **NEVER** been 1,496 in the file's recorded history; its maximum is
  today's 777.
* **The FILE was exactly 1,496 lines at commit `7cad574` (2026-09-26).** The
  row took the file's length and attributed it to the function, so the stated
  scale is roughly double the real one.
* **The finding the row does NOT state is the growth rate:** 241 lines
  (2026-08-30) to 777 (2026-10-06) — **+536 lines in 37 days** — while 17 of
  24 clusters queued up behind it. That, not the absolute size, is what
  justifies acting first.

### "No separable stages" is also wrong. There are four, and one boundary matters

```
main() 777
├── SETUP                                     82   args, universe, config, queues, stamp priors
├── while  →  for cls in classes             578   33 statements at the branching level
│   ├── per-INSTRUMENT prologue             ~158   cost route, cost band, series fetch,
│   │                                              truncation, bar floor, staleness,
│   │                                              reference price, labels, gate records,
│   │                                              hand-off rows
│   └── for eff_name, family in EFFECTS      353   THE PER-CELL PIPELINE
└── TEARDOWN                                  64   six try blocks
```

`main()`'s own seams are CLEAN — one statement is 75% of it. **The K18
instance is the sweep body, and the stage boundary that frees the 17 clusters
is PER-INSTRUMENT vs PER-CELL, not setup vs sweep.** The live mean-comparison
screen CL-22 names (`:1689`) sits inside the 353-line inner loop, and so do
most of the queued call sites. A refactor that extracted setup and teardown
would feel like progress and free nobody.

### What the extraction has to thread

**19 locals cross a seam inside the sweep** (and 29 across `main()`'s own
statements) — enumerated in the artifact under
`M1_M3_shape.sweep.cross_seam_locals`. The heavy ones in `main()` are
`run_on`, `hunt`, `classes`, `queues`, `_plan`, `args`, `_trows`. That list IS
the stage signature; K18's definition is *"its stages sharing one frame of
locals"*, so the locals are the defect rather than a side effect of it.

### THE HARD PART, and it is not the extraction

**A refactor must be a provable NO-OP, and this loop writes nine ledgers.**
The honest proof is a before/after run on the same inputs producing
byte-identical writes — not a passing suite, which would not notice a cell
processed in a different order. Budget most of the cluster for that harness,
and note L03's precedent: it consolidated 18 sites and proved the change a
no-op on 84 real combinations before shipping.

Two traps specific to this file:

* `--continuous` changes `cell_run_on` to the DATA's date rather than
  `run_on` (`:1498`). Any stage taking a date must take it as a parameter;
  threading `run_on` where `cell_run_on` was meant is a silent determinism
  break.
* `prod-10` committed `_fx_targeting_rows()` here (`3dfa980`) and `L07` struck
  a redundant tier derivation inside the inner loop. Read addenda 595 and the
  `cost_blocks_for` region before moving anything.

### Why this session stopped here

Station 1 is the non-obvious part and it is complete. The extraction needs the
511 lines read in full, 19 locals threaded, and the no-op harness built — and
this is the one file 17 clusters depend on, so a half-extracted inner loop is
the worst loose end in the programme. Starting it on a nearly-full context
would have risked exactly that. **A fresh window starts at station 5 with the
decomposition already decided.**
