# R-CL869 — the execution-delay record every decision reader trusts was refreshed by no loop (F235 / CL-869)

Session A12, worktree wt-A12, 2026-11-20. Cluster F235-EXECUTION-DELAY-REFRESH, handed from batch B-8 (Hussain, 2026-11-20: "b-8 is approved").

## Route (R4)

**The claim, with its file and quote.** CL-869 (vault `05-build/open-items.md`): *"The execution-delay record that the creation judge, T2's (f) and T2's (g) read is refreshed by no loop: `scripts/measure_execution_delay.py` runs only by hand, so once orders reach the journal every reader keeps the last hand-run reading"*. The writer's own docstring: *"Writes `data/live/execution_delay.json` (the latest reading; the journal is the record) unless `--no-write`."* The readers, each opening the file directly with no age check: `scripts/loop_background.py` `_judge_fill_plan` (*"p = REPO / "data" / "live" / "execution_delay.json"*"), `scripts/t2_live_run.py` `_pass_row_and_delay_record`, `scripts/t1_paper_run.py` `sub_day_delay` (`DELAY_RECORD`, cached per process), `adaptive_apex/research/convention_recheck.py` `delay_record_at`, `scripts/run_bound_rejudge.py` `listing`.

1. **Our cached data.** The live record (`data/live/execution_delay.json`, mtime 2026-11-03 17:46) reads `as_of` 2026-11-03, journal `exists: false`, 0 rows, both venues WAITS_ON_EXECUTION. The journal `data/live/order_events.jsonl` is absent today.
2. **The failing thing's own docstring.** `runtime/execution_delay.py`: *"`report` — The whole reading, for a script or a nightly receipt."* A nightly receipt was intended; no nightly caller exists.
3. **The provenance and its scope.** `adaptive_apex/governance/live_stores.py` describes the store as *"re-derived from the order-event journal each run"*. That is true of each RUN OF THE SCRIPT, and no loop runs the script. The scope is the hand-run.
4. **Who consumes it.** Five decision readers (above) plus two gates (`scripts/mc_cl517_intraday_family.py`, `scripts/mc_cl521_judge_late_fill.py`), which replay worlds and are not decision paths.
5. **The store of what happened.** The journal is the record; the JSON is a summary of it at one day.
6. **The ledger.** Addendum 665 rules the horizon rule; R-CL517-2 (addendum 1057) rules the declared bound and *"(iv) re-judge once measured"*. Both presuppose the reading follows the journal. CL-815's note (A4, 2026-11-19) named the staleness as its pre-mortem 1 and carried it as a stated limit.

**The step that answered: 3 (provenance scope)**, confirmed by 6. The claim SURVIVES: a grep (research/ and artifacts/ excluded) finds the script called by no loop, daemon, scheduled task or config, and no reader bounds the record's age.

## Differential

- **G1 — no loop runs the measurement** (the row's own reading). Evidence for: the grep above. Predicts: a loop refresh closes it.
- **G2 — the readers decide on a stored snapshot at all.** Evidence for: every reader reads a file whose freshness depends on a writer the reader cannot see; scheduling the writer moves the dependency onto the loop's liveness (Google SRE, below: runs are skipped by design). Predicts: a loop refresh leaves a gap whenever the loop stops.
- **G3 — the readers lack an age bound.** Predicts: a TTL closes it; but a TTL needs a number in a decision path that no source grounds.

What separates them: the simulation (below) gives each design a journal that changes after the hand-run. A refresh loop that dies is UNSAFE on 33 of 120 reader-reads in the degrading world; a TTL trades staleness for always-waiting and is still UNSAFE at 14 or 30 days. Only reading on read is never wrong. **G2 is the gap; G1 and G3 are fixes of its symptom.**

## Gap (R3)

**Missing:** a way for a decision reader to read the execution-delay record AS THE JOURNAL STANDS. **What the system does today in its absence:** every reader decides on the last hand-run snapshot (2026-11-03). With the journal absent the reading would not change, so no verdict is wrong today. The first measured delay — the F132 bar loop's journal, or T2's — would reach none of the judge, T2 (f), T2 (g), the paper twin, the convention re-check or the bound re-judge until a session ran the script. A FAST reading, once written, would be trusted with no age bound, including after the venue got slower.

## Classification

Engineering. No money, no venue order, no universe or compliance change, no §51/§46.3 amendment, no append-only rewrite, no external send. **No new number in a decision path**: the reading uses the existing `WINDOW_DAYS` (30) and thresholds; design C, the only option that would add a number (a maximum age), is not adopted. Every verdict is unchanged today (measured below).

## Pre-mortem — "this failed in a month: why?"

1. **A reader is handed no day** and reads at the journal's newest stamp, not its own day. Then an order still open at the journal's last row is censored at the end of that row's day, not the reader's day. Effect: its lower-bound contribution is shorter, so it can help prove SLOW later than it would have. It still counts as infinitely slow for the FAST bound. Every production caller is handed its run's day except `scripts/run_bound_rejudge.py` `run`/`main` (A4's `run`, uncommitted under F240): stated as a LEFTOVER.
2. **Cold read cost at a large journal.** Measured: 0.65 s at 1,000 orders (the existing exact binomial sum, n ≤ 1000 per leg), 0.41 s at 20,000, 0.2 ms warm. The judge reads once per cell, memoised; acceptable at today's size (0 rows).
3. **Two readers on different days disagree.** By design: each reads as of its own day. Two readers on the same journal and day agree (one computation).
4. **The hand-run receipt is read by a person as current.** It carries its own `as_of`; this note and the script's docstring say it decides nothing.
5. **A gate still reads the receipt.** `mc_cl517`/`mc_cl521` do; they replay synthetic worlds and decide nothing live. Stated as a LEFTOVER (LIMIT).

