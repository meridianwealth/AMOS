# R-CL97-1: may the neighbour rule ALTER a series a decision reads, and which flags

*Cluster `F18-STATISTICAL-POLICY`, row **CL-97**. Session A2, worktree wt-A2,
2026-12-02, dispatched from batch B-2026-12-02. Builds on
`research/R-F18-statistical-policy.md` (2026-10-07), whose graded sources are
read again here, not re-searched. Measuring script:
`research/measure_cl97_shadow_flags.py`.*

## 1. The question

What CL-97 still owes, read from the record (R2: check for a disposition
before raising a ruling):

- **The policy's FORM is ruled.** Addendum 614 self-resolved it as R-F18-2
  (`config/outlier_policy.yaml`); addendum 1095 RATIFIED *"CL-97's built
  provisionals"* on Hussain's *"accepting all the provisionals as built."*
  This note does not re-open it.
- **The rule runs WATCH-ONLY.** Ledger, the 2026-10-09 sitting, CL-39
  sub-ruling 6, Hussain *"accepted"*: the rule *"runs in watch-only mode,
  flagging every price it judges bad and changing nothing, until evidence
  shows what it catches and whether it ever mistakes a real crash-and-recovery
  for an error; it then returns to him before it may fix data."* The same note:
  *"the HALT class 7 act of letting it alter data a decision reads remains
  owed."*
- **That return is the open ruling, and nobody has made it.** The data gate
  writes `bad_print` as a count (`research/data_gate.py`, *"(watch-only,
  sub-ruling 6)"*) and `seam_repair.watch_prints` says *"WATCH-ONLY ... Nothing
  is altered."*

**The question (R-CL97-1):** on the evidence the sitting asked for, may the
neighbour rule's flags alter the series the creation loop judges, and if so
which flags, and how?

Who consumes the answer: the creation loop's series preparation
(`scripts/loop_background.py` `prepare_instrument`, where CL-941/CL-948's
first-block neutraliser already alters bar 0 under its own provisional), and
through it every daily judgement. Not live orders, not money, not Sharia, not
an ARCH-06 ratification: under the standing rule (ledger 0766b79b) it is built
PROVISIONAL and the live act waits.

**Four-step: step 1 of 4**

## 2. Step 1 — each option broken alone on the stores

**Measured on the live tree, 2026-12-02** (derived from data:
`data/loop_state/bg_data_gate.json`, 4,535 records, run_on that day, and the
`data/cache` files each record names; `research/measure_cl97_shadow_flags.py`).

The shadow record, by interval:

| Interval | Series | Series flagged | Bars flagged |
|---|---|---|---|
| 1d | 1,002 | 67 | 170 |
| 1h | 883 | 75 | 149 |
| 4h | 883 | 28 | 38 |
| 8h | 884 | 10 | 12 |
| 15m | 883 | 287 | 1,258 |

Re-deriving the 1d flags bar by bar at the policy file's values gives the same
170 in 67 series, so the record and the rule agree.

