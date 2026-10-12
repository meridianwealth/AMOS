# R-F63 — How fast do we trade? The bar-close-to-fill delay, measured (CL-197)

*2026-10-09, session prod-29. Cluster `F63-EXECUTION-LATENCY-UNMEASURED`, one row: CL-197.*

## 1. The question and the ruling it serves

Hussain ratified the declared-horizon rule in the addendum 665 sitting, with the condition verbatim: *"keep 60
minutes provisionally, applied only at bar sizes of an hour or less and only once the measured bar-close-to-fill
delay is under about 5 minutes; at 15 minutes or more such a cell waits on faster execution"*. In the same breath he
asked: *"how can we measure how fast we trade? have we added that as a fault log?"*. CL-197 is the answer to the
second half. This note answers the first.

## 2. Station 1 — what the row said, and what is true (re-verified 2026-10-09 at HEAD `0087b0a`)

| Row claim | Verified | What is actually true |
|---|---|---|
| "latency_monitor judges latencies handed to it and nothing hands it one" | HELD | Repo-wide grep: `LatencyMonitor(` appears only in its own module and the scenario harnesses |
| "there is no fill kind, so a fill reaches the journal only as `ORDER_STATUS`" | **STRONGER THAN STATED** | `ORDER_STATUS` is declared in `runtime/order_event_log.py` and **written by no code**. A fill never reached the journal at all |
| "`:472` writes `SUBMIT_INTENT` with `ts_origin=market_event.get("ts")`, the signal time, not a named bar-close stamp" | HELD, and sharper | On the live path that `ts` is `time.time()` at the ticker poll (`execution/live_kraken_adapter.py:452`). It is the decision instant. No record anywhere names the BAR a decision acted on |
| "The delay ... is never computed" | **PARTLY FALSE** | `connectors/venue_telemetry.delay_bars` computes fill time minus the AMOS1 tag's `signal_at`, in BARS, from a venue fill history. Nothing the live path writes reaches it, and `signal_at` is the decision time, not a bar close. Not a duplicate: a different source and a different end |
| "0 order events for any venue" | HELD | `data/live/order_events.jsonl` does not exist |
| "the judge's realistic-fill delay" | LOCATED | `testing/t1_paper.py` fills every decision at the next bar's close, `execution_delay_bars=1.0`, a constant nobody measured |
| not in the row | FOUND | `process_symbol` never syncs an entry in flight. A fill reaches the lifecycle only through `reconcile()`'s repair after two disagreeing reads (CL-71), about two minutes at the runner's 12-cycle cadence. So the moment we *notice* a fill is not the moment it *happened*. Only the venue's own fill stamp measures the delay |
| not in the row | MEASURED | Two Kraken market orders, the operator's GBP 10 probe legs (`data/tester/probe_sell_leg.json`, `probe2_sell_leg.json`): `opentm == closetm` to the microsecond in both. The VENUE's accept-to-fill time is 0 s. That speaks for the venue's part only; our send time is on no record for those orders |

