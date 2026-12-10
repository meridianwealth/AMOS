# R-CL96-1 — a revisited cell's holdout boundary: fixed at the reservation, or rolling with the series (four steps)

F62 / CL-1269 (the measurement) and CL-96's open question R-CL96-1, session A7, worktree wt-A7, 2026-12-10.
amos-assistant, 2026-12-10: *"F62 is in the creation batch B-2026-12-10 he approved today ("yes"), so carry
on: R-CL96-1's four steps for CL-1269, then the PROVISIONAL build with its break-test to me."* The question
was first framed in `research/R-CL96-boundary-owner-callers.md` (f896bbe9), sections Classification and
Reconciliation, and corrected under addendum 1363: record-only is an addendum-718 PROVISIONAL, and the real
ask goes to Hussain only after these four steps.

**Four-step: step 1 of 4**

## 1. Step 1 — each option, broken alone on our stores

### The question

`scripts/loop_background.py` `run_cell_pipeline` cuts every visit of a cell at
`dev_n = boundary_for_dated(dated).index` (75% of TODAY's series), and `judge_survivor` cuts its own
`dated` the same way (`dev_n = boundary_for_dated(dated).index`, inside its grid loop). The cell's FIRST
visit wrote a reservation (`reserve_dated`, R-L02-1, ledger 1f14895b), once per (instrument, interval),
never re-written. On a revisit the series has grown, so the caller's boundary moves past the reserved one.
`holdout_reservation.check` says MISMATCH, and `run_pilot(..., reservation_mode="record")` runs anyway
(R-L02-1: *"RECORDING only"*). Which boundary should a revisit use?

### Measured (derived from data, 2026-12-10, live root `data/trials/`; `research/measure_cl1269_boundary.py`, output `research/measure_cl1269_boundary.out.jsonl`)

`kc4_pool.jsonl` (265,429 lines, read in full), the first RESOLVED row of every `pilot adjustment` dated
2026-12-08 or later. Each was replayed against `holdout_reservations.jsonl` (1,247 rows):

| Verdict | Pilots | What it is |
|---|---|---|
| VERIFIED | 20 | the caller's boundary equals the reservation's |
| MISMATCH | 51 | the caller's boundary is later than the reservation's in **51 of 51**: 5 to 769 bars over, median 34 (15m 16, 1d 11, 8h 10, 4h 9, 1h 5) |
| UNVERIFIED | 36 | *"no reservation on record"*, though **36 of 36** had a reservation written before the pilot ran |

**The 36 UNVERIFIED are the old release, not a live gap (routed, R4 step 5).** All 36 count trades
*"from return runs (approximation)"*, and none of the 71 others do. Only code before F198 (CL-38,
`in_sample_positions`) and CL-96 (b774e03f, the `reservation=` hand-over) counts that way.
`git merge-base --is-ancestor b774e03f 9af1181` says NOT IN: release r20261118-9af1181 lacks the wiring.
r20261207-0ba5bb7, adopted 2026-12-08 (`release_acts.jsonl` seq 14, ADD-1651), has it. The 36 are dated
2026-12-08 01:00 to 07:30, and there are none after. CL-1269's *"36 more ran with no reservation on
record"* is therefore the pre-adoption release's last runs. A15's R12 count (79 pilots: 16 / 27 / 36) is
the same window cut at 2026-12-09 07:00. This count runs to 2026-12-10, adds 28 later pilots, and is
consistent with it.

**The live gap is the MISMATCH: 51 of the 71 pilots on the wired release (72%) ran on a boundary past
the reserved one.**

**How many moved bars had already been READ as holdout.** A judge read is a RESOLVED `held-out batch`
row. Its basis names its strategy, and the strategy's own rows name the (instrument, interval). That gives
7,353 judge reads over 1,352 keys. For each MISMATCH pilot, the reads on its key after the reservation
and before the pilot:

- **8 of 51**: a judge had read that key's holdout, bars [reserved, caller) included, and this pilot then
  FITS on those bars (`read-then-trained`);
- **43 of 51**: no judge read in between. The moved bars were reserved but never looked at (`never-read`).

**Stated limit:** this is the key-level read, not a bar-level one. A judge that read the key read from
ITS OWN boundary, which on a revisit is itself past the reservation. "Read" therefore means the holdout
the judge took contained those bars, which holds whenever its boundary was at or before the caller's.

### The options, each broken alone on these stores

**O1 — rolling, recorded (today, the PROVISIONAL in force).** Each visit cuts at 75% of today's series,
and the MISMATCH is written on the verdict.
- Breaks: bars reserved as holdout enter development on 51 of 71 revisits. In 8 of them a judge had
  already read those bars. A later judge verdict on that key stands on a holdout whose first part was
  read by an earlier look (Dwork et al. 2015's reuse). The record says so, and nothing acts on it.
- Holds: refuses nothing, and needs no change.

**O2 — refuse the pilot on MISMATCH** (`reservation_mode="enforce"`, I46's original contract).
- Breaks: it refuses **51 of 71** wired pilots (72%), rising toward every revisit as the series grow.
  Every cell is effectively visited once. That is the 96% R-CL96 measured on daily caches, now confirmed
  on pilots.
- Holds: no reserved bar is ever trained on.

**O3 — fixed: every visit cuts at the RESERVED boundary**, the pilot and the judge both, so the holdout
is [reserved, today) and grows.
- Cost measured: development shrinks by at most **1.3%** (the largest `over / caller`), and the holdout
  share today is **25.05% to 25.98%** (median 25.61%) against §46.9's *"at least 25%"*. Nothing is refused.
- Breaks: the judge's holdout always INCLUDES the bars earlier looks read. That is reuse again, but now
  on a fixed candidate (development unchanged means the same grid winner). Whether a fixed candidate on
  a re-read holdout inflates the cumulative false pass less or more than O1's moving candidate is not
  answerable from the store. **It is the simulation's question (step 4).**
- Breaks (long run): the holdout share drifts up as the series grows. At today's growth it stays near
  25% for months. A series that doubles would hold a 62.5% holdout. No bound is set here; a cap would be
  a new number.

**O4 — fixed development, judged on FRESH bars only** (after the newest series end any judge on the key
read).
- Breaks: fresh bars since the reservation are **6 to 1,025**, median **45**: a median **3.1%** of
  O1's holdout. Under §46.9's 25% floor almost every revisit is thin, so in effect this is O2 with a
  record.
- Holds: no reused look and no trained-on read.

**O5 — roll the reservation** (re-reserve per series end, keyed `series_end`, which `lookup` already
supports).
- Breaks: it makes O1's moved boundary VERIFIED by writing a new record after the fact. That is the
  mechanism `reserve`'s own refusal names: *"resizing the split after the fact — the mechanism §46.9's
  split exists to prevent"*. It re-opens R-L02-1's "never re-written".
- Holds: nothing O1 does not.

**Not routed here (stated, not claimed):** 7,353 judge reads over 1,352 keys is about 5.4 holdout reads
per key, because many families read one (instrument, interval) holdout. That is key-level reuse
whichever boundary rule holds. Whether the trial counting (KC4 / SPA) prices it is a separate question.
It is not measured here, and it is not a defect claim.