**What the rule catches at 1d** (shape = how much of the jump the next bar
undoes; second reading = the instrument's own 1h file on that day):

| Shape | Bars | 1h agrees | 1h refutes | no 1h |
|---|---|---|---|---|
| one-bar spike, ≥80% undone | 125 | 3 | 25 | 97 |
| partial, 30-80% undone | 9 | | | |
| persists, <30% undone | 28 | | | |
| at the series' edge | 8 | | | |

**Real events it flags as errors — the sitting's own question, answered YES:**

- **NOK.US 2021-01-27**: 4.17 → 5.78 → 4.14 (+0.326, −0.334 in logs), stat
  11.1. The 1h file reads +0.338 that day: the move is in the intraday
  record. This is the January 2021 retail squeeze, a real crash-and-recovery
  in reverse.
- **USDC-USD 2023-03-11**: 0.9995 → 0.9715 → 0.9921, stat 69.6. A stablecoin
  sits so still that any real depeg is many MADs; no 1h reading exists. The
  date is the USDC depeg weekend; it is graded C until a source is read (step
  2), and no option below leans on it.
- **Stablecoins generally** (USDT, USDS, USDQ, USDC, PYUSD, RLUSD, USD1): 24
  of the 170 bars. Their neighbourhood MAD is near zero, so the rule's band is
  near the granularity allowance and real small depegs read as errors.

**What it catches that is not a one-bar error:** multi-bar junk blocks (JUP-USD
2025-06-03..06 at ~650x, APE-USD 2025-04-10..13, SPACE-USD 2022-05-05..06,
ARB-USD 2024-01-05..07, PLAY-USD 2023-12-09..10). The rule flags each bar of
the block; neutralising one bar inside a block leaves the block. And
**NOVO-B.CO** carries an exact doubling (log 0.693) on 2003-04-17,
2004-04-08, 2005-03-24 and 2006-04-13 that persists: an adjustment defect, not
a print, which no one-bar repair touches (routed in step 3).

### The options, each broken alone

| Option | What it alters at 1d | Breaks on |
|---|---|---|
| **O0 WATCH** (today) | nothing | 97+ junk spikes stay in judged series; the record says so and nothing acts |
| **O1 ALTER-ALL** | 170 bars, 67 series | NOK.US 2021-01-27 (1h agrees) and the stablecoin depegs erased: AHM 3(d) broken; block bars neutralised one at a time leave the block |
| **O2 ALTER-SPIKE** (≥80% undone) | 125 bars | still erases NOK.US 2021-01-27 (undone 102%, 1h agrees) and 2 crypto spikes the 1h file confirms |
| **O3 ALTER-REFUTED** (O2 and the 1h file refutes the daily print) | 25 bars (20 crypto, 5 fx) | erases no bar the 1h record confirms, by construction; 97 junk spikes with no 1h reading stay watch-only (recall about 1 in 5); and the 1h file is the same vendor's other product, so it is a second reading, not an independent one |
| **O4 REFUSE** (the gate refuses a flagged series) | 67 series leave the hunt | refuses NOVO-B.CO and every stablecoin for one bar each: a series-level answer to a bar-level defect |

No option survives whole. O3 is the only one that alters nothing the store
itself confirms as real.

**Four-step: step 2 of 4**

## 3. Step 2 — graded sources, full text, at each break

Sources read again from `research/R-F18-statistical-policy.md` §2 (read from
source 2026-10-07, quoted there in full) and five read today by a source
search (2026-12-02; the quotes are the fragments the fetch returned). An
unrefereed preprint sells nothing and is not peer-reviewed: it is graded E,
shapes a pre-registration, and decides nothing.

| Grade | Source | What it says, at which break |
|---|---|---|
| A | Arnott, Harvey & Markowitz (2019), *J. Financial Data Science* 1(1), item 3(d) (SSRN 3275654), read 2026-10-07 | O1, O2: *"In general, no influential observations should be deleted. Assuming the observation is based on valid data, the model should explain all data"*. A rule that alters NOK.US 2021-01-27 alters valid data |
| A | Barndorff-Nielsen, Hansen, Lunde & Shephard (2009), *Econometrics J.* 12(3), Q4 and footnote 8, read 2026-10-07 | the rule itself: *"Delete entries for which the mid-quote deviated by more than 10 mean absolute deviations from a rolling centered median ... of 50 observations"*: DELETE, from ONE series, at tick frequency |
| A | Brownlees & Gallo (2006), *CSDA* 51, Florence WP §3.1, read 2026-10-07 | *"The procedure is inevitably heuristic"*: the source of the rule's own γ says it decides nothing for certain |
| A | Verousis & ap Gwilym (2010), *J. Derivatives & Hedge Funds* 15(4), abstract only, NOT USED | its point that a return-only filter may overscrub is a paraphrase, not a quote |
| E | Cipollini, Cruciani, Gallo, Insana, Otranto & Spagnolo, "VOLARE", arXiv 2602.19732 (unrefereed preprint, read in part) | delete vs replace: *"Observations identified as outliers are set to NaN"*, then *"each outlier is replaced by the mean of the two preceding and two following valid prices"*. Against: *"excessive filtering may remove small but informative price movements."* |
| E | "Entropy and efficiency of the ETF market", arXiv 1609.04199, Appendix C.1 (unrefereed as fetched) | O1, O2, the counter-source: a Brownlees–Gallo filter *"spuriously identifies as outliers some genuine observations"*, at the open and close, on 1-minute ETF bars |
| C | R package `highfrequency`, `rmOutliersQuotes` documentation (rdrr.io) | the package prefers its advanced method because *"it will not incorrectly remove large price jumps"*: an admission, at C, that the Q4-style rule can |
| C | R. Maxwell, Quantpedia (the author directs FirstRate Data, which sells intraday data; Quantpedia sells research subscriptions) | *"over-cleaning is a problem"*; keep the cleaned set apart from the raw. Shapes nothing |
| B | Tick Data Inc., "High Frequency Data Filtering" white paper (Tick Data sells historical tick data and TCA tools), behind a signup, NOT USED | its page says *"Tick Data is phasing out the filter described in this white paper"* |

**At each break:**

- **O1 and O2 erase real moves.** A (AHM 3(d)) says valid data must stay;
  the store (step 1) shows the rule flags valid data (NOK.US, the 1h file
  agreeing). The E and C sources agree that single-series filters flag
  genuine observations. Nothing found argues the other way.
- **O3's second reading has NO source.** Every source found decides from one
  series; the search looked for a second-source gate in cleaning practice and
  found none (an Olsen patent lead returned 403 and is not cited). O3 is our
  own proposal, grade E: it is pre-registered and simulated before it is
  adopted (step 4).
- **Delete, replace or flag.** BNHLS delete (A); VOLARE replaces with the
  mean of two prices each side (E); the estate's precedent (CL-941/CL-948,
  addendum 1419) neutralises in place, keeping the date and recording an
  `outlier_policy.Exclusion`. Deleting a daily bar merges the two returns
  around it and moves every bar-count boundary (CL-941's finding: the holdout
  is cut by count). Replacing in place keeps the count.
