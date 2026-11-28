# R-CL95/96 — One owner for the development/holdout boundary

*Research, break tests and the build for the third fault-log fold (`L03
CR-BOUNDARY-OWNER`; method: vault `05-build/fault-build-order.md`). Fault rows
CL-95 (the boundary re-derived and recorded nowhere) and CL-96 (the stage
contracts no caller passes), re-verified 2026-10-05. Three legs and an
Agreement line, per I43's pin.*

## 1. The gap, named (R3)

| Row | Where | What it admits today | What it cannot see |
|---|---|---|---|
| CL-95 | *"`loop_background.py:934`, `loop_first_pass.py:231/304`, `loop_kk_queue.py:182`"* | §46.9's boundary computed inline as `int(len(x) * 0.75)`, with no owner and no record | that the copies DISAGREE — nothing compares them, so one convention splitting a different input is invisible |
| CL-96 | `loop_background.py`, `loop_first_pass.py`, `loop_kk_queue.py` | four stage contracts that bind only their own drills: the screen's span, the pilot's reservation, and (after L01/L02) the pilot's positions and the replay path | that the number of unpassed contracts has GROWN — each fold adds one |

**What the system does in the gap's absence:** every judged strategy's window
is decided by whichever copy its code path happens to reach, and when §46.9's
fraction is re-ruled, seventeen of eighteen sites will not notice.

**One mechanism.** Both rows are the same act seen twice: a loop deciding where
development ends. CL-95 is the boundary it computes, CL-96 is what it then
fails to hand the stages that check it. One owner fixes the first and makes the
second one line instead of two.

## 2. Leg 1 — the estate's own record first (R4 step 1), measured 2026-10-05

`scripts/measure_boundary_sites.py` (new; it parses the AST rather than
grepping a literal, so `0.750` or `1 - HOLDOUT_FRACTION` is caught too).
Artifact `artifacts/measure_boundary_sites.json`.

| figure | the rows said | measured today | outcome |
|---|---|---|---|
| files re-deriving the boundary | 3 | **9** | **RESTATED** |
| sites | 4 | **18** | **RESTATED** |
| callers of the one library that owns §46.9's rule | — | `holdout.partition` has **one**, `research/evidence_collector.py`, and it is not a loop | the intent exists and is unreachable |
| stage contracts with a production caller | 2 unpassed | **0 of 4** — `development_bars`, `reservation=`, `in_sample_positions`, `replay_window(` | **LIVE and GROWN** |

**AND THE CLONE IS ALREADY INCONSISTENT, WHICH IS THE WHOLE ARGUMENT.** The
eighteen sites split **five different inputs** — `dated`, `dated_net`,
`dated_gross`, `bars`, `rets` — and use **two spellings of the fraction**:
seventeen hardcode `0.75`, and `run_specifications.py:1432` alone reads
`1.0 - holdout_frac`. `loop_kk_queue.py:317` splits RAW bars where every other
site splits the label-filtered returns, and the two conventions put the same
instrument's boundary **68 bars apart on every one of five instruments** —
exactly 0.25 of the 272 bars dropped before the split (252 warm-up + 20
unlabelled). This is not a style preference. It is one ruled decision with two
live answers, and nothing in the estate compares them.

**A SECOND FINDING, measured on the way: the count rule breaches §46.9's own
floor on real instruments.** The section says *"a contiguous most-recent
holdout of at least 25% of the span"*; the loops split by COUNT. On six real
instruments the count rule delivers, as a share of calendar span:

      AMD 25.0%   SPY 25.0%   009150.KO 25.1%     -- met
      BTC-USD 25.0% (short on one reading of two)
      ISUS 24.3%   MXNZAR 24.1%                   -- SHORT ON BOTH READINGS

**And the trap inside that measurement, which nearly produced a false
finding.** There are two readings of "the holdout's span": from the boundary
row's own date, or from the last development row's. The holdout holds `n − i`
ROWS but only `n − 1 − i` INTERVALS, so on a perfectly gapless 400-day series
the first reading gives 0.248 and the second 0.251. A check built on the first
alone would file a breach against correct behaviour — the same trap
`scripts/mc_pit_replay.py`'s I2 fell into one fold earlier. So both readings
are carried and a breach is claimed only when BOTH are short, which leaves
ISUS and MXNZAR as genuine and the gapless case quiet.

