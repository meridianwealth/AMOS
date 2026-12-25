# R-CL1369-1: the config-versus-registry cost guard rests on a premise false since 2026-10-26, and cannot fire where it is registered. What should it be, and whose question is the route? The four steps (F316 / CL-1369)

Session A15, worktree wt-A15, 2026-12-25. Dispatched from batch B-2026-12-24a
(Hussain, 2026-12-24: *"so lets tell the dispatcher group B is done and have a batch of 33 approved?"*).
Row CL-1369 (vault `05-build/open-items.md` line 1964), cluster F316-COST-GUARD-PREMISE-STALE.
No ruling on the board's record for CL-1369 (dispatcher, read 2026-12-25).

**Four-step: step 1 of 4**

**Simulation leg:** scripts/mc_cl1369_cost_premise.py (written at step 4, after its pre-registration)

**R2 check, before raising anything.** The row's ruling cell asks *"which Kraken route a crypto
decision is priced on: the USD pair with a GBP/USD conversion (registry, 180) or the GBP pair the
account has traded since 2026-09-03 (no schedule; 160 taker), and whether the guard is then
activated"*. The route half is ALREADY OPEN with Hussain under another name: `MILESTONE_LEDGER.md`
addendum 1654, RULINGS, *"The BTC pilot pair (BTC-USD with its conversion, or BTC-GBP, the pair
traded since 2026-09-03), with the route evidence folded in: open, not yet four-stepped."* and item
12 of the same addendum folded A8's venue evidence into it (*"Fold it into the BTC ruling?" Answer:
"yes"*). So this note does NOT raise the route as a new ruling: it carries the route evidence this
row adds into that open ruling, and asks only what is this row's own (section 3).

## Route (R4, with file and quote)

The defect claim, with its file and quote: `adaptive_apex/runtime/config_resolution.py`
`build_default_conflict_registry` docstring: *"`config/system.yaml:136` carries 160.0, which matches
the CURRENT Kraken schedule (80 bps/side taker from 2026-07-31)"* and *"Running this check active
would therefore fire on every decision dated before 2026-07-31"*; registered with
`registry.register_check("cost_scalar_vs_registry", cost_scalar_vs_registry, active=False)`.

1. **Our own cached data.** The registry and config, run, not read (section 1.1): on 2026-10-26 and
   after, BTC-USD and XRP-USD resolve to BUY 100.0 + SELL_TO_CLOSE 80.0 = 180 against the scalar's
   160. The claim survives step 1.
2. **The failing thing's own docstring.** Quoted above. It states its reason for staying inactive as
   a fact about dates; the fact has been false since 2026-10-26. Not an explanation; it is the defect.
