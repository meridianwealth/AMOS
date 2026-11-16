# R-CL706: does `focused --scanners` catch the loop-reach slips? (F140, session A9, 2026-11-16)

**Asked by:** amos-assistant, from A2's CL-732 hand-off. Three row readers entered the standing loops' reach past the census in one week, and `test_cl544_nul_tail_readers.py` never ran in the builders' focused sets. The proposal under test: turn `--scanners` on by default, or point FIX_DRILL's one-liner at it.

## The three slips, replayed on today's index (`tools/suite_time.py focused`, with and without scanners)

| Slip | Commit | Plain focused set | With `--scanners` | `test_cl544` selected? |
|---|---|---|---|---|
| `dispatcher.read_rows` | 2c408339 (F160) | 12 files, about 1 min | 57 files, about 16 min | no / no |
| `focus_allocator.pending_promotion` | 7b5b0979 (F170) | 14 files, about 3 min | 59 files, about 18 min | no / no |
| `nightly_task._rows`, through `alerts/rules.py` | a993a441 (CL-726) | 71 files, about 20 min | 105 files, about 28 min | no / no |

Serial minutes are from `data/governance/test_durations.jsonl`, the newest duration per file.

**Finding: `--scanners` would have caught none of the three.**
- `test_cl544` scans the LOOPS' REACH, not a changed file's folder, so the folder-scanner rule never selects it for these paths.
- `--scanners` caught CL-732's case only because CL-732's own paths sat in a folder it scans.
- Turning `--scanners` on would cost 8 to 15 extra serial minutes a build and still miss this class.

## What would have caught them: a LOOP-CENSUS trigger

- In each of the three commits, a changed path is inside a standing loop's reach (`store_write_census.loop_reach`, all loops, 471 files today): `dispatcher.py`; `focus_allocator.py` with `scripts/run_prospecting.py`; `alerts/rules.py`.
- A rule that adds the loop-census tests whenever a changed path is in any loop's reach would have selected `test_cl544` in all three. The tests are `test_cl544_nul_tail_readers` (0.9 min), `test_f98_store_writes` (1.2 min) and `test_cl731_loop_reach` (0.7 min).
- **Cost:** about 3 serial minutes, on builds that touch the loops' code only.
- **Limit:** reach was computed on today's tree. A commit that first makes a file reachable changes an importer that is already in reach, so the trigger fires on that commit too. That is the bd42c7ad / CL-731 shape.

**Break test:**
- Small N (3 slips) is stated.
- The selection reads the census's own walker, so it duplicates nothing.
- It amends the focused set Hussain ruled (note 20690e1e), so it is his call. `--scanners` stays off, as my provisional said.

**Recommendation:** keep `--scanners` off by default. Add the loop-census set to `focused` whenever a changed path is in a standing loop's reach.

## RULED and built (2026-11-16)

**Ruling:** Hussain, "okay approve as recommended" (ledger 24e394f9).

**Built** in `tools/suite_time.py`:
- `LOOP_CENSUS` names the three census tests.
- `loop_reach_files()` uses the census's own walker over every standing loop: 471 files, about 66 s.
- `focused(..., reach=None)` adds the census whenever a changed path is in that reach, and prints which paths triggered it. `--scanners` stays off.
- FIX_DRILL.md gains a dated addition pointing builders at the verb.

**Plants** (`tests/test_cl706_loop_census_trigger.py`): 4 RED on ae01ead8, 4 GREEN after.
- `dispatcher.py`, 2c408339's slip, now selects the census through the REAL reach.
- A path outside every loop's reach adds nothing.

**Tests moved with the ruling** (`tests/test_cl706_focused_verb.py`, by function identity):
- The one-liner equality still holds outside the reach; inside it, the only addition is the census.
- The closure-subset twin is read outside the reach.
- Calls pass `reach` where it is irrelevant.
- All 8 tests across both files pass.

**Focused** (through the verb): 204 collected, 204 passed.