## 3. Leg 2 — the literature, graded, including one source that argues the other way

| Grade | Source | Quote / what it contributes |
|---|---|---|
| A | Juergens, Deissenboeck, Hummel & Wagner, *Do Code Clones Matter?*, ICSE 2009 (PDF read) | *"Code cloning is not only assumed to inflate maintenance costs but also considered defect-prone as inconsistent changes to code duplicates can lead to unexpected behavior."* And on their case study: *"we not only found that inconsistent changes to clones are very frequent but also identified a significant number of faults induced by such changes."* The fault class is named and measured; this estate's instance is realised, not potential |
| **A, AND IT ARGUES THE OTHER WAY** | Kapser & Godfrey, *"Cloning considered harmful" considered harmful: patterns of cloning in software*, Empirical Software Engineering 13:645–692 (2008) | cloning is *"often used as a principled engineering tool"*, and they find as many as **71% of clones have a positive effect on maintainability**. So duplication is not a defect per se, and a consolidation needs a reason beyond tidiness |
| A | Parnas, *On the Criteria To Be Used in Decomposing Systems into Modules*, CACM 1972 | *"Every module … is characterized by its knowledge of a design decision which it hides from all others"*, and the decisions to hide are **those most likely to change**. §46.9's fraction is a ruled decision that changes by governance act — precisely the class |
| B (self-published; the authors sell the book) | Hunt & Thomas, *The Pragmatic Programmer*: *"Every piece of knowledge must have a single, authoritative, unambiguous representation"* | shapes the wording of the fix; decides nothing. The estate's own R-002 is the same finding reached from its own evidence |
| C | blog advocacy for and against DRY | named, not leaned on |
| D | this session's measurements (§2) and simulation (§4) | the facts the design is fitted to |
| E | whether the span reading or the count reading governs §46.9, and therefore whether ISUS's and MXNZAR's windows move | pre-registered, surfaced, NOT taken here |

**THE RECONCILIATION, AND KAPSER & GODFREY DECIDE IT AGAINST THEMSELVES.**
Their defence of cloning rests on clones that evolve INDEPENDENTLY by design —
different platforms, forks, deliberately divergent variants. The test they
imply is whether the copies are expected to change together. §46.9 rules ONE
boundary for the estate, so all eighteen must change together or the estate
judges strategies on different windows; their own criterion therefore places
this clone in the harmful class rather than the 71%. Juergens supplies the
fault class, and here it is not hypothetical: two conventions, 68 bars apart,
today. Parnas supplies the remedy and the reason it is a MODULE and not a
constant: the thing to hide is the decision, because the decision is what will
change.

**Where the three sources disagree, and why.** The vault INTENDED one owner —
`holdout.py` says of itself *"the partition happens once, at the outermost
level"* — the code has eighteen, and the library has a single caller that is
not a loop. The cause is measurable and is neither staleness nor laziness:
`partition`'s contract takes rows carrying `information_anchor` and
`resolved_at`, the evidence corpus's shape, while every loop holds
`[(date, return)]` tuples. **The intent was built for a different caller.**
That explains eighteen clones better than any account of carelessness, and it
dictates the fix: the same rule needs a second entry point in the shape the
callers have, not a scolding.

## 4. Leg 3 — simulation: `scripts/mc_boundary_owner.py` (600 worlds, seed 20261005; `artifacts/mc_boundary_owner.json`)

Dated sequences over four calendar patterns (regular daily, weekday-only,
sparse head with dense tail, random gaps) and thirteen lengths from 4 to
12,000. Six invariants, four plants.

      I1  NO-OP: index == int(len * 0.75) on every world        OK  0 of 300 differ
      I2  both sides partition; an unsplittable length refused   OK
      I3  NO FALSE BREACH on a gapless world                     OK  0 of 67
      I4  a world short on BOTH readings is reported              OK  108 of 108
      I5  unsorted and mixed-key refused; a dateless caller
          makes no span claim                                     OK
      I6  the reservation: one row, idempotent, moved REFUSED     OK

      --plant-round-index     RED  round() for int(): 55 of 300 boundaries MOVE
      --plant-single-reading  RED  57 of 67 gapless worlds falsely breached
      --plant-allow-unsorted  RED  the order refusal gone
      --plant-resize-thin     RED  36 of 300 boundaries moved by widening a
                                   thin window — the overfitting mechanism the
                                   split exists to prevent, in the module that
                                   forbids it

