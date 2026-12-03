# R-CL780 — the regime loops' recorded staleness, and the daemon policy (F211-REGIME-STALL-UNGRADED)

Session A1, worktree wt-A1, 2026-11-20. Hand: F211-REGIME-STALL-UNGRADED, row CL-780,
dispatched from batch B-9, **RESEARCH ONLY to station 3 (ruling-blocked)**. Nothing in
the code is changed by this note. Base: 29c87657.

**Four-step: step 1 of 4**

The row (vault `05-build/open-items.md:1376`), quoted: *"A stalled cross-asset panel and a
long regime seed gap are recorded and graded or alerted by nothing; the live regime loop
still reports a 78-day seed gap after CL-739; the daemon policy is still provisional.
Carries register row L24 (b)-(d) (`CR-REGIME-LIFECYCLE`), whose Status reads OPEN."*
Needs ruling: *"**YES** — (d) only"*.

The three parts, as L24's 2026-10-09 note (addendum 665/672) names them:
- **(b)** *"nothing grades the `panel-stalled` phase"*;
- **(c)** *"`seed_gap_days` is recorded and acted on by nothing, 44-48 days and growing"*;
- **(d)** *"Hussain's confirm on the PROVISIONAL default that these loops belong under the
  daemon manager"* (`scripts/daemon_manager.py`, the comment above `"regime"` in `LOOPS`:
  *"PROVISIONAL. The CL-123 row says 'whether it belongs under the daemon manager is the
  runtime owner's' call."*).

## 1. Route (R4), in order

| Step | What was read | What it answered |
|---|---|---|
| 1 own cached data | `data/loop_state/regime_loop_calls.jsonl`, `cross_asset_regime_calls.jsonl`, `cross_asset_panel.json`, `data/health/alive_baselines.json`, `data/daemon/*` (live tree, read-only) | §4 measurements. The 78-day clause no longer holds. |
| 2 docstrings | `scripts/regime_loop.py` `seed_gap_days` (*"recorded, never a decision input"*); `scripts/cross_asset_loop.py` `panel_has_stalled` (*"`written == 0` with a non-empty sweep is the stall"*); `adaptive_apex/health/checkers/alive.py` (*"The SPACING BETWEEN WRITES of a store ... a stall cannot move the limit it is judged by"*); `adaptive_apex/data_vendors/freshness.py` (*"Is the newest bar the newest bar there SHOULD be?"*) | A `panel-stalled` row means "this RUN found no new bar", not "the panel is behind". |
| 3 provenance and scope | `read_daily` docstring (*"~~The seed read `run_specifications.load_prices()`~~ - artifacts price files written once ... so every restart stitched an 80+ day hole"*); CL-739 | The 78-day gap's cause was the retired seed reader, replaced under CL-739. |
| 4 who consumes | grep `regime_loop_calls\|cross_asset_regime_calls` over `adaptive_apex scripts tools`: `adaptive_apex/testing/regime_sizing_shadow.py` (`CALLS_REL`, cross-asset calls, SHADOW, no money), `adaptive_apex/runtime/regime_exit.py` (a docstring mention), `scripts/daemon_manager.py` | The per-asset call store has no decision reader; the cross-asset store has one SHADOW reader. |
| 5 store of what happened | `data/daemon/deploy_decisions.jsonl`; `py -3.14 scripts/daemon_manager.py status` from `releases/current` | Both loops RUNNING under the manager on r20261118-9af1181. |
| 6 ledger | `MILESTONE_LEDGER.md` grep `L24 (d)`: line 81424 (the ask list, *"confirm or reverse the provisional default"*) and line 105002 (the CL-771 list of rulings owed). No disposition. | (d) is unruled. R2: not re-asked, because never answered. |
| 7 external | §6 (Step 2, next commit) | — |

Clause (b) of R4 (silence is not an explanation) applied: (b) and (c) are not called
closed because no one complained; §4 replays the graders that cover them.

## 2. What exists (S3 / S4)

`tools/capability_inventory.py --check`: `stale` (191 modules), `stall` (49), `publication
lag` (8), `freshness` (16), `data age` (1); `input staleness` and `bar age` match nothing.
The ones that bear:

- `adaptive_apex/health/checkers/alive.py` — ALIVE, the store-liveness census: XmR
  deadline on the spacing between a store's writes, FIRM at 20 spacings, AMBER past the
  deadline, RED on the third consecutive.
- `adaptive_apex/data_vendors/freshness.py` + `adaptive_apex/health/freshness_wire.py`
  (I22, `HC.freshness`): cache series graded nightly in missing bars against each venue's
  calendar, aggregated per vendor; `adaptive_apex/alerts/rules.py` `stale_traded_series`
  raises P1 *"TRADED SERIES STALE"* for a traded symbol.
