# R-CL924 — EVT-013's persistence window DELAYS a fast change instead of deleting it (F248 / CL-924)

Session A1, worktree wt-A1, 2026-11-20. Cluster F248-EVT013-PERSISTENCE-LOSES-CHANGE, one row, CL-924 (logged by A10 from CL-918's step-4 simulation). Tier 3, needs no ruling.

## Route (R4, in order)

**The claim, with its file and quote.** `adaptive_apex/runtime/regime_events.py` `detect`, at 131a3e45:

    supporting = _supporting(observations, new.declared_regime)
    if supporting < min_supporting:
        return None

applied to `prior` and `new` only, where its one windowed caller passes the previous call: `adaptive_apex/scenarios/family_regime_builders.py` `build_rg2_1`, "detect(calls[i - 1], calls[i], observations=calls[:i + 1])".

1. **Our own cached data.** `artifacts/mc_cl918/gate_seed918.json`, `gate_seed20261120.json`, `gate_seed121652.json` (commit 2f0f9d77), H4: change-world detection within 5 days is 100% with the window off and 0% with it on, every seed and every noise level. Reproduced by me on 131a3e45 with five calls in RISK_ON_TREND then five in RISK_OFF_TREND (TV 0.70): no window, one event at bar 5; window on, no event at all.
2. **The failing thing's own docstring.** `detect`: "Given one, the detector counts how many agree with the new regime and REFUSES TO FIRE below `min_supporting`", and "a transition resting on a single observation does not become an event at all." `MIN_SUPPORTING_OBSERVATIONS`: "One observation cannot distinguish a regime change from a single noisy bar: the smallest window in which 'it persisted' is a claim at all is two." The stated purpose is to wait for persistence; nothing in either says a change that DOES persist is to be dropped.
3. **Provenance and scope.** Built 2026-08-21 for RG2-1, whose stressor is a one-bar spike that reverts (`build_rg2_1` docstring). Its scope was the spike; a sustained one-bar step was never in a scored world (the row's own text).
4. **Who consumes the value.** No production consumer (module docstring, "No consumer is required and none is wired"). Windowed callers: `build_rg2_1` (full history) and `scripts/mc_cl918_evt013_noise.py` (last 5 calls). Every other caller passes no window.
5. **The store of what happened.** None: the event is not written by any loop.
6. **The ledger.** No ruling scopes the window to drop sustained changes; CL-918's ask (criterion ratification) is about the threshold, not the window.

Step 2 answers: the docstring's purpose (wait for persistence) and the code's effect (delete what persists) disagree, which by R4 (a) IS the finding.

## Check what exists

`tools/capability_inventory.py --check persistence`: 48 modules, none a regime-event confirmation (`health/finding_persistence.py` counts run days of a health defect). `--check "regime event"`: none. `runtime/liquidity_regime.py`'s `persistence` counter is a debounce on a different signal (named in `regime_exit.py`'s docstring), and is not importable as a general confirmation rule. Nothing duplicated.

## Differential

- **G1, the detector has no memory of the refused change** (locus `regime_events.detect`). Evidence for: the docstring's own rule refuses at one observation and the code compares only successive calls; the reproduction above.
- **G2, the caller passes the wrong prior** (locus `build_rg2_1`): a caller that remembered the last reported call and passed it as `prior` would see the change on bar 2. Evidence against making this the fix: every windowed caller would have to re-implement the same memory, and the window already carries it; the persistence rule and the measure of what it confirms belong to one owner.
- **G3, the persistence count is on the wrong object** (the label, while section 21 says the event is about the distribution). Real, and wider than this row: in world N5 the window does nothing because the label never changes (CL-918 H4). Not this defect: G3 is about what persists; CL-924 is about what happens after it has persisted. Carried as a named limit, not built here.

Separating evidence: under G2 alone, a caller fix would leave `detect` deleting changes for the next windowed caller (mc_cl918 is already a second caller written the same way). G1 is chosen.

## Gap

**Missing:** a confirmation step. When the new regime's trailing run first reaches `min_supporting`, nothing measures the new call against the regime the window last confirmed. **Today, in its absence:** a change completing in one bar is refused on bar 1 and invisible from bar 2, so a consumer wired to EVT-013 with the window on is never told of any fast change.

## Classification

Not money, a venue order, the universe or compliance; no section 51 or 46.3 amendment; no append-only rewrite; no external send; **no new number** (`MIN_SUPPORTING_OBSERVATIONS = 2` and 0.10 are unchanged and no consumer is in a decision path). Builds without a ruling.

## Pre-mortem

Assume this failed in a month. Why?
1. It fires on the reversion from a refused spike (A A B A A reported as B to A). Answered: a run shorter than `min_supporting` is stepped over when finding the regime left; a plant pins it.
2. It double-fires: once from the regime left and again later. Answered: the confirmed measure runs only on the bar the run equals `min_supporting`; pinned (one event over 20 held bars).
3. It loses an event the old rule fired. Answered: where the confirmed measure does not fire, the old pair test runs unchanged; pinned by a property test over 300 random sequences against a frozen copy of the old rule.
4. It raises the false-fire rate at a regime boundary (a flip-flop now reports each confirmed switch). Expected and measured below; this is the price of not deleting changes, and it is reported, not hidden.
5. A short window cannot show the regime left. Stated as a limit, pinned: window 2 fires nothing, window 4 fires.

## Research, graded

A research leg fetched the sources; I hold its quotes, not my own reading, except where marked.

| Grade | Source | Read | Says |
|---|---|---|---|
| B | Bulla, Mergner, Bulla, Sesboüé, Chesneau, MPRA 21154 (2010; J. Asset Management 12, 2011) | full text (the leg); also read in full by A10 for CL-918 | median filter of lag k on predicted states, "The number of state changes reduces by about 50-65%"; "A too high value delays the reaction to regime changes too much". A sustained change appears late; a run shorter than the filter never appears. One author at Quoniam Asset Management; the paper sells nothing |
| B | Hamilton, Econbrowser, his own description of his recession indicator | web summary quoting the page | "When the above strictly real-time index crosses 67%, the economy is declared to be in a recession"; the start date is then dated back to "the first date for which the nonlinear inference ... went above 50%". Announced at confirmation, dated to the regime left. Sells nothing |
| B | Adnan, Izadi, Chen, "Computing Detection Delays in Industrial Alarm Systems", ACC 2011 | full text (the leg) | on-delay: "the alarm is raised if n consecutive samples cross the alarm limit ... if the system goes back to normal operating state during the intermediate states, alarm is not activated". Table I: on-delay 4, false and missed alarm rate 2.63%, expected detection delay 5.04 samples. Izadi was at Matrikon, a vendor of alarm software |
| B | Roda-Salichs et al., arXiv 2509.16177 (2025), CUSUM | web summary, first half | the stopping time is the alarm, and the argmax index "provides a very good guess of where the change actually occurred": alarm late, change dated earlier |
| B | NIST/SEMATECH e-Handbook, CUSUM | web summary | "we can determine the first point that signaled an out-of-control situation" |

No source is A. Not used (not fetched): Page 1954, Lorden 1971, Basseville and Nikiforov 1993, ISA-18.2 and EEMUA 191 own text.

**The source that argues the other way.** Bulla's "delays the reaction ... too much" and Adnan's "using these techniques introduces some delay in raising the alarm"; Adnan's Table I shows the expected delay growing faster than n, because noise resets the run counter. Both are about the COST of confirmation, not a case for dropping a confirmed change. No fetched source shows a confirmation rule that drops a sustained change.

## Reconciliation

- **Code (what runs):** refuses below two and forgets, so it drops sustained fast changes.
- **Vault and ledger (what was ruled):** EVT-013 is PROPOSED (CL-918); the window was built for RG2-1's spike and nothing ruled that a persisting change be dropped.
- **Research:** every confirmation device found delays a sustained change and suppresses a short one; two date the change back to the state left.

They disagree because of an **unbuilt intent**: the 2026-08-21 build implemented the suppression half of a confirmation rule and not the reporting half. The fix reports at confirmation against the regime left (Hamilton's shape), without dating the event back (the event carries both calls, so a reader has the regime left's own time).

## Measured on our stores

Measured on this tree (131a3e45 against the fix), on constructed calls through the shipped `RegimeCall`: one-bar step, window on: 0 events before, 1 event at bar 6 (one bar late) after, prior RISK_ON_TREND, TV 0.70. Spike A B A: 0 and 0. Flip A A A A A B A B B B A A: 0 before; after, events at bar 8 (from the confirmed A run, stepping over the A spike) and bar 11. There is no live EVT-013 store to measure on (Route step 5); the re-score below is the measurement on the shipped estimator.

## Simulation

**Simulation leg:** scripts/mc_cl918_evt013_noise.py

The re-score is CL-918's own pre-registered gate, unchanged, on the fixed `detect`: `scripts/mc_cl918_evt013_noise.py` (blob unchanged since 26207875), run on the build's bytes before they were committed, seeds 918 and 20261120 and one fresh seed, records `artifacts/mc_cl924/rescore_cl918_seed<seed>.json`. It reads the shipped `_distribute` and the shipped `detect`, so it scores the mechanism, not a copy. What it must show (fixed before the run, from the defect's own statement, chosen a priori): change-world detection within 5 days with the window on rises from 0% to at least 95% at every m and seed; H2 (no event below threshold) still passes; the window-off arms are byte-identical to CL-918's records, since nothing without a window changed. Reported, no pass mark: the window-on fire rate in N4 and N5.

**Results.** Seeds 918, 20261120 and fresh 155104 (the run's UTC start time). Records `artifacts/mc_cl924/rescore_cl918_seed918.json`, `rescore_cl918_seed20261120.json`, `rescore_cl918_seed155104.json`. Live PANEL-I2 at 3,985 rows through 2026-11-19 (one row more than CL-918's runs), fit unchanged on its first 2,351 rows.

- **Detection with the window on: 0% before, 100% after**, in all three change worlds (m 0.25, 0.5, 1.0), on all three seeds and at all three thresholds. One event per replication in the change worlds: no extra fire within or after the change.
- **H2 still passes** on every seed (0 events below threshold, 0 support changes); plants OK.
- **The window-off arms are unchanged.** The one extra panel row moves the noise unit d slightly (term_ratio 0.026321 to 0.026345), so CL-918's own records cannot be compared byte for byte. The comparison is made instead on the same panel: `research/measure_cl924_ab_pre_fix.py` runs the same gate with the PRE-FIX `detect` (131a3e45), seed 918, record `artifacts/mc_cl924/ab_pre_fix_seed918.json`. Every window-off arm in every world is identical to the re-score's.
- **The price, reported (seed 918, 0.10 with the window, fires over 49,900 pairs):** N4 5,073 to 7,445 (m 0.25), 11,624 to 13,048 (0.5), 14,364 to 15,162 (1.0); N5 7,473 to 7,473, 17,964 to 18,242, 18,180 to 19,561; N1 to N3 unchanged. At a regime boundary the window now reports each confirmed switch, which it used to lose; the N4 rate with the window (15.0% at m 0.25) stays far under the no-window rate (58.3%).

Every figure here is derived from data (the records named), except the 95% bar, chosen a priori.

**Did it miss a scenario the research covered?** Adnan's case of noise resetting the run counter is N4 and N5 (noise around a boundary), measured above. A serially correlated world is not covered, as in CL-918.

## Break-test before adopting

- Reused holdout: none; no fit, no score is tuned.
- Hindsight labels: none; the truth is the simulated world's own level.
- Small N per cell: 100 replications x 500 days per world per seed (CL-918's design).
- Uncounted trials: one rule built, no variant tried and discarded.
- Cost differences: none computed; no return.
- A settled ruling it re-opens: none. CL-918's ask (ratify 0.10 or not) is untouched; the threshold and `MIN_SUPPORTING_OBSERVATIONS` keep their values.
- An existing module it duplicates: none (Check what exists).

## Triangulation

**Agreement:** the research (every confirmation rule found delays a sustained change and suppresses a short one, and two date the change to the state left), the store (CL-918's records: 0% detection with the window; the re-score: 100%) and the code (the docstring's purpose, waiting for persistence) agree on the fix. **Where they disagree:** the research also prices confirmation as delay and more alarms near a boundary, and the re-score shows that price on our estimator (N4 with the window, 10.2% to 15.0% of days at m 0.25). The build accepts that price because the alternative is deleting real changes; whether the window should be on for a future consumer is that consumer's decision (CL-918, step 3).

## What the mechanism does that the check does not require (R3)

The check (CL-918's H4) only asks that a one-bar change be detected. The mechanism also measures the confirmed change from the regime LEFT, so a change made in two or more small steps is reported with its whole distance (a change of 0.70 TV made as 0.25 then 0.45 reports 0.70), and it steps over unconfirmed spikes when finding that regime, so a reversion from a refused spike stays silent. Neither is asked by H4.

## Limits, named

- A window too short to hold the regime left fires nothing new (pinned). `mc_cl918` passes 5; `build_rg2_1` passes all history.
- The persistence count is on the label (Differential G3): a distribution change with no label change is not delayed at all (N5). Not built here.
- The event is reported `min_supporting - 1` bars late and is not dated back; its `prior` carries the regime left's own time.
