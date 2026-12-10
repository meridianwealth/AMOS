# R-CL1367 — the universe's departure derivation, WIRED into its writer (F314, session A3, 2026-12-10)

Cluster F314-UNIVERSE-DEPARTURE-UNWIRED, row CL-1367, handed by amos-assistant
from batch B-2026-12-10 (Hussain, "yes"). Group-4 judge, build J: *"a planted
delisting in a scratch build records DEPARTED; the 18 names that vanished on
11-20 are recorded per the ruling. Check: catalogue_discovery; the hunt's
universe reads."*

**Simulation leg (planted run):** tests/test_cl1367_departures_wired.py

## Route

The claim, with its file and quote: `scripts/run_prospecting.py` builds each
snapshot with `build_universe_v1(...)` and then called `save_universe(snapshot,
OUT / f"universe_u-{on}.json")` with nothing between them, and
`adaptive_apex/prospecting/universe_graph.py` line 53 reads `status: str =
"listed"`. So every node is written `listed`, and `departures.apply_listing` /
`diff` have no production importer.

- Step 1, our own data: answered. 100 dated snapshots under the live
  `data/prospecting/` (2026-09-01..2026-12-09) hold status `listed` only. The
  pair 2026-11-19 / 2026-11-20 loses 18 nodes and records nothing.
- Step 2, the docstring: `departures.py` says "Status is now DERIVED from the
  venue's own listing". That is true of the module and false of the writer.
