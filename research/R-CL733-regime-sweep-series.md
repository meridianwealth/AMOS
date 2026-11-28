# R-CL733 — the regime-proposal sweep reads a frozen file, so S1-7 cannot be scored

F32-REGIME-LOOPS-NOT-RUNNING / CL-733 (and the schedule half of CL-195). Session A4,
worktree wt-A4, 2026-11-16, researched at 6de01f41. Dispatched in batch B-3d
(Hussain, 2026-11-16: "yes but we need to make s1-7 scorable as well"; the
ruling is ledger note 03c8f3b0).

## Route (R4)

The claim, with its file and quote: `scripts/run_regime_proposals.py` `series_for`
called `scripts/run_specifications.load_prices()`, whose `PRICES` tuple ends with
`REPO / "artifacts" / "crypto_group_a_prices_raw.csv"` (`run_specifications.py:110`);
and `regime_proposals._score` returns `INCONCLUSIVE` with *"{n} bar(s) after the
proposal against a {horizon}-bar horizon; recorded, never scored as a pass"*.

1. Own cached data — **answered it.** `data/cache/` holds `<SYM>-USD_CC_daily.csv`
   for all ten Group A pairs, each fetched 2026-11-16 (sidecar `fetched_on`), ending
   2026-11-15 or 2026-11-16. The row's "nothing refreshes" is true of the
   artifacts file and false of the data layer.
2. The failing thing's own docstring: `run_regime_proposals.py` said *"THE SERIES
   ARE THE LOOP'S OWN TOO, through `scripts/run_specifications.load_prices()`"*: a
   choice to share `regime_loop`'s loader, made when both were fresh.
