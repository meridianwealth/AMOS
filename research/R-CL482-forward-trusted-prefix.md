# R-CL482 — the forward stage consumes only what R-TB-4 declares complete (CL-482)

*Session prod-c5, 2026-11-03. Cluster F43-TRUSTED-PREFIX-UNENFORCED, fault CL-482 (handed by Hussain, relayed by
amos-assistant, F43#2). Module `adaptive_apex/testing/forward_series.py`; gate
`scripts/mc_cl482_forward_trusted_prefix.py`; tests `tests/test_cl482_forward_trusted_prefix.py`. CL-490 (F16) is
sequenced BEHIND this build by R-CL490-1 (addendum 1029) and is NOT in it.*

## §0 — Pre-registration (written 2026-11-03 by prod-c5, BEFORE the gate first ran)

**The gap (R3).** R-TB-4 (ratified 2026-08-14): bars beyond the trusted count *"must not be consumed ... A consumer
that ignores the marker is the defect."* The forward stage ignores it. `scripts/t0_parity_run.py` and
`scripts/t1_paper_run.py` hand whatever the cache serves straight to `run_parity` and `step_paper`; the consumer
rule (`series/trusted_series.py` `trusted_reading`) has one caller, the creation loop. **What the system does today
in its absence:** a 24/7 or fx holder's paper step marks equity and takes a decision on a bar the vendor is still
writing, records that provisional value as forward evidence, and never revisits it (the step skips every bar at or
before its last date); T0 records a signal on the same bar, and a later run sees it "flip" when the bar completes.

**The proposal.** One consumer module for the forward stage, `forward_series.consumable(series, symbol, interval)`:
the trusted prefix where the record answers (state OK), the whole series where it cannot (the UNREACHED states,
named, as `trusted_series` already does for the sweep), and the reading carried beside the kept bars so the runner
can put the exclusion ON THE RECORD (R-TB-4: *"the exclusion visible rather than silent"*). A one-word policy
switch, `FORWARD_TAIL_POLICY` (`"enforce"` / `"record"`), reverts it. Both runners call it once per leg, before
anything consumes the series, and pass the kept bars to the step, to T0 and to the F16 consumed record (with the
trusted count of the KEPT series, so that record never claims a bar was untrusted when it was never consumed).

**Worlds** (seeded; a daily price path of WARMUP+40 history bars then 60 forward fetches; families ma_cross,
breakout, rsi_reversion, stretch_reversion, buy_and_hold at their cited grid points; `t1_paper.step_paper` and
`t0_parity.run_parity` called as shipped, on temp stores; sidecars written in the fetcher's own spelling):

| kind | the vendor | the sidecar |
|---|---|---|
| V0 settled | the newest bar is final when served | trusted = all bars (SESSION_CALENDAR) |
| V1 provisional | 24/7: each fetch's newest bar is the final value times exp(N(0, 0.4%)); corrected next fetch | trusted = all but the newest (UTC_GRID) |
| V2 undetermined | the newest bar is final but nobody can say so | trusted = all but the newest (UNDETERMINED) |
| V3 unreadable | as V1 | sidecar malformed (RECORD_MALFORMED) |
| V4 cutover | as V1; the status quo for the first 30 fetches, then the enforced arm on the SAME stores | as V1 |

**Arms.** A0 the status quo (whole series consumed); A1 the proposal (`consumable` with `"enforce"`). **Truth** is
the same engine run ONCE on the final, fully-corrected series in a fresh store (`step_paper` is a pure function of
its inputs and its state).

**Adoption rule (fixed now):** A1 is adopted only if ALL hold on both fixed seeds and the fresh seed:
- **I1 truth** — in V0, V1 and V2, A1's per-date equity and its trade list (date, side, fill) equal truth's within
  1e-12, every world.
- **I2 the gap is real** — ~~in V1, A0 misses truth (an equity date off by more than 1e-9) in at least 0.95 of
  worlds.~~ in V1, among worlds where truth HOLDS a position on at least one forward bar (the declared domain: a
  flat book's equity cannot carry a provisional close), A0 misses truth (an equity date off by more than 1e-9) in
  at least 0.95; the out-of-domain count is reported.
- **I3 no spurious STUCK** — no `pending_expired` in any A1 step of any world, V4 included.
- **I4 no-op where unreached** — in V3, A1's stores are byte-identical to A0's, and every A1 reading names
  RECORD_MALFORMED.
- **I5 parity** — in V1, A1 files no DEFECT_DATA_REVISION on any run; A0 files ~~at least one in at least 0.5 of
  worlds~~ at least one on every seed, its rate reported (a provisional signal "flipping" when the bar completes).

*Amended 2026-11-03 by prod-c5, BEFORE the gate first ran (the gate did not yet exist): I2's denominator included
worlds whose book is never in a position, where no provisional close can reach equity, so the criterion measured
the family mix rather than the fix; I5's 0.5 was a guess at a rate nobody had measured, where the gap claim is
existence. Neither change touches A1's criteria.*
- **I6 lag** — at every fetch, A1's last stepped date is A0's or the bar before it, never earlier.
- **I7 visible** — every A1 step that excluded a bar carries the exclusion on its record (the reading returned with
  `bars_excluded >= 1`, state OK).
- **I8 cutover** — ~~in V4, after the switch A1's equity matches truth's RETURNS on every date after the first
  post-switch step, and its level differs from truth's by exactly the one provisional mark the status quo already
  wrote (no compounding drift).~~ in V4, every date A1 steps after the switch equals (within 1e-12, equity and
  trades) the engine RESUMED from the status quo's own state at the switch and run once on the settled series:
  from the switch on, no new provisional value enters, and what the status quo already wrote is carried, not
  repaired. *Amended 2026-11-03, before the first run: the struck form is false for a correct build, because each
  status-quo step compounds its own provisional mark and a decision taken on a provisional close can leave a
  different position from truth's.*
- **I9 determinism** — two runs of a seed give identical summaries. **I10 hermetic** — nothing written outside the
  gate's temp folder and its record.

**Plants that MUST read RED:** P1 policy `"record"` (I1, I5); P2 exclude TWO bars (an off-by-one; I6, I1);
P3 the consumed record fed the WHOLE series while the step gets the kept bars (I7's twin: the record claims bars
the step never consumed); P4 a silent exclusion (the reading dropped; I7); P5 slice on a malformed record (I4).

**Found by the first (smoke) run, a defect of the GATE, not the build:** I6 compared `last_date` values and read
A1's `None` (no forward bar consumed yet) as earlier than A0's first forward bar, so it went red on 4 of 8 worlds a
seed for a correct build. On a provisional world's first fetch the only forward bar is the untrusted one; `None`
there IS the admission bar. The check now reads it so; the criterion (never more than one bar behind) is unchanged.

**Predictions (before the run):** A0 misses truth in essentially every V1 world (each fetch's newest bar is off by
~0.4%); A1 equals truth exactly in V0-V2; A1's T0 runs file nothing in V1 while A0's file in most worlds.

## Route (R4, in order)

The defect claim, with its file and quote: **`scripts/t1_paper_run.py` hands the served series straight to the
step — `r = _step(STATE, TELEMETRY, ..., series=series, ...)` — and `adaptive_apex/series/trusted_series.py`
states the rule it breaks: *"A consumer that ignores the marker is the defect."***

1. **Our own cached data** — ANSWERED. Station 1 (below): the rule reaches all 49 tester legs (state OK on every
   one) and today holds back one bar on 8 of them. Our own vintage ledgers (F16 station 1) show BTC-USD.CC's
   2026-11-01 bar served at 04:27 UTC that day and CORRECTED on the next fetch.
2. **The failing thing's own docstring** — `t1_paper.step_paper`: *"Idempotent: bars at or before the last
   processed date are skipped"* — so a bar consumed provisional is never revisited, which is the mechanism.
3. **Provenance and its scope** — R-TB-4 is ratified (2026-08-14) and scoped to every consumer, not to the
   creation loop; `market_data`'s own docstring: *"the declaration travels beside the data and the consumer's own
   rule decides"*.
4. **Who consumes the value** — T1's state feeds the running score, `holder_restatement`, T2's fill evidence and
   its promotion gate; T0's rows feed T2's parity streak. T2 places orders off its own gate and never off a T1
   pending decision (`scripts/t2_live_run.py`, the `_live_order` call follows `gate.passed`), so no live order
   timing moves.
5. **The store of what happened** — `data/tester/t1_state.jsonl` (prod-e0's replay: up to 0.79% of log return on
   HOLD-BTC-USD.CC-1d). The F16 consumed record (`data/tester/consumed_bars.jsonl`) does NOT exist yet: the
   current release r20261028-c10a975 predates F16, so no live loop has run that code.
6. **The ledger** — R-TB-4 ratified; CL-142 (F43) built the rule for the sweep; addendum 1029 (R-CL490-1)
   sequences CL-490 behind this build. No disposition of CL-482 exists; its row reads "Needs a ruling: no".
7. **External research** — below.

## Research, graded

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| A | Stark & Croushore 2002 (*J. Macroeconomics* 24(4)), Croushore & Stark 2001 (*J. Econometrics* 105(1)) — read for F16 (`research/R-F16-holder-restatement.md`), abstracts only, not re-read this session | errors look *"deceptively lower when using latest-available data rather than real-time data"* | the record must keep what the decision was TAKEN on; this build makes what it is taken on a COMPLETE bar, and the consumed record keeps it |
| B | EODHD, the vendor's own API page (selling the feed; quoted by prod-e0, read 2026-11-02) | *"Treat the last row of a 24/7 series as a partial bar that is still being written, not a settled close."* | the mechanism: the newest 24/7 / fx row is provisional by the vendor's own statement |
| B | this estate's R-TB-4 (ratified 2026-08-14), quoted in `adaptive_apex/series/trusted_series.py` | *"must not be consumed ... with the exclusion visible rather than silent"* | the rule, and why the exclusion rides on T0's row and T1's period row |
| C | Wealth-Lab staff, forum (wealth-lab.com/Discussion/5504); cephalopod thread (threadreaderapp 1599071391973711872) | acting on the current bar's indicator at its close *"is possible by looking ahead"*; form the signal *before* the price you trade at is observed | shapes: a decision on a still-forming bar is look-ahead unless the fill is provably later than the information |
| C — ARGUES THE OTHER WAY | Quantra community thread (quantra.quantinsti.com/.../26696) | the author assumes signals are *computed seconds before the close* and executed near it: a partial-bar decision taken deliberately, near-close ~ close | the case FOR consuming the forming bar: latency. It does not apply here (below) |

**The source that argues the other way, and what it changed.** Consuming a forming bar can be right when the FILL
is at that same bar's close: the decision buys time it would otherwise lose. T1's fill is the NEXT bar's close
(`step_paper`: *"execute yesterday's decision at TODAY's close"*), so waiting for the bar to complete costs no fill
bar at all, and the gate's I1 and the live replay show it: the same trades on the same bars. What it changed: the
build was checked for exactly that cost (the lag invariant I6, the live before-and-after's fill bars) rather than
assuming it away, and the one real cost — wall-clock on UNDETERMINED venues — is stated as a limit.

## Reconciliation — code, vault, research

- **Code**: the sweep honours R-TB-4 (F43, CL-142); T0 and T1 did not; T2 reads T1's state, not the cache.
- **Vault**: R-TB-4 ratified for every consumer; CL-482's row (no ruling needed); R-CL490-1 sequences CL-490 here.
- **Research**: the vendor says the last 24/7 row is partial (B); real-time vintages are the honest basis (A); the
  practitioner case for a partial-bar decision is a latency case (C) that T1's next-bar fill removes.
- **Where they disagree, and why**: the vault rules a consumer rule for every consumer and the code applies it in
  one — **unbuilt intent**, which is this build. The practitioner literature's partial-bar decisions rest on a
  fill-at-this-close **assumption the engine does not make**.

**Agreement:** the three legs agree that the forward stage must step only bars the record calls complete and say
what it held back; the one apparent disagreement (a partial-bar decision can be right) dissolves on the engine's
next-bar fill, and the simulation and the live replay are the legs that measured it.

## Measurement (our own stores, 2026-11-03, HEAD 2eac2987)

- **Station 1 — the row's claim, re-measured** (`trusted_reading` on each leg's series as the runners load it,
  read-only): all 49 legs state OK; 8 hold back one bar — CHFSGD.FOREX and CHFZAR.FOREX (SESSION_CALENDAR, the fx
  day not yet closed), BTC-USD.CC (UTC_GRID), and five non-US equities at basis UNDETERMINED (ABBN.SW, 009150.KO,
  005930.KO, AI.PA, ASML.AS: by addendum 768's fallback their newest daily bar is never declared complete).
- **Before-and-after on the money path** (the shipped `step_paper` from each leg's admission on today's cache,
  temp stores, (a) whole series, (b) kept): on every date both arms stepped, equity identical (max |log
  difference| 0.0) and trades identical; 8 legs one bar behind the raw cache; HOLD-AI.PA-1d and HOLD-ASML.AS-1d's
  entry, which the status quo filled on the UNDETERMINED 2026-11-02 bar, is held as `pending` and fills at that
  same bar's close once the record can call it complete. No decision moves to another bar.
- **The health checker's lane question** (`adaptive_apex/health/forward_lane.py`): BEHIND is *"older than the
  series' SECOND-newest bar"*, so a lane held back exactly one bar reads CURRENT; no false alarm.

## Simulation — `scripts/mc_cl482_forward_trusted_prefix.py`

Pre-registered in §0 (three criteria amended BEFORE the first run, struck in place with the reasons). 200 worlds a
seed (40 of each of five kinds), 60 daily fetches each, the shipped `step_paper`, `run_parity`, `consumable` and
`record_consumed`. Record `artifacts/mc_cl482_forward_trusted_prefix_2026-11-03.json`.

| seed | I1 fails | A0 miss rate, V1 in domain (out of domain) | spurious STUCK | I4 fails | A1 / A0 parity defects in V1 | I6 / I7 / I7c / I8 fails | verdict |
|---|---|---|---|---|---|---|---|
| 3 | 0 | 1.00 (1) | 0 | 0 | 0 / 9 worlds | 0 / 0 / 0 / 0 | all hold |
| 41 | 0 | 1.00 (3) | 0 | 0 | 0 / 11 worlds | 0 / 0 / 0 / 0 | all hold |
| fresh 20261103 | 0 | 1.00 (5) | 0 | 0 | 0 / 10 worlds | 0 / 0 / 0 / 0 | all hold |

Plants: P1 (policy record) RED on I1; P2 (two bars held back) RED on I6; P3 (consumed record fed the whole
series) RED on I7; P4 (silent exclusion) RED on I7; P5 (slice on an unreadable record) RED on I4. I9
deterministic; I10 hermetic (an audit hook on every open-for-write: none outside the temp root). **GREEN — 3
seeds, 5 plants.**

- **The gate was wrong about itself once, found by running it** (§0's dated note): I6 read `None` as earlier than
  A0's bar on a provisional world's first fetch. The criterion did not change; the reading of `None` did.
- **Predictions, against the run.** A0 misses truth in essentially every in-domain V1 world: 1.00 — HELD. A1
  equals truth exactly in V0-V2: 0 failures — HELD. *"A0's T0 runs file in most worlds"*: 9, 11 and 10 of 40 —
  **FAILED**: a 0.4% provisional error flips a threshold rule's signal in about a quarter of 60-fetch worlds, not
  most. The criterion as amended before the run (at least one a seed) holds; the failed prediction is recorded.

## Break-test before adopting

| check | result |
|---|---|
| reused holdout | none: nothing judged is re-read; the forward record moves to final values, no held-out window is touched |
| hindsight labels | none: completeness is the RECORD's declaration (R-TB-4's *"declared, not inferred"*), never a clock or a later look |
| small N per cell | the gate's rates are over 40 worlds a kind on three seeds; the live measurement is per leg, no statistic pooled |
| uncounted trials | none: nothing is selected |
| cost differences | none: the same cost_side on the same fill bars (I1, and the live replay's identical trades) |
| a settled ruling it re-opens | none: R-TB-4 applied as ratified; R-CL480-1/2 untouched; T0's window stays 30 (CL-490 is its own act, R-CL490-1) |
| an existing module it duplicates | `series/trusted_series.py` (REUSED, the only reader); `research/bar_io.py` `load_trusted_bars` (dead, a creation-side loader, not reused); `holder_restatement.record_consumed` (reused, now fed the kept bars) |
| the transition on the live stores | a leg whose last step consumed a provisional bar steps nothing until the trusted prefix passes it, then resumes on the immediately next bar (I8: equal to the engine resumed from that state on the settled series; I3: no carried decision expires). What the status quo already wrote is CARRIED, not repaired — stated below |

## Limits, stated

- a provisional value the status quo already consumed stays in `t1_state.jsonl` — LIMIT — append-only; the F16 reading attributes it (cause INCOMPLETE_AT_CONSUMPTION where the consumed record has it, which no live loop has yet written)
- on a venue whose newest daily bar the record can never call complete (basis UNDETERMINED, addendum 768's fallback), paper evidence arrives one tester cycle later — LIMIT — the fill bar does not move; the venue calendars are addendum 768's
- the fix reaches the live loops only when a release carrying it is adopted — LIMIT — the current release r20261028-c10a975 predates it (and F16); adoption is Hussain's authority (F109)
- only T0 and T1 are in scope; T2 reads T1's state, the creation loop already honours R-TB-4 — LIMIT — `holder_restatement.measure` reads the whole cache on purpose (it compares vintages)