- Step 3, provenance: F04 / CP-SURV-1 was closed DONE on 2026-09-26 on a module
  and its tests, with no caller (commit 7cad5741 is the file's only commit).
- R4 (a): CL-481 says it "never fired because no universe member has delisted",
  and CL-1156's dated note says it "cannot fire, because the catalogues it
  reads are not refreshed". The code contradicts both: it could not fire
  whatever the market or the catalogues did. Measured below, the Kraken
  listing the estate refreshes daily already disagrees with 21 nodes.

## Differential

- G1, the writer never derives (the row's reading). Separating evidence: the
  writer's source has no call; a scratch write through the shipped module
  records the 18 and a planted delisting.
- G2, nothing has delisted, so `listed` is merely true (CL-481's reading).
  Refuted on the stores: 21 crypto nodes in the 2026-12-09 snapshot are absent
  from Kraken's own AssetPairs fetched 2026-12-10, in every quote currency
  (`kraken_asset_pairs.json`, `parse_usd_spot_bases` plus a base search).
- G3, the listing catalogues are stale (CL-1156's reading). Partly true and not
  the cause: the US list was fetched 2026-11-06 and the FOREX list 2026-09-09,
  but Kraken's is fresh, and the writer read none of them.

## Gap

What is missing is the call from the universe writer to the derivation, and a
place on the record for departures. What the system does today without them:
every node reads `listed` for ever, and a node that leaves the build vanishes
with no record of when or why.

## Classification

This touches the universe's RECORD, not its membership. `run_prospecting`
keeps the BUILT snapshot for every downstream reading (readings, emission,
pre-screen, targeting). The hunt reads `universe_files.load_universe` (the
YAML merge), not these files, so no instrument the loop looks at moves. One
health reader changes: `health/stage_probers.py` counts `listed` nodes, and it
will see 21 fewer. That is correct for that reader. Whether names a venue
stopped listing should leave the hunt is a universe act. It is NOT built. It
goes to Hussain as an ask through amos-assistant. No new number is introduced,
and no settled ruling is re-opened (F04's pin is applied as written).

## Pre-mortem

Suppose this fails within a month. Five ways it could:
- (1) A listing file goes stale and starts delisting new arrivals. Guarded:
  absence counts only for a name present in the newest snapshot taken on or
  before the listing's fetch date.
- (2) A failed fetch flips delisted names back to listed. Guarded: an unread
  route carries the previous derived status.
- (3) An alias makes a live coin read absent. Checked for all 21: none has any
  Kraken pair in any quote. `KRAKEN_ALIASES` is the one map, and a new alias
  is added there.
- (4) The first reading's date is read as the event date. Guarded: the record
  carries `first_reading` and says "date unknown".
- (5) The live-lane test that pinned the defect goes red. It was retired in the
  same build (see Build).

## Research (graded)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Shumway (1997), "The Delisting Bias in CRSP Data", Journal of Finance 52(1), doi:10.1111/j.1540-6261.1997.tb03818.x | missing delisting records bias measured returns; the delisting must be recorded with its date | for: a departure needs a dated record |
| A | Elton, Gruber and Blake (1996), "Survivor Bias and Mutual Fund Performance", Review of Financial Studies 9(4), doi:10.1093/rfs/9.4.1097 | samples that drop the dead overstate performance | for: retain the dead (P-R19) |
| A | Chan, Jegadeesh and Lakonishok (1995), "Evaluating the performance of value versus glamour stocks: the impact of selection bias", Journal of Financial Economics 38, doi:10.1016/0304-405X(94)00818-K | selection (survivor) bias was too small to explain their result | the other way: the size of the bias depends on the question; recording departures is still the precondition for measuring it |

## Reconciliation

- Code: the module worked, and the writer never called it.
- Vault: F04 is DONE on the module. CL-481 and CL-1156 give causes the code
  refutes. That is a stale document plus an unbuilt intent.
- Research: survivorship correction needs dated departure records and needs
  the dead retained, which is what F04 specified.

The three legs agree on the mechanism. They disagree only on why it never
fired: the vault's two causes are both wrong.

## Own measurement

Derived from data, on a scratch copy of the live stores (the 100 snapshots
before 2026-12-10, the three cached listings, and the live 2026-12-10
snapshot used as the build). The first wired write records:

- 1,187 nodes: 1,166 listed and 21 delisted (crypto, Kraken 2026-12-10).
- 39 departures: the 18 of 2026-11-20 as departures by disappearance (status
  unknown: AUD.US, BRL.US, CAD.US, CHF.US, CNY.US, DFKUY.US, EUR.US,
  EUREUR.FOREX, GBPGBP.FOREX, HKD.US, JPY.US, KVUE.US, MYR.US, SAR.US,
  SEK.US, THB.US, TWD.US, USDUSD.FOREX), and the 21 delisted on their first
  reading.
- The US list (2026-11-06) is 0 of 431 absent. The FOREX list (2026-09-09) is
  0 of 80 absent.

The 18 match CL-1367's own list exactly. They were withdrawn by discovery
(CL-527 / CL-528 refusals: currency cash rows and identity pairs), not
delisted by a venue. `diff` records them as it was ruled to: departures by
disappearance, with that reason.

## Build

- `departures.py`: `route_of`, `read_listing` (Kraken, US and FOREX cache
  files; absent, unreadable or undated reads UNAVAILABLE), `derive`,
  `backfill`, and `write_snapshot` (cumulative `departures`, `listing_basis`,
  `relisted`, and `first_reading` on a route's first read).
- `universe_graph.save` takes `extra`, which cannot replace a core key.
- `run_prospecting` writes through `write_snapshot`.
- `tests/test_universe_departures.py`: the defect pin
  `test_the_live_ledger_has_never_recorded_a_departure`, which predicted its
  own failure once the path ran, is replaced by
  `test_the_live_ledger_holds_only_the_status_vocabulary`. Its lane entry in
  `tests/live_state_tests.json` is renamed to match. Collected: 12 before, 12
  after.

What the mechanism does that the check does not require: the witness-date
guard, the carry on an unread route, the retention after the build drops a
name, the cumulative record backfilled from the whole history, and the
first-reading date caveat.

## Break-test

- Reused holdout: none; nothing is scored.
- Hindsight labels: the backfill applies today's `diff` to past snapshots.
  `diff` reads only the two files and no later information.
- Small N: 18 and 21 are counts, not estimates.
- Uncounted trials: none.
- Cost differences: none.
- Settled ruling re-opened: none, because F04's pin is applied as written.
- Duplicated module: none. The build reuses `listing_reconciliation.reconcile`,
  `kraken_listing_feed.parse_usd_spot_bases`, and the US list format of
  `catalogue_discovery`.

**Agreement:** the planted run (12 tests, all RED on HEAD 0e3112a0 and green
after), the scratch run on the real stores (18 on 2026-11-20, 21 on first
reading) and the row's own measurement agree. They disagree with CL-481's and
CL-1156's stated causes. The open question that remains belongs to Hussain:
should a venue-delisted name leave the hunt?
