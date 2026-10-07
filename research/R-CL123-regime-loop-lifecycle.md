# R-CL123 — the regime loops' lifecycle: what should have restarted them

*Fault CL-123, cluster F32-REGIME-LOOPS-NOT-RUNNING. Written 2026-10-07.
Taken out of wave order on Hussain's ruling, because a dead loop behind a
green dashboard is the false positive the whole parallel build exists to
avoid.*

The question is not "how do I restart two scripts". It is **what mechanism
should have noticed, and why did none?** — and then, separately, whether
restarting them produces a loop that does anything.

---

## §1 — Station 1: what the row says, and what is actually true

The row's own figures were re-measured first. Most held; two did not, and the
second one changes what the cluster is.

| Row's claim | Measured 2026-10-07 | Verdict |
|---|---|---|
| Both loops silent for weeks | `artifacts/regime_loop_calls.jsonl` newest row `recorded_at` **2026-09-01T11:57:23Z** (36 days); `artifacts/cross_asset_regime_calls.jsonl` **2026-08-26T11:39:20Z** (42 days) | **HOLDS** |
| Neither is in `scripts/daemon_manager.py` | `git log -S "regime_loop" -- scripts/daemon_manager.py` and the same for `cross_asset_loop` return **no commit in the whole history**. Neither was ever removed; neither was ever there | **HOLDS, and is stronger than stated** |
| "nothing runs them" | `daemon_manager.py status` lists seven loops, none of them these. A process listing accounts for all nine live pythons (seven managed daemons, the bridge on 8787, one unrelated elevated python from 17/09 holding no listener). Both loops write their log unconditionally per tick, so a running-but-silent loop is excluded | **HOLDS** |
| The panel "stops 2026-08-26 too" | `artifacts/cross_asset_panel.csv` mtime 2026-08-26, newest **bar** 2026-08-20, 4,989 data rows | **HOLDS (the bar is 08-20)** |
| "every regime reader downstream reads a month-old call" | **NO downstream reader exists.** `regime_loop_calls.jsonl` has **zero** code readers — only its writer and a research note name it. `cross_asset_regime_calls.jsonl` is read by one offline gate (`scripts/mc_f11_regime_modules.py`) and the loop's own `--score`. The creation loops (`loop_background`, `loop_first_pass`, `loop_kk_queue`, …) import `regime_estimator.filtered_labels` and compute labels **themselves** from `data/cache/`; they never read either log | **REFUTED** |
| (implicit) restarting the loop makes the panel advance | **Nothing in the tree writes `cross_asset_panel.csv`.** `git log -S` over all history returns two commits: the one that committed the CSV as data, and F11's, which read it | **REFUTED** |

**Why the refutations matter.** No gate ever consumed a stale regime label, so
no verdict needs revisiting — which lowers the blast radius. But the second
refutation *raises* the difficulty: a registration alone gives a cross-asset
loop that runs for ever and emits nothing, which is a worse state than being
plainly dead.

### The two panels, which are not one panel

`scripts/build_cross_asset_panel.py` writes `cross_asset_panel.**json**`. The
loop reads `cross_asset_panel.**csv**`. They are different measurements under
one name, each matching its own script's docstring:

| column | CSV (the loop's input) | JSON (the builder's output) |
|---|---|---|
| rows / start | 4,989 from 2006-10-19 | 3,926 from 2011-01-04 |
| `vix` | **0.0669** — SPY's 21-bar realised vol | **17.38** — FRED VIXCLS |
| `participation` | **0.733** — advancing share | **0.110** — share below the 200-day MA |
| `rho_proxy` | **−0.0089** — negated dispersion | **+0.1037** — index var / mean single-name var |

Derived from data: both files, read 2026-10-07. The builder's `START, END` is
the hardcoded literal `"2011-01-01", "2026-08-21"`, so re-running it cannot
advance the panel either. **Repointing the loop at the JSON is not the fix**
and was not done: the parameter set is fitted on the CSV's definitions, so
switching inputs would silently change what every call means. Logged as its
own fault.

### Why nothing alarmed — the mechanism, not the omission

Two independent blindnesses, both by derivation:

1. `adaptive_apex/health/store_liveness.py` `stores()` walks `data/<folder>/`
   and filters to `.json` / `.jsonl`. **Both loops write `artifacts/`**, and
   the panel is a `.csv`. Its own docstring claims *"the list is DERIVED; a
   store added tomorrow is looked at tomorrow"* — true only inside `data/`.
2. `adaptive_apex/health/monitors.py` `WIRINGS` names neither loop's store, so
   the ALIVE checker's wired set does not cover them. Confirmed directly:
   `alive_last_write.json`, `alive_baselines.json` and `alive_last_on.json`
   hold **no key** for either file.

