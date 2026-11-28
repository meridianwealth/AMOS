# R-CL521 — per-bar writes: T1 stops recording copies

*Session adaptive-apex-oneclick-prod-2f, 2026-11-06, on Hussain's word through amos-assistant, hand F131#4. It builds the third step of R-CL521-1's ruled order, clause (viii) of ledger addendum 1063: per-station timing, the CL-522 reads, per-bar writes, the scheduler. Per-station timing and the CL-522 reads are prod-8a's, landed. No live order, no loop act, no release act.*

## §0 Pre-registration

Written in `scripts/mc_cl521_per_bar_writes.py`'s docstring before its first run: invariants I1 to I7, seeds 521, 1063 and 545, 12 worlds a seed, a fresh seed at the close, four plants. One amendment added I8, in the docstring and in §6. The replay's rule is in `scripts/measure_cl521_per_bar_writes.py`'s docstring: every reader returns the same answer on both records, except `cycle_words`, and a difference is the finding.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/testing/forward_exposure.py` `one_per_period`: *"T1 writes a period row every cycle, so a window of N "periods" over the raw rows is a window of N cycles"*, and `adaptive_apex/testing/t1_paper.py`'s snapshot comment: *"The runner steps every cycle, so most snapshots repeat the last bar"*. Both are declared, so this is not a defect found by surprise: it is a cost the record has carried knowingly since L12 (addendum 613), which R-CL521-1 now rules gone. Our own stores (step 1 of the routing) give the size, below.

## Differential

The alternatives are: write on every cycle (today); write only when a bar arrived (the obvious form); write when the row differs from the last. The second is refuted by construction: prod-8a's warning, F132 and CL-545, is that a period can change its word with no bar, from WAITING to STALE, and the plant `drop-zero-step` shows it hides exactly that. The third is built.

## Gap (R3)

**Missing:** any way for T1 to not write a row that says nothing. **What the system does today in its absence:** it appends a state row, a period row and a bucket row per leg per cycle, whether or not anything happened.

**What the mechanism does that the check does not require.** A gate could be turned GREEN by suppressing state rows alone. `repeats_last` also covers the period row and the bucket row, keeps a row at every word change, keeps one at each new data day because `exposure.as_of` is part of the row, fails toward writing on anything it cannot compare, and reverts in one word.

## Classification

Rows only. No decision path reads a different value; the engine's own last row is the same in everything it reads (I1). It is not live until a release carrying it is adopted.

## Pre-mortem

Assume this failed in a month. (1) A reader counted rows and nobody listed it: prod-8a's list found the chart, the spacing limit and the held share, and §4 reads each. (2) A strategy went quiet and the store's age tripped a limit: §4. (3) A row was lost that should not have been: the failure direction is one extra row, tested in I7. (4) The runner's wire is only proved by a source check, because `main` needs a registry and the cache: so the first adopted cycle should be read against the replay, and that is stated in Limits.

## Research, graded

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| B | Kleppmann 2017, *Designing Data-Intensive Applications*, ch. 11, log compaction; cited from memory, not re-read | a log keeping the latest value per key serves a reader of current state as well as the whole log | why dropping exact repeats can be safe for a reader of state; it says nothing about a reader that counts, which is why §4 exists |
| B — ARGUES THE OTHER WAY | the same chapter on event sourcing, cited from memory, not re-read | events are the record and are not compacted away | a repeat row here is no event: nothing happened on it. Every row with a bar, a trade, a dropped order or a changed word is kept |
| E | `research/R-CL521-live-loop-cadence.md` §11, prod-8a's blind read | set the build order this step sits in | followed |

## Measured on our own stores

`scripts/measure_cl521_per_bar_writes.py`, record `artifacts/cl521_per_bar_writes_2026-11-06.json`, the shipped filter over the recorded rows, read-only, evidence token in the addendum.

| store | rows now | rows filtered |
|---|---|---|
| state | 24,856 | 699 |
| period | 24,855 | 7,577 |
| bucket | 24,775 | 64 |

