# R-CL552-CL558 — a reference and a deflator that stopped, and were read as current

*Session adaptive-apex-oneclick-prod-18, 2026-11-04. Cluster F14-VENDOR-FETCH-AND-TIME (F14#8). Rows CL-552 and CL-558, each logged needing no ruling and each with one design choice to record. CL-532, the third small row of this hand, is in its commit message and its test. Grades: A peer-reviewed, B practitioner, D our own measurement, E a priori.*

## 1. Route (R4, in order)

**CL-552, the claim.** `scripts/loop_background.py` `_reference_prices` read `data/cache/kraken_reference_prices.json`, fetched 2026-09-09, with no age check. Step 1, measured on this tree against a fresh public Ticker read, without writing it: 30 instruments carry an identity refusal, 27 of them still on the venue. **12 pass against a fresh reference** (QNT 211.54 against 201.77, where the snapshot had 69.31), **15 stay refused** (ARB, JUP, CYBER at hundreds of times: true collisions). Step 2: `sentinel`'s text names an absent reference as a gap and says nothing of a stale one. Clause (c): the snapshot's hand-run status explains why no refresh exists, not that today's refusals are right. **Survives, and it cuts both ways:** 16 of 600 prices moved 3x or more since the snapshot.

**CL-558, the claim.** `scripts/regime_loop.py`: `live[twin] = live[sym] / _last_usd`, where the leg comes from `artifacts/asset_class_proxies.csv`, last row 2026-08-21, with no producer. The loop's comment explains a one-day lag, not a stopped series: clause (c). Consumers: none in a decision path. **Survives.**

## 2. Check what exists

`aux_feeds.refresh_due` is the sweep-start edge for feeds, and the reference joins it at the same seam. `scripts/cross_asset_loop.py`'s `panel-stalled` row is the shape the deflator's refusal copies.

## 3. Differential

- **CL-552 A: the reference is stale.** Supported: 12 flip on a fresh read.
- **CL-552 B: the tolerance is too tight.** Not supported on these rows: the 15 that stay refused sit far beyond any tolerance, and the 12 that flip are explained by the reference. The 3x is not touched, because it is GATING with its own evidence.
- **CL-558 A: produce UUP.** A real route, a new feed. **B: refuse the twin.** Chosen first because the record is what is wrong today, and refusal is right whether or not a producer ever comes.

## 4. Gap

Missing: an age on the reference and on the deflator. Today a two-month-old price and a wrong coin produce the same row, and half the regime record is a scaled copy read as deflated.

## 5. Classification

CL-552 changes what the gate compares against, so some refused cells may now run. That is a change in a decision path with no new number: a fresh price under the same 3x, and the row was logged needing no ruling. CL-558 stops writing rows no decision reads. **Not a stop.** One provisional each, section 9.

## 6. Pre-mortem

1. **The fetch failed for weeks unseen.** It logs a line each sweep, and every refusal says the age.
2. **A fresh price admitted a wrong coin.** A wrong coin near a current price was already possible near a stale one. Identity is one check, and this does not make it a proof.
3. **The twins never come back.** Nothing produces UUP. Named in LEFTOVERS, not hidden.
4. **A reader choked on the diagnostic row.** `grep` finds no reader of the store outside the loop, and the row carries no `as_of_bar`.

## 7. Research, graded

| Grade | Source | What it gives | How it was used |
|---|---|---|---|
| B | Kraken public REST API, AssetPairs and Ticker, as already used by `scripts/fetch_kraken_reference.py` | A public read with no key | The fetch, unchanged in substance |
| A | Schwenkler, Shah and Yang (already the estate's source in `g4_clock`; `research/R-CL415-sibling-identity.md`) | **Against a level check alone:** two series can agree by level and be different assets; identity is better read on returns | A fresh reference narrows the level check's error and does not make it sufficient. CL-415's sibling reading stands beside it |

No literature decides a refresh cadence here: one day is a priori, matching the feeds beside it, and it costs one public call. The evidence that matters is our own, measured above.

## 8. Reconciliation

The row asks for a standing loop, and the code's existing edge is the sweep start. A new row in `LOOPS` adds a P0 page and a lifecycle for a daily read, so the sweep start was used. **Where they differ:** the fabric's sentinel reads the same snapshot, and it stops aging only while the creation loop sweeps. Today's stop shows that can happen.

## 9. Simulation and break test

No Monte Carlo: nothing is tuned, and the tests plant each case. The measurement above is the check on real rows. `scripts/mc_loop_stage_noop.py` already stubs the reference.

Break test:
- **Reused holdout, uncounted trials:** a cell the old reference refused was never judged, so running it is a first look. Each is a counted trial on arrival.
- **A settled ruling it re-opens:** no. `IDENTITY_MAX_RATIO` and the GATING state are untouched.
- **An existing module it duplicates:** the fetch moved out of the script into `kraken_reference.py`, and the script now calls it.
- **Cost:** one public call a day.
- **A venue returning nothing:** refused, and the old snapshot stands. Tested.

**R-CL552-1, self-resolved, provisional:** a refusal against an old reference still PARKS rather than waits, and says its age. Alternative: wait for a fresh one. Parking is the gate's existing act, and the next look re-reads the reference. **R-CL558-1, self-resolved, provisional:** the 86,670 frozen-bar twin rows are NOT marked or rewritten: the store is an append-only record, and a row's own `as_of_bar` shows what it stood on. Both IN FORCE, AWAITING PRESENTATION.

**What it does that no check requires (R3):** every identity refusal now says its reference's age, and the deflator's refusal names the leg and its last bar, so a later reader can tell a drift from a wrong coin and a refusal from a quiet loop.

**Agreement:** code and measurement agree that the reference was stale, measured on real rows: 12 of 27 flip. The literature cautions that a level check is not an identity check at all, which this does not resolve. The row and the code disagree on where the refresh lives, and that is stated in section 8.
