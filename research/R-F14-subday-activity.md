# R-F14 — sub-day crew activity: the two fields that carry an hour are DATA DATES

*2026-10-01, eighth session. Charter build order addendum 22 row F14.
Research → break-test → MC → build. The break-test found a decoy that a
careful build would have charted.*

---

## 1. The row, and what C10 had already said

> **F14 NEW** — sub-day activity per crew: the fabric ledger, the tester's
> progress ledger and the harness ledger stamp a DAY; a finer series needs the
> loops to stamp their rows (backend track)

C10 put the same thing in its own docstring: *"only the creation ledger carries
an hour, so a sub-day series would be invented for three crews of four"*
(`R-C10-crew-activity.md`, alternative 3).

**Both are optimistic, and the gap between them and the measurement is where
the danger is.**

## 2. Break-test: measured per store, per field, 2026-10-01

Every field on every crew store whose values look temporal, with its
granularity mix:

| crew | store | field | sub-day rows | total |
|---|---|---|---|---|
| LO | `fabric_ledger.jsonl` | `occurred_at` | **875** | 49,589 |
| LO | `fabric_ledger.jsonl` | `recorded_on` | 0 | 49,589 |
| LO | `loop_progress.jsonl` | `cycle_on` | 0 | 695 |
| MA | `bg_failures.jsonl` | `run_on` | **2,490** | 4,931 |
| MA | `bg_passes.jsonl` | `run_on` | 0 | 20 |
| MA | `bg_progress.jsonl` | — | 0 | 165,384 |
| PR | `loop_progress.jsonl` | `cycle_on` | 0 | 731 |
| PR | `telemetry.jsonl` | `as_of` / `period_end` | 0 | 13,386 |
| HE | `harness_ledger.jsonl` | `run_on` | 0 | 17,703 |
| HE | `work_orders.jsonl` | — | 0 | 795 |

So **two** stores carry an hour, not one. That looked at first like good news —
F14 would be easier than the row said. It is the opposite.

### The decoy, and how it was caught

The two sub-day fields were checked for *recency*, on the theory that a writer
which gained a stamp on some date would give an honest series over a recent
window. The answer refuted the theory and exposed the field:

* `fabric_ledger.occurred_at` — the fully-stamped days are **2022-02-16 to
  2026-05-27**, and the recent share is **0–1.2%**. Rows carry
  `occurred_at = 2025-07-04 00:00` against `recorded_on = 2026-09-18`: the act
  occurred **fourteen months before it was recorded**. **2,810 rows have an
  `occurred_at` strictly before their own `recorded_on`.** The field is the date
  of the act's SUBJECT. Its own declaration says so — *"ISO timestamp of the act
  itself — Q4's per-stage timing input"* — beside `recorded_on`, *"ISO date the
  row was written"*.
* `bg_failures.run_on` — 22 rows carry a 2022 or 2023 `run_on`, and one of them
  is `{'strategy_id': 'S-BG-3239', 'instrument': 'HNT-USD.CC', 'interval':
  '1h', 'run_on': '2022-10-14 02:00'}`. **The hour is the data BAR's.**

**A sub-day activity series built from either would plot when the market data
was, clustered at bar boundaries like 02:00 and 04:00 — plausible-looking and
entirely wrong.** This is the F21 shape exactly: the field that looks right is
about something else. And `run_on` is the name the harness ledger uses for a
genuine write date, which is what makes it dangerous rather than merely wrong.

**The honest statement, which neither the row nor C10 reaches: ZERO of the four
crews carry a sub-day stamp of their own ACTIVITY.** All four need stamping, and
one of the two apparent sub-day fields is a trap.

## 3. Why a separate store and not a field — a hard constraint, not a preference