The threshold derivation already decomposed the quantity (`artifacts/data_thresholds_2026-10-09/data_thresholds.md`
§3.3): λ is data arrival (vendor publication plus the loop's polling cadence), plus the decision, plus the venue round
trip. Polling dominates, and *"median and p90 are needed per venue"*.

## 3. Sources, graded

| Grade | Source | What it supplies | Read |
|---|---|---|---|
| A | Lo, MacKinlay & Zhang (2002), *Econometric models of limit-order executions*, JFE 65:31–71 | Execution time is a SURVIVAL quantity. Quoted from the abstract: *"hypothetical limit-order executions, constructed either theoretically from first-passage times or empirically from transactions data, are very poor proxies for actual limit-order executions."* So an unfilled order is evidence and must not be dropped | abstract, from source (web.mit.edu/Alo) |
| A | Moallemi & Sağlam (2013), *The cost of latency in high-frequency trading*, Operations Research 61(5):1070–1086 | Latency is *"the delay between a trading decision and the resulting trade execution"*. Its cost rises with σ√Δt against the spread, and it asks whether latency *"also affect[s] long-term investors such as pension funds"* | full text, from source (PDF, pypdf) |
| A | Wilks (1941), distribution-free tolerance limits by order statistics; read through Pál & Makai (2004), arXiv physics/0308086 | *"Wilks [8] was the first who found a satisfactory solution to the problem ... distribution free tolerance limits can be given only by means of order statistics."* The bound needs only continuity, so it holds for whatever shape our delays turn out to have | Wilks CITED AND NOT QUOTED; Pál & Makai from source |
| A | Perold (1988), *The implementation shortfall: paper versus reality*, JPM 14(3) | The delay is priced as the move from the DECISION price to the fill | CITED AND NOT QUOTED (paywalled); it shapes nothing that Frazzini et al. do not also carry |
| A | Frazzini, Israel & Moskowitz, *Trading Costs of Asset Pricing Anomalies* (2012 draft of the 2018 paper), $1tn of AQR live trades | **THE SOURCE THAT ARGUES THE OTHER WAY.** Quoted: *"we assume that the pre-trade moves ... are randomly distributed with expected mean of zero ... or in cases where trading begins almost immediately after portfolio formation, the model price and arrival price are effectively the same."* On their reading the delay's DURATION hardly matters; only its price could | from source (NBER PDF, pypdf) |
| B | Kraken API reference, QueryOrders | `opentm` is *"Unix timestamp of when order was placed"*; `closetm` is *"Unix timestamp of when order was closed"*, with fractional seconds. The venue's own documentation, published by the party that sells the service | from source |
| B | Microsoft, *Support boundary for high-accuracy time* (W32Time) | Windows 10 can hold 1 s, 50 ms or 1 ms accuracy only "under the right operating conditions". So our clock is not trusted unmeasured; the bot's `ClockCheck` measures it against the venue's | CITED AND NOT QUOTED (search summary only); it shapes the decision to keep the headline delay on ONE clock |
| C | The retail rule of thumb, repeated in `latency_monitor.py`'s own docstring, that "a swing strategy tolerates 50–150 ms" | nothing — not leaned on | — |

**Reconciling the counter-source rather than ranking it.** Frazzini et al. are right about THEIR trades: daily
rebalancing whose signals are not about the next hour, executed "almost immediately". The ratified rule concerns the
opposite case, a cell whose edge decays within the hour. There the delay's mean move is NOT zero by construction:
the derivation's d/H rule (grade E) and Moallemi & Sağlam's σ√Δt dependence (A) both say so. So the build measures
both the DURATION, which the rule turns on, and the PRICE of the delay (`drift_bps`, Perold's component), which
decides nothing yet. If the price turns out to average zero on our fills, the counter-source wins on our data, and
that reading is on record to show it.

## 4. What was decided, and why — three self-resolved readings, PROVISIONAL

*Dated note, 2026-10-12:* all three readings below are RATIFIED by Hussain in session (*"prvsional rulings are ratified"*, verbatim; ledger addendum 683). The heading's PROVISIONAL is left as written, as history.

**R-F63-1 — which statistic "measured under about 5 minutes" means.** Adopted: the distribution-free 95% UPPER bound
on the 90th percentile is under 300 s. "15 minutes or more" means the 95% LOWER bound on the median is at or over
900 s. Censored orders count as infinitely slow for the upper bound and at their censoring time for the lower. Both
bounds stay valid; neither flatters the estate. Basis: Wilks (A) for the bound; Lo, MacKinlay & Zhang (A) for
censoring; the derivation's *"median and p90"* for the quantiles. Which quantile gates which claim was chosen a priori
by the harm of each error.

**R-F63-2 — between 5 and 15 minutes the ruled text is silent.** Self-resolved: such a cell is JUDGED AT THE
MEASURED DELAY, waiting neither on finer data nor on execution. Basis: the derivation's pre-registered sweep found
finer data helps no cell once λ ≥ 5 minutes (*"λ ≥ 5: never"*, §3.2), and the retention ruling under addendum 665
uses the same fallback wording, *"judged at our measured delay"*. An UNMEASURED leg reads WAITS_ON_EXECUTION, as the
derivation's own effect line put it (*"WAITING ON EXECUTION while λ is unmeasured or ≥ 15 min"*).

**R-F63-3 — both legs are required.** A sub-hour edge needs the exit in time as well as the entry. The derivation's
cost λ/H applies to each execution. Consequence, stated rather than hidden: the live path sends no exit today
(`live_bot.sync_order_into_lifecycle`: *"it cannot arise while LiveBot submits no exit"*), so EXIT is UNMEASURED by
construction, and the rule reads WAITS_ON_EXECUTION until an exit path exists.

**Not adopted — the point median and point p90 the derivation named.** The simulation in §5 shows why.

## 5. Simulation — `scripts/mc_f63_execution_delay.py`

It runs the REAL `execution_delay.summarise` on synthetic legs: 9 worlds × 6 sample sizes (5 to 250 orders) × 400
repetitions, on fixed seeds 20261009 and 20261010, and two runs are byte-identical. The criteria were pre-registered
in the gate's docstring before the first run.

| World (truth) | n | Adopted bound: reads FAST | Point median: reads FAST | Point p90: reads FAST |
|---|---|---|---|---|
| A_fast (p90 66 s, FAST) | 29 / 60 / 250 | 1.000 / 1.000 / 1.000 | 1.000 | 1.000 |
| A_fast | 5 / 10 | 0.000 (below the 29-order floor) | 1.000 | 1.000 |
| **H_over** (p90 308 s, NOT fast) | 5 / 29 / 60 / 250 | **0.000 / 0.030 / 0.003 / 0.000** | 0.98–1.00 | **0.48 / 0.29 / 0.41 / 0.11** |
| C_tail (15% stall, p90 1,003 s) | 5 / 29 / 120 | 0.000 / 0.003 / 0.000 | 0.98–1.00 | 0.44 / 0.12 / 0.09 |
| D_censor (15% never fill) | 29 / 60 / 250 | 0.010 / 0.000 / 0.000 | 1.000 | 1.000 |
| G_no_close (decision stamp only, true median 30 min) | 29–250 | 0.000 | 0.000 | 0.000 (the plant "lower as exact": **1.000**) |
| **I_under** (median 885 s, NOT slow): reads SLOW | 5–250 | **≤ 0.043** | — | — |
| E_hourly (median 1,809 s, SLOW): reads SLOW | 29 / 60 | 0.863 / 1.000 | — | — |

Verdict: **GREEN, 4 of 4 invariants, 4 of 4 plants RED (4 plants ran), 9 of 9 worlds as designed.**

**The gate's own invariant was break-tested, and it failed the first time.** As first written, every not-fast world
sat far from the line. Even the point p90 passes those at large n, so I1 ("never calls a not-fast world FAST") was
close to vacuous. H_over and I_under were added after the first run, at true p90 ≈ 308 s and true median ≈ 885 s. On
them the adopted bound holds its 5% (worst 3.0% and 4.3%), and the point p90 fails at every n.

**POST HOC, stated as such — world J_degrade.** Wilks assumes one distribution, so a loop that got SLOWER recently is
averaged away by its own fast history. With the newest 8% of orders at the hourly cadence, the pooled bound still
called the present FAST 5.75% of the time at n = 250, rising with n. Reading only the newest quarter brings that to
0.0%. Hence `WINDOW_DAYS = 30` in `report`, chosen a priori: 29 orders at one a day, short enough to drop a month-old
cadence. A shorter window is never wrong, only slower to prove FAST.

## 6. Measured on our own stores, today

`python scripts/measure_execution_delay.py --as-of 2026-10-09`: the journal is ABSENT, with 0 rows and 0 orders. The
declared-horizon rule reads **WAITS_ON_EXECUTION for both Kraken and IBKR, entry and exit UNMEASURED.** The two Kraken
probe legs read venue accept-to-fill 0.0 s, which is the venue's part only.

What that predicts, and how it can be falsified: polling, not the venue, will dominate λ (derivation §3.3). The live
runner polls every 5 s and the tester cycles hourly. Any cell executed from the tester's cadence will read SLOW (world
E_hourly), whatever the venue's speed.

## 7. Checks before adopting (the method's list)

* **Reused holdout** — none. The bound is a coverage statement on fills, with no fitted parameter.
* **Hindsight labels** — the world truths are read on 200,000 independent draws, never from the sample judged.
* **Small N per cell** — this IS the build's subject. FAST is refused below 29 orders, by construction and by
  test, and the n grid starts at 5.
* **Uncounted trials** — counted: one statistic family (point median, point p90, bound) × 9 worlds × 6 sizes. Two
  worlds (H, I) and the J measurement were added after the first run, all stated. No threshold was tuned. 300 s and
  900 s are the ruled values.
* **Cost differences** — the delay's price is reported (`drift_bps`), not netted into any verdict.
* **A settled ruling it re-opens** — none. 5 and 15 minutes are kept verbatim, and R-F63-1..3 read words the ruling
  left open.
* **An existing module it duplicates** — `connectors/venue_telemetry.delay_bars` (a different source and end,
  named in both docstrings) and `latency_monitor` (now fed, not replaced). `effective_age_ticks` remains the place a
  bar-age staleness check belongs. Nothing calls it yet, and wiring a staleness gate is not this row's.

## 8. Limits, stated

* **IBKR fills are UNTIMED on the journal.** The IBKR adapter's sync status carries no execution time. Such a fill
  counts as FILLED (never censored), never as fast, and adds nothing to the lower bound. Only the
  `wait_for_fill` path reads IBKR's `lastExecutionTime_r`.
* **The live tick path carries no bar.** Today's intent rows will record `bar_close: null`, and such an order can
  only ever help prove the estate SLOW. A bar-strategy runner must put `bar_close` on its market event, and the
  field is named on the intent for it.
* **The round-trip monitor is SHADOW.** The 250 ms spike alarm was derived from Kraken's co-located figures and has
  never been measured on this machine's link, so D4-2's send block is not wired.
* **No consumer of the horizon rule exists yet.** `report()["horizon_rule"]` is the reading, and the creation loop
  does not read it. Wiring a reading into a money-path verdict is its own act.

**Agreement:** the three legs agree on the mechanism and disagree on the statistic. The A-grade sources (Wilks;
Lo, MacKinlay & Zhang) say a delay claim from a handful of completed fills is not a measurement. The simulation
measures by how much: the point p90 calls a not-fast world FAST up to 61% of the time, and dropping unfilled orders
calls a censored world FAST every time. Our own stores agree in the only way they can today: with 0 orders, the
honest reading is UNMEASURED, so every sub-hour cell waits on execution, exactly as the ratified rule's condition
implies. The counter-source (Frazzini et al.) disagrees on whether the delay's duration matters at all. That
disagreement is kept open on purpose, by measuring the delay's price beside it.