3. Provenance and scope: `market_data.py`'s docstring, *"THE RULING THIS
   IMPLEMENTS (operator, 2026-08-28, addendum 132): price data on disk is retired
   ... No loop code opens a price file directly any more"*. The sweep (built
   2026-10-09) is loop code and opened one. Clause (a): two owners contradict
   (addendum 132 and the sweep's loader), and that contradiction is the finding.

## Differential

* **G1, the series is frozen** (the row): the loader reads a file nothing writes.
  Evidence for: 0 bars after any of the 4 proposals under the frozen file.
* **G2, the vendor/refresh is down** (nothing fresh exists anywhere). Refuted,
  measured: all ten dailies were fetched today by the tester's `bar_refresh` and
  the creation loop's `prepare_instrument`.
* **G3, the scorer burns a short window** (found while routing): `resolve_due`
  resolves on the CALENDAR tick, and a window with fewer bars than the horizon
  is written `resolved` INCONCLUSIVE, so the claim is spent. Independent of G1:
  with a fresh series it still bites whenever the sweep runs before the cache
  holds yesterday's bar. Separated by the simulation (below): under the frozen
  plant G3's fix alone scores nothing; on fresh series G1's fix alone still burns
  4 to 24 of 40.
* **G4, unscheduled** (CL-195): the sweep has run once (2026-10-09). Necessary,
  not sufficient (the row says so); scheduled here.

## Gap

**Missing:** a read of the sweep's crypto series through the ruled data layer
(addendum 132) with R-TB-4 applied, and a scorer that tells a data gap from an
outcome. **What the system does today in their absence:** it prices the
universe from a file ending 2026-08-25, so every proposal has zero bars after
it; at the horizon tick it writes `resolved` INCONCLUSIVE and the proposal can
never be scored again; and nothing runs the sweep.

## Classification

No money, venue order, universe or compliance change; no §51/§46.3 amendment;
no append-only rewrite; no external send. **No new number in a decision path**:
the proposals are SHADOW at authority A1 and apply nothing. One POLICY moves
(defer a short window rather than resolve it) and it is held provisional,
**R-CL733-1**, for Hussain via amos-assistant. In the delegation interval.

## Pre-mortem

Assume this failed in a month. (a) The cache for one pair stops refreshing (the
tester drops the leg, the creation loop stops visiting it): its proposals sit in
`awaiting_bars` forever. Visible, not silent: the row repeats every sweep and
`series_read` names the pair's `last_trusted`; Rule A's 90-day freshness reads
it as stale. (b) The sweep is never adopted because `loop_background.main` is
held by A3 (F176): the wiring is a later commit of this cluster and the close
waits for it. (c) A vendor revision rewrites history under a proposal; measured
below at zero on the overlap, and the cache keeps a vintage ledger per file.

## Research, graded

| Grade | Source | What it says here |
|---|---|---|
| A | Croushore, D. & Stark, T. (2001), "A real-time data set for macroeconomists", *Journal of Econometrics* 105(1) | **Argues the other way:** a forecast evaluated on a later vintage of the data than the one it was made on can look better or worse for reasons that are not the forecast. Applied: refetching could score a proposal on revised bars. Answered by measurement: 0 revisions above 1e-6 on 35,058 of 35,059 overlapping bars; the one is a forming bar. |
| A | Gneiting, T. & Raftery, A. (2007), "Strictly proper scoring rules, prediction, and estimation", *JASA* 102(477) | A proper score is a function of the forecast and the REALISED outcome. A window with missing bars has no realised outcome; recording it as a scored INCONCLUSIVE conflates a missing observation with an outcome. Supports deferral over burning. |
| B | EODHD's own documentation of crypto `.CC` daily bars (the vendor sells the data) | The daily bar is the UTC day, so the newest bar is forming until 00:00 UTC; R-TB-4's trusted prefix is what keeps it out. |
| E | p_late, the share of sweeps that land before the cache holds yesterday's bar | Unmeasured, because the sweep has never been scheduled. Worth measuring once wired: `awaiting_bars` rows are the measurement. |

Ruled inputs read, not re-derived: R-TB-4 (2026-08-14), addendum 132 (2026-08-28),
the S1-7 ruling (ledger 03c8f3b0, Rule A).

## Reconciliation

* **Code** (what runs): the sweep's loader opens an artifacts file; the data layer
  beside it is current; nothing schedules the sweep.
* **Vault/ledger** (what was ruled): addendum 132 retired price files on disk;
  CL-195 says the sweep must be scheduled; Rule A wants every past-horizon
  proposal resolved and scored on bars after its last input.
* **Research** (what is known): score on realised outcomes (A); beware vintage
  drift (A, the other way).
* **Why they disagreed:** an *unbuilt intent*. Addendum 132 moved loop readers
  to `market_data` on 2026-08-28; the sweep was built on 2026-10-09 by reusing
  `regime_loop`'s loader, which still predates the ruling. `regime_loop.seed_history`
  has the same defect and stays out of scope (LEFTOVER below).

## Own measurement (measured on this tree's live stores, 2026-11-16)

* The frozen file against the cache, per pair: identical on every shared bar
  (0 differences above 1e-6 over 35,059 bars, summed over the ten pairs) **except ETH-USD 2026-08-25, off by
  2.7%**: the frozen file caught that bar while it was still forming, which is
  R-TB-4's fault in the very file the four proposals were fitted beside. The cache
  holds 82 to 87 bars after each pair's frozen last bar.
* `load_series` on the live cache (worktree code, `market_data.CACHE` pointed at the
  live tree): 10 of 10 read state OK, last trusted 2026-11-15, the forming
  2026-11-16 bar excluded on BTC and ETH.
* The real sweep on a scratch copy of the live record: run_on 2026-11-16 raises
  nothing (all four open); a second call that day is skipped. Projected on today's
  bars, run_on 2026-12-11 RESOLVES the XLM and XRP proposals over 82 bars
  (no_change AS_EXPECTED / BETTER_THAN_EXPECTED); under HEAD's loader they would
  have had 0 bars. run_on 2027-02-12 holds BTC and ATOM in `awaiting_bars` (86 and
  82 of 126) instead of burning them.

## Simulation

`scripts/mc_cl733_regime_scorable.py` runs HEAD's seam (git, 6de01f41) and the
fix's seam on the same worlds: 40 proposals per world, horizons 21 or 63, a 2%
refresher outage, p_late in {0, 0.1, 0.3, 0.5} (chosen a priori; E above).

| p_late | head burned of 40 (seeds 20261116 / 20261117 / 99) | fix burned | fix scored, max sweeps after horizon |
|---|---|---|---|
| 0.0 | 1 / 1 / 3 | 0 | 40, 1 |
| 0.1 | 6 / 4 / 5 | 0 | 40, 1 |
| 0.3 | 9 / 10 / 12 | 0 | 40, 1-2 |
| 0.5 | 24 / 22 / 20 | 0 | 40, 1 |

Plant `--plant-frozen`: 0 scored under BOTH policies (head burns 40, fix holds 40
awaiting), so the series is necessary and the deferral alone fixes nothing. I4:
HEAD at p_late 0 with no outage burns 0, so the burn is caused by lateness.
GREEN on the fixed seeds and on fresh seed 99. Scenarios the research covers and
this checks: vintage drift (measured, 0); forming bar (excluded, plant test).

## Break-test before adopting

* Reused holdout: none; the scored window is fixed at the first H bars after
  `last_labelled` whatever day it is resolved on.
* Hindsight labels: deferral cannot choose bars. The window does not move with
  the resolution day, and the labeller is the causal one at the row's own version.
* Small N per cell: unchanged; Rule A's occasion count governs.
* Uncounted trials: a proposal is scored once; `awaiting_bars` rows carry no
  score. The A4 offer is made once, at the first sweep at or past the horizon
  tick, as before (pinned by `tests/test_f59_regime_proposals.py`), and never
  repeated for a deferred proposal, so `refused_by_gate` counts proposals, not
  sweeps. (Corrected the same day: a first draft offered only on resolution,
  and the focused set's f59 test caught it.)
* Cost differences: none (no trade).
* A settled ruling re-opened: Rule A says every proposal past its horizon is
  resolved. A deferred one is not yet, so the reader counts it unresolved, which
  is the truth. F59's "never scored as a pass" still holds. Held **provisional,
  R-CL733-1**, because it changes when a proposal resolves.
* An existing module duplicated: none. The read is `market_data.get_bars` plus
  `trusted_series.trusted_reading`, the creation loop's pair; no second refresher
  is built, since `bar_refresh` and the creation loop keep the cache current.

**Agreement:** the code (a fresh, trusted cache exists beside a frozen file), the
ledger (addendum 132 retired the file; Rule A wants scored past-horizon proposals)
and the research (score realised outcomes only) agree that the sweep must read the
data layer and must not spend a proposal on a missing window. They DISAGREE on one
point: Croushore & Stark warn that refetched data can differ from the vintage a
forecast saw, and our own measurement answers it (0 revisions; the one difference
is a forming bar the frozen file should never have held).

## LEFTOVERS

* **CL-739** (logged through the door into F32, K04): `scripts/regime_loop.py` `seed_history` (and its UUP deflator) still read
  `run_specifications.load_prices()`; the live regime loop seeds from the frozen
  file and stitches an 80+ day gap. Same unbuilt intent, a standing loop.
* **CL-740** (logged through the door into F53, K09, held by amos-assistant): the S1-7 reader (`health/milestone_score.py`) still counts `n_scored` on the
  no-change head; Rule A's reader is its own build (ledger 03c8f3b0).
* **LIMIT, the scheduling wire:** `scripts/loop_background.py::main` is held by A3 (F176) at 2026-11-16 ~21:00Z; the one guarded call to `regime_proposals.sweep_once` lands in a later commit of this cluster, and the close waits for it.

## Dated addition, 2026-11-16 (same session): CL-739 built in this cluster

CL-739 (logged above as a leftover) is in F32 and A4's hand, so it is built here.
**Gap:** `scripts/regime_loop.py` `seed_history` and its per-poll dollar leg read
`run_specifications.load_prices()`; a restart labelled over an 80+ day hole and the
deflated twins were refused for a dollar series frozen at 2026-08-21. **Built:**
`read_daily` / `deflator_series` route both through `regime_proposals.load_series`
(the CL-733 reader), so the loop and the sweep stand on one series; the dollar leg
(`UUP.US`) is re-read once per UTC day and refetched only when its newest bar is
older than yesterday (orchestration, not a decision input); a failed read never
discards a good leg. **Measured on the live cache:** a restart now seeds all ten
pairs to 2026-11-15 (gap 1 day, was about 83). `UUP.US` is not in `data/cache/`
yet, so the loop's first read fetches it once from EODHD. Plant
`tests/test_cl739_regime_loop_seed.py::test_plant_the_seed_no_longer_opens_the_retired_price_files`
is RED on HEAD (two `load_prices()` calls), its twin GREEN. No figure, threshold
or policy moved here (the 5-day deflator age is CL-558's, unchanged), so no
simulation leg is owed for this row; the cluster's is `scripts/mc_cl733_regime_scorable.py`.
The code reaches the running loop only through a release (CL-244); nothing here
restarts it.