## Research (graded)

Research leg (agent, 2026-11-20), one question: recompute-on-read vs scheduled refresh vs a maximum age, for a derived record decided on. Gupta & Mumick (view maintenance) and Labrinidis & Roussopoulos (freshness of materialised web views) could not be read (publisher refusals); none of their findings is cited.

| Grade | Interest | Source | Finding (quoted) | Scope |
|---|---|---|---|---|
| A | peer-reviewed, replication not checked | Gwertzman & Seltzer, "World-Wide Web Cache Consistency", USENIX 1996, usenix.org/legacy/publications/library/proceedings/sd96/seltzer.html (abstract) | a weak consistency protocol *"can be tuned to return stale data less than 5% of the time"* | Web caches saving bandwidth. Staleness is a tuned parameter, never zero: bears on C |
| B | Google sells cloud scheduling; this page sells nothing directly | Google SRE book, "Distributed Periodic Scheduling with Cron", sre.google/sre-book/distributed-periodic-scheduling/ | *"In general, we favor skipping launches rather than risking double launches."* *"Cron job owners can (and should!) monitor their cron jobs."* | A skipped run is designed-in: bears on A, which needs its own liveness monitor |
| C | author sells CronCanary, a hosted cron monitor | "The cron job that failed silently for three weeks", dev.to/contrite42 | *"The script just... wasn't running, and nothing told me."* | One incident, backups. Anecdote of A's failure |
| C | practitioner essay, sells nothing here | Kleppmann, "Turning the database inside out" (2015), martin.kleppmann.com | *"A materialized view is just a cached subset of the log, and you could rebuild it from the log at any time."* With a TTL you *"accept that you sometimes read stale data"* | Argued, unmeasured |
| C | consultancy author | Fowler, "Event Sourcing", martinfowler.com/eaaDev/EventSourcing.html | state *"is purely derivable from the event log"*; replay is *"a slow process, particularly if there are many events"* | The case AGAINST replay is cost at large counts; no threshold |
| C | sells KurrentDB, an event store | Dudycz, "Snapshots in Event Sourcing" (2021) | *"Downloading even a dozen, or several dozens of small events is not a significant overhead."* *"Our system should be designed to ensure that it's operational even if the optimisation wasn't applied."* | Snapshots aimed at thousands of events; a memo must be safe to throw away |
| C | consultancy author; the source arguing the other way | Fowler, "CQRS", martinfowler.com/bliki/CQRS.html | separate models raise *"questions about how hard to keep those models consistent"*; *"for most systems CQRS adds risky complexity"* | Against a separate read model (A); against B only through replay cost |
| E | our own | recompute cost at our journal's size | no source gives a threshold | Measured below, not assumed |

Decide on A: only Gwertzman & Seltzer is peer-reviewed, and it says a maximum age bounds staleness and never removes it. B shapes: a refresh job needs its own liveness monitor. C is not leaned on. The cost question (E) is measured.

## Reconciliation

- **Code** (what runs): one writer, run by hand; five readers of its file, none bounding age; one existing in-estate precedent of the opposite design, `runtime/bar_scheduler.scheduler_bound`, which derives the bar loop's delay bound from its live store on every read, cached on mtime, so it cannot go stale.
- **Vault/ledger** (what was ruled): R-CL517-2 (iv) and addendum 665 presuppose the reading follows the journal; `live_stores.py` says the record is *"re-derived ... each run"*.
- **Research**: a stored copy needs either a monitored refresher or a staleness bound; deriving from the log removes the copy.
- **Why they disagree: an unbuilt intent.** `report`'s docstring intends *"a nightly receipt"*; nothing was scheduled, and every reader was written against the file. The reconciled picture is the estate's own `scheduler_bound` pattern applied to this record.

