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
