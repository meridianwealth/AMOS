# R-CL761 — the silent paper book (F195 / CL-761): research and a parked design

Session A12, worktree wt-A12, 2026-11-19. **Status: RESEARCH ONLY, BUILD NOT LANDED.** Hussain
re-handed A12 to F232 / CL-874 mid-build ("you hand 874 to a session to fix", relayed by
amos-assistant at 14:2xZ), so F195 returns to the pool. Nothing in `adaptive_apex/` or
`scripts/` changed. The design and its first code are parked as plain text under
`research/wip/` (`CL761-paper_book.py.txt`, `CL761-mc_cl761_paper_book.py.txt`). They are not
importable and not wired. The next holder reads this note first.

## Route (R4)

The claim (vault `05-build/open-items.md`, row CL-761): *"A day with zero paper fills across the
whole book, or zero signals, raises no health reading and no alert."*
- Step 1, our own data. The paper book is `data/tester/t1_state.jsonl`, and its per-period
  words are in `data/tester/telemetry.jsonl` (`shape: period`, `exposure`).
- Step 2, the docstrings. `alerts/activity.py` says it *"decides nothing; no decision path
  reads it"*. `health/store_liveness.py` judges a store *"only once it has been seen rewritten
  six times"*. `testing/forward_exposure.py` writes the closed vocabulary ACTIVE, QUIET,
  WAITING, STALE, BLOCKED and STUCK, and nothing that raises reads it (only `activity.py`
  reads `exposure_of`).
- Step 5, the store of what happened. This step answered the claim; the measurements are in
  the next section.

## Measured on this tree

These were measured read-only on the live stores on 2026-11-19, and each figure is derived
from data.
- **A zero-fill day is the book's normal day.** The timing book traded on 17 of 40 period days
  since 2026-10-06: 18 ACTIVE leg-days out of 370 exposed leg-days, a share of 0.049. It runs
  about 12 timing legs on a weekday and 2 at the weekend. A per-day "zero fills" alarm would
  fire on most nights, so the row's literal reading is refuted.
- **Engine-fault words are recorded and read by nothing.**
  - 34 legs read STALE on 2026-10-29 and 16 on 2026-10-31.
  - On those nights `H32.tester.stage3_filling` read "quiet within chance".
  - `tester.loop.A1` read "within measured deadline 1.3" (`data/health/harness_ledger.jsonl`).
  - Every one of those STALE words was the engine's *"no bar has ever reached the engine since
    admission"*, on the HOLD legs admitted on 10-29, whose first bar arrived on 11-02. That is
    an admission transient, not a fault. A fault reading needs an admission grace.
- **Live reading of the parked design on 2026-11-19:**
  - faults: GREEN, QUIET 3.
  - drought: GREEN. The book has gone 35 quiet leg-days and the chance of that is 0.160.
  - Reading the 31,244 period rows took 0.5 s.
- **Replay over all 44 nights:**
  - The drought rule would have filed once, on 2026-10-27, after 64 quiet leg-days (chance
    0.035). The cause of that drought is NOT established.
  - The fault rule would have filed zero times; the admission grace absorbed 10-29 and 10-31.

## Differential

1. **The literal reading: "zero fills today".** Rejected by the measurement above.
2. **Engine faults across the book go unread.** Confirmed: STALE, BLOCKED and STUCK are
   written per leg and raise nothing.
3. **A rule-level drought.** Every leg is QUIET, meaning bars were seen and no trade was given,
   for longer than the book's own rate allows. A broken signal path reads QUIET, so this is the
   only reading that would see one. Confirmed: no reading compares trading against its own
   history.
4. **The loop stops altogether.** Already covered by `tester.loop.A1` and stage 3. Not the gap.

## Gap (R3)

Nothing that raises reads the engine's own period words. Nothing judges the book's trading
against its own measured rate. A book whose legs are faulted, or whose rules have stopped
trading, reads healthy for as long as the loop keeps writing rows.

## Classification

This is a health reading. It detects and decides no trade, and needs no ruling: health-checker
upgrades need none (2026-10-05). It should be AMBER only, as R-12's rule requires for a new
reading, and born in shadow. Whether it PAGES Hussain stays his under the alert rules. No new
number is introduced: the design reuses `forward_exposure.STALE_AFTER_DAYS["default"]` (5),
`loop_stages.QUIET_BOUND` (5%) and `loop_stages.quiet_run_files`.

## Pre-mortem

Assume this fix had failed a month later. The likely reasons:
- (a) Trades cluster by regime, so a healthy cold spell files, and the alarm is learned to be
  ignored.
- (b) At the lowest trade share, a real stop is seen too late to matter. The MC below already
  shows this.
