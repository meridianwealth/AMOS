# R-C10 — the crew page's activity from the crews' OWN ledgers; the incident, the drill and the quarantine from the health estate's records

*2026-09-20, sixth session. Research → break-test → MC → build, per the ruled
method. Closes B-014's residual (the literal activity engine on the crew page)
and re-measures the register's count. Addendum 21 row F1.*

## 1. What exists (measured, not recalled)

**B-014's count is stale.** Measured on the live page (bridge 8787, GET only,
`setLens` × `nav('crew')`, every `[onclick]` collected): the owner lens carries
**102 controls, 2 of them `moment()`** — both the "Step into this role · SOON"
shadow buttons whose toast says *Being built* (an honest not-wired). The other
24 toasts the register counted were the report-card buttons C2 replaced
(`opCtxArgs('CMD-007', …)` × 47 and `compInspect` × 47 today). The engineer
lens has one control (`panelTog`), the scholar, investor and family lenses
none. **The interaction surface is closed; the residual is the literal STATE
the page draws around it:**

| Surface (render site) | What it draws today | Basis |
|---|---|---|
| `CREWLIVE[k].stats` (3 chips × 4 crews, `supBand` + `crewRow`) | 12 invented figures ("214/340 screened today", "£3.10 cost per pass", "62% finder–exam agreement" with a source chip graded *A · measured*, "142 checks at 03:04", "41 s last plant caught" with a source chip) | literal, no store |
| `CREWLIVE[k].log` (21 rows) | clock-of-day stamps and invented events ("Rejected MEME-4", "M12-2 failed on unseen data — killed") | literal |
| `CREWLIVE[k].next` (8 rows) | invented next acts ("15:0x weekly universe sweep") | literal |
| `drawCrewSparks` (4 canvases, "activity, last 30 intervals") | a seeded random walk plus `Math.random()` per tick | fabricated series |
| `incidCard` (owner, engineer) + `cInvestor` rows | "INCIDENT — YESTERDAY 14:10, RESOLVED … 42 minutes … W-R02 … structurally impossible" | literal; `L.heartbeats.lastIncident` reads **"none on record"** and the harness ledger carries **6** WATCH alarms the page never shows |
| heartbeat row (owner) | "deadline record ALV-D1: 15 min, measured median 6 m 40 s, worst 11 m 12 s" · "✓ all live" fixed green | literal; `L.alive` (C4) carries the measured median/worst (5.0 min today) and is read on the parts page only; `L.parts` can read STALE and the tick cannot |
| `cEngineer` "Degraded — named fix, dated", "Single points of failure" | "one family at 1.3× · Fri", "one twitchy test quarantined · this week", three SPOF rows | literal |
| `cFamily` | "Everything is okay." | a status the page asserts; `L.status` reads **attention** today |
| `crewRow` footer | "live view · demo cadence — production streams the real event bus" | literal admission |
| `CREWD.*.today` | four narrative literals | dead (no render site) |
| `crewTick` (`beat 8 s` → pulses) | rebound 2026-09-16 to `adCrewFeed()` (real checker words) | already honest; the initial `beat 8 s` literal shows for one tick |

**Every one of those has a store, or an honest absence, today** (inventory
`--check crew | activity | incident | planted | acceptance | quarantine |
cadence`, then the stores sampled by their newest row):

- **LO** — `data/prospecting/fabric_ledger.jsonl` (31,184 rows; `event` LOOK
  17,321 · ACQUISITION_FETCH 6,394 · ACQUISITION_PROPOSAL 5,849 · INDEX_VALUE
  1,248 · FOCUS_DECISION 320 · SHADOW_CHALLENGE 41; `recorded_on` per day,
  1,008–3,070 rows/day over the last 8; `occurred_at`, `findings`, `stage`);
  `data/prospecting/loop_progress.jsonl` (428 rows; `cycle_on`, `full_tick`,
  `presence_records` 4,778); `targeting_table.json` (`row_count` 64,
  `generated_on`); `screen_buckets.json` (`verdict_count`).
- **MA** — `bg_failures.jsonl` / `bg_passes.jsonl` (`run_on` **with the hour**
  — the one sub-day stamp among the loops; 10–448 judged/day over the last 8;
  `g1_doors`, `final_pass`); `bg_progress.jsonl` (112,799 rows, **no stamp** —
  cannot source anything dated, not used); `bg_hunt_allocation.jsonl` (plans,
  `phase` — the phase boundary is `phase_calendar.phase_started_on`).
