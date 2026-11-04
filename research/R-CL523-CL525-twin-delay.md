# R-CL523-CL525 — the paper twin's fill delay in seconds, and the decision stamp it is measured from

*Session adaptive-apex-oneclick-prod-49, 2026-11-04, F16-PAPER-AND-FORWARD-EVIDENCE#4 (rows CL-523 and CL-525, handed by Hussain at this terminal and recorded by amos-assistant). Codebase readings at HEAD 87d58a96. Every figure names its basis (R1).*

## 1. Route (R4, in order)

1. **Our own data.** All 58 `trade` rows in `data/tester/telemetry.jsonl` carry `execution_delay_bars` 1.0, route `paper-pessimistic-v1`, and `decided_on` equal to `fills[0].date` (measured 2026-11-04, this session, a full read of the store: 58 of 58 each). `data/tester/registry.jsonl` holds 49 rows: 46 `1d` and 3 with no interval, so no sub-day holder has been stepped and CL-523 is latent.
2. **The failing thing's own docstring.** `adaptive_apex/testing/t1_paper.py` pessimism 1: *"One bar of delay, always. A signal computed at bar t's close executes at bar t+1's close"*, and at the stale check *"THE COUNT IS IN BARS, AND THE SERIES DEFINES WHAT A BAR IS"*. The docstring states bars, which is true; it never states seconds, which is where the claim *"the engine may never grant a better fill"* fails.
3. **The provenance and its scope.** `fill_convention.DELAY_BOUNDS` (R-CL517-2, addendum 1057): ibkr 3,660 s, kraken 3,600 s, *"the live loop's measured poll interval 3,600 s plus"* an accept-to-fill. Scope: a SUB-DAY decision of the creation judge. R-CL476-1 (addendum 1019) kept the twin *"at T-R1"* and did not apply the bound to it.
4. **Who consumes the value.** The twin's equity feeds `running_score_record` (T1's score), the forward judge, `evidence_sizing` and T2's promotion. Each trade row's `decided_on` is read by `scripts/t2_live_run.py` (`_paper_fills_bps`, `_paper_fill_qtys` filter on it against `evidence_since`; the flat-fee dates), `adaptive_apex/testing/forward_intake.py` (the window's end), `scripts/mc_f95_paper_fx_notional.py` (the charge's date) and `scripts/mc_pit_replay.py` (the close at the fill). **Every one reads it as the FILL date**, read in code 2026-11-04. The row's "nineteen readers" count every `decided_on` in the tree. The rest belong to verdict and batch rows, a different field of the same name.
5. **The store of what happened.** No live order exists (`execution_delay.json` reads WAITS_ON_EXECUTION on both venues; R-CL521 §2.1), so the paper-to-live gap cannot be measured here. The simulation leg (§8) stands in.
6. **The ledger.** R-CL521 (amos-assistant, 2026-11-04) §2.2, §4 D4, §5.4 and §11 items 5 and 6 found both rows. §7 lists CL-521 (ii) as a ruling owed (*"the twin follows (CL-523)"*) and also says *"CL-522 and CL-523 are engineering rows"*.

**Clause (a), a contradiction between owners:** R-CL521 §7 both routes the twin through ruling (ii) and calls CL-523 engineering. The reconciliation is in §11: the twin's half rests on T-R1, which is ruled; the judge's half is (ii).

## 2. Check what exists

`tools/capability_inventory.py` with `--check` on "decision_bar", "fill delay", "decision stamp" and "twin delay" (run 2026-11-04; it names `runtime/execution_delay.py`, this fold's own files, and `scripts/mc_bar_latency_edge.py`, the 2026-10-08 break test of the creation JUDGE's same-close fill, which predates CL-476 and does not touch the twin), and a read of `fill_convention`. Present: the delay owners (`measured_latency_s`, `declared_latency_s`), each bar's close instant (`research/intraday_session.close_instant`, the vendor's convention), the judge's close-plus-delay planner (`plan_fills`, `_latency_plan`), and the stale-carry rule (`_carried_is_stale`). Absent: any way for the twin to take a delay, and any decision stamp on a trade row. **Nothing is duplicated.** The twin reads the judge's two owners through one new composer, `fill_convention.decision_delay_s`, and the bars' instants through `close_instant`. It does not price a fill from finer bars (the judge's planner): the twin fills on its OWN series' closes, which is T-R1's form.