**I1 is the invariant the whole build rests on**, because it is what makes
replacing eighteen live call sites safe: if the owner's arithmetic were not
bit-identical, the consolidation would silently re-judge every past verdict.
Verified twice over — 300 random worlds here, and **84 real (instrument,
family, input) combinations with zero differences** on the cached series.

**Does the simulation miss what the research covers?** Two things, named. It
cannot show that the five different INPUTS are wrong, only that the arithmetic
over each is now one function — the 68-bar divergence is a measurement (§2),
not a world. And Kapser & Godfrey's legitimate-clone case is not simulated
because it is a question about intent, not behaviour; it is answered in §3 by
their own criterion.

## 5. Checked before adopting

* **reused holdout** — none; the boundary is unmoved at every site, proven.
* **hindsight labels** — untouched; the owner reads keys and lengths only.
* **small N per cell** — unchanged by construction (the no-op), and a thin
  holdout is REPORTED in the module's existing words and never resized.
* **uncounted trials** — none; no trial is registered or consumed.
* **cost differences** — none.
* **a settled ruling it re-opens** — **NONE, and this is where the build stops
  short deliberately.** §46.9's fraction is untouched, `HOLDOUT_FRACTION` is
  reused rather than restated, and the two genuinely divergent sites are left
  alone: `loop_kk_queue.py:317`'s raw-bar split and the span-versus-count
  reading both MOVE a boundary, which re-judges history. Both are recorded on
  the register row as the operator's decision rather than folded into a
  consolidation (R3: never change a verdict inside a build authorised to
  remove duplication).
* **an existing module it duplicates** — checked with
  `tools/capability_inventory.py` (`--check holdout_boundary`, `boundary`,
  `partition`): nothing owned this. The new entry points live IN `holdout.py`,
  beside `partition`, sharing `HOLDOUT_FRACTION` and one thin-holdout figure
  (`THIN_HOLDOUT_ROWS`, which the existing method's local default now names
  once). It is the same section read over a second shape, not a second rule.

## 6. What was built, and what is named and not done

**Built** (`adaptive_apex/research/holdout.py`): `boundary_for_dated` — the
loops' entry point to §46.9's rule, bit-identical to what it replaces,
reporting the span fraction on both readings and whether the ruled floor is
met, refusing an empty sequence, an improper fraction, a split that leaves no
development span, an unsorted dated sequence (*"the most recent"* has no
meaning without an order) and a mixed key space; `reserve_dated` — the
boundary AND its I46 reservation record in ONE call, which is what turns
CL-96's *"two lines per caller"* into one; `DatedBoundary` carrying the figures
and the two notes. **Wired: all 18 production sites across 9 files now call
the owner**, and `scripts/measure_boundary_sites.py` reads 0 re-derivations.

**Named, not done, and on the row.** (a) The 68-bar divergence: `loop_kk_queue.py:317`
still splits raw bars, now through the owner, so the inconsistency is in ONE
visible place instead of eighteen. (b) The span-versus-count reading of §46.9,
with ISUS at 24.3% and MXNZAR at 24.1% short on both readings. (c) The other
three stage contracts — the screen's span, the pilot's positions and the replay
path — still have no production caller; `reserve_dated` makes the reservation
half a one-liner but the loops must now call it.

**Agreement:** the three legs agree that this duplication is the harmful kind —
Juergens names the fault class and the estate's instance is realised at 68
bars, Parnas names the remedy as hiding the decision, and Kapser & Godfrey's
own criterion (do the copies change together?) puts a ruled constant squarely
in the harmful class rather than their 71%. The simulation shows the owner is a
no-op at every length and that each plausible deviation from it moves real
boundaries. **Where they disagree is the finding:** the vault intended one
owner and the code has eighteen, and the reason is not carelessness but a
contract built for a different caller — which is why the fix is a second entry
point to one rule rather than an instruction to use the first.