- **O4, refusing a series, has no source.** BNHLS delete an entry, not an
  instrument.
- **O0, watch only,** is what Tick Data's retreat from its own filter and the
  over-cleaning warnings would favour, at B and C: they shape, they do not
  decide.

**Four-step: step 3 of 4**

## 4. Step 3 — refine, and the recommendation

**Refinements, each from a break above:**

1. **The replacement value is the PREVIOUS close, not a neighbour mean.**
   VOLARE's mean of two prices each side puts the next two days' prices into
   bar t: a judged rule then trades on a value nobody had on day t, a
   hindsight leak. The previous close says "no new price that day", which is
   what the policy's own live rule does to a suspect print
   (`live: quarantine_until_judged`: a quarantined bar is not acted on).
   The date stays, so the bar count and every count-cut boundary stay
   (CL-941's precedent).
2. **The second reading must refute, not merely be absent.** A bar whose day
   has no 1h reading stays watch-only, however junk it looks. That keeps the
   97 unreadable spikes unaltered: low recall, chosen, because the sitting's
   question was whether the rule ever mistakes a real move, and a bar with
   one reading cannot answer it.
3. **Refute is stated in the record's own units:** the 1h day return (last
   1h close over the previous day's last 1h close) is under HALF the daily
   jump in size, or of the opposite sign. Half is chosen a priori (R1): the
   midpoint between "the 1h file saw the move" and "it saw none"; the gate in
   step 4 measures how much the verdict moves at a third and two thirds.
4. **Shape stays required** (≥80% of the jump undone by the next bar): a
   persisting level is not a print, and the neighbour rule flags each bar of
   a block (JUP, APE, SPACE, ARB, PLAY). Blocks are the seam and first-block
   owners' (`series/seam_repair.py`, `series/first_block.py`), not this rule's.
5. **Scope: daily series the creation loop judges, at its series
   preparation, once.** Intraday intervals stay watch-only: there is no finer
   file to refute them with, and 15m's 1,258 flags sit mostly on thin FX
   crosses, where the 2026-10-07 note found holiday plateaus and rollover
   prints ambiguous.
6. **Every altered bar is an `outlier_policy.Exclusion`** carrying its
   original value and the 1h reading, on the judged row beside CL-941's
   `first_block` record, so a re-judge can undo it.

**Side finding, routed and not built here:** zero-volume holiday bars at a
level far from both neighbours (NOVO-B.CO, 32 bars, 30 at exactly 2x). The
neighbour rule sees 4 of them; no check reads volume. Logged as **CL-1026**
(K04, F03, owner A1) through the door, measured by
`research/measure_cl97_zero_volume_bars.py`.

**The options as refined:**

| Option | What it alters, 1d, live cache | Real moves it alters | What it costs |
|---|---|---|---|
| **A, O3 refined** (spike, the 1h file refutes, previous close, Exclusion recorded) | 25 bars | none the store confirms (by construction) | 97 junk spikes stay; the 1h file is the same vendor's other product |
| **B, O0** (watch only, today) | nothing | none | every junk spike stays in judged series; the sitting's "return to him" never comes |
| **C, O2** (every spike) | 125 bars | NOK.US 2021-01-27 and two crypto spikes the 1h file confirms | breaks AHM 3(d) on the store's own evidence |
| **D, O4** (refuse the series) | 67 series out | n/a | a series answer to a bar defect; no source |

**RECOMMENDATION: A**, PROVISIONAL, built now under the standing rule
(ledger 0766b79b; CL-1025 records the two owners' conflict). It is the only
option that alters a bar the record contradicts and never a bar the record
confirms. It is not O2's recall, and it does not pretend to be: the 97
unreadable spikes are named as a stated limit. **What would overturn it:**
step 4's gate finding that A alters a planted real move, or that its Sharpe
error is not below B's where glitches are planted.

**Four-step: step 4 of 4**

## 5. Step 4 — pre-registration

Written and committed BEFORE the gate exists.

**Simulation leg:** scripts/mc_cl97_1_corroborated_repair.py

**Worlds** (each 40 series of 2,000 daily bars, Student-t(4) returns at
daily sd 0.02, unless named; every series carries a 1h day-return reading
equal to the true day return plus noise of sd 0.1 x the daily sd):

| World | What is planted, per series | What a right rule does |
|---|---|---|
| W1 glitch | 3 one-bar daily glitches, log size U(0.3, 1.5), sign random, reverting next bar; the 1h reading shows the TRUE day | repairs them |
| W2 real | 3 one-bar REAL spike-and-reverts of the same sizes, in the true price, so the 1h reading shows them | alters none |
| W3 replicated | W1's glitches copied into the 1h reading too | alters none (a miss, not harm) |
| W4 uncovered | W1's glitches, with the 1h reading absent for the first 1,000 bars | repairs only the covered half |
| W5 stablecoin | daily sd 0.0005, 3 REAL depegs of log size U(0.02, 0.06) reverting next bar, the 1h reading showing them | alters none |
| W0 clean | nothing planted (the twin) | alters none |

**Options run:** A (flag by `outlier_policy.scan_with_policy` at
`config/outlier_policy.yaml`; one-bar spike, ≥80% undone; 1h refutes at
HALF; previous close), B (watch, nothing altered), C (every flagged one-bar
spike, previous close, no 1h test). A is also run at refute thresholds 1/3
and 2/3 as a REPORTED sensitivity, never a choice.

**Measures:** bars altered that are real (W2, W5) or replicated (W3); share
of W1 glitches repaired; bars altered in W0; the mean |Sharpe error| of a
one-day reversal rule (position = -sign of yesterday's return) against the
same rule on the TRUE series, per world.

**Criteria, fixed now (each with its basis, R1):**

- **C1** A alters **0** bars in W2, W3 and W5, on both seeds. Basis: the
  sitting's question (*"whether it ever mistakes a real crash-and-recovery
  for an error"*); zero because one real move erased is the failure named.
- **C2** A repairs **≥ 90%** of W1's glitches. Chosen a priori: the 1h
  reading refutes every W1 glitch by construction, so a lower share is a
  defect in the rule's shape or flag test, not in the second reading.
- **C3** A's mean |Sharpe error| is **below** B's in W1 and W4. Basis: the
  point of altering at all; equal or worse means do nothing.
- **C4** A alters **0** bars in W0. Basis: the twin; any alteration of a
  clean series is a false repair.
- **Plant, must read RED:** C alters **> 0** bars in W2 or W5 (the store's
  NOK.US case, planted). If C passes C1, the worlds cannot tell A from C and
  the gate is vacuous.

**Seeds:** 20261202 (fixed) and 20261203 (fresh). Two runs on one seed must
be byte-identical. **Adopt A only if C1-C4 hold on both seeds and the plant
reads RED.** Otherwise A is not built and the finding is recorded.

## 6. Step 4 — results

`scripts/mc_cl97_1_corroborated_repair.py`, 40 series per world, run
2026-12-02. **Fixed seed 20261202: GREEN. Fresh seed 20261203: GREEN.** Two
runs on the fixed seed are byte-identical.

| World | A altered / real or replicated / glitches repaired / mean abs Sharpe error | B (watch) | C (every spike) |
|---|---|---|---|
| W0 clean | 0 / 0 / - / 0.000 (both seeds) | 0.000 | 0 altered |
| W1 glitch | 108 / 0 / **90.0%** / 0.058; fresh 114 / 0 / **95.0%** / 0.037 | 0.381; 0.496 | same as A |
| W2 real | **0** / 0; fresh **0** | 0.000 | **103 real altered**; fresh 102 |
| W3 replicated | 0 / 0 / - / 0.350; fresh 0.414 | same as A | 103 altered; fresh 100 |
| W4 uncovered | 53 / 0 / 44.2% / 0.377; fresh 47 / 0 / 39.2% / 0.363 | 0.531; 0.493 | 105, 87.5% / 0.109 |
| W5 stablecoin | **0** / 0; fresh **0** | 0.000 | **120 real altered**; fresh 119 |

- **C1** holds: A alters no real, replicated or stablecoin move on either seed.
- **C2** holds, at the bar on the fixed seed (108 of 120 = 90.0%) and 95.0% on
  the fresh. The glitches missed are the ones the neighbour rule does not
  flag at all (small ones; the 2026-10-07 note's stated ~40% small-glitch
  recall), so no second reading reaches them.
- **C3** holds: A's Sharpe error is about a seventh of B's in W1 and below it
  in W4.
- **C4** holds: W0 untouched.
- **The plant reads RED:** C alters every planted real move and depeg, which
  is the store's NOK.US case reproduced.
- **Sensitivity, reported, not chosen:** A at refute 1/3 and 2/3 gives the
  same counts as at 1/2 on both seeds. In these worlds the 1h reading either
  shows the whole move or none of it, so the threshold never bites; on the
  store it may, and the record carries the 1h reading so it can be measured.

**What the worlds do not cover, stated:** a 1h reading that is itself wrong
in a way that REFUTES a real daily move (it would make A erase a real move).
W3 covers the 1h file copying a glitch, not inventing a flat day. On the
store, of the 25 bars A would alter, each carries its 1h reading in its
Exclusion record, so this can be audited after the fact.

**Scenario coverage against the research:** the 2026-10-07 note's REAL
one-bar overreaction (a valid move, half retraced) fails A's ≥80% shape
test before any second reading, so A cannot erase it; real jumps that
persist fail the same test.

**Agreement:** the three legs agree. The store (step 1) shows single-series
alteration erasing real moves; the A-grade source (AHM 3(d)) forbids it; the
simulation shows A erases none while repairing 90-95% of the glitches a
second reading refutes. They DISAGREE on reach: the worlds give A full 1h
coverage, while on the store only 28 of 125 daily spikes have a 1h reading
at all, so A alters 25 bars there. That gap is the stated limit, not a
reason to widen the rule.

**ADOPTED: A**, built PROVISIONAL (section 7), under R-CL97-1.

## 7. Step 4 — results, re-run on the gate committed alone

The gate first landed together with section 6's results (dec83fed), which the
readiness check refuses. It was recommitted ALONE at 49359ce4 (logic
unchanged, one docstring note) after the pre-registration **593adf9b**, and
both seeds were re-run on that commit, 2026-12-02: **fixed seed 20261202
GREEN, fresh seed 20261203 GREEN**, each output JSON identical to the
section 6 run. Section 6's figures and its **Agreement:** line stand as
written; this section adds only the run on the lone gate commit. ADOPTED: A,
PROVISIONAL.
PROVISIONAL.
## 8. Option A built PROVISIONAL (2026-12-02, A2)

Built under the standing rule (ledger note 0766b79b; CL-1025 records the
dispatcher's contrary label as a fault), claim taken on this READY note.

- `adaptive_apex/series/print_repair.py` (new): `repair(series, policy,
  h1_day_returns)` and `day_returns(hourly)`, at the gate's SHAPE 0.8 and
  REFUTE 0.5 (`tests/test_cl97_print_repair.py` pins that the module's
  numbers are the gate's).
- `scripts/loop_background.py`: `prepare_instrument` runs it on every 1d
  series after the first-block neutraliser and before TRUNCATE, reading the
  1h rows only through `_cached_hourly_rows` (an existing 1h cache file;
  never a fetch); `_PRINT_REPAIR_READINGS` holds the reading and
  `judge_survivor` writes it to the judged row as `print_repair`.
- Plants RED before the wiring (2 of 10 failed: the loop judged the glitch,
  the row carried no reading), GREEN after; the twins (a real spike the 1h
  record shows, no 1h reading, a persisting level, a clean series) GREEN
  throughout. `tests/test_cl941_cl948_first_block.py` still 10 of 10.

**What the mechanism does that the check does not require (R3):** it
records every flag it leaves alone and why (no 1h reading; the 1h record
shows the move; not a one-bar spike), so the watch record the 2026-10-09
sitting asked for keeps growing on the judged rows, and each repaired bar
carries the 1h reading that refuted it, so a wrong refutation can be found
and undone by a re-judge.

**PROVISIONAL, and what Hussain reviews:** R-CL97-1 = A. Its live effect: on
today's cache about 25 daily bars in the judged series change (20 crypto,
5 FX), and every re-judge of those series reads the repaired values; the
fingerprints of those series' judged inputs move.
_PRINT_REPAIR_READINGS = {}  # F18 / CL-97 (R-CL97-1): what `series/print_repair` repaired or only watched, by (symbol, interval) (PROVISIONAL, ledger 0766b79b)
        # F18 / CL-97 (R-CL97-1): the daily bad prints the series had set to
        # the previous close (each with its original value and the 1h day
        # return that refuted it) and the flags left alone, with why.
        # Recorded, never gating. None: the series was not prepared here.
        "print_repair": _PRINT_REPAIR_READINGS.get((inst_key, interval)),
def _cached_hourly_rows(spec: dict, run_on: str) -> list:
    """F18 / CL-97 (R-CL97-1): the instrument's 1h rows ONLY where its 1h
    cache file already exists; [] otherwise. A missing file is never fetched
    here: `get_bars` on a cache miss would call the vendor, and the print
    repair must not spend a request to read a second opinion."""
    from adaptive_apex.data_vendors.market_data import cache_path
    sym = (spec.get("symbol") or "").strip()
    if not sym or not cache_path(sym, "1h").exists():
        return []
    return list(get_bars(spec, interval="1h", fetched_on=run_on))


    # F18 / CL-97, R-CL97-1 (session A2, 2026-12-02; BUILT PROVISIONALLY under
    # ledger note 0766b79b, Hussain reviews after): a daily print the outlier
    # policy's neighbour rule flags, that the next bar undoes, AND that the
    # instrument's own CACHED 1h record refutes, is set to the previous close in
    # place (dates kept); every other flag is only recorded. No 1h file is no
    # refutation, and none is fetched for this. Research and gate:
    # research/R-CL97-1-bad-print-alter.md, scripts/mc_cl97_1_corroborated_repair.py.
    _PRINT_REPAIR_READINGS.pop((sym, hunt_iv), None)
    if hunt_iv == "1d":
        try:
            from adaptive_apex.research.outlier_policy import load_policy as _olp
            from adaptive_apex.series import print_repair as _prep
            _h1 = _prep.day_returns(_cached_hourly_rows(spec, run_on))
            series, _pr_reading = _prep.repair(series, _olp("."), _h1)
            _PRINT_REPAIR_READINGS[(sym, hunt_iv)] = _pr_reading
            if _pr_reading.get("state") == _prep.REPAIRED:
                log(f"  [{sym}|{hunt_iv}] print repair: "
                    f"{len(_pr_reading['repaired'])} refuted print(s) set to the "
                    f"previous close (R-CL97-1)")
        except Exception as exc:                        # noqa: BLE001
            _PRINT_REPAIR_READINGS[(sym, hunt_iv)] = {
                "rule": "print_repair", "state": "NOT_JUDGED",
                "why": f"{type(exc).__name__}: {str(exc)[:160]}"}
            log(f"  [{sym}|{hunt_iv}] print repair not run: "
                f"{type(exc).__name__}: {str(exc)[:120]}")
