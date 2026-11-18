# R-CL777: the rule programme's eight short cells, wave 3 (F142, register row L98 CR-RULE-PROGRAMME)

Session A3, worktree wt-A3, begun 2026-11-18 at db40cd4b. RESEARCH ONLY until a pre-registration is committed; no rule
return is read anywhere in this note. Builds on `research/R-CL577-rule-programme.md` (addendum 1100), which is read first
and not repeated.

## Route (R4)

**The claim:** eight (interval, market) cells are short of designed rules and no candidate is open.
FILE `tools/rule_programme.py`, run `owed` on 2026-11-18 at db40cd4b, QUOTE: *"RESEARCH 1d   fx      short by 2; no open
candidate; refused so far: RP-filter"* (and seven lines like it: fx 15m by 1, fx 1h by 2, fx 4h by 2, fx 8h by 2, crypto 4h by
2, crypto 8h by 2, crypto 1d by 1). Step 2 (the owner's own docstring) answers that it is OWED WORK, not a defect: addendum
1100's note says the eight cells *"stay short, and that is on the record as owed work, not hidden"*. Step 6 (the ledger) gives
the route: R-CL577-1 (addendum 1091) puts rule entry with engineering through FIX_DRILL and the admission bar.

## Check what exists

`tools/capability_inventory.py --check` on overreaction, reversal, ibs, nr7, rule_programme (2026-11-18): the bench
(`adaptive_apex/research/rule_bench.py`), the runner (`scripts/run_rule_bench.py`), the library
(`adaptive_apex/research/rule_library.py`) and the reader (`adaptive_apex/research/rule_programme.py`) all exist and are reused
whole. Nothing new is needed to MEASURE a candidate: a candidate is a pure function and a grid entry in `CANDIDATES`.

Three settled facts bound the search, each read at its owner:
- **Seasonality is off FX as a theme**: `adaptive_apex/research/family_scope.py` `OUT_OF_CLASS = {"seasonality": (FX,)}`
  (R-CL576-1). No calendar rule may fill an FX cell.
- **Range input on FX is REFUSED as ratified**: `adaptive_apex/series/range_input.py:202`, *"FX and other markets stay
  refused (addenda 1083, 1085)"*; addendum 1085: *"FX, measured in the same sitting and NOT ruled ... FX stays refused as
  ratified"*. IBS, NR7 and Keltner on FX would re-open a settled ruling (break-test item 6). Out.
- **A one-point grid can never pass gate 1's plateau door** (`rule_library.PAUSED`, CL-614: *"nr7_close's grid has one
  point, so gate 1's plateau door can never evaluate it"*). Every wave-3 candidate carries at least two grid points, each
  with a stated basis.

## Differential

Two readings of why the cells are short, and what separates them:
- **(D1) No one has looked at the remaining structures.** Predicts: some never-benched structure clears every door.
  Evidence for: on FX only trend (`filter_rule`, `filter_fast`) and one clock rule were ever benched; the reversal theme was
  never benched on FX at any speed.
- **(D2) The cells cannot hold a distinct rule at our costs.** Predicts: every distinct candidate fails cost or overlap.
  Evidence for: the crypto sub-day refusals were all cost or phi with the daily form (R-CL577 table).
- **What separates them:** the cost ceiling per cell (measured below) against the trade rate a sourced structure makes,
  and phi against the daily form. A cell where no sourced structure can sit under its ceiling AND off its daily form is D2,
  and is closed with a reopen condition as crypto 15m/1h were; a cell with such a structure is D1, and is benched.

## Gap (R3)

**Missing:** designed rules on eight cells, or a dated closure that says why a cell cannot hold one and what reopens it.
**What the system does today in their absence:** the loops hunt nothing designed on those cells, and `owed` prints eight
RESEARCH lines with no candidate, so the coverage target reads as stalled. **What the build does that no check requires:**
for each cell, either a benched candidate with a recorded verdict or a closure with its measured reason, so that `owed`
reads either a candidate under test or nothing, and a closed cell names the fact that reopens it.

## Classification

Rule entry and settings: engineering's, R-CL577-1. No gate, threshold or bar moves (COST_SHARPE_LIMIT, DUPLICATE_PHI,
MIN_TRADES_PER_YEAR, ADMISSION_BAR and CL-254's 0.05 are read, never changed). Closing a cell is the programme's own act,
done by prod-53 for crypto 15m/1h under the same ruling. No money, order, universe or compliance path. Not parked.

## Pre-mortem

Assume wave 3 failed in a month. (i) A candidate was tuned against the doors until it passed: guarded by committing the
grids and the pre-registration before the first bench run, and by wave 2's rule that a move made after a reading is final.
(ii) Two reversal rules were admitted on one FX cell and are the same bet: the duplicate door (phi 0.40) reads them against
each other only if the first is in the book when the second is benched, so the pre-registration benches them in a stated
order. (iii) A cell was closed on cost when a cheaper venue tier exists: the reopen condition names the round trip. (iv) A
reversal rule was admitted on FX where the literature has it decayed: the counter-source is carried on its hypothesis.

## Own measurement: each cell's cost ceiling (derived from data, live cache read shared, registry as of 2026-11-18)

`COST_SHARPE_LIMIT * vol * sqrt(exposure) / round_trip`: the most trades a year a rule can make and still pass the cost door.
Vol is the median of the four reference series' own close-to-close vol over the bench's tail; the round trip is
`cell_cost.registry_cost` through the bench's own `_round_trip`. No rule's return was read.

| Cell | Median vol | Round trip (bps) | Max trades a year at exposure 0.1 / 0.2 / 0.3 |
|---|---|---|---|
| fx 15m | 0.064 | 12.4 | 16 / 23 / 28 |
| fx 1h | 0.069 | 12.4 | 18 / 25 / 31 |
| fx 4h | 0.081 | 12.4 | 21 / 29 / 36 |
| fx 8h | 0.090 | 12.4 | 23 / 33 / 40 |
| fx 1d | 0.105 | 12.4 | 27 / 38 / 46 |
| crypto 4h | 0.698 | 180 | 12 / 17 / 21 |
| crypto 8h | 0.713 | 180 | 13 / 18 / 22 |
| crypto 1d | 1.021 | 180 | 18 / 25 / 31 |

Read: **FX is not cheap in this estate.** Its registered 12.4 bps round trip against a 6-10% vol puts every FX cell's ceiling
near crypto's. The floor is MIN_TRADES_PER_YEAR = 3. So every short cell has a window of roughly 3 to 20-40 trades a year,
and a sub-day rule must also sit off its daily form (`SUBDAY_SAME_BET_PHI` 0.70 in the runner).

## Research, graded (three passes on 2026-11-18, each read for scope; access stated; quotes as fetched)

| Grade | Source | Access | What it says, quoted | Scope | Used for |
|---|---|---|---|---|---|
| A- | Caporale & Plastun 2020, "Daily abnormal price changes and trading strategies in the FOREX", J. Economic Studies 48(1) 211-222 | full text (HTML, CC BY) | section 3: *"specifically, k = 2"*; abstract: prices *"move in the opposite direction on the following day"*; *"does not incorporate transaction costs"* | EURUSD, USDJPY, USDCAD, AUDUSD, EURJPY, 2008-2018; daily trigger, hourly entries; long-after-fall passes on 2 of 5 pairs (as extracted) | `abnormal_fall_fx` k 2.0, one-day hold |
| A- | Caporale & Plastun 2020, FMPM (crypto) | read for CL-577 | ETH 3.96% a trade after an abnormal fall, no cost | crypto | k 1.5, the admitted form |
| A- | Miralles-Quiros & Miralles-Quiros 2022, J. Applied Economics 25(1) | abstract | *"clear evidence of overreaction after negative shocks"*, *"between 6 and 24 hours after the event"* | BTC, hourly shocks, filter sizes UNVERIFIED | the sub-day crypto event; graded **E** for our use (no cost, no frequency) |
| A- | Kumar 2022, Managerial Finance 48(5) | abstract | *"TOM returns are positive and significantly higher than that of non-TOM returns"* | BTC, ETH, LTC 2015-2021; window UNVERIFIED | turn of the month on crypto 1d (the existing `seasonality`) |
| A- | Vasileiou 2023, IJBAF 13(3) | abstract | names the conventional (-1, 3) window; *"may not always lead to higher profits"* than buy-and-hold | BTC, ETH | the window `seasonality` already uses (d 3) |
| A- | Caporale, Gil-Alana & Plastun 2018, Computational Economics 51(4), **against** | abstract | *"counter-movements after overreactions does not generate profits in the FOREX"* | FX, daily; k UNVERIFIED | carried on the FX hypothesis |
| A- | Zarrabi, Snaith & Coakley 2017, IRFA 49, **against** | abstract | technical FX rules *"are not consistently profitable"* after costs and snooping | six USD crosses, 1994-2014 | why an FX admission promises nothing |
| A- | Ergun 2024, J. Research in Economics, Politics & Finance 9(1), **against** | abstract | turn of the month absent in BTC 2019-2023: *"The remaining cryptocurrencies do not have such an anomaly"* | BTC and three NFT coins | carried on the turn-of-month entry |
| A- | Mueller 2024, FRL 64, **against** | abstract | *"The evidence on seasonality in cryptocurrency returns is not robust"* | BTC and about 500 coins | why the declaration is a look, not a claim |
| B | Quantpedia (sells subscriptions), Bitcoin overnight sessions | page read | the edge *"doesn't offer the same juice as before"* after 2021 | BTC hourly 2015-2024, gross | context only |

No study of IBS or NR4/NR7 on FX was found at any bar size; moot, since FX range is refused as ratified. Every journal source
was read at abstract depth except the JES 2020 paper; the full-text PDFs did not decode in this session.

## Results (bench as pre-registered, d1ade388; records `artifacts/rule_programme_wave3_2026-11-18/bench/`)

Derived from data: the wave-1 reference series, live cache read shared, 2026-11-18. No mean return or Sharpe of a rule read.

| Rule, cell | Trades a year | Cost Sharpe | Excess phi (nearest) | Phi with daily form | Breadth | Verdict |
|---|---|---|---|---|---|---|
| **abnormal_fall_fx, fx 1d** | 7.5 | 0.53 | 0.04 (stretch_reversion) | n/a | **+0.763** | ADMIT |
| **abnormal_fall_fx, fx 8h** | 19.2 | 0.91 | 0.17 (stretch_reversion) | 0.43 | **+0.627** | ADMIT |
| abnormal_fall_fx, fx 4h | 33.8 | 1.37 | 0.23 | 0.39 | n/a | REFUSE_COST |
| abnormal_fall_subday, crypto 8h | 27.4 | 2.42 | 0.17 | 0.53 | n/a | REFUSE_COST |
| abnormal_fall_subday, crypto 4h | 44.2 | 2.94 | 0.22 | 0.34 | n/a | REFUSE_COST |
| abnormal_fall_subday, crypto 1d (daily form only) | 11.1 | 1.07 | 0.05 | n/a | n/a | REFUSE_COST, not a candidate |
| **seasonality, crypto 1d** | 12.0 | 0.59 | 0.02 (rsi_reversion) | n/a | **+0.707** | ADMIT, abnormal_drop now in its book |
| seasonality, fx 1d | 12.0 | 0.33 | 0.02 | n/a | +0.651 | written by the CL-576 path; NOT a candidate (off FX, R-CL576-1) |

The cost ceilings measured before any run predicted every verdict: each refused sub-day rule sits over its cell's ceiling,
and fx 8h's 19.2 trades sits under its 23-33.

**Found by running: CL-840.** Declaring RP-turn-of-month ADMITTED made `tools/rule_programme.py coverage` read crypto 1d as
THIN, *"held seasonality: not hunted: missing from loop_background.KU_HYPS, family_scope"*, while the live
`data/loop_state/bg_failures.jsonl` holds 484 seasonality rows, crypto 1d among them (SOL-USD.CC, LTC-USD.CC, run_on
2026-11-12). Two owners disagreed (R4 clause a). Logged through the door (vault b4524069) and fixed in this cluster:
`wiring_gaps` asks the two programme-only owners (`KU_HYPS`, `F04_FAMILIES`) only of families the programme built.

## Reconciliation

**Code:** the structure is `abnormal_drop`'s, reused whole through a day-unit wrapper; `seasonality` existed and was hunted.
**Ruling:** R-CL577-1 gives entry to engineering; R-CL576-1 keeps seasonality on crypto and off FX; addenda 1083 and 1085 keep
range off FX. **Research:** the FX reversal evidence is split and costless, the sub-day crypto evidence is grade E, and the
turn-of-the-month evidence is split. Where they disagree: the literature does not show a reversal edge on FX after costs,
and the bench admits the rule anyway, because the bench reads distinctness and turnover, never edge. That is the programme's
design (addendum 1100's Reconciliation); the judge decides edge. The 2026-11-06 seasonality ADMIT was read without
`abnormal_drop` in its book; today's reading with it agrees (+0.707 against +0.710).

## Simulation

`scripts/mc_cl777_wave3.py` (R24 literal), seeded random walks, no store read: I1 causal, I2 day units at 1d/8h/4h, I3 the
k-2 event rate, I4 no FX range reader, I5 every cell fits the bench's tail, I6 on the register. GREEN on fixed seeds 20261118
and 777 and fresh 739938 (`gate_seed*.json`). Each plant reads RED on its own invariant: leak (I1-I3), bars (I2), nok (I2, I3),
fxrange (I4), fifteen (I5), noentry (I6). The bench's door simulation (4,000 reps a seed against CL-254's 0.05) is the
second simulation leg, and it cleared on all three admissions.

## Break test (step 14)

- **Reused holdout:** none; no return of a rule read.
- **Hindsight labels:** the grids and the candidate point were committed before the run (d1ade388). k 2.0 was chosen against
  the cost ceilings, a measurement of cost and volatility, never of the rule.
- **Small N per cell:** four reference series per cell. fx 1d's 7.5 trades a year is thin but over the 3.0 floor.
- **Uncounted trials:** no judged look spent; each admission's looks are counted by the door from its first cell.
- **Cost differences:** fx 8h's cost Sharpe 0.91 sits near the 1.0 screen, so a registry move on FX could refuse it. Stated.
- **A settled ruling re-opened:** none. FX range and FX seasonality stay out, and crypto 15m/1h stay closed.
- **An existing module duplicated:** none. The FX rule wraps `r_abnormal_drop`; the turn of the month is the existing family,
  declared, not rebuilt.
- **Dropped:** the sub-day crypto rule and fx 4h, on cost, each refused with a reopen condition.

## Limits

- No rule is shown to earn anything; the judge decides.
- ~~`abnormal_fall_fx` is admitted on the bench but NOT yet wired. Its register entry stays OPEN until
  `rule_programme.wiring_gaps` reads empty for it, which is a separate act.~~ *(Dated 2026-11-18, same session: wired.
  `rule_library.ADMITTED_SCOPE` fx 1d and 8h; `loop_background` EFFECTS, KU_HYPS (window 63 DAYS, 189 bars at 8h,
  stated in the hypothesis), TURNOVER 0.0571 (measured: flips per bar of the candidate, median over EURUSD, USDJPY,
  GBPUSD, CHFZAR, last 6,000 daily bars; 8h reads 0.0492), E_FIELDS, FORM_BASIS; shape `stretch`, theme
  `short_term_reversal`; mechanism `time_series` at mech-v8; `family_admissions.yaml` and `theme_variants.yaml` dated
  entries. `wiring_gaps` reads empty and the register reads ADMITTED. Coverage: fx 1d and 8h THIN, one designed each.)*
- FX 1h and 15m: no source found for any permitted structure; owed RESEARCH.
- Crypto 4h and 8h: every candidate so far is refused on cost or overlap; owed RESEARCH, and closure is the likely next act.
- FX 4h: refused on cost; a second structure would face the same ceiling.

**Agreement:** the measurement and the bench agree exactly: the cost ceilings measured before any run predicted every
refusal and every admission. The bench and the literature DISAGREE on FX: the sources do not show a reversal edge after
costs, and the bench admits the rule as a distinct look, which is all an admission means. The register and the store
disagreed about whether seasonality is hunted; the store was right, and CL-840 fixes the reader.