`fabric_ledger.MEASURED_FIELDS` is a **closed set** (*"every row carries every
field"*) and `_from_json` reads `d[f]` over it, raising on a missing key, with
the handler refusing **the whole file**:

> "The whole file is refused rather than this row skipped: a ledger that drops
>  what it cannot parse reports fewer acts than were taken."

So adding a field would make **all 49,589 existing rows unparseable and break
every reader at once** — the prospecting loop, the crew page, the emitter, the
health monitors. A migration is not available either: the store is append-only
and no writer rewrites a row.

The estate has already answered this shape **twice**: F5 put lesson resolutions
in their own store, and F20 filed a `SEEN` row rather than a field *"because the
ledger is append-only and no writer rewrites a row already on it"*. One stamp
store also covers all four crews with one writer, instead of four schema changes
to four differently-designed ledgers.

**One deliberate departure, reasoned.** The stamp store reads its own rows with
`.get()` and **skips** a bad row rather than refusing the file — the opposite of
the fabric ledger. The refusal that protects a ledger of ACTS is the wrong trade
for a ledger of stamps: losing the file loses every other crew's. The skip is
**counted and returned**, never silent.

## 4. The architectural constraint on where the writer lives

The stamp could not be written from inside a loop's library module.
`loop_stages.py` derives every store a loop touches **from its import closure's
path literals**, so importing `health/activity_stamps` into
`prospecting/fabric_ledger` would add a health store to the prospecting loop's
closure and change what the loop-learning checker sees as the loop's own stores.

The stamp is therefore written by the **runner**, where health imports are
already normal. The store lives under `data/health/`, which **no loop owns**, so
the directory-per-loop ownership convention cannot count it as a loop's own
store either.

## 5. What was built

**`adaptive_apex/health/activity_stamps.py`**

* `ActivityStamp` — `crew`, `store`, `row_key`, `recorded_at`. **A bare date is
  REFUSED**: the point of the store is the time of day, and a date would draw
  every act at midnight. `recorded_on` and `hour` are **DERIVED** from
  `recorded_at`, so the date and the time can never disagree — which is the very
  divergence that makes `occurred_at` a decoy. The separator is normalised, so
  two writers spelling `T` and ` ` differently cannot split one hour into two.
* `DATA_DATE_FIELDS` — the **declared decoys**, each with what the field is
  actually about, and `is_activity_stamp_field` / `why_not_a_stamp` over it.
  **A high sub-day share is not a licence**: a decoy is refused at 99% as firmly
  as at 1%.
* `subday_series` — the gate. **Draws nothing below `MIN_COVERAGE = 0.95`**
  (a priori, UNRULED, gating a chart and never a decision), because a chart's
  SHAPE is what a reader takes from it and a series over 1.8% of the rows is a
  lie that a count beside it does not repair. Every answer carries `placed` and
  `unplaceable`, drawn or not, and the refusal says **why** coverage is short
  (stamping is forward-only) so it does not read as a defect.
* Coverage is measured against the **crew's own ledger** rows per day, not
  against the stamp store — a stamp store counting itself would always read
  100%.
* `over_stamped` — days whose stamps outnumber their acts. `placed` is capped so
  coverage cannot read over 100% and unlock a series the ledger does not
  support, but the cap would then **hide** a double-stamping writer, and the
  series is drawn from the stamps, so a reader could sum the chart and exceed
  the ledger with nothing to explain it. The days are named.
* `first_stamped_on` — the honest left edge. **Forward only: no stamp is ever
  derived from a data date.**

**Wired: the LO crew, through `scripts/loop_fabric.py`.** `main()` reads the
clock **once per cycle, there and nowhere else**, and threads it; `one_cycle`
and every module it calls stay clock-free, which is why the stamp has to be
supplied rather than filled. The stamp is written **before** the progress row so
a failure can be carried **on** that row (`stamp_error`) rather than discovered
nowhere — this file's own convention for a non-essential write is *"loud, never
fatal"*, and the cycle's work must not be lost to a stamp.

## 6. What the mechanism does that no check requires (R3)

It makes the **absence of a sub-day stamp a stated condition instead of a
silently coarse chart**, and it makes the two decoys **unusable by name** so the
next build cannot reach for them. Today the crew page draws one unit for every
crew with a sentence explaining why; after this, a crew that gains stamping gets
a series on its own evidence and the others keep saying what they are missing
and from which day stamping began.

## 7. Verification

* `tests/test_activity_stamps.py` — **29 pins**. The load-bearing ones are the
  decoy tests, including one run against the **live** fabric ledger rather than
  a fixture, and three on the runner wiring: that `_stamp_cycle` lands one
  joinable row, that a stamp failure is loud but not fatal, and that `main`
  actually **threads** the clock read — so the wiring cannot rot into an
  unstamped loop while the store still exists.
* `scripts/mc_activity_stamps.py` — 400 random worlds, seven invariants
  (partition · threshold · crew isolation · no over-count with the day named ·
  decoy refusal at every share · bucketing · no bare date). **MC GREEN**, 100 of
  the 400 worlds drawing a series so both branches are exercised.
* **Five plants, every one RED**: decoy, threshold, crew, overcount, date.

**A finding about my own gate, kept.** The `--plant-date` plant was at first a
**no-op**: with the date check blinded, the datetime check still rejected a bare
date on the next line — the module has defence in depth. The gate reported *"the
plant was NOT caught … the gate is not proving what it claims"* rather than
passing, which is how the no-op was found. The plant now models the guard being
**removed** rather than merely weakened. A plant that does not create the hole
proves nothing, and a gate that cannot say so is worse.

## 8. Stated limitations

1. **Coverage compares a stamp's write day against the crew ledger's own day
   field.** For the standing daemon these coincide. A **backdated manual run**
   writes today about an earlier day, so that day's coverage reads low — which is
   a true statement (an act written today cannot be placed in an earlier day's
   hours), but it will look like a gap rather than a backdating. Not papered
   over; recorded.
2. **Three crews are not wired.** MA's seam is `scripts/loop_background.py`
   (which writes `bg_failures.jsonl`), PR's is the tester loop's progress
   writer, HE's is the harness ledger's. Each is the same two lines as LO's and
   each is a live daemon, so each is its own observable act. Until then those
   crews' coverage reads 0% **and says so** rather than drawing a day.
3. **No `L.` key is emitted and the page is unchanged** — `L.crewActivity` is
   CR-043 and still unsigned, and the sub-day field would be a further change to
   it. The reader is built and pinned so wiring it is one call.
4. The threshold `MIN_COVERAGE = 0.95` is **a priori and unruled**. It gates
   whether a chart is drawn. Nothing was tuned against the live coverage, which
   is 0% for every crew today and so could not have informed it.

## 9. Recorded, not built

* `bg_passes.run_on` is a date today but is written by the same writer as
  `bg_failures.run_on` and carries the same meaning, so it is declared a decoy
  **pre-emptively** — if that writer ever stamps an hour there, it must not
  become an activity series.
* `fabric_ledger.occurred_at` is a legitimate and useful field —
  *"Q4's per-stage timing input"*. Nothing here asks it to change. The finding is
  only that it is not an activity stamp.
* A `recorded_at` on the fabric ledger itself would need the closed-field set
  opened, which is a change to that ledger's own guarantee and its own decision.

---

## 11. CORRECTION, same day: the LO wiring stamped the WRONG POPULATION

*Found 2026-10-01, after §5–§10 were written and committed, while measuring
which store each crew's day series actually counts — the very check §8's
limitation 2 should have prompted before the wiring, not after.*

`crew_activity` counts each crew's activity series like this:

| crew | day series counts |
|---|---|
| LO | `activity(fabric, "recorded_on", FABRIC)` — the **fabric ledger** |
| MA | `activity(rows, "run_on", BG_FAILURES + " + " + BG_PASSES)` |
| PR | `activity(progress, "cycle_on", TESTER_PROGRESS)` |
| HE | `activity(ledger, "run_on", HARNESS_LEDGER)` |

**LO's day series counts the FABRIC LEDGER, and the first wiring stamped
`loop_progress.jsonl` — one row per loop CYCLE.** Measured on the live store:
**1,510 fabric rows that day against 6 cycles, so coverage read 0.2%** and could
never have reached the 95% threshold however long it ran.

**A wired crew that can never draw is worse than an unwired one, because it
looks like progress.** The gate was not wrong — it correctly refused to draw —
but it was refusing for a reason that would never have changed, and the refusal
text said "stamping is forward-only", which would have read as *wait longer*
rather than *this is the wrong population*.

### The two-part fix

1. **`coverage` and `subday_series` take an optional `store`**, and the bucket
   loop honours the same filter so the chart cannot draw what the coverage did
   not count. A crew may legitimately stamp more than one store, and the
   superseded cycle stamps are **still on the live append-only store** — the
   filter is what makes them harmless rather than a 3-row inflation of the
   fabric count. Nothing is deleted; the store is append-only.
2. **`loop_fabric` stamps the fabric ledger's NEW rows**, each keyed on its own
   `entry_id`, at the cycle's single clock read. `_fabric_lines()` takes the mark
   **before** any work and `_stamp_fabric_delta()` stamps only what appeared
   after it, so an idle cycle stamps nothing and the stamp count cannot drift
   above the act count.

**Resolution is the RUN, not the individual act** — every row a cycle appended
carries that cycle's timestamp. At hour buckets that is exact unless a cycle
straddles an hour boundary; the loop's cadence is five minutes, and the
limitation is stated rather than hidden.

### What this says about the method

§8's limitation 2 listed the three unwired crews and named their seams. It did
**not** say "check that each crew's stamp population matches the store its day
series counts" — because I had not checked that for the crew I did wire. The
limitation I wrote was about *coverage*; the defect was about *population*, one
level beneath it. The lesson is the handover's, arriving a third time: **when you
are sure you know where a figure comes from, measure it anyway.**

Pins rise 29 → 33 (the three `_stamp_cycle` tests are replaced by five on the
delta seam, plus two on the store filter). The MC gate gains **I8 PER STORE** and
a sixth plant, `--plant-store`: **400 worlds GREEN, all six plants RED.**

---

## 12. The three remaining crews, measured — and only ONE should be wired

*2026-10-01, continued. OneClick ledger addendum 470. §8's limitation 2 said
"three crews are not wired, two lines each". Measured, that is wrong twice: one
of them cannot be wired at all, and one should not be.*

**The check that decided it**, run before any wiring — because coverage compares
stamps (write days) against the crew ledger's own day field, so that field's
semantics decide whether the comparison means anything:

| crew | day field | span | verdict |
|---|---|---|---|
| LO | `recorded_on` | 2026-09-01 → 2026-10-01, 31 days | WRITE — wired (§5, corrected §11) |
| MA | `run_on` | **2022-01-16 → 2026-10-01, 67 days** | **DATA — refused** |
| PR | `cycle_on` | 2026-09-02 → 2026-10-01, 30 days | WRITE — **wired** |
| HE | `run_on` | 2026-09-04 → 2026-10-01, 27 days | WRITE, but **declined** |

### PR wired — and it is the contrast that proves §11's lesson

`scripts/loop_tester.py` stamps **per CYCLE** — the shape that was *wrong* for
LO — because `crew_activity` counts PR's day series over its progress store at
~25 rows a day, one per cycle, while LO's counts the fabric ledger's ~1,500 acts
a day. **Same mechanism, opposite correct answer, decided by the population and
not by the pattern.** Had I copied LO's corrected delta stamp here it would have
been wrong in the other direction.

### MA refused, and the refusal is DECLARED

MA's day field spans **2022 to 2026**. No daemon wrote a row in 2022: `run_on`
there is the data bar's timestamp, already a declared decoy. **Coverage against
it is meaningless however the stamp is written.** MA needs a write date of its
own — a change to the creation loop's row shape, not two lines in a runner. A
pin now holds the refusal so it cannot drift back into a to-do.

**A second finding, about MA's EXISTING day series.** Because it buckets on a
data date, a row computed today about 2022 falls outside the eight-day window
entirely — so **MA's activity undercounts the creation crew's work**, attributing
backtest rows to the data day rather than the day the loop did them. Bounded (the
window clips rather than mis-draws) and recorded, not fixed: it is C10's series.

### HE declined — measured cost against measured value

All **939** receipts on 2026-10-01 are the nightly checkers and **not one is a
WATCH row**, so the entire day's HE activity is a single nightly burst. An hourly
series would be **one bucket at the daemon's scheduled hour** — the schedule, not
information about the estate — at ~939 stamp rows a night, about 50MB a year.
The day series already says the estate ran. **R3 says build the gap; here there
is no gap.** (A `question_id` is also not unique within a day — `Q50.C1` and
`Q50.G1` each appear twice — so there is no clean join key either.)

### What would reverse either refusal, so this is not re-litigated

MA becomes wireable the day its rows carry a **write date**. HE becomes worth
wiring the day the harness ledger carries rows written **outside** the nightly
run — a WATCH receipt or an on-demand check — because then the hour would carry
information the day does not.

Pins 33 → **38**. The MC gate is unchanged and still GREEN over 400 worlds with
all six plants RED: the mechanism did not change, only which crews feed it.
