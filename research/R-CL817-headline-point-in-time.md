# R-CL817 — the trading headline's stage 2 read point-in-time (F168, CL-817) — RESEARCH, before the build

Session A5, worktree wt-A5, 2026-11-17. The row was logged by A5 through the door: vault 06adce38, code
da3d8f64, K06. This note was committed before the build because the build waits for a context clear
(CL-692). **Read it before building.**

## Route (R4), short

The claim is that `reporting/trading_headline.measure` counts a leg in every past week.

FILE and QUOTE: `measure`, `rows_asof = [r for r in rows if not r.get("last_date") or
str(r["last_date"])[:10] <= end]`. A row with no `last_date` passes for ANY `end`. Each leg's first
t1 row is undated: 49 of 49 legs in `data/tester/t1_state.jsonl`, live, read-only.

The docstring says the opposite: *"Everything is AS OF THE WEEK'S LAST DAY ... so a headline for a
past week is reproducible"*. That contradiction is the finding (clause a). Measured: stage 2 reads
14 timing legs in every week from 2026-W16, months before any timing leg was in paper.

## Measured on the live stores (2026-11-17 ~18:25Z, read-only)

1. **A dated admission record exists for 41 of 49 legs.** It is `data/tester/loop_progress.jsonl`:
   each cycle row `{"cycle_on": D, "intake": {"admitted": [...]}}` (first `cycle_on` 2026-09-02).
2. **The first DATED t1 row of every one of those 41 legs falls 1 to 3 days AFTER its admission**,
   never before: 36 at 1 day, 1 at 2 days, 4 at 3 days. **t1 does not back-date bars.** The worry
   that a replay writes old bar dates for a new leg is measured false on this store.
3. **The other 8 legs** (S-BG-0238, S-BG-0239, BH-ISUS-001, S-BG-8878, S-BG-7669, S-BG-7685,
   S-BG-7900, S-BG-7903) predate the admitted lists. Each has a dated t1 row 1 to 4 days after
   `registry.jsonl` `verified_on` (2026-08-30, 2026-09-11), and after its first `t0_parity`
   `data_date`.

## The build this points to (not yet built)

**A leg is in a week's set when its FIRST DATED t1 row is on or before the week's end, OR its
`loop_progress` admission `cycle_on` is.** The admission arm covers a leg admitted late in the week
whose first bar has not been written by Monday, the 1-3 day lag measured above.
- The undated row then never decides membership. It still feeds `bar_path` exactly as now: the
  path reader is untouched, and only the `legs` set changes.
- Plant (RED on HEAD): a store with one leg whose undated row is followed by a dated row in week N.
  `measure` for week N-5 must not count it.
- Twin (GREEN on HEAD): a leg dated in week N counts in week N.
- Replay: back-measure W16..W46 on the live stores. Stage 2 must read 0 before the first admission
  week (W35/W36) and rise only as legs are admitted.

**What it does that the check does not require:** it makes every past week re-measurable, which
the docstring already promises. The weekly record, which is first-write-wins, can then be
back-filled or audited against a re-measure.

## Classification

Reporting, read-only on stores. No money, venue order or universe. No new number. Within the
delegation interval.
