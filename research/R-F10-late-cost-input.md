# F10 late rows: query-time freshness, measurement age, and venue tick states

Date: 2026-11-06  
Cluster: `F10-LOOP-COST-INPUT`  
Rows: `CL-529`, `CL-531`, `CL-553`, `CL-561`

This note is a preregistration, not a cost ruling. It changes no schedule,
threshold, fill, strategy verdict, or live-trading state.

## 1. The four gaps, before the build

1. `CL-529` is a reach question, not a request for another alarm. The live
   reader in `adaptive_apex/research/cell_cost.py::open_registration_needs`
   folds creation needs and T2 `ABSENT` refusals. The P1 route in
   `adaptive_apex/alerts/rules.py::t2_verdicts` already pages a T2 refusal,
   while `_shelf_and_needs_lines` names every open registration need in the
   dated digest. A second P1 from `cost_registration_needs` for the same T2
   refusal would duplicate one condition. The build owes a re-verification of
   reach, not another candidate producer.
2. `CL-531` is two joined defects in
   `adaptive_apex/alerts/rules.py::stale_traded_series`: the configured traded
   symbols are bare (`BTC-USD`, `XRP-USD`) while their cache sidecars use the
   vendor suffix `.CC`; and `adaptive_apex/data_vendors/freshness.py::assess`
   ends age at `fetched_on`. A sidecar abandoned after a successful fetch can
   therefore remain "fresh" forever and cannot join the traded universe.
3. `CL-553` is a query-age defect. `latest_measurements` correctly preserves
   the newest row per key, but `drift_vs_registry` judges that row at any later
   check and `_drift_text` omits its measurement date. A daily measurement
   older than one completed daily cadence has not shown the registry equal or
   drifting today. It should be `SKIPPED`, with its date and age visible.
4. `CL-561` is a unit defect in both a recorder and its guard. Exact binary
   bps values treat two one-tick books at different mids as distinct states.
   When every sample carries the venue's price increment, the state is the
   integer number of price ticks between bid and ask. Raw bps remain evidence;
   only the distinct-state count and endpoint guard use ticks.

## 2. Graded research

The grade definitions are the operator's: **A** peer-reviewed and replicated;
**B** practitioner-measured but self-published by a party selling something;
**C** marketing or anecdote; **E** worth preregistering as an experiment.