- `adaptive_apex/runtime/publication_lag.py` — measured publication lag; daily EODHD files
  are out of its scope (`adaptive_apex/series/vintage_arrival.py`: *"Daily files are out of
  scope: their close needs a session calendar this reader does not hold"*).
- `scripts/daemon_manager.py` `LOOPS` + `scripts/loop_alerts.py` `daemon_liveness` +
  `alerts/rules.py` `daemons_down` (P0) — the loops' lifecycle and alarm.

## 3. Differential (at least two candidate gaps)

- **G1 — no grader exists for a stalled panel or a stale seed** (the row's reading). Evidence
  for: no code reads `seed_gap_days` or the `panel-stalled` phase (grep, §1 step 4).
  Evidence against: ALIVE and HC.freshness grade the underlying conditions, not the fields.
- **G2 — the conditions ARE graded, by mechanisms built after CL-194 was written (CL-131's
  move under `data/`, addendum 634; ALIVE's spacing baseline, I08; I22; CL-739's seed), and
  what is missing is only the record that says so.** Separating evidence: a replay of each
  grader on the stall the row names (§4.2, §4.3).
- **G3 — the `panel-stalled` row is itself mis-specified**: it fires on every run that finds
  nothing new, so grading the rows would grade restarts, not stalls. Separating evidence:
  the age distribution of the 71 rows against closed sessions (§4.2).
- **G4 — (d) is the only open part, and it is a ruling, not a gap.**

## 4. Measured on our stores (live tree, read-only, 2026-11-20 ~18:10Z)

### 4.1 The 78-day seed gap is gone (part (c)'s premise)

`regime_loop_calls.jsonl` (53.3 MB), rows by month and `seed_last_bar`:

| month | seed_last_bar | rows |
|---|---|---|
| 2026-08 / 09 | (field absent) | 157,342 / 14,240 |
| 2026-10 | 2026-08-21 / 08-24 / 08-25 | 166 / 166 / 1,328 |
| 2026-11 | 2026-08-21 / 08-24 / 08-25 | 47 / 47 / 376 |
| 2026-11 | **2026-11-17 / 11-18 / 11-19** | **18 / 78 / 24** |

Every row since 2026-11-19T02:17Z (first poll of r20261118-9af1181) carries `seed_gap_days`
1. The newest row, 2026-11-20T11:03:58Z: `"seed_last_bar": "2026-11-19", "seed_gap_days": 1`.
**The row's clause "still reports a 78-day seed gap after CL-739" was true when CL-780 was
logged (2026-11-17T00:00Z row, `seed_gap_days 78`) and stopped being true when CL-739's code
reached the loop by release.** Derived from data, the store named.

### 4.2 The `panel-stalled` rows, and who grades the panel

`cross_asset_regime_calls.jsonl`: 6,729 rows, **71** `panel-stalled` (55 in October, 16 in
November). Each row's panel newest bar against `recorded_at`, counting US sessions that had
CLOSED (21:00Z, weekdays; no publication lag allowed) and are absent:

| closed-but-absent sessions | rows |
|---|---|
| 0 | 28 |
| 1 | 37 |
| 33-34 | 6 (all 2026-10-07, panel ending 2026-08-20: the real stall CL-123 found) |

65 of 71 rows sit inside one session of normal EOD publication: they record a run (a
restart) that found nothing new. `freshness.assess` at day resolution reads 32 of those 65
stale (`missing_bars` 2) — the day-granularity false-stale its own docstring warns of for
an early-UTC look. **A grader on these rows would grade restarts (G3).**

The panel itself, `data/loop_state/cross_asset_panel.json`: `refresh`'s no-new-day path
returns without writing it (`adaptive_apex/runtime/cross_asset_panel.py`, the `"unchanged":
True` return), so a stalled panel stops being written. ALIVE holds 29 spacings for it
(`data/health/alive_baselines.json`; FIRM, ≥ `BASELINE_FLOOR` 20); its XmR deadline,
computed with the checker's own `XMR_CONSTANT` 2.66 from those spacings: **4.28 days**
(max spacing seen 4.0, p90 3.26, median 1.0). `alive_last_write.json` carries the store
(`quiet 0`), so the nightly looks at it. **The 48-day stall of August-October would read
AMBER from day ~4.3 and RED two looks later.** That is arithmetic on the shipped rule and
the live baseline, not yet a run of `check_alive` on a planted store — the replay is owed
before (b) can be marked done (memory: replay before claiming a check catches).

Deadlines of the sibling stores, same computation: `cross_asset_regime_calls.jsonl` 3.82 d
(n 32), `regime_loop_calls.jsonl` 1.53 d (n 40).

A BREAK of ALIVE here, recorded as a prediction: it is calendar-blind. Thanksgiving
(Thursday 2026-11-26, NYSE closed) makes the expected spacing from the Wednesday bar to the
Monday bar about five days, over the 4.28 deadline: **predicted one or two AMBER looks on
`cross_asset_panel.json` around 2026-11-30 and no RED** (RED needs three consecutive).
Falsifiable on the nightly's receipts.

### 4.3 The seed's staleness is graded at the cache (part (c))

Since CL-739 the seed reads `regime_proposals.load_series` → `market_data.get_bars` at 1d,
i.e. `data/cache` series with sidecars, which `HC.freshness` (I22) grades nightly per
vendor and `alerts/rules.py` `stale_traded_series` raises P1 on for a traded symbol. A
78-day-old seed series would be `missing_bars` 78 on a crypto venue (every day open), far
past the one-session tolerance. What HC.freshness does NOT do: name the regime loop as the
consumer (vendor aggregate, the worst series named), and the loop reads its seed once per
process start. The field `seed_gap_days` stays a provenance record, as its docstring
states; nothing decides on the per-asset labels (§1 step 4).

### 4.4 The loops under the manager (part (d))

- `daemon_manager.py status` (from `releases/current` → r20261118-9af1181): `regime
  RUNNING pid 21892`, `cross_asset RUNNING pid 6380`, both on 9af1181e.
- `deploy_decisions.jsonl`, rows naming each loop: regime START 9, RESTART 5,
  RESTART_RELEASE 4, DEFER_UNCOMMITTED 10; cross_asset START 9, RESTART 5,
  RESTART_RELEASE 4, DEFER_UNCOMMITTED 11.
- Regime loop process starts (distinct first-poll minutes): October 59, November 15;
  1,450 `first-poll` rows in all (20 series per start).
- **Trap, recorded (S4):** a WMI `Win32_Process` CommandLine query from this session finds
  NO `regime_loop` or `cross_asset_loop` process, and `Get-Process 21892` returns no start
  time or path, while the manager reads RUNNING. The managed processes are not readable from
  a session shell. An absence claim from WMI would have been false.

### 4.5 Side finding, routed (R4 step 6): already logged as CL-960

At 2026-11-20T11:03:58Z twenty regime rows and at 11:06:59Z one `panel-stalled` row were
written to the LIVE stores stamped `release r20261119-784e31a`, a release whose build
reads `gate_status FAIL` (`data/governance/release_acts.jsonl`) and which was never
current (`releases/current` → r20261118-9af1181 since 2026-11-19T10:01Z). Same minute
range: a creation `run_start` (`bg_events.jsonl`, 10:56:15Z, code r20261119-784e31a). This
is CL-960 (*"`tools/release.py inventory` without `--hermetic` runs every loop of an
UNADOPTED release ... one pass each against the LIVE root"*). The regime and cross-asset
rows are further evidence for CL-960, not a new fault. One of the 71 stall rows is
therefore not the managed loop's.

## 5. Gap (R3), as far as research can name it before the ruling

- **(b)**: no gap in the mechanism — ALIVE grades the panel store, and the stall rows are
  the wrong thing to grade (G2 + G3). What is missing is (i) a replay proving ALIVE catches
  a planted panel stall on the shipped path, and (ii) the record: L24's Status still says
  "nothing grades". Plus the calendar-blindness break above, which is ALIVE's, not this row's.
- **(c)**: no gap in the mechanism since CL-739 — the seed reads the graded cache. Missing:
  the replay (a planted stale seed series read through `freshness.assess` and
  `stale_traded_series`) and the record.
- **(d)**: a ruling, owed by Hussain: confirm or reverse the provisional default.

## 6. Classification (drill step 6)

(b) and (c): health-checker evidence and a register record; no money, venue order,
universe, compliance, §51/§46.3 amendment, append-only rewrite, external send or new number
in a decision path. (d): a runtime-ownership ruling (the row's own *"the runtime owner's"*);
not Sharia, not money, not a live order — eligible for a provisional build under ledger
0766b79b once its four steps read READY, but this hand is research only.

## 7. Pre-mortem

Assume in a month (b)/(c) are found still ungraded: (1) ALIVE's panel baseline learned a
long spacing (a holiday, an outage) and the deadline widened past a real stall — the XmR
limit is on spacings, and one 48-day spacing would move it; (2) the panel's i2 sibling or a
future refresh starts rewriting `cross_asset_panel.json` on the unchanged path, so the store
looks fresh while stalled — exactly CL-194's shape moved one file over; (3) the seed reader
is changed back to a non-cache path. Each is a plant the replay owes.

## 8. Step 1 — every option for each open part, broken alone on our stores

### 8.1 (d) the daemon policy

| Option | What it is | Break, measured on the stores |
|---|---|---|
| **D1 confirm** | Both loops stay standing processes under `daemon_manager.py` (today's state since addendum 626). | Restarts are frequent (regime: 59 starts in October, 15 in November) and each start writes 20 `first-poll` rows (1,450 in all) and, on the cross-asset side, a `panel-stalled` row when nothing is new (65 of 71 such rows, §4.2). The cost is record noise, not a wrong call. A manager restart also brings in only ADOPTED code (RESTART_RELEASE 4 each), and the one wrong-code write seen (§4.5) came from outside the manager (CL-960). No break that reaches a decision. |
| **D2 reverse** | Neither loop is a standing process; run on demand. | CL-123's own measurement: on demand, the per-asset call store's last row was 2026-09-01 and the cross-asset 2026-08-26 when found on 2026-10-07 (36 and 42 days of silence). `regime_sizing_shadow.py` reads `cross_asset_regime_calls.jsonl` each tester cycle and would starve. `daemons_down` (P0) would no longer see them. Breaks on the record. |
| **D3 split** | Regime (60 s Kraken poll) stays standing; cross-asset becomes a once-daily scheduled pass after EOD publication. | The cross-asset loop polls every 60 s for a panel that advances once a day (`cross_asset_run.log`: 4,848 lines, the tail all *"already current through 2026-11-19"*) — waste, but harmless. A scheduled pass leaves `LOOPS`, which is the one table `daemon_liveness` iterates, so it loses the P0 alarm unless a second lifecycle is built; R-F72-1 (ratified, addendum 752) already rules the pattern "a standing loop under the daemon manager at the CONSUMER's cadence", so D3 re-opens a settled pattern and duplicates the manager. Breaks on two checklist items. |

### 8.2 (b) the panel stall

| Option | What it is | Break |
|---|---|---|
| **B1 grade the `panel-stalled` rows by calendar missing bars** (`freshness.assess`) | Read each stall row; stale when bars are missing. | 32 of the 65 restart rows read stale at day resolution (§4.2): false alarms on most early-UTC restarts. Grades restarts. |
| **B2 grade the rows instant-aware** (sessions closed + measured publication lag) | As B1, against the instant. | EODHD daily publication lag is UNMEASURED (`vintage_arrival.py` scope); R4 (c) forbids reading the absence as a bound. With a two-session a-priori tolerance it flags exactly the 6 genuine rows and 0 of 65 — but it is a new grader beside ALIVE, and a dead loop writes no rows at all, so it misses the stall CL-123 actually was. |
| **B3 rely on ALIVE on `cross_asset_panel.json`, prove it, correct the record** | No new grader. | Calendar-blind (Thanksgiving prediction, §4.2); deadline can widen after one long spacing (pre-mortem 1). Both are ALIVE-wide properties, owed to ALIVE's owner if they bite, not to this row. |

### 8.3 (c) the seed gap

| Option | What it is | Break |
|---|---|---|
| **C1 alert on `seed_gap_days` > N** | A health read of the row field. | N is a new number; the field is set once per process start, so it measures the seed at start only. Duplicates HC.freshness on the same series. |
| **C2 refuse to label past N** | Make the gap a decision input. | Contradicts the field's own contract (*"never a decision input"*), adds a new number in a path, and nothing consumes the labels for a decision (§1 step 4). Drill step 6: STOP class. |
| **C3 rely on HC.freshness on the seed's cache series, prove it, correct the record** | No new grader. | Vendor-aggregate: names the worst series, not the regime loop; reads the cache, not the seed the running process holds (a process seeded from a stale cache and never restarted keeps that seed — but it stitches live bars from then on, so the stale part does not grow). |

Steps 2 (graded full-text sources at each break), 3 (refine and recommend) and 4
(pre-registration, then simulation) follow, each its own commit.

## 9. Step 2 — research at each break, graded (addendum 411's scale)

**Four-step: step 2 of 4**

Gathered by a research leg for this session on 2026-11-20. Each source below was read in
FULL TEXT. "Direct" means read whole from the PDF, with quotes as in the bytes. "Via fetch"
means the full page went through a fetch summariser: those quotes are as returned and are
marked so. Sources read at abstract depth only are listed as NOT USED.

### 9.1 Sources

| # | Source | Read | Grade | Quote | Scope |
|---|---|---|---|---|---|
| S1 | Chandra & Chen, "Whither Generic Recovery from Application Faults?", DSN/FTCS 2000 | direct | **A** | *"We find that 72-87% of the faults are independent of the operating environment and are hence deterministic (non-transient)."* / *"only 5-14% of the faults were triggered by transient conditions"* | 139 bugs in Apache, GNOME and MySQL, classified from bug reports |
| S2 | Lowell, Chandra & Chen, "Exploring Failure Transparency and the Limits of Generic Recovery", OSDI 2000 | via fetch | **A** (agrees with S1) | *"applications with Bohrbugs inherently violate Lose-work."* | generic recovery that preserves state; a restart that rebuilds from a store is outside its model |
| S3 | Gray, "Why do computers stop...", Tandem TR 85.7, 1985 | via fetch | **B**: Tandem sold process-pair (NonStop) systems | *"one out of 132 software faults was a Bohrbug, the remainder were Heisenbugs"*; Gray calls it *"The one experiment I did"* | Tandem system software, 1985; not replicated, and contradicted by S1 |
| S4 | Candea & Fox, "Crash-Only Software", HotOS 2003 | direct | **E** (peer-reviewed workshop position paper; its 78% figure is cited from the authors' own other work) | *"recovery code is exercised every time the system starts up"*; *"Components themselves can also implement progress counters that more accurately reflect application semantics, but they are less trustworthy, because they are inside the components."* | idempotent request/reply services, state kept in stores |
| S5 | Google SRE Book ch. 25, "Data Processing Pipelines" | via fetch | **C** (Google sells cloud and monitoring; no data) | *"if a data processing problem is continuous or will organically grow to become continuous, don't use a periodic pipeline."* | large multi-worker batch pipelines |
| S6 | Google SRE Workbook, "Data Processing Pipelines" | via fetch | **C** | *"Alerting on the symptom (versus the cause) reduces monitoring gaps."*; the SLO form *"The oldest data is no older than Y"* | data age and job completion, not write spacing |
| S7 | Google SRE Book, "Monitoring Distributed Systems" (the other side of S6) | via fetch | **C** | *"White-box monitoring therefore allows detection of imminent problems, failures masked by retries"* | general monitoring practice |
| S8 | Human, Kritzinger & Chakraborti, "Robustness of the EWMA control chart for individual observations", J. Applied Statistics 38(10), 2011 (preprint) | direct | **A** (its simulations match Borror, Montgomery & Runger 1999) | *"An excessive number of false alarms will be expected under this chart for the t, gamma and the contaminated normal distributions."* For Gam(1,1) with the MR/d2 sigma estimator, m=50: in-control ARL 27-49% short of nominal (Table 4) | EWMA, i.i.d. data; λ=1 (pure Shewhart) not tested; no calendar structure |
| S9 | McNeese, "Control Charts and Non-Normal Data", SPC for Excel, 2014 (the other side of S8) | via fetch | **B**: BPI Consulting sells SPC for Excel | *"Data do not have to be normally distributed before a control chart can be used – including the individuals control chart."* | one simulated series of 100 points |
| S10 | JMP, "Rare Event Control Charts" | via fetch | **C** (vendor documentation of its own tool) | *"using a T chart avoids flagging numerous points as out of control."* | mechanism only, no measurement |

NOT USED, read at abstract depth or not at all: Wheeler, "Hazardous Ideas About Charts for
Individual Values" (Quality Digest, 2026; paywalled after the introduction); Armstrong
2003 (thesis, not rendered); Candea et al., "Microreboot" (OSDI 2004); Borror et al. 1999,
Montgomery & Mastrangelo 1991, Wheeler 1991, Montgomery's textbook (each cited only
second-hand in S8 or the SAS/QC documentation). The Erlang/OTP supervision documentation
and the SRE cron chapter were read but carry no measurement (C) and decide nothing here.

### 9.2 What each break meets in the research

- **D1, confirm.** The A sources (S1, S2) undercut the reason `scripts/daemon_manager.py`
  states for restarting: it cites Gray (S3) as grade A, but by this scale it is **B**,
  with the seller named, and S1 contradicts its 1-in-132 figure. **D1 does not rest on
  restart curing faults, though.** It rests on CL-123's measured silence and on the P0
  alarm in `daemons_down` (§8.1), and on RESTART_RELEASE bringing adopted code in. S4's
  condition for crash-only (idempotent restart, state in stores) is the shape CL-123
  built: the `recorded_bars` restart guard and `should_record`. The grade on that comment
  is a record correction to make with any build, not a reason to reverse. No break of D1
  grows.
- **D2, on demand.** S5 (C) agrees with the store evidence: periodic is fragile for work
  that becomes continuous. It shapes and does not decide. CL-123's 36-42 days of silence
  is our own measurement and decides.
- **D3, cron the cross-asset loop.** No A source compares a supervised loop with cron for
  daily-cadence work; S5 is silent on a single polling process. The break stays our own:
  it re-opens R-F72-1 and leaves the one alarm table.
- **B1/B2, grade the `panel-stalled` rows.** This is the producer's self-report. S4 says
  such counters carry more meaning but are *"less trustworthy, because they are inside the
  components"*. S7 (C) is the other side: internal signals catch failures that retries
  mask. Our §4.2 measurement decides it: 65 of 71 rows are restarts, so the self-report
  here says less, not more.
- **B3, rely on ALIVE.** S6 (C) favours grading the symptom on the output side, but as data
  AGE, not write spacing. ALIVE's spacing equals data age for `cross_asset_panel.json` only
  because the unchanged path writes nothing (§4.2). Pre-mortem 2 is that equivalence
  breaking. S8 (**A**) is against ALIVE's statistic: on skewed spacings (exponential-like)
  XmR limits from MR/d2 run 27-49% short of the nominal in-control run length, so they
  raise more false alarms than nominal. S9 (B, seller named) argues for robustness. No
  source tests calendar-structured spacing, either way. This is ALIVE-wide, and it already
  carries its own measured answer: addendum 501's simulation, *"false alarms per 100 healthy
  nights 0.00 against 1.55 on a daily writer"* (`alive.py` docstring), plus the three-look
  RED. The Thanksgiving prediction (§4.2) is where our data tests S8 on this store.
- **C1/C2/C3, the seed gap.** No external source bears beyond S6/S7. C2 stays a STOP
  class on the drill's own terms.

### 9.3 E — worth pre-registering

S8 leaves one question no source answers: on a calendar-driven writer, does the deployed
XmR deadline (a) flag holiday spacings and (b) widen enough after one long spacing to miss
a real stall? Step 4 replays each regime store's own write-spacing history through
`AliveBaselines.deadline` and `check_alive`. It plants a panel stall, a stale seed series
through `freshness.assess` / `stale_traded_series`, and a long-spacing contamination, then
counts signals by weekday or holiday against the planted truth.

## 10. Step 3 — refine and recommend

**Four-step: step 3 of 4**

No option is added in this step, so no new option needs breaking (§8 stands for every
option recommended here).

### 10.1 The recommendation, and why

- **(d): D1, confirm the default.** Both regime loops stay standing processes under
  `scripts/daemon_manager.py`. The reason is our own measurement, not Gray: on demand they
  were silent for 36-42 days (CL-123), `daemons_down` P0 sees only `LOOPS`, the shadow
  consumer reads the cross-asset calls each tester cycle, and R-F72-1 (ratified, addendum
  752) already rules this pattern. D2 breaks on the record. D3 re-opens R-F72-1 and has no
  A source for it. **The one correction D1 carries:** the `LOOPS` comment's *"Gray 1985
  ... grade A"* should read grade B, with the seller named and S1 cited against it. That is
  a comment edit, made with the build on the ruling and not here.
- **(b): B3, no new grader.** ALIVE on `data/loop_state/cross_asset_panel.json` is the
  grader. The `panel-stalled` rows stay a record of what a run found, and are not graded:
  65 of 71 are restarts (§4.2), and a dead loop writes none. What is owed is PROOF, not a
  mechanism:
  - (i) a planted panel stall run through the shipped `check_alive` with the store's
    baseline, which must read AMBER then RED;
  - (ii) a plant that a no-new-day `refresh` leaves `cross_asset_panel.json` unwritten
    (pre-mortem 2: the equivalence B3 rests on);
  - (iii) L24 (b)'s Status corrected as DONE-SINCE with that proof.
- **(c): C3, no new grader.** HC.freshness and `stale_traded_series` grade the seed's cache
  series. Owed:
  - (i) a plant that a stale seed series reads stale through `freshness.assess`;
  - (ii) a plant that the regime loop's seed reads the cache path (`read_daily` →
    `regime_proposals.load_series`), so pre-mortem 3 is guarded;
  - (iii) the record. C1 duplicates HC.freshness, and C2 is a STOP class.
- **CL-780's own text** says *"still reports a 78-day seed gap after CL-739"*. That clause
  was true on 2026-11-17 and is false since 2026-11-19T02:17Z (§4.1). Correct it by a dated
  note, never by rewriting it.

### 10.2 What the mechanism does that the check does not require (R3)

The proof plants test the shipped grader on the condition, not on the row field, so they
also cover a DEAD loop (no rows at all), which grading `panel-stalled` or `seed_gap_days`
could never cover. Plant (ii) of (b) guards the one assumption under B3, so a later change
to `refresh` that rewrites an unchanged panel is caught.

### 10.3 Criteria fixed now, before step 4's pre-registration

Each is judged PER STORE, not pooled across the three stores, so a good result on one store
cannot hide a failure on another.

- **K1.** The planted panel stall is AMBER by the first look past 4.28 days and RED by the
  third.
- **K2.** A replay of `cross_asset_panel.json`'s own 29 spacings raises no AMBER on a
  non-holiday spacing.
- **K3.** One planted 48-day spacing added to the baseline: report how far the deadline
  widens. If it widens past 14 days, that is a finding against ALIVE, logged through the
  door and not fixed here. The 14 days is CHOSEN A PRIORI: two calendar weeks, the longest
  NYSE closure on record plus margin.
- **K4.** A stale seed series reads stale; a current one does not.

The Thanksgiving prediction (§4.2) is scored when the nightly receipts arrive, apart from
the simulation.

Provisional: (b) and (c) close as DONE-SINCE only on the step-4 proof. (d) is Hussain's
ruling, asked through amos-assistant as R-CL780-1 once the four steps read READY.

## 11. Step 4 — pre-registration

**Four-step: step 3 of 4**

(Step 4's pre-registration: the line above stays at step 3 until the results land.)

Committed BEFORE any code. The gate is `scripts/mc_cl780_regime_stall.py`. It is committed
ALONE after this section, then run, and its results land in their own commit citing this
one. It reads no live store and writes only `artifacts/mc_cl780_regime_stall.json`.

**Inputs pinned.** The 29 spacings of `store:data/loop_state/cross_asset_panel.json` from
`data/health/alive_baselines.json`, read 2026-11-20, are pasted into the gate as a literal
(derived from data, the store named), so the run is reproducible after the live baseline
moves. The deadline is computed by the shipped `AliveBaselines.deadline` in a temporary
root, never the live one (`read_only` construction plus a scratch root).

**Seeds.** Fixed 780 and 20261120, plus a fresh seed derived from `--recorded-on`. A seed
sets the hour of each daily look (uniform over 0-23 h) and the order of K2's replay. A
verdict that moves across seeds is reported as a non-deterministic gate.

**Plants, each with a healthy twin on the same path (R24):**

| Id | RED plant | GREEN twin | Criterion |
|---|---|---|---|
| P1 | the panel store last written at T0, then looked at daily with no write for 10 days, through `check_alive` with the pinned baseline | the same looks with a write before each look | **K1**: the plant is AMBER at the first look whose age exceeds the deadline, and RED by the third consecutive AMBER; the twin is GREEN at every look. Material: a stall unseen for more than 3 looks past the deadline is a miss. |
| P2 | `cross_asset_panel.refresh` patched to rewrite the document on its unchanged path (the pre-mortem 2 change) | the shipped `refresh`, run twice on the same offline world (the `tests/test_f33_cross_asset_panel.py` helpers) | the panel file's bytes and mtime_ns after the second run: changed under the plant (RED), unchanged under the twin. Material: any rewrite on an unchanged run defeats B3. |
| P3 | the pinned baseline plus one 48-day spacing (the August-October stall, closed by its write) | the pinned baseline | **K3**: report both deadlines. RED here means "the widened deadline exceeds 14 days" (a priori, §10.3). It is a FINDING about ALIVE either way and decides nothing about CL-780's options. |
| P4 | a crypto sidecar (`venue` kraken, 1d) whose `last` is 78 days before its `fetched_on`, through `freshness.assess` | the same sidecar with `last` one day before | **K4**: `stale` True under the plant, False under the twin. Material: either way round fails. |
| P5 | `regime_loop.read_daily` called with no loader and `regime_proposals.load_series` replaced by a recorder | — (the plant IS the check that the default path is the cache reader) | the recorder is called: the seed reads the graded cache path (pre-mortem 3). |

**K2** (not a plant): replay each pinned spacing as an open gap against the deadline of the
other 28. Report how many read AMBER. Prediction: 0, since the maximum spacing (4.0) is
below the deadline (4.28). Material: any AMBER on a recorded healthy spacing is a false
alarm on this store.

**Predictions, written before the run:** P1 AMBER at the look of day 5, RED at day 7; P2
plant RED, twin GREEN; P3 widened deadline about 9-10 days (below 14, so not RED); P4 as
designed; P5 called; K2 0 AMBER.

**What would change the recommendation.**
- If K1 fails (no AMBER within 3 looks past the deadline), B3 is dropped and B2's
  instant-aware grader is re-opened, through the four steps again.
- If K4 or P5 fails, C3 is dropped and the seed needs its own grader.
- K3 and K2 inform ALIVE's owner and do not move CL-780.
- (d) is not simulated: it is a ruling on ownership, decided on §8.1's measured breaks.

## 12. Step 4 — pre-registration, amended after a crash that produced no verdict

**Four-step: step 3 of 4**

The gate committed at bcb352d6, `scripts/mc_cl780_regime_stall.py`, was run once
(`--recorded-on 2026-11-20 --write`). It raised on its FIRST `check_alive` call (P1, seed
780, look of day 1), before any outcome was computed, printed or written:
`LedgerMisuse: component_no 0 is outside 1-50`. No plant verdict, deadline or K figure
was seen, and no record was written. The gate passed component number 0, which the
receipt refuses.

So that the gate's history stays honest under G1 (*"not edited again before the
results"*), the crashed file is LEFT as committed, superseded and never cited for a
result. The scored gate is a new file, **`scripts/mc_cl780_regime_stall_r2.py`**,
committed alone after this amendment. It is identical except for `component_no` 1, the
value `scripts/mc_alive_spacing.py` uses for a simulated store, and the record path
`artifacts/mc_cl780_regime_stall_r2.json`. Every plant, twin, seed, input, criterion and
prediction of §11 stands unchanged.

## 13. Step 4 — results

The run is scored against the pre-registration at **32e41bcd** (§11), as amended at
**033048e7** (§12). Gate `scripts/mc_cl780_regime_stall_r2.py`, committed alone at
ff3ea8d6. Run `--recorded-on 2026-11-20 --write`, exit 0. Seeds 780, 20261120 and 61120
(the fresh seed). Record `artifacts/mc_cl780_regime_stall_r2.json`. Verdicts were stable
across seeds.

| Criterion | Result | Prediction | Scored |
|---|---|---|---|
| **K1** (P1, planted panel stall) | Deadline 4.284 d. The first look past it is AMBER at day 4 (seeds 780 and 61120) or day 5 (seed 20261120), and RED two looks later (day 6 / 7). The twin is GREEN at every look. | AMBER day 5, RED day 7 | **PASS**. The day was predicted one early for the two seeds whose look hour put day 4 past 4.284 d; the criterion (AMBER at the first look past the deadline, RED by the third) holds on every seed. |
| **P2** (unchanged refresh) | The plant moved the file; the shipped twin left bytes and mtime_ns untouched and returned `unchanged` | plant RED, twin GREEN | **PASS** |
| **K3** (one 48-day spacing) | The deadline widens from 4.284 d to **10.049 d** | about 9-10 d, below 14 | **GREEN** (below 14). Slightly above the predicted band. |
| **K4** (stale seed sidecar) | stale under the plant, not stale under the twin | as designed | **PASS** |
| **P5** (seed reader) | `regime_proposals.load_series` was called by `read_daily` with no loader | called | **PASS** |
| **K2** (replay, leave one out) | **2 of 29 AMBER**: spacing 7 (3.999 d against 3.707 d) and spacing 25 (3.994 d against 3.709 d) | 0 | **PREDICTION FAILED** |

### 13.1 What the results say

- **(b) B3 holds.** ALIVE catches a stalled panel on the shipped path within 4-5 daily
  looks and turns RED two looks later (K1). Its one assumption, that an unchanged refresh
  leaves the panel unwritten, is now planted (P2).
- **(c) C3 holds.** A 78-day-stale seed series reads stale through the shipped assessor
  (K4), and the regime loop's seed reads that graded path (P5).
- **Findings about ALIVE.** Both were pre-registered as informing ALIVE's owner, not as
  moving CL-780.
  - **K2:** each 4-day spacing, which is a holiday weekend's shape, reads AMBER when the
    baseline does not already hold one. The pinned deadline sits at 4.28 only because the
    two 4-day spacings are in it. This supports S8 (**A**) against S9 (B): XmR limits
    false-alarm on calendar-structured spacings. The Thanksgiving prediction (§4.2) tests
    it on the live receipts.
  - **K3:** after one long stall closes, the deadline is 10.05 days, so for a while a
    second stall goes unflagged for about ten days instead of about four.
  - Neither is a confirmed defect in a live receipt yet. Both are carried as a candidate
    door row for ALIVE's calendar-blindness, to be logged if the Thanksgiving receipts
    show the AMBER (R4 clause (b): a prediction is not a measurement).
- **The recommendation stands.** (b) B3 and (c) C3, each to be recorded DONE-SINCE with
  this gate and a test pinning P1, P2, P4 and P5. (d) D1, which is the ask.

### 13.2 Disclosed

The first gate file (bcb352d6) crashed before any verdict (§12). It is superseded and cited
for nothing.

**Agreement:** the three legs agree on (b) and (c): the code (ALIVE and HC.freshness
grade the conditions), the store measurements (§4) and the gate (K1, P2, K4, P5). They
DISAGREE on ALIVE's false-alarm behaviour: addendum 501's simulation measured 0.00 false
alarms per 100 healthy nights on a daily writer, while K2's replay of this store's real
calendar-shaped spacings raises 2 of 29, and S8 sides with K2. That disagreement belongs
to ALIVE and is not resolved here.

## 14. After the results: what the build found (dated 2026-12-03, session A6, F211)

It re-scores nothing: section 13's results stand as scored against the pre-registration
32e41bcd, as amended at 033048e7, on the gate scripts/mc_cl780_regime_stall_r2.py
(ff3ea8d6). (Heading restored by 5cfe6f71's successor: ask_readiness
dates a results heading by the commit that introduced it, so a rename in place could not
stop bc671ff3 reading as the newest results; this sentence carries the citation C1 reads.)

Written by the session that took the hand after A1's results (74aa4ba4). Nothing above
is edited. Each finding below was measured on 2026-12-03, read-only, on the live tree's
stores.

### 14.1 The proof plants, pinned in the suite

`tests/test_cl780_regime_stall_proof.py` (12 nodes) pins P1 (three seeds, plant and twin),
P2, P4 and P5, each beside its twin, by calling the scored gate's own functions. P5 gains a
twin that the gate did not have: an injected loader bypasses `load_series`, so the recorder
is not called vacuously. All 12 pass on HEAD 861e4949. Each plant was then seen to fail
against a broken grader, one mutation at a time (scratch script, not committed):
`check_alive` fed a fresh age turns the 3 P1 plants RED and nothing else; `freshness.assess`
returning `missing_bars` 0 turns the P4 plant RED and nothing else; `read_daily` defaulting
to another loader turns the P5 plant RED and nothing else.

### 14.2 The Thanksgiving prediction (section 4.2): FAILED, and its premise was wrong

Predicted: one or two AMBER looks on `cross_asset_panel.json` around 2026-11-30, from a
Wednesday-to-Monday spacing of about five days. Measured: no receipt from 2026-11-25 to
2026-12-03 names the panel store (`data/health/harness_ledger.jsonl`, every
`HC.store_liveness` row; the only receipt ever to name it is 2026-10-20's). The premise
was wrong: NYSE trades on the Friday after Thanksgiving (an early close), so there was a
2026-11-27 bar. The baseline's newest spacings read 1.996 and 3.009 days
(`data/health/alive_baselines.json`, 37 spacings now), Wednesday to Friday and Friday to
Monday. No 5-day gap existed. So this tested nothing about calendar-blindness. K2's
finding stays a CANDIDATE (R4 clause (b)): a prediction that did not come about is not a
measurement either way. The next test is Christmas: Friday 2026-12-25 closed makes
Thursday to Monday a 4-day spacing, which K2 says reads AMBER only when the baseline holds
no other 4-day spacing. It holds two.

### 14.3 (b) does NOT hold as recorded: the panel's grader is never raised

Section 13.1 says *"ALIVE catches a stalled panel on the shipped path"*. That is true of
the COMPUTATION (`check_alive`, K1) and not of the ALARM. The panel store is looked at by
exactly one question, and that question does not alarm:

- `scripts/run_health_checker.py` step 3 runs the adopted ALIVE pass over `LOOP_LEDGERS`
  only, which is `prospecting.loop`, `tester.loop` and `creation.loop`. Neither regime
  store is in it, and neither is an artifact in `adaptive_apex/health/monitors.py`
  `WIRINGS`.
- So the panel falls to `adaptive_apex/health/store_liveness.py`, which judges every
  unwired store. `adaptive_apex/health/detector_changes.py` `refused_questions()` lists
  `HC.store_liveness` (measured 2026-12-03). Its docstring: *"A REFUSED CHANGE RUNS IN
  SHADOW ... it may not alarm ... It is adopted the day the record shows it catching
  one."* Every nightly receipt from 2026-11-25 to 2026-12-03 reads `SKIPPED` with
  *"SHADOW - not adopted by the detector gate, so not raised; it would read AMBER"*.
- `daemons_down` (P0) catches a DEAD process. It does not catch a live process whose
  panel has stopped advancing, which is the stall CL-780 names.

So for a stalled panel under a live loop, CL-780's *"graded or alerted by nothing"* is
still half true: graded in shadow, alerted by nothing. Section 8.2's break of B3 missed
the shadow cap, and section 13's gate could not see it, because it called `check_alive`
directly. That is the "simulate on the shipped path" failure. R4 step that was skipped:
**step 4, who CONSUMES the value**: the note named the grader and never followed its
verdict to where it is raised. Section 13's *"What would change the recommendation"*
expected K1 to fail on the computation, and did not foresee it passing with no consumer.
R3: *"Where a build does not move the verdict, that is the finding."*

(c) is not affected. `HC.freshness` is raised: AMBER every night from 2026-11-29 to
2026-12-03, *"121/1781 stale"*. Its limit is the one section 8.3 recorded, that it names
the worst series, not the regime loop.

### 14.4 What follows

(c) closes DONE-SINCE on P4, P5 and 14.1. (b) stays OPEN with the gap renamed: **no
adopted question alarms on a regime store that stops advancing while its process
lives.** A new option, B4, is taken through the four steps below, each its own commit,
before any code. (d) is unchanged: D1, PROVISIONAL.

**Simulation leg:** scripts/mc_cl780_regime_stall_r2.py