- **PR** — `data/tester/loop_progress.jsonl` (462 rows; `cycle_on` a DAY —
  the ledger records no finer stamp; `intake.admitted/halted/duplicates_
  surfaced`, `t0_rc/t1_rc/t2_rc`; 15–44 cycles/day); `t2_status.json`
  (`status` → 12 rows: REFUSED 7 · HOLDING_AT_T1 5); `registry.jsonl` (12).
- **HE** — `full_assurance_report.json` (`run_on`, `receipts` 450,
  `receipts_graded` 683, `mechanical_receipts` 233, `checker_words` × 8);
  `harness_ledger.jsonl` (8,076 receipts; 253–683 per `run_on` over the last
  8 days); **the drill is real**: 30 `Q17.C1.drill` receipts, one per night,
  newest 2026-09-20 GREEN *"all planted defects caught and attributed"* — no
  timing is recorded anywhere, so "41 s" has no source; **the incident record
  is real**: 25 `WATCH.*` receipts, 6 AMBER/RED (funnel_stall 2026-09-11,
  funnel_creation 2026-09-17/18 …); `authority_ladder.json` (per suite: rung,
  false_alarms, consecutive_false_alarms, quarantine_note, runs — 4 suites, all
  AMBER_ONLY, quarantine_note null: **nothing is quarantined**, so "one twitchy
  test quarantined" has no source); `work_orders.jsonl` (OPEN 440);
  `daemon_starts.log` (the newest STARTED line 2026-09-16 loop_tester).
- **The acceptance matrix** (`full_assurance.run_acceptance`, twenty planted
  cases) runs only under `--acceptance`; the nightly report carries no
  `acceptance_matrix` key today — an honest absence, named as such.
- **The weekly heavy boundary** is a rule (`scheduler.is_weekly_boundary`:
  Sunday); the **phase boundary** is a rule (`phase_calendar`). Both derive a
  next date from a STORE date, never from a clock.

## 2. The gap, named

No projection carries any crew's activity to the crew page, so the page draws
the same twelve figures, twenty-one log rows and four random sparklines every
day regardless of what the loops did. In its absence: a loop that stopped would
still show today's invented work; the drill's real nightly receipt is hidden
behind a fictional "41 s"; the incident card claims a resolved incident the
estate never recorded while the six real alarms on the ledger are not shown;
the heartbeat row prints a median the estate does not measure beside the one it
does (`L.alive`); and the family lens says *okay* on a day the machine's own
word is *attention*.

## 3. Alternatives weighed (break-testing the obvious builds)

1. **Read the existing keys only** (`L.loops`, `L.probes`, `L.posts`,
   `L.alive`, `L.parts`) and delete `CREWLIVE`. Closes the incident, drill,
   heartbeat and family rows; **cannot** source a log (posts is one row per
   crew), an activity series, or a per-crew stat with its source. Partially
   adopted: the heartbeat row reads `L.alive`; the family lens reads
   `L.status`; the engineer's "degraded" rows read `L.probes`; the tick line
   reads `L.heartbeats`. **Rejected** as the whole build — the activity
   engine needs a reader of its own.
2. **Compute the activity series on the page** (count the fabric ledger in the
   browser). The page never reads a store and never computes truth (law 1).
   **Rejected** — the emitter counts rows per day, the page draws bars.
3. **A 30-interval spark from sub-day stamps.** Only `bg_failures` carries an
   hour; the fabric ledger, the tester's progress and the harness ledger carry a
   DAY. A 30-bucket hourly series would be invented for three crews out of four.
   **Rejected** — one unit for every crew: **rows per day over the eight days
   ending at that store's own newest day**, which every ledger can source.
4. **Drop "next".** The literal `next` rows claimed times of day. The estate's
   next acts that are RULED and DATED are two: the weekly heavy suite (Sunday,
   `is_weekly_boundary`) and the phase boundary (`phase_started_on` of the
   next quarter). Each derives its date from the newest store date — the
   report's `run_on`, the newest plan's `run_on` — never from a clock.
   **Adopted as `boundaries`**; cadence per part is already `L.parts`.
5. **Keep "41 s" and cite the drill receipt as its source.** The receipt
   carries no timing; a figure the source does not carry is the B-031 class.
   **Rejected** — the drill line is the receipt's own outcome, detail and day.
6. **Grade activity ("busy" / "quiet").** No estate rule grades a row count.
   **Rejected** — counts and stamps only; the page assigns no state.
7. **Fold the whole ledger history for the incident** (one alarm last week
   colours today). The incident line is the NEWEST AMBER/RED WATCH receipt in
   ledger order (the same rule as `L.heartbeats.lastIncident`) plus the count
   of alarms on the ledger, and the newest daemon start with its own stamp.

## 4. Proposal (built)

**OneClick `adaptive_apex/reporting/crew_activity.py`** (observer prefix; no
clock — every stamp is a row's own field; every figure carries its `src`):
- `look(root)`, `make(root)`, `prove(root)`, `health(root)` → per crew
  `{stats: [[value, label, src] × 3], log: [[stamp, text, src] × ≤6],
  activity: {days, counts, unit: "rows per day", src}, absent: [part, …]}`.
  Stats: LO — LOOK events on the fabric ledger's newest day; targeting rows
  (`row_count`, `generated_on`); presence records (newest progress row).
  MA — judged on the newest `run_on` day; G1 passed that day; the door that
  failed most that day. PR — cycles recorded on the newest `cycle_on`; intake
  admitted that day; the paper book's states from `t2_status`. HE — receipts
  graded (report); checker words fine·watch·failing; work orders OPEN.
  Log: the newest six rows of the crew's ledger in ledger order (HE: the
  newest day's RED/AMBER receipts first, then the newest receipts), stamp
  verbatim. Activity: rows per day over the eight days ending at the store's
  newest day.
- `incident(root)` → the newest AMBER/RED `WATCH.*` receipt (stamp · outcome ·
  question · detail), the alarm count on the ledger, the newest daemon start
  line; `drill(root)` → the newest `*.drill` receipt (run_on, outcome, detail)
  and the count of drill receipts; `quarantine(root)` → suites, rungs,
  quarantined names, false-alarm total; `boundaries(root)` → the next Sunday
  after the report's `run_on` (heavy suites) and the next phase start after the
  newest plan's `run_on` (tier split re-ruled), each with its basis.
- `project(root)` → `L.crewActivity = {on, crews, incident, drill, quarantine,
  boundaries, absent, note}` or a STATED absence.

**Emitter:** `crewActivity` in `SLICE` and `SECTION_SOURCES` and `build_l`.

**MC gate `scripts/mc_crew_activity.py`:** random stores (ledgers with random
day spreads, random events and outcomes, random alarms, random drill
receipts, a random authority ladder), invariants: I1 no date in the projection
is later than the newest date in any written store (no clock); I2 the activity
counts equal the per-day row counts and the eight days end at that store's
newest day; I3 an absent store puts the part under `absent` and draws nothing;
I4 the incident is the newest AMBER/RED WATCH receipt in ledger order, "none
on record" when there is none; I5 the drill is the newest drill receipt in
ledger order. Plant `--plant-clock-day` ends the activity window at the
machine's today: RED on I1/I2.

**Charter:** `CREWLIVE` deleted; `caStats / caLog / caSpark / caBoundaries /
caIncident / caDrill` read `L.crewActivity`; `drawCrewSparks` draws
`activity.counts` (no random); the heartbeat row reads `L.alive`; the tick
line reads `L.heartbeats` from the first render; the engineer's degraded rows
read `L.probes`; the investor's rows read the incident and the drill; the
family lens prints `L.status`; the SPOF register and the acceptance timing
are stated absences; the `catch41` / `agree` source chips go with their
figures. Sweep +N; mc_render PR23 + `--plant-crew`; CR-043 PROPOSED; live
proof `verify/research/live_proof_c10.js` (served counts == rendered bars;
served incident == rendered card).

## 5. What the mechanism does that no check requires (R3)

A loop that stops shows a log whose newest stamp stops moving and an activity
bar that falls to zero, on the crew's own row. The drill line reads the
receipt's own words, so a night the plants are NOT caught reads RED on the
crew page the next morning. The incident card shows the estate's real alarms
(today: the funnel starving, twice) instead of a fiction, and says "none on
record" only when the ledger says so. The family lens carries the machine's
own word. Every figure names its file, so any chip can be checked against the
rows that carry it.

## 6. Recorded, not built

- The SHADOW page (`shadowEnter`, page-side exam verdicts, `RECS`, `CLOCKS`,
  `WIG`) is one of the ten pages **deferred by ruling** (build order D-1,
  2026-09-18); its literals were seen and left. The two SOON buttons on the
  crew page stay as honest "being built".
- The acceptance matrix's timing: no store records how fast a plant was
  caught; the nightly does not run `--acceptance`. Stated absence.
- A single-points-of-failure register: no store. Stated absence.
- `bg_progress.jsonl` carries no stamp; a creation activity series at
  sub-day resolution would need the loop to stamp its rows (a loop change,
  the backend track's).