| Grade | Finding | Source and reconciliation |
|---|---|---|
| A | Freshness is age from generation to the time information is observed, not merely age at the last successful fetch. | Kaul et al., *The Age of Information: Real-Time Status Updating by Multiple Sources*, IEEE Transactions on Information Theory 65(3), 2019, DOI [10.1109/TIT.2018.2871079](https://doi.org/10.1109/TIT.2018.2871079). The metric is peer-reviewed and subsequently reproduced and extended across the AoI literature. It supports passing the report's explicit day into the existing calendar-aware reader. |
| A | The serious counter-case is that age matters at query instants, not continuously when nobody consumes the value. | Chiariotti et al., *Query Age of Information: Freshness in Pull-Based Communication*, IEEE Transactions on Communications 70(3), 2022, DOI [10.1109/TCOMM.2022.3141786](https://doi.org/10.1109/TCOMM.2022.3141786). This argues against a global mutation or wall-clock watcher. It supports aging the row when the alert/digest queries it, using the threaded `day`. |
| A | Binary floating-point encodes most decimal quantities approximately; exact equality can distinguish arithmetic representations rather than domain states. | Goldberg, *What Every Computer Scientist Should Know About Floating-Point Arithmetic*, ACM Computing Surveys 23(1), 1991, DOI [10.1145/103162.103163](https://doi.org/10.1145/103162.103163). The peer-reviewed result is replicated by Python's IEEE-754 implementation and by the estate measurement below. It explains the red, but does not choose a tolerance. |
| B | Kraken defines `price_increment` (formerly `tick_size`) as the minimum price increment for new orders. | Kraken's own [instrument reference](https://docs.kraken.com/exchange/api-reference/spot-websocket-v2/instrument) and [AssetPairs response](https://docs.kraken.com/api-reference/market-data/get-tradable-asset-pairs). This is self-published by a venue selling execution, so it shapes the experiment but is not treated as independent proof of performance. It supplies the domain unit: integer ticks. |
| E | A generic approximate comparison is not a safe substitute for a domain unit because the appropriate tolerance is use-case dependent. | Python's accepted [PEP 485](https://peps.python.org/pep-0485/) explicitly leaves absolute tolerance to the use case and warns that numerical-algorithm checks may require ULP/error analysis. This is a standards proposal, not peer-reviewed replicated evidence, so it is experimental guidance. It is the counterargument to a convenient `isclose` patch. |
| E | The current estate is small but diagnostic: 42 rows have a resolved spread width; 41 raw medians are exact endpoints; the sole mismatch is ETH-USD on 2026-10-29, whose recorded bps map to `[1, 1, 40]` ticks and two states. | Measured on `data/health/per_instrument_cost.jsonl` on 2026-11-06. Only four resolved rows currently carry a tick field, so this cannot support a distributional or performance claim. It is enough to preregister the arithmetic break test and nothing more. |
| E | At query time, the newest 20 fee/spread rows span 2026-09-26 to 2026-11-05, yet the current reader reports 9 EQUAL, 1 DRIFT, 1 ABSENT and 9 UNMEASURED without expiring old claims. | Measured through `latest_measurements` and `drift_vs_registry(..., on="2026-11-06")`. This is the exact CL-553 failure and motivates a planted cadence test; it does not establish that any old fee changed. |
| E | Registration reach already exists: the 2026-11-06 digest names 34 T2-unpriceable instruments and the 34 strategies they block. | Measured through `open_registration_needs` and `_shelf_and_needs_lines`. This includes the old F10 refusals still open for a missing share price. The finding argues against adding a duplicate candidate and for folding CL-529 by re-verification. |

No C-grade source is used.

## 3. Code, vault intent, and research reconciled

The code shows what runs. `freshness.assess` already owns venue calendars and
interval-to-bar conversion, so the missing mechanism is an explicit `as_of`,
not a second freshness module. `venue_fee_measure` already owns the daily
measurement join and check date, so it owns age and `SKIPPED`. `fold_samples`
already owns the sample-state record and receives per-sample `tick_size_bps`,
so it owns tick-state metadata. `alerts.rules` already owns the traded-universe
join and the two non-duplicating registration surfaces.

The vault rows describe intended outcomes: traded cached series must age
against the run day; old venue measurements must stop claiming present drift;
and one venue tick must not become multiple states because the mid moved. The
dated ledger addenda 1066 and 1077 also explain why CL-529's registration and
alerting halves landed at different times. The live reader now proves the
alerting half exists even where a registered per-share schedule still cannot
price without a share price.

The research supplies the missing distinction. AoI says age is evaluated at
use; QAoI narrows that to the digest query and therefore argues against a
continuous global invalidation. Floating-point research explains the false
third state; venue documentation supplies the integer tick unit; PEP 485
argues against inventing a generic tolerance.

**Agreement:** code, vault intent, and the graded sources agree on explicit
query time, existing-owner extensions, and domain units. They disagree only
with the stale implementation assumptions that `fetched_on` remains the check
day and exact bps identity is market-state identity. CL-529 is already covered
by later code and evidence, so changing it would be duplication rather than a
fix.

## 4. Preregistered candidate comparison and break test

The gate will be `scripts/mc_f10_late_inputs.py`, with fixed seeds
`20261106`, `531`, `553`, and `561`, plus an explicit fresh seed. It will run
the real owners on deterministic planted worlds.

### I1 — query-day freshness and alias join

- Healthy: a `.CC` sidecar joins its bare configured traded symbol; age ends
  at the supplied report day; calendar and interval logic remain the existing
  `freshness` implementation.
- RED plant: omit the query day, reproducing the `fetched_on` endpoint.
- RED plant: compare the unnormalised `.CC` spelling to the bare configured
  symbol.
- Refusal: no suffix other than the single vendor suffix `.CC` is removed.

### I2 — daily measurement age

- Healthy: age 0 or 1 calendar day can be judged; age greater than one daily
  cadence is `SKIPPED`; a future-dated row is also `SKIPPED`; every summary
  carries the measurement date or date range.
- RED plant: judge the same old row on its own measurement day, reproducing
  the former present-tense EQUAL/DRIFT.
- The gate changes no registered value and makes no claim that a stale value
  is wrong.

### I3 — tick states, not an arbitrary tolerance

For each world, draw a positive mid, one or more integer spread-tick states,
and small deterministic mid movement; compute the bps and tick-size-bps seen
at each sample. Compare three preregistered candidates:

1. exact bps identity — expected to split equal tick states as the mid moves;
2. generic `isclose` — refused because its tolerance is not supplied by the
   venue and can merge genuinely adjacent states;
3. integer `round(spread_bps / tick_size_bps)` per sample — adopt only if it
   recovers every planted integer state without merging adjacent states.

The production row will retain raw bps samples and record both raw distinct
count and tick-state distinct count. If any sample lacks a positive tick size,
the old raw-state path remains explicit; no tick is fabricated.

### I4 — CL-529 reach without duplication

Run the existing T2 P1 reader and digest registration-needs reader on planted
refusals. Every refused strategy must be present in at least one P1 condition
and in the digest, while `cost_registration_needs` remains creation-origin
only. The negative control removes the digest need and must go RED.

Decision rule: adopt only if all healthy invariants hold on every fixed world,
the fresh seed agrees, every plant is RED, and the existing
`scripts/mc_f10_cost_input.py` plus `scripts/mc_cl491_baseline_reach.py` remain
GREEN.

## 5. Pre-adoption break list

- **Reused holdout:** fixed seeds are for regression; the fresh seed is run
  after the mechanism is frozen. No parameter is tuned to either.
- **Hindsight labels:** labels are explicit report dates, the daily cadence,
  configured aliases, and integer venue ticks—not later prices or outcomes.
- **Small N per cell:** the four tick-tagged live rows support no performance
  claim. The simulated worlds test arithmetic state recovery only.
- **Uncounted trials:** exact bps, generic tolerance, and tick state are the
  complete preregistered candidates. A fourth candidate requires a new note.
- **Cost differences:** no fee, spread, impact, fill, threshold, or schedule
  value changes. If any test observes one, the proposal is dropped.
- **Settled ruling reopened:** none. CL-529 preserves one-condition/one-alert
  behavior and the dated registration route; the other rows are engineering.
- **Existing module duplicated:** none. Each change extends the current owner
  named in section 3.
- **Missed scenarios:** missing/zero tick, changing mid, adjacent tick states,
  all-identical states, stale and future measurement dates, exact and `.CC`
  aliases, equity weekends, and an unrecognised suffix are all planted.

## 6. What this note cannot show

It cannot show that an old fee is wrong, that a current fee is right, that the
four tick-tagged rows describe a population, or that every vendor alias is
interchangeable. It cannot ratify a schedule or a threshold. Those claims are
outside this cluster and remain refused.