3. **The provenance and its scope.** The 180 is F93's conversion (`cost_registry.py`
   `KRAKEN_FX_PAIR_TAKER_BPS = 20.0`, *"the price of the GBP/USD trade a USD-quoted"* pair's buy
   needs, ruling 920). Its scope is a USD-quoted pair bought from a GBP-holding account. The 160 is
   ruled figure R-COV-9 (`adaptive_apex/health/ruled_figures.py` line 77, *"the round-trip cost basis
   is 160.0 bps"*). Two owners, two scopes, one quantity: clause (a), a contradiction between two
   owners IS the finding.
4. **Who consumes the value.** The config key `costs.round_trip_cost_bps` is read by
   `adaptive_apex/config.py` `get_cost_config` (line 179), whose only callers are the two manual
   research CLIs `adaptive_apex/run_regime_backtest.py` (line 164) and
   `adaptive_apex/research/run_calibration.py` (line 349); by the guard itself (`config_resolution.py`
   line 762); and by R-COV-9's binding. Every other `round_trip_cost_bps` in `adaptive_apex/` is the
   ATTRIBUTE of a registry-built `CostEstimate` (`execution/cost_model.py` line 100), not the config
   key (grep of `\["round_trip_cost_bps"\]`, `get("round_trip_cost_bps"` and
   `costs.round_trip_cost_bps` over `adaptive_apex/ scripts/ tools/`, 2026-12-25). Decision paths
   price on the registry.
5. **The store that records what happened.** The live tree's `data/forward/fills_unattributed.jsonl`
   (14 Kraken fills, section 1.1): since 2026-09-03 every BTC fill is on XXBTZGBP, which has no
   schedule.
6. **The ledger.** Addendum 1654 (above): the route is open with Hussain. No disposition for
   CL-1369 itself.
7. External research: section 2.

**Step that answered: 1 and 4.** And step 4 found what the row did not record (section 1.1, M3): the
guard's only call site, `adaptive_apex/runtime/pipeline.py` line 729,
`conflicts = self.conflict_registry.detect(identity, {})`, passes an EMPTY context, and the guard
returns `None` *"where `context` lacks what it needs rather than guessing"* (its own docstring). So
the guard cannot fire in the pipeline whether registered active or not: "activate it" is a no-op.

## Differential

At least two candidate gaps, and the evidence that separates them:

- **G-a: a stale sentence.** Only the docstring's premise is wrong; the guard is a sound, reachable
  detector waiting for an activation ruling. Predicts: activating it would refuse current USD-pair
  decisions. **Refuted by M3**: activated with the pipeline's own context, it returns `[]`.
- **G-b: a detector that can never run, and a suite that cannot see a premise go stale.** The guard
  is unreachable at its only call site (empty context), and every test that pins the relation pins
  it at a FIXED date (`tests/test_cost_registry_pipeline_integration.py` `_CURRENT_TS =
  "2026-08-05T08:00:00Z"`; `tests/test_rule_conflict_registry.py` June 15 and August 13), so a
  supersession after that date changes the truth while the suite stays green. Predicts: M3's `[]`,
  and 103/103 green on the three cost suites while the premise is false (the row's own run).
  **Matches.**
- **G-c: a route question, not a code defect.** The 160 is RIGHT for the route the account takes
  (XXBTZGBP fills at 80/80 taker, M4) and the registry's 180 prices a route the account has not taken
  since 2026-07-31; the disagreement is a symptom of the open BTC pilot pair ruling. Predicts: no code
  change makes the two sources agree without choosing a route. **Also matches**, and it is not
  separable from G-b by evidence: both hold. G-b is the code's; G-c is Hussain's (addendum 1654).

## Gap

**Named before any build (R3).** What is missing: a disagreement between the estate's two cost
sources at the CURRENT date has no detector that runs anywhere. What the system does today in its
absence: the guard is registered inactive and, at its one call site, is handed no context, so it is
inert twice over; the tests pin "current" to 2026-08-05, so the conversion of 2026-10-26 made the
premise false without a red; a manual backtest at the scalar's 160 is 20 bps a round trip more
permissive than the registry's USD route, and the route the account actually trades (BTC-GBP)
cannot be priced by the registry at all (`CostScheduleAbsent`).

## Classification

Against the delegation interval (drill step 6) and the kept kinds (ledger 0766b79b):

- **Activating the guard as a REFUSAL** (any option that makes a cost disagreement stop a decision)
  changes live orders or money: STOP, Hussain's. It is also the second half of the row's own ruling.
- **Choosing the route** a crypto decision is priced on (BTC-USD with conversion, or BTC-GBP), or
  registering a BTC-GBP schedule: a NEW NUMBER in a decision path and the open BTC pilot pair ruling
  (addendum 1654): Hussain's, already with him.
- **Moving the scalar** off 160: re-opens ruled figure R-COV-9. Not this row's to do.
- **Correcting the stale premise, and giving the suite a detector of a premise gone stale,** with
  nothing refusing and no figure moved: none of the kinds. But the cluster's row reads as a kept
  kind by words (`provisional_build.kept_reading`, *"live orders or money (notional)"*, recorded in
  `research/data/R-CL1550/kept_flip_5d66ecbf.json`), and its ruling cell is in substance the route
  and activation question above, so the cluster WAITS for Hussain after these four steps, as F293
  did. Nothing is built before his word.

## Pre-mortem

"Assume this fix failed in a month: why?"

1. The detector fires on every commit that adds any schedule, people learn to update the pin
   mechanically, and it stops being read (alarm fatigue): the detector must fire on an UNDECLARED
   disagreement only, and a declaration must carry its reason and the route it prices.
2. The pin is computed from "today" and the suite becomes date-dependent, reddening on a calendar
   day with no commit (S8 forbids the wall clock in a decision path; a test that reads it is
   non-deterministic). The as-of date must come from the registry's own newest effective date.
3. The guard is wired into the pipeline with a fabricated size or account class and starts refusing
   or reporting on a figure nobody chose (its own docstring's warning).
4. The route ruling lands BTC-GBP, the registry gains a schedule, and the detector, keyed to USD
   pairs only, compares the scalar against the wrong pair: the detector must name the route the
   scalar prices, not assume one.
5. A successor reads "the guard is inactive by ruling" and never learns it was also unreachable.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores show (measured on this tree, read-only; `research/data/R-CL1369/measure_guard.py` and `.txt`)

Run 2026-12-25 against the live tree's `config/system.yaml` (scalar 160.0) and
`build_default_registry()`, retail_spot, size USD 25 (the pilot size the row used):

| pair | 06-01 | 07-30 | 08-05 | 09-03 | 10-25 | 10-26 | 12-10 | 12-25 |
|---|---|---|---|---|---|---|---|---|
| BTC-USD legs (BUY, SELL) | 40, 40 | 40, 40 | 80, 80 | 80, 80 | 80, 80 | 100, 80 | 100, 80 | 100, 80 |
| BTC-USD guard fires | yes | yes | no | no | no | **yes** | **yes** | **yes** |
| XRP-USD legs | absent | absent | absent | absent | 80, 80 | 100, 80 | 100, 80 | 100, 80 |
| XRP-USD guard fires | no | no | no | no | no | **yes** | **yes** | **yes** |
| BTC-GBP legs | absent | absent | absent | absent | absent | absent | absent | absent |

- **M1.** The premise *"matches the CURRENT Kraken schedule"* was true 2026-07-31 to 2026-10-25 and
  has been false since 2026-10-26, for both registered USD pairs (derived from data: the registry
  and config above).
- **M2.** The tests that pin the relation pin it at fixed dates: 2026-08-05
  (`test_cost_registry_pipeline_integration.py` `_CURRENT_TS`), 2026-06-15 and 2026-08-13
  (`test_rule_conflict_registry.py`). Each is still true OF ITS DATE, so none can go red when a later
  schedule supersedes.
- **M3.** The pipeline's only call, `detect(identity, {})`: with the guard forced ACTIVE in a copy of
  the default registry, `detect(identity, {})` returns `[]`. Active or not, it cannot fire there.
- **M4.** The 14 held fills, by date and pair, with the fee the venue charged (bps of notional):
  2026-05-31 USDT/USD sell 20; 06-01 BTC/USD buy 40, sell 40; 06-06 XLM/GBP buy 40, sell 25;
  07-31 BTC/USD buy 80, sell 80; **09-03 BTC/GBP buy 80, sell 80, buy 80, sell 80; 11-20 BTC/GBP buy
  40, sell 40, sell 40** (the post-only probe fills, maker). Since 2026-09-03 every BTC fill is on
  the GBP pair; no fill since 2026-07-31 is on a USD pair. Notionals 0.94 to 19.69.
- **M5.** The config key's readers (Route step 4): two manual CLIs, the guard, R-COV-9. No decision
  path reads it.

### 1.2 The options, each broken alone

| | Option | Broken on our stores |
|---|---|---|
| O0 | Leave it (inactive, stale premise, fixed-date pins) | M1+M2: the premise is false and nothing can say so; the next supersession is as silent as this one was. The successor reads a false sentence as the reason (pre-mortem 5). |
| O1 | Activate it, as the row's ruling cell offers | M3: a no-op. The pipeline gives it no context, so activation changes nothing and would read as a control that exists. |
| O2 | Wire the pipeline's context into it AND activate (refuse on disagreement) | M1: refuses every BTC-USD and XRP-USD decision from 2026-10-26 on. M5: those decisions are priced on the REGISTRY, so a decision whose own cost is right is refused because an unread scalar is stale. Money; kept. Its size input at the config step does not exist yet (sizing runs later): a size would have to be invented (pre-mortem 3). |
| O3 | Move the scalar to 180 so the two agree | Re-opens R-COV-9 (a settled ruling). M4: 180 prices a route the account has not traded since 2026-07-31; for the route it does trade, 160 is the venue's own taker figure. Chooses the route by the back door. |
| O4 | Register a BTC-GBP schedule from M4 (80 taker, 40 maker) | A new number in a decision path, and the open BTC pilot pair ruling (addendum 1654). Hussain's. The evidence for it is real (7 fills) and goes to that ruling. |
| O5 | Retire the guard and the scalar (one source, nothing to disagree) | M5: the two CLIs and R-COV-9 read the scalar; retiring it rewrites two research tools and a ruled figure in one act. The guard is the one detector of R-002's shape (two cost sources); retiring it removes the detector rather than mending it. |
| O6 | Correct the premise text only (a dated note on the docstring and tests) | M2: true today, false at the next supersession, and nothing notices; that is the check, not the gap (R3). |
| O7 | A premise detector in the SUITE: run the guard, for every registered Kraken crypto pair, at the registry's OWN newest effective date (no clock), and fail on any disagreement not DECLARED with its reason and the route the scalar prices; correct the premise text; record in the guard's docstring that its pipeline registration is unreachable | M1: it would have gone red at the commit that registered the 2026-10-26 conversion. M3: changes nothing in the pipeline, refuses nothing. Breaks: a declaration list is a place to park a disagreement forever (pre-mortem 1); it only sees schedules registered in code, so a config change is caught only if the config is the live one the test reads. |

### 1.3 Open questions the stores cannot answer

Three questions the stores cannot answer: (i) is a disabled-and-unreachable control a recognised
hazard, and is the cure removal or making it run (O1, O5, O7)? (ii) should a cross-source check
refuse or report, and what does a check that fires on every event do to the people reading it (O2,
O7's declaration)? (iii) does the venue publish the same fee for BTC/GBP and BTC/USD, and a fee for
the GBP/USD conversion (O3, O4, the route evidence for addendum 1654)?