## 3. Sources, graded

| Grade | Source | What it says, and what it is used for |
|---|---|---|
| A | Perold, A. F. (1988), "The Implementation Shortfall: Paper vs. Reality", *Journal of Portfolio Management* 14(3), 4–9 | The paper portfolio trades at the DECISION price; delay cost runs from the decision to the order. A shortfall decomposition therefore needs the decision's own stamp, separate from the fill's. Used for CL-525's `decision_bar` and for keeping `shortfall.delay` measured from it |
| A | Moallemi, C. C. and Sağlam, M. (2013), "The Cost of Latency in High-Frequency Trading", *Operations Research* 61(5), 1070–1086 (read from the abstract at RePEc) | The cost of latency is a function of the TIME lag between the decision and its execution and of the asset's volatility, valued in closed form. Used for the claim that a delay is a duration, never a count of bars: one bar is 900 s on a 15m series and 86,400 s on a daily one |
| B | Kissell, R. (2006), "The Expanded Implementation Shortfall", *Journal of Trading* (practitioner journal; the author's firm sells TCA analytics), as documented by MathWorks' Kissell-based TCA pages | Delay cost is measured from the decision to the order's release, execution cost from the release to the fill. It shapes the row's `fill_timing`, which carries the decision instant, the due instant and the fill instant |
| B | DXRG, "How to test parity between paper and live trading fills" (a vendor field note), as graded in R-CL521 §3 L4 | Decision, submission and acknowledgement stamps on one reference, because a fill price alone cannot separate a paper convention from a delay. Shapes the same field |
| C | Practitioner backtesting notes (rqf-ml backtest spec; a DEV Community post on delay scans) | Next-bar fills as the conservative default, and a 0/1/2/3-bar delay scan as a look-ahead test. **The other side, in bars:** both treat "the next bar" as conservative at any interval. Not leaned on, and refuted here below one hour (§8) |
| A | The estate's own ruling R-CL517-2 (addendum 1057) and R-CL476-1 (addendum 1019) | The bound and its basis; the twin kept at T-R1. Read, not re-opened |

**The source that argues the other way.** The practitioner convention (grade C) and the estate's own ruled fallback both say the next close is the conservative fill. Under R-CL517-2 the judge falls back to the next close on 15m and 1h bars (`NO_FINE`), because a one-hour bound is longer than the bar. The argument is sound in bars and fails in seconds; §8 measures by how much.

## 4. Differential

- **(a) The twin is optimistic only because the bound is a placeholder.** If live actually filled within 900 s, next-close would be fine. Refuted as the reading that governs: `DELAY_BOUNDS`' basis is the live loop's MEASURED poll interval of 3,600 s (24 cycles a day, 2026-10-24 to 11-02), and R-CL521 §11 (4) calls it a FLOOR of the loop's own delay.
- **(b) The twin should fill later — a longer delay is pessimism.** Partly refuted by the pre-test. In a world whose edge runs AGAINST the signal for the first half hour after each decision, a twin delayed by the full bound beats live in every world (§8.1). A later fill is pessimistic only in the edge's direction (R-CL521 §11 (5)).
- **(c) The twin should fill at the WORST price inside the live delay window** (the worse of the window's two ends). That is structurally never better than live at those two points. But it is punitive under NO edge: mean twin minus live was -0.087 log equity over 1,200 bars, against 0.000 for a fixed delay (§8.1). It would fail every sub-day holder on noise. Rejected.
- **(d) The decision stamp is missing because `decided_on` was meant to be it.** Read in code: every reader of a trade row reads `decided_on` as the fill date (§1.4). So the name is the defect, not the value. Renaming it would change seven readers' meaning; adding the stamp changes none.

## 5. The gap, named (R3), and the pre-registration

**Missing:** a twin delay in seconds, and a decision stamp on the row. **What the system does today in their absence:** on a 15m series it fills 900 s after the decision against a declared live bound of 3,660 s, and records only a fill date under the decision's name. **What the build does that the check does not require:** it queues orders across tester cycles (a fill due five bars later survives a restart and obeys `G14`'s stale rule); it compares a new signal with the position the queue will leave, so an order in flight is never sent twice; and it records on each row the price the old rule would have charged, so the delay's own cost is readable later. It also marks every sub-day step that could read no delay as UNBOUNDED against live, rather than silently keeping the old fill.

Pre-registered before the gate's first run, in `scripts/mc_cl523_twin_delay.py`'s docstring: the invariants I1 to I5, the world kinds, 3 fixed seeds × 40 worlds × 700 15m bars, and the decision rule.

## 6. Classification (the drill's step 6)

Not a HALT class on its face. **No new number enters a decision path:** the delay is `DELAY_BOUNDS`' ruled figure (or the measured one), read through its existing owners. The rule applying it to the twin is new, and it moves T1's score in the pessimistic direction only, on sub-day holders, of which there are none today. Recorded as provisional **R-CL523-1**, IN FORCE, AWAITING PRESENTATION (addendum 718), because it extends R-CL517-2's bound to a path that ruling did not name. *Dated note, 2026-11-04, same day:* Hussain has since ruled the pricing rule itself as R-CL521-2 (addendum 1064), on the ground of accuracy and not pessimism, and R-CL521 §7 had already said the twin follows it. So what stays provisional in R-CL523-1 is narrower: the queue and intended-position rule, and the reading that R-CL521-3 (addendum 1065, ruled later the same day, written of the judged row) binds the twin too. Its first form here filled a too-late entry on the next session's first close, the option Hussain was told "invents an entry live would have cancelled at the bell"; it was rebuilt before landing to hold as ruled: an entry so decided is recorded `unfillable` and not taken, and an exit so decided carries overnight to the next session's open plus the delay. **R-CL525-1**, also provisional: on a trade row `decided_on` stays the fill bar by name and `decision_bar` is added. It is a reading of the record, not a behaviour change.

## 7. Measured on this tree

The 58 of 58 trade rows (§1.1). The registry's 46 + 3 intervals. The seven readers of a trade row's `decided_on` and their meaning (§1.4). The suite before and after is recorded in the addendum.

## 8. The simulation leg

**8.1 The pre-test (scratch, before any code; not shipped).** 1-minute paths, 15m bars, a long/flat rule. Live fills at T + U(0, 3,600 s) + 60 s.

- With signals redrawn at every bar and an edge that runs against each decision for its first 30 minutes, a twin at the full bound beat live in 100 of 100 worlds; the next-close twin beat it in none.
- With persistent regimes (mean 240 min), the next-close twin beat live in 98.7% of momentum worlds and 87.3% of delayed-edge worlds. The bound-delayed twin did so in 0.0% and 0.7%, and its mean under no edge was -0.0001 (se 0.0018).
- The worse-of-two-ends twin read -0.087 under no edge.

**8.2 The gate** (`scripts/mc_cl523_twin_delay.py`), on the SHIPPED `t1_paper.step_paper`, both arms over the same drawn paths. As built, on the fixed seeds, I1, I3, I4 and I5 held and I2 failed on its share clause alone. Seed 104's delayed worlds read the bound-delayed twin beating live in 5 of 40 worlds (0.125, against 0.10) with mean -0.030 (se 0.003). The clause had no noise standard: a true share of 0.10 reads 5 or more in 40 about 37% of the time. **Amendment 1** made it a one-sided binomial test at 5%. **Amendment 2:** the known-gap world as first written did not show the gap (the twin beat live in 7.5% to 20% of worlds, its mean below live's), so it was lengthened to 60 minutes. **After both amendments**, on the three fixed seeds and the fresh seed 31104 (the gate's record under the gate's artifacts folder, `gate_seeds_523_525_104_31104.json`): **GREEN, I1 to I6 on every seed** (I6, R-CL521-3 on a session world, was added with the rebuild; §6).