And `c19`, the one monitor whose subject is regime detection, grades **shape,
not recency**: it asks whether the lag dial carries a numeric bars figure, a
trial id, and per-instrument accuracy scores. It reads
`data/forward/regime_lag_dial.json` (**2026-08-28**) and
`data/loop_state/regime_estimator_accuracy.json` (**2026-09-12**) and returns
**GREEN**. Both are logged as faults of the health estate, not fixed here.

---

## §2 — Leg 1: graded sources

Primary sources, read from source. The grade is the first column.

| Grade | Source | What it establishes, quoted |
|---|---|---|
| A | Gray, *Why Do Computers Stop and What Can Be Done About It?*, Tandem TR 85.7, June 1985 (rev. Nov 1985), §"Software faults are soft — the Bohrbug/Heisenbug hypothesis". Quoted from the PDF via `pypdf` | Retry is the right default: *"If the program state is reinitialized and the failed operation retried, the operation will usually not fail the second time."* And measured: *"In the measured period, one out of 132 software faults was a Bohrbug, the remainder were Heisenbugs."* Corroborated independently — of MVS/XA faults, *"about 90% of the software faults in system software had functional recovery routines (FRRs). Those routines had a 76% success rate"*, i.e. *"MTBF by a factor of 4"* |
| A | Gray 1985, the same paper, §"Fault containment through fail-fast software modules" | **The argument against restart alone, from the same author.** Retry is also the DISCRIMINATOR: *"If the brother also fails, then the bug is a Bohrbug rather than a Heisenbug."* And what to do instead: processes *"check all their inputs, intermediate results, outputs and data structures as a matter of course. If any error is detected, they signal a failure and stop"* — *"it should detect the fault, signal failure and stop operating"* |
| A | Candea & Fox, *Crash-Only Software*, HotOS IX, 2003 (USENIX, read from the paper's own HTML) | What a component must satisfy before it goes under a restarting supervisor: *"a crash-only system is defined by the equations stop=crash and start=recover"*; *"All important non-volatile state is managed by dedicated state stores, leaving applications with just program logic"*; and on recovery, *"Recovering from a failed idempotent sub-operation entails simply reissuing it"* |
| B | Google, *Site Reliability Engineering*, ch. 6 "Monitoring Distributed Systems" (self-published by a company selling cloud monitoring — say what it sells) | The distinction the design turns on. White-box is *"monitoring based on metrics exposed by the internals of the system"*; black-box is *"testing externally visible behavior as a user would see it"*; and decisively, white-box *"allows detection of imminent problems, failures masked by retries, and so forth"*. It **shapes** — process liveness and work liveness are two questions — and decides nothing |

**The source that argues the other way, and how it was handled.** A search for
the anti-automatic-restart case returned almost entirely **grade C** material
(vendor blogs and content farms) carrying suspiciously exact figures — "error
rates up 41%", "11.3 minutes per week", "3.7× more CPU", attributed to
telemetry no citation supports. **Not leaned on, and named here so a later
session does not mistake its absence for an absence of counter-argument.** The
real counter-argument is grade A and comes from Gray himself: the Bohrbug.
`ensure` restarting a loop whose input has no producer is a Bohrbug on a
schedule.

**Reconciling the three sources.** The code shows two loops outside every
lifecycle, one of them with a dead input. The vault agrees and had already
named it: row `L18` lists *"(d) the loops do not run (CL-123)"* as named-and-
not-done, so there is no stale-document or unbuilt-intent conflict to resolve.
The research supplies what neither had — that restart is right for ~131 faults
in 132, that *this* fault is in the other class, and that the remedy for the
other class is to check inputs as a matter of course and say so.

---

## §3 — Leg 2: own measurement

Derived from data, our own stores, 2026-10-07.

| Measurement | Figure | Source read |
|---|---|---|
| Regime log size and growth | 171,582 rows / **52.4 MB**, ≈ 8,579 polls over ~6 days (171,582 ÷ 20 series), ≈ **8.7 MB/day** | `artifacts/regime_loop_calls.jsonl` |
| Rows that are a distinct call | `hist[sym]` gains a bar only on the UTC date roll, so between rolls `filtered_labels` is invariant: **1 call per instrument per day**, written **1,440 times** | `scripts/regime_loop.py`, the `if day != today and ticks:` branch |
| Seed stitch on a restart today | **43 days** (ETH-USD, XRP-USD, last bar 2026-08-25) to **48 days** (BTC-USD, SPY, UUP, 2026-08-20) | `scripts/run_specifications.load_prices()`, timed at 0.12 s — the per-poll reload is **not** the reason the loop was never daemonised |
| Cross-asset log | 1,696 rows, **every one** `phase: "historical-sweep"`, all `recorded_at` 2026-08-26, newest `as_of_bar` 2026-08-19 | `artifacts/cross_asset_regime_calls.jsonl` |
| Live cross-asset calls ever emitted | **zero** | the same file: no row carries `phase: "live"` |
| Duplication per restart | the sweep is recomputed and appended on every start; `_watched` derives the import closure, so the manager restarts on any change to code the loop reaches | `scripts/cross_asset_loop.py` `main()`, `scripts/daemon_manager.py` `_watched` |

**The alarm path, measured end to end.** `scripts/loop_alerts.py`
`daemon_liveness()` iterates `dm.LOOPS` and nothing else;
`adaptive_apex/alerts/rules.py` `daemons_down` turns a False into a **P0**
`DAEMON NOT RUNNING` candidate (`Candidate(P0, f"daemon:{name}", …)`), which
the alerts loop delivers. So **registration is the alarm**, and the absence of
registration was the absence of the alarm — one mechanism, not two.

---

## §4 — Leg 3: simulation

`scripts/mc_cl123_regime_loops.py` — five plants, each with a healthy twin
differing only by whether the mechanism is applied, over three seeded worlds
(fixed `7` and `11` plus one derived from the run day, so the figures are
reproducible and the run is not clock-dependent). R-24 declaration carried in
the module.

| Plant | The defect it plants | What must happen |
|---|---|---|
| P1 | a liveness map built from a `LOOPS` table without the two loops | `rules.daemons_down` raises **nothing** for them; with them registered and dead it raises both at P0, and stays quiet when they are alive |
| P2 | the sweep written twice with no restart guard | rows **double**; through `recorded_bars` the second pass appends **0** |
| P3 | a non-advancing panel with no stall row | the log is **silent**; through `panel_stall_row` the `panel-stalled` phase is on the record with its bar and a reason |
| P4 | a stall row keyed with `as_of_bar` | `score_recorded_calls` **loses** a scored bar; the real stall row (no `as_of_bar`) loses none |
| P5 | a writer ignoring `should_record` | N polls of one unchanged call write **N** rows and carry no `seed_gap_days`; through the rule, **one** row carrying the 43-day stitch, while a label change and a bar roll are still admitted |

P4 exists because building P3 created it: a diagnostic row keyed like a call
would have silently dropped a bar from the forward score — the mechanism
meant to make a silence visible, creating a new silence. It was found by
running the gate, not by reading it.

**Agreement:** all three legs agree on the registration and disagree with the
row about the harm. Gray's 131-in-132 and the measured fact that the alarm
path is `dm.LOOPS` and nothing else agree that **registration is both the
restart and the alarm**, and the vault's `L18` already named it as owed. The
legs then part company with the row's stated consequence: the row says
*"every regime reader downstream reads a month-old call"*, and the measurement
found **no downstream reader at all**, so nothing was decided on stale data
and no verdict is revisited. Where the legs genuinely conflict is restart
itself: Gray's own fail-fast section and the SRE white-box/black-box split
both say a process that is up is not a process that is working, and the
cross-asset loop **already failed on retry** — it ran on 2026-08-26, entered
its poll, and emitted no call for the rest of its life. That conflict is
resolved not by widening the remedy but by **splitting it**: register for the
Heisenbug half (the process dying), declare the input for the Bohrbug half
(the panel that cannot advance). Registering without declaring would have
manufactured precisely the green-on-a-dead-input state the fault was logged
against.

---

## §5 — What was built, and what it does that the check does not require

**The gap, named (R3).** Both regime loops sit outside every lifecycle and
every liveness mechanism the estate has. In their absence nothing starts them
after a reboot, nothing restarts them on a code change, nothing alarms when
they stop, and no store they write is inside any liveness census — which is
why they were silent 36 and 42 days with no signal of any kind.

1. **`daemon_manager.LOOPS` gains `regime` and `cross_asset`**, and both join
   the ghost-walker regex in `_unmanaged` — without that a stale regime loop
   is a ghost `clear_unmanaged` cannot see, the exact defect recorded beside
   that regex for `loop_executor.py` in 2026-09.
2. **The cross-asset sweep is idempotent on restart.** The fit still runs over
   the whole sweep, so no parameter moves; only the write is filtered.
3. **A stalled panel is declared** — one `panel-stalled` row per distinct
   stalled bar, carrying no `as_of_bar` so it cannot shadow a call.
4. **The regime loop records the stitch** (`seed_last_bar`, `seed_gap_days`)
   and writes **one row per call** rather than per poll.

**What the mechanism does that the check does not require.** The cluster's
done-line asks only that *something notices when they stop*. Registration
additionally **restarts** them on current code, raises a **P0 to Hussain's
phone** through the alerts loop, brings each under `HC.daemon_code`'s
code-freshness question, and puts both on the digest's `daemons:` line. And
items 2–4 are required by no check at all: they are what makes the
registration honest rather than a green light over a dead input.

**Where the build does not move the verdict, that is the finding.** The
cross-asset loop will run and still emit no live call, because its input has
no producer. That is recorded as a new fault rather than papered over, and the
loop now says so on its own record every start.

---

## §6 — Limits, stated

* **The stall row is a record, not an alarm.** Nothing grades
  `phase: "panel-stalled"` yet, because `artifacts/` is outside the liveness
  census (the first fault logged below). A reader must look at the log. The
  P0 covers the process; nothing yet covers the work.
* **`seed_gap_days` is recorded, not acted on.** A 43-day hole stitched to
  live ticks is now visible on every row; no consumer refuses on it, because
  there is no consumer. Whether a gap that wide should stop the loop labelling
  at all is a measurement nobody has made.
* **One row per call loses the within-day price path.** `live_price` and
  `ticks_since_bar_close` survive only on written rows. Nothing read them
  (measured: zero readers), which is why this was safe; if a consumer ever
  wants the path, this is the change that removed it.
* **PROVISIONAL on one point.** The CL-123 row says *"whether it belongs
  under the daemon manager is the runtime owner's"* call. The stated default
  is implemented, marked provisional in the code comment and surfaced in the
  addendum — not resolved.
* **The honest limit on the gate.** Five plants over three seeds is 15 plant
  runs, all of which must alarm. That proves the mechanisms are present and
  the twins quiet; it does not prove the registration survives a real reboot,
  which only a reboot shows.

---

## §7 — Dated addition, 2026-10-07: CL-131 ruled, and the move built

§1 and §3 above state that both loops write their live call store under
`artifacts/`, and that this is why nothing alarmed. **That was true when
written and is no longer.** CL-131 was ruled by Hussain in session the same
day (ledger addendum 633, his verbatim answer *"adopt it"*), and the build
landed here because both loop scripts belong to this cluster.

**What he adopted, as put to him at his request for "high level":**

> "We have a nightly check that raises an alarm if any of our record-keeping
> files stops being updated. But it only looks in one folder. Our two
> market-mood logs are kept in a different folder, so when one of them stopped
> for six weeks, nobody noticed. The simple fix is to move those two logs into
> the folder the check already watches. The alternative, pointing the check at
> the other folder too, would mean watching nearly 3,000 one-off files and
> crying wolf every night."

**Built, and measured after:**

| | Before | After |
|---|---|---|
| regime store | `artifacts/regime_loop_calls.jsonl` | `data/loop_state/regime_loop_calls.jsonl` |
| cross-asset store | `artifacts/cross_asset_regime_calls.jsonl` | `data/loop_state/cross_asset_regime_calls.jsonl` |
| stores the census returns | 145, **zero** under `artifacts/` | **147**, still zero under `artifacts/` |
| either store in the census | no | **both**, and neither skipped as already-wired |

**THE MOVE IS A COPY, AND THAT MATTERS FOR ONE REASON.** The ruling leaves the
old files frozen — not deleted, not rewritten — so the content was copied to
the new paths byte-identical (171,602 and 2,718 rows, sha256 equal both ways)
rather than the loops starting fresh. Had they started fresh, the cross-asset
restart guard would have found an empty log and re-swept all 1,696 bars, and
the forward record this cluster had just populated would have restarted.
Measured across the move: `--score` reads **n_scored 1013, monitor_auc 0.792,
Brier skill +0.0236** — identical either side of it. The record moved; it did
not restart.

Verified after the restart: the live stores gained rows at the new paths while
the frozen originals' mtimes did not move, and the cross-asset loop's own log
reads *"restart guard: 1696 sweep bar(s) already on the log, 0 appended"*
followed by its panel-stalled line — so the copy was read, not re-derived.

**The refusal is pinned as positively as the move.** Widening the census was
the alternative he declined, and a later session reading only the first half of
the ruling could "finish the job" by pointing `stores()` at `artifacts/`. A
test asserts the census reaches nothing under `artifacts/`.

**What is NOT done, and is not an oversight.** `scripts/mc_f11_regime_modules.py`
still reads the FROZEN `artifacts/` copy. The F11 measurement's basis is a
recorded window, and freezing it is what keeps that measurement reproducible;
repointing it would silently change what the gate measured. Stated here so the
next reader does not treat it as a missed reference.

**The alive baselines are NOT hand-written, deliberately.** The ruling asks for
them keyed on the new paths; a baseline here is the MEASURED spacing between a
store's own rewrites, and H16 forbids invented deadlines. Both paths are in the
census and neither is wired elsewhere, so the nightly keys them as it observes
rewrites — six before a provisional deadline exists. Until then a stall in
either is not yet seen, which is `store_liveness`'s own stated limit and not a
new gap. **What re-opens CL-131: another live store found under `artifacts/`.**