## Measured (own stores, this tree)

- Derived from data, the live stores: `py -3.14 scripts/measure_execution_delay.py --as-of 2026-11-20 --journal <live>/data/live/order_events.jsonl --no-write` reads journal ABSENT, 0 orders, ibkr and kraken WAITS_ON_EXECUTION (entry and exit UNMEASURED): the same verdicts as the stored 2026-11-03 record. **No verdict moves today.**
- Recompute cost, `research/measure_cl869_reading_cost.py` (this machine, 2026-11-20):

| orders | rows | bytes | cold | warm (memo hit) |
|---|---|---|---|---|
| 100 | 200 | 45,222 | 4.8 ms | 0.18 ms |
| 1,000 | 2,000 | 456,173 | 654.3 ms | 0.24 ms |
| 5,000 | 10,000 | 2,294,174 | 93.8 ms | 0.22 ms |
| 20,000 | 40,000 | 9,236,674 | 414.5 ms | 0.20 ms |

The 1,000-order cold read is the existing exact binomial sum (`EXACT_MAX_N` = 1000 per leg), not the journal read.

## Simulation

**Simulation leg:** scripts/mc_cl869_delay_on_read.py

`scripts/mc_cl869_delay_on_read.py` (R24 literal in the file). Two worlds (U_fast; D_degrade, FAST for 30 days then 25-35 minutes), 60 days, 2 orders per leg per day, two reads a day (after the morning and afternoon orders), 20 reps. Every reader reads the same journal file; TRUTH is `execution_delay.report` over the rows in memory, never through the file or the memo, so the shipped path's file read and memo are tested, not assumed.

- Plants RED: `--plant-hand-run` (the readers read the day-20 hand-run record, the shipped state before CL-869): G1 false; `--plant-memo-on-day-only` (a memo keyed on the day alone): G1 false.
- Seed 869 (artifact `artifacts/mc_cl869_delay_on_read.json`), seed 870 and fresh seed 20261120 (`artifacts/mc_cl869/`): results in the addendum.
- Seed 869, D_degrade, mean reader-reads out of 120 — SHIPPED wrong 0, unsafe 0; HAND wrong 110.2, unsafe 59.85 (20 of 20 reps); LOOP (dies on a random day 10..50) wrong 42.6, unsafe 33.15 (20 of 20); TTL7 wrong 111.35, unsafe 0.2; TTL30 wrong 110.2, unsafe 41.85.
- Scenario coverage against the research: A's failure (silent death) is world LOOP; C's tuning trade (stale vs always-absent) is the TTL sweep 1..30; the cost objection is the measurement above. None the research covered is missed.

## Break-test (seven items)

- **Reused holdout / hindsight labels:** no fitted figure; the gate's truth is the same statistic over rows held in memory.
- **Small N per cell:** 20 reps × 120 reads × 2 worlds × 3 seeds; G1 is a zero-count criterion, so one disagreement in 14,400 reads reds it.
- **Uncounted trials:** one design built; the two others measured in the same gate, reported.
- **Cost differences:** none charged; the reading's decisions are unchanged today.
- **A settled ruling it re-opens:** none. Addendum 665's thresholds, R-F63-1/2/3, R-CL517-2 and `WINDOW_DAYS` are read unchanged; the receipt still writes.
- **An existing module it duplicates:** none. The script's probe and journal code moved INTO `execution_delay.py` (`venue_side_probes`, `reading`) and the script calls it: one computation, not two. `scheduler_bound` is the precedent, not a duplicate (it reads the bar loop's tick store, a different quantity).

## Left open, stated

`scripts/run_bound_rejudge.py` `run` and `main` call `listing(root)` with no day (A4 holds `run`); they read the journal at its newest stamp, never stale. The gates `mc_cl517_intraday_family.py` and `mc_cl521_judge_late_fill.py` still read the receipt (worlds, not decisions). The receipt's description in `live_stores.py` is unchanged.

**Agreement:** the three legs agree on the gap (readers decide on a snapshot whose writer they cannot see) and on the remedy (derive from the journal, the record of what happened). They DISAGREE on one point: the event-sourcing sources treat a stored snapshot as a legitimate optimisation and replay as costly at scale, while the code's own precedent and the simulation favour reading on read. The reconciliation is that at this journal's size the cost is measured (≤ 0.65 s cold, 0.2 ms warm) and the snapshot is kept only as a memo that is safe to throw away, keyed on the journal's size and mtime.
