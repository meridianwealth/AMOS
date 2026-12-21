# R-CL1302-1: staged adoption (require the shadow at adopt? partial adoption?)

Session A10, worktree wt-A10, F119-S28-RELEASE-FLOW / CL-1302, 2026-12-21.
The row's built half (the shadow on request, `tools/rollback_drill.py run --candidate`, and the nightly
`HC.release.rollback`) is in `research/R-CL1302-CL1303-release-pair-and-rollback-drill.md` and addendum 1785.
This note is the four steps for the half that note left open, because it changes WHEN a release reaches the
loops. Under the row that is Hussain's call.

**The question put to the sitting.** Should `adopt` change? Three ways it could:
- require the candidate-against-current shadow before it acts;
- print that shadow without requiring it;
- move the loops in stages instead of all at once.

Each option below is broken on our stores first (step 1). Then come the sources (step 2), the refined set and a
recommendation (step 3), and a pre-registered simulation (step 4).

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

Measured on this tree against the LIVE root `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` (read-only there)
with `research/cl1302/measure_step1.py --on 2026-12-21`. The record is
`artifacts/cl1302_staged_adoption/step1_2026-12-21.json`. Derived from data, with the stores named on each line.

**The measurements.**

- **M1, every recorded one-pass run** (`artifacts/release_inventory/`). There are four:
  - 2b96bbe, 2026-10-17, hermetic: 11 loops, 860 s of loop time;
  - b88fad4, 2026-11-11: 14 loops, 1,054 s;
  - 9af1181, 2026-11-19: 15 loops, 1,079 s;
  - 784e31a, 2026-11-20: 15 loops, 1,305 s.
  - None exists for r20261207-0ba5bb7, the release adopted 2026-12-08. The times are loop time only; the
    estate copy each run makes is extra and is not in the record.
- **M2, the built `rollback_drill.compare` over each consecutive recorded pair.** `OTHER_FAILS` (the second
  release fails a loop the first runs) occurs **0 times in 3 pairs**.
  - 2b96bbe to b88fad4: 9 SAME_OK, 3 MISSING_IN_BASE (loops added) and 2 BASE_FAILS (regime and venue_fees
    were failing under the OLDER release).
  - b88fad4 to 9af1181: 13 SAME_OK, 1 added (bar_loop), and shared_watch SAME_FAIL (`exit 2` under both).
  - 9af1181 to 784e31a: 14 SAME_OK and shared_watch SAME_FAIL. **784e31a was the NO-GO candidate** (CL-960,
    CL-903). Its red was a test in the release review, not a loop. A shadow would have read it all clear.