- (c) Admissions read as faults. The grace handles this.
- (d) One leg breaks while its siblings trade. That is book-level blind, a limit stated in the
  design.

## Graded sources (the research leg, 2026-11-19; "other way" rows marked)

| Grade | Claim | Source | Scope |
|---|---|---|---|
| A | The Poisson CUSUM is the standard tool for a shift in a count rate, and lower-sided ARL tables exist | Lucas 1985, Technometrics 27(2):129-144 | Assumes a known rate and independent counts |
| A | For 0/1 days, the Bernoulli CUSUM is equivalent to a geometric run-length CUSUM | Reynolds & Stoumbos 1999, JQT 31(1); Szarka & Woodall 2012 | Known p0, with a head start |
| A | Estimating parameters degrades in-control performance, so a larger Phase I is needed | Jensen, Jones-Farmer, Champ & Woodall 2006, JQT 38(4) | Review; the attribute-chart case is under-studied |
| A | Use a Bayes estimate of p0 when Phase I has zeros | Lee, Wang, Xu, Schuh & Woodall 2013, QREI | Upper-sided chart only. The Laplace share used here is its analogue |
| A | Estimation errors badly affect a CUSUM on autocorrelated counts | Weiß & Testik 2011, IIE Trans 43(11) | INAR(1) counts |
| A/B | OTHER WAY: on zero-heavy counts, a Poisson model sets limits too tight and false alarms rise | BMC Med Inform Decis Mak 2021 (ZIP CUSUM) | Influenza data, unreplicated |
| B | OTHER WAY: pages that come too often are skimmed or ignored | Beyer et al., Google SRE book ch. 6 (Google sells cloud and SRE services) | Web services |
| C | Fault signals that were not designed as alerts went unread (97 emails) | SEC 2013-222, Knight Capital | A single incident |

The sources are graded as the research leg found them, mostly from abstracts and secondary
summaries; none was read in full. Derived, not sourced: for a stop to exactly zero, the lower
Bernoulli CUSUM reduces to the run-length rule `(1-p)^k < bound`. That is
`quiet_run_files`, already in `health/loop_stages.py`.

## Reconciliation

- The code shows the vocabulary exists and has no raising reader.
- The vault (the row) asked for a zero-fill-day reading. The measurement shows the row
  mis-states the failure. This is a stale reading of the intent, not of the code: the row was
  written from the docstrings without the trade rate.
- The research agrees with reusing the run-length rule with a smoothed share. It warns about
  a short history and about clustering, and both are tested below.

## Simulation (the parked gate, one run, seed 20261119, 60 worlds per invariant)

The thresholds were set a priori, before the first run:
- I1, independent healthy books: 1.21 drought onsets per 100 nights against a bound of 3.
  **OK.**
- I2, regime-clustered healthy books: 3.69 against a bound of 6. **OK.**
- I3, books whose rules stop: 80.0% filed within 21 days, against a required 95%.
  **FAIL.** The worlds at a trade share of 0.02 need about 150 quiet leg-days, which is
  about three weeks.
- I4, faults: named 100%, admissions raised 0%, raised at 5 days behind 0%, at 6 days behind
  100%. **OK.**

**The gate's two plants are defective, and neither turns its own invariant red:**
- `--plant-no-grace` swaps `ADMISSION_REASON`, which the gate's own planted world reads too,
  so the admission still matches.
- `--plant-day-share` did not raise I1.

Both must be rebuilt before the gate counts as R-24 evidence.

**Agreement:** the measurement and the research agree that the row's literal per-day reading
is wrong and that the run-length rule with a smoothed share is the right family. The
simulation agrees on false alarms (I1, I2) and on faults (I4). It DISAGREES on detection
power at the lowest trade share (I3, 80%). That is open: either the 21-day expectation is too
strict for a book trading once every few days, or a lower-share book needs a different unit.
The next holder decides that with evidence, not by moving the threshold (R3).

## What the next holder starts from

1. Read `research/wip/CL761-paper_book.py.txt`. It contains the two questions,
   `HC.paper_book.faults` and `HC.paper_book.drought`, the admission grace, and the
   holds-excluded drought over `loop_stages.quiet_run_files`. Restore it to
   `adaptive_apex/health/paper_book.py`.
2. Fix both plants in `research/wip/CL761-mc_cl761_paper_book.py.txt`, then answer I3.
3. Wire the questions in `scripts/run_health_checker.py` beside 6e (`store_liveness`).
4. Add a `Registered` entry in `health/detector_changes.py` with `can_shadow=True`, and name
   the questions in `amos_health_checker_v10.yaml`.
5. Write tests: plant and twin per invariant. Then work through the new-HC-question checklist.