Telemetry 43.3 MB to 9.6 MB, state 4.9 MB to 0.15 MB. **No reader differed**, across 49 strategies: `one_per_period` (but for `cycle_words`), `latest_exposure`, `bar_path`, `leg_bar_points`, `paper_daily_returns`, `carry_events`, the last row per strategy. Going forward about 61 rows a data day (median of 14 days, by the row's own `exposure.as_of`) against 2,303 written today. The history stays as written: only new rows change.

## §4 What reads a count or an age

Read by code, and the three monitors below replayed, from prod-8a's list.

| reader | what it reads | reading |
|---|---|---|
| `monitors.py` `telemetry_rows` increment chart, on c37, c38, c40, c42 | rows a day | **Already OUTSIDE today**, 2,303 against a band of 540 to 1,397, since the rate jumped in late October. Filtered, about 61 reads OUTSIDE on the low side. So the word does not change at adoption, the side does, and the chart stays outside until it re-bases. A zero still alarms by its own rule. Whether the report phrases this AMBER was not run here |
| `alive_monitor`, c35, c37, c38 | a store's age against a limit from its write spacing | limit 1.222 days, from nightly spacings near 1.0. Telemetry still writes each data day. State writes only on a bar, and bars arrived on each of the last 14 days only because crypto legs step on weekends. **Without them a state store can go 3 days unwritten and this reads AMBER, once.** Time of day of a write is not recorded, so a late bar could also cross 1.222 |
| `store_liveness`, `loop_stages` | file age, file changed since last night | same exposure, same limit |
| `t1_held_share` | share of all rows held | row-weighted over history: 0.5229 whole, 0.5267 as if switched at 70% of the rows. A drift of 0.004, not a step |
| `milestone_score`, `g3_resolution`, `boundary_learning` | DISTINCT `period_end` dates | unaffected, by code |
| `held_book`, `forward_intake`, `forward_lane` | last row, or newest period | unaffected, by code |
| `activity` | sums `trades_this_step`; sets of words per day | unaffected: a trade always writes, a word change always writes |

**The release stamp.** Addendum 717 ruling 3 says a release id is recorded on its rows. `release` is left out of the comparison, so a release adopted during a quiet stretch reaches the record at the next written row. Every bar row still carries the release that stepped it, and telemetry writes each data day. prod-8a read no reader of it under five packages; that grep did not cover `scripts/`.

## Simulation

`scripts/mc_cl521_per_bar_writes.py`, record under `artifacts/mc_cl521_per_bar_writes/`. The SHIPPED `step_paper` and `write_period`, change-only against every-cycle, a planted rule, no-bar cycles, several-bar cycles, the resting bar removed, stretches to STALE. GREEN on seeds 521, 1063, 545 and fresh 20261106: 48 worlds, 8,322 cycles, 2,602 state rows against 8,322, STALE read 5,295 times, 149 orders dropped. All four plants RED on their own invariants.

## §6 Found by running it

The first form read GREEN with every plant RED, and one of those was empty: one order expired in 36 worlds because the world removed the bar AFTER the one an order rests on, and I3 and I4 carried their own no-vacuous-pass clauses, so I4 read false under every plant at 4 worlds. Fixed by removing the resting bar and moving those clauses to I8. Then `lose-expiry` did NOT fire: an expiry also clears `pending`, so its row differs anyway and the forcing clause is only a backstop. The plant now loses the row itself. The first monitors reading used the level station, whose values climb, and not `_per_day`; it read 61 against a centre of 5,516, when the right chart was centred near 1,008 and already outside today.

## Reconciliation

Code against vault: `one_per_period`'s docstring describes every row before this act and stays true of them. Vault against research: 1063 orders this step and says nothing of how; the filter is this note's choice.

**Agreement:** the replay on real rows, the simulation on the shipped path and the reading of the readers agree that no reader of state, words or bars can tell. They disagree in one place, the rows-a-day chart, which is meant to see the rate, and does.

## Break test before adopting

| check | result |
|---|---|
| reused holdout | none: no strategy is selected |
| hindsight labels | none |
| small N per cell | 49 strategies in the replay, 14 days for the rate; stated |
| uncounted trials | one design, one obvious form refuted by a plant; §6 |
| cost differences | none: no price or charge moves |
| a settled ruling it re-opens | none; 717 ruling 3 read above and held consistent, which is my reading |
| an existing module it duplicates | none: `tools/capability_inventory.py --check "change only write"` found none |

## Limits, stated

Not live until a release carrying it is adopted, which is Hussain's act. The runner's wiring is proved by a source check only: no real cycle has run on it, so the first adopted cycle should be read against §Measurement. The rate of 61 a day counts period and bucket rows on the record's history, not a run of the new code. CL-521 stays OPEN: the scheduler, the order module, the watcher's heartbeat, the bound re-derived from drift, `account_sync`'s minimum time and retiring T2 `--live` are not built.

## §8 Clause (vii): the minimum time between counted disagreements (dated 2026-11-06, same day)

`research/R-CL521-live-loop-cadence.md` §11 (12), the blind read: *"`account_sync` K_MISSES = 2 counts RECONCILES, not seconds, and was measured at its own cadence (addendum 451); at a 5 s poll two misses can fall inside one in-flight transition and trigger a false repair."* R-CL521-1 (vii) offers a minimum time or a re-measure; this builds the minimum time, because a re-measure needs transition durations and no store records them.

**The figure.** `MIN_COUNT_GAP_S = 55.0`, derived and not measured: K=2 was measured at one reconcile a minute (`scripts/mc_position_sync.py`, `adaptive_apex/run_live_loop.py` `RECONCILE_EVERY_CYCLES`, 12 cycles of 5 s), less one 5 s poll so today's path counts every pass as before. **It carries the meaning K=2 was measured with into seconds. It does not say how long a transition lasts.**

**What it does.** A miss sooner than the gap after the last counted one holds the run; the gate stays held either way, because `agrees` reads the disagreement and not the run. No clock, every pass counts. **It is off until the scheduler's order module passes `AccountSync(clock=...)`.** Today's runner counts every pass, byte for byte as before.

**Found by the closure set.** The first form had `live_bot.reconcile` hand its threaded clock, and I reasoned that today's minute could not reach the gap. `tests/test_f63_execution_delay.py` `test_the_real_bot_puts_both_ends_of_the_delay_on_the_journal` went red, because its clock counts calls and does not stand for elapsed time, so its two reconciles fell inside 55 s and the fill never reached the journal. That form landed in cfa09980 and HEAD read red until the next commit. The test stands unedited; the wire was what was wrong, because a bot's clock is not promised to be elapsed time and today's path has no need of the gap.

**The gate.** `scripts/mc_cl521_account_sync_gap.py`, on the shipped `AccountSync`, GREEN on seeds 521, 1063, 451 and fresh 20261106, 400 worlds a seed; four plants RED on their own invariants. Its I6 is the reason for the rule: with passes counted, 826 transients at the faster cadences repaired a picture that was about to agree. That count depends on the a priori 2 to 45 s lengths, so it shows the failure exists and estimates no rate.

**The price.** A real disagreement at a fast cadence now waits up to 55 s plus a period to repair instead of one period, the same wait it has today. The gate stays held throughout, so no order goes out on the wrong picture.

**Limits.** Nothing runs faster than a minute yet, so at today's cadence this changes nothing, and it is not live until a release carrying it is adopted. The stamp is in memory, as the run always was, so a restart forgets it.