- **M3, an error the exit code cannot see.**
  - The 2026-10-17 run fell inside CL-459 (the fabric's presence refresh raised on every cycle from 2026-10-08).
  - In that run, the fabric's one pass ended `exit 0`, and `ends_well` reads that as true.
  - The pass's own tail carries `presence_refresh_error`.
  - The fabric writes the failure onto its progress row ("loud, never fatal") and exits cleanly.
- **M4, the adopts** (`data/governance/release_acts.jsonl`).
  - There are five adopt acts on four releases: 10-29 (ADD-975), 11-11 (ADD-1130), 11-19 (ADD-1325, twice,
    around the accidental rollback, seq 10, by `<reason>`) and 12-08 (ADD-1651). Each cites Hussain's
    addendum.
  - The gaps are 13, 8 and 19 days. CL-844 records the 11-11 to 12-08 gap as a real cost: Stage-1 fixes "dark
    to the standing loops".
  - `releases.json` holds `current`, `previous`, `history` and `releases_dir`: ONE current release.
- **M5, the one loop fault on record that an adoption caused: CL-1155.**
  - The new creation outcome kind (F198) first reached `data/loop_state/bg_progress.jsonl` at row 533327,
    `2026-12-08T16:53:15Z`, run `bg-20261208T164530Z-55956`. That was eight minutes into the creation loop's
    first run on r20261207-0ba5bb7.
  - The fabric's `presence_refresh_error` naming that kind is on **247 cycles (246 at the first run the same afternoon; the store grows each cycle) of
    `data/prospecting/loop_progress.jsonl`, every one tagged `release: r20261207-0ba5bb7`**. The first is on
    2026-12-08 and the newest (the store's last row) on 2026-12-21: the fault is still on the live loops today.
  - `adaptive_apex/prospecting/presence_seeding.py` is **unchanged between 9af1181 and 0ba5bb7**
    (`git diff --stat` empty). The writer moved; the reader did not.
  - This is the third occurrence of the mechanism, after CL-459 and CL-839: new writer code meets old reader
    vocabulary on a shared store.

**The options, each broken alone.**

| Option | What it is | Breaks measured on our stores |
|---|---|---|
| **O1** status quo | the shadow exists on request (`run --candidate`); `adopt` neither requires nor prints it | **B1a:** nothing reads a candidate against current before the switch unless someone asks, and nobody has: M1 holds no record for 0ba5bb7. **B1b:** the one adoption fault on record (M5) was found by an audit reading on 2026-12-09, a day later, not by any release mechanism. CL-1248's loop-error reader (6732bd96, PROVISIONAL, not yet on a release) would now page it, but as a loop fault. Nothing would tie it to the adoption. |
| **O2** `adopt` refuses without a fresh candidate-against-current shadow | the built exit-code compare made a precondition of `adopt` | **B2a, it would not have caught the fault on record.** The fabric exits 0 with the error on its row (M3), so the verdict reads SAME_OK. And M5's trigger needs the creation loop to write the new kind first: the first such row came 8 minutes into a live run, while a creation pass in the shadow is cut at 180 s (M1: `terminated at budget` in all four runs). **B2b, recall on record is 0 of 1, and the precision evidence is empty:** OTHER_FAILS appears 0 times in 3 pairs (M2), including the NO-GO 784e31a. **B2c, cost:** about 18 to 22 minutes of loop time per release (M1), so twice that per pair, plus the copy. That runs on the one host the live loops use (the 14 loops killed on 2026-12-14, CL-1462, and the commit exhaustion that ended in the 2026-12-17 reboot, CL-1467). **B2d, it lengthens a lag already logged as a fault** (CL-844: adoption gaps of 8 to 19 days, M4). **B2e, it changes `tools/release.py adopt`, which is held by A4 (F118).** That is a sequencing fact, not a break of the idea. |
| **O3** `adopt` prints the pair, does not refuse | the same compare, advisory | **B3a, false assurance:** on the record it would have printed "all SAME_OK" before the one adoption that broke a loop (B2a). An all-clear that cannot see the fault class on record reads as evidence. Its words would have to say "exit codes of one pass on a copy". **B3b:** same cost as B2c whenever it is run; if a stale record is printed instead, the CL-1303 staleness rule applies (a record counts only on or after the current adoption). **B3c:** with no record for 0ba5bb7 (M1), it would print "no shadow" on every adopt until someone pays B2c. |
| **O4** partial adoption (a canary loop set first, the rest after one work unit) | two releases running at once, by loop | **B4a, the state model has one `current`** (M4). `daemon_manager.release_action` replaces any loop that runs "OTHER code than this release". A canary needs two current releases and a per-loop map: a new release model, not a flag. **B4b, it would not have contained M5.** The fault crossed through a shared store: the canary is the WRITER (creation), the victim is the READER (fabric), and the reader's code is the same in both releases. Creation-first produces CL-1155 exactly. Fabric-first catches nothing, because the new kind is not written yet. **B4c, it MAKES the class on record more likely:** mixed versions writing and reading one store at once is the M5 mechanism held open for the whole stage. **B4d:** there is one host and no traffic to split, so the canary's "small blast radius" is not small. Every loop shares `data/`. |
| **O5** post-adoption attribution (named here, broken here) | when a loop opens a recorded-error run, or ends unwell, after an adopt, before any clean cycle on the new release, the reading names the adoption and points at `HC.release.rollback`'s readiness | **B5a, it would have caught M5:** the error rows carry `release: r20261207-0ba5bb7` (M5), and CL-1248's `open_error_run` reads them. The attribution is a join on a field the rows already carry. **B5b, it depends on CL-1248**, which is PROVISIONAL (R-CL1248-1) and not yet on a release. **B5c, it acts AFTER the switch:** a fault is live until it is read (M5: found by an audit a day after the adopt, and still failing 13 days later on 2026-12-21). Attribution shortens time to cause, not time to detect. **B5d, the risk of duplicating a module:** CL-1248 already pages per episode. O5 adds only the adoption join and the rollback pointer, and it must reuse `loop_error`, not re-read the ledgers. **B5e:** is "a run that opens after an adopt" a new number? Only if a window is chosen. Keyed on the event (the first cycle tagged with the new release), it is not. |

**What step 1 settles before any source.**
- O2 and O3 read the wrong signal for the only fault class on record. They would have to read the loops' own
  recorded errors, not exit codes, to see it (M3).
- O4 is a new release model, and it holds open the very mixed-version state that produced M5.
- O5 is the only option that reads the fault on record. It works after the switch, not before.