| kind (40 worlds a seed) | next-close twin beats live | bound-delayed twin beats live | mean bound-delayed minus live (log equity, 700 bars) |
|---|---|---|---|
| momentum | 92.5% to 95% | 2.5% to 10% | -0.027 to -0.034, se about 0.003 |
| delayed | 80% to 95% | 2.5% to 12.5% | -0.028 to -0.034 |
| null | 35% to 52.5% | 37.5% to 57.5% | -0.003 to +0.001, inside 3 se of 0 |
| adverse (known gap, ungated) | 2.5% to 12.5% | **92.5% to 100%** | **+0.034 to +0.037** |

All three plants go RED. `--plant-next-close` (the pre-fold twin) fails I2. `--plant-no-stamp` (the pre-fold row) fails I5. `--plant-price-after-close` (this build's own first form) fails I6. The no-stamp plant first CRASHED I6 on a missing key rather than firing; I6 now leaves a stampless row to I5, and the plant reads RED on I5. **The known gap is measured, not hypothetical:** for an edge that runs against the signal for its first hour after each change, the bound-delayed twin is OPTIMISTIC against live by about as much as the next-close twin is on a momentum edge. No fixed-delay twin is pessimistic for both shapes, so this is carried as the stated limit, and each sub-day row's `fill_timing.next_close_px` keeps the price that would expose it.

**8.3 An independent measurement on real bars** (prod-c5, `research/R-CL521-ii-bound-pricing.md`, 90e51d76; reported to this session 2026-11-04 and not re-run here; one week, three instruments; not yet ruled). The same series' first close at or after the bound, which is this fold's rule, halves the next close's absolute price error at 3,660 s (SPY 6.62 against 12.73 bps, BTC 13.64 against 26.28) and equals the next close whenever the bound fits inside the bar. It shows no reliable signed bias in that week. **So the rule's ground is that it is closer in time to the delay live pays, not that it is pessimistic**: this note's gate measures it below live only on an edge that keeps accruing, and above live on the known-gap shape. On SPY at 3,660 s every `intraday_momentum` decision has no bar left in the session. That case was raised as its own question and is ruled as R-CL521-3 (addendum 1065), which this twin follows; see §6.

## 9. Break test before adopting

- **Reused holdout:** none; no strategy is judged here.
- **Hindsight labels:** the live model draws its delay before the path is read.
- **Small N per cell:** 40 worlds per kind per seed, across 3 seeds plus a fresh one. I2's share clause was found to need a noise test by running it.
- **Uncounted trials:** none.
- **Cost differences:** both arms and live pay the same side cost.
- **A settled ruling re-opened:** none. R-CL476-1 keeps the twin "at T-R1", and this makes T-R1 true in seconds. R-CL517-2's bound is used as ruled. CL-521 (ii), the judge's own rule, is untouched.
- **A duplicate module:** none (§2).
- **What it misses that the research covered:** Perold's opportunity cost (unfilled size) and the implicit part stay declared seams, as before. The edge whose first minutes run against the signal from the decision itself is the one shape in which the bound-delayed twin beats live. It is measured as the gate's known-gap world and carried in the module's docstring.

## 10. Pre-mortem

*Assume this failed in a month. Why?*
- (a) The first 15m holder is admitted, its twin fills an hour late, and its forward score reads worse than the judge's. That is the design: the judge's own sub-day fallback is next-close (R-CL517-2's `NO_FINE`) until CL-521 (ii) is ruled, so judge and twin disagree in the pessimistic direction.
- (b) `execution_delay.json` gains a measured kraken delay of seconds. The twin then fills at the next close on every 15m bar again, correctly, because live would.
- (c) The gap world turns out to describe a real family (a fade entered into continuing pressure). Its twin would read optimistic against live. The row's `fill_timing.next_close_px` lets a reader measure exactly that.
- (d) `pending_carry` grades one-bar carries only. A queued sub-day carry is graded by nothing (logged as its own fault).

## 11. Reconciliation

- **The code** runs a one-bar twin at every interval and stamps the fill bar as the decision.
- **The vault and the ledger** ruled T-R1 (never a better fill), ruled the live bound for the judge only, and kept the twin at T-R1 when the judge moved.
- **The literature** says latency is a duration and the decision needs its own stamp.

They disagree because the one-bar rule was written when every holder was daily, where a bar is a day and longer than any live delay. In that world "one bar" and "never better than live" were the same claim. Below one hour they part, and the ruled principle (T-R1) governs over its bar-count implementation.

**Agreement:** the three legs agree that below a one-hour bar the next close is the wrong fill for a live loop with an hour's delay, on accuracy (R-CL521-2) and, on any edge that keeps accruing, on sign. The next close is optimistic against that loop on such edges. Perold and Moallemi–Sağlam say a delay is a time from a decision stamp. The store measures 58 of 58 rows with no such stamp. The simulation finds the next-close twin beating live in 87% to 99% of worlds with an edge, and the bound-delayed twin in at most a few percent with no bias under no edge. They DISAGREE with the practitioner convention (C) that the next bar is conservative at any interval. They name one shape, an edge adverse from the decision itself, in which no fixed-delay twin is pessimistic, and that limit is carried rather than closed.
