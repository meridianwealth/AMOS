# R-CL902-1 — should `register_order.py --check` read RED on a declared cycle? (CL-902, provisional sent back)

Session A1, worktree wt-A1, 2026-11-20 (date -u). Cluster F242-REGISTER-ORDER-STARTABLE-BLOCKER, row CL-902 (FOLDED fa9d52ad). This is the provisional R-CL902-1, built at 89ef7ccc and IN FORCE, which Hussain sent back on 2026-11-20 with the other provisionals that had not run the four steps (ledger dated note, amos-assistant, *"ones which are not please send them back to finish the four step method"*). It stays in force as built while this runs (addendum 718).

**Nothing is changed by this note.** `tools/register_order.py` and every register cell stay as they are until he rules.

**Four-step: step 1 of 4**

## 0. The question

`tools/register_order.py` `check_column`, as built at 89ef7ccc:

> *"# F242 / CL-902: a declared cycle reads RED here even when the column is current. The order test is already red on one (some row of a cycle must precede its blocker), and before this it was the only signal, with a message that named a symptom."*

and `_say_cycles`, which `--write` calls:

> *"`--write` is NOT refused on one: the column it writes is still the computed order, and a refusal would leave the register stale as well as knotted. `--check` is where a cycle reads red."*

The basis given so far was chosen a priori: *the order test is already red on any cycle*. The question is what `--check`'s exit code should mean when the register declares a cycle.

## 1. Step 1: each option broken alone on our stores

**Method.** `research/measure_cl902_1_check_on_cycle.py`, read-only. The two order rules are applied through `research/measure_f242_order_rule.py`'s `rule()` (T = the rule before R-CL902-2 option D, frozen there; D = the rule shipped at a366f96e); the tool on disk is not touched, the vault is read through `git show`. Derived from data: vault `05-build/open-items.md`, every commit of it since 2026-10-20 (874 commits, 4bd62ff to bb66093), the live register at vault bb66093, tree 984cff1d. Record: `artifacts/cl902_1_check_on_cycle/step1_run1.json`.

**The options.**

| | What `--check` and `--write` do on a declared cycle |
|---|---|
| i | `--check` RED, column current or not; `--write` writes and prints the cycle (AS BUILT, 89ef7ccc) |
| ii | `--check` GREEN when the column is current; the cycle is PRINTED as a warning; `--write` as i |
| iii | as i, AND `--write` REFUSED on a cycle, the column left as it was |
| iv | `--check` RED on a cycle only when a cycle row is ordered BEFORE its live blocker (the order test's own failure); else as ii |

**Who consumes the exit code** (grep of `adaptive_apex/`, `scripts/`, `tools/`, `tests/` for `check_column` and `register_order` with `--check`, 2026-11-20; no `.yaml`, `.ps1` or nightly config names it):

1. `tests/test_register_order_is_derived.py` `test_the_written_column_matches_what_the_register_implies`, the anti-drift pin: *"assert check_column(REGISTER) == 0"*, docstring *"If this fails, the column was hand-edited or the register moved under it: re-run `tools/register_order.py --write`."*
2. `tools/fold_pending/F46_fix_order_cell.py` (a one-off fold tool of 3ac1d958): *"if RO.check_column(probe) != 0: raise SystemExit("REFUSED: the check does not read OK after the fix")"*.
3. `tests/test_register_order_cycles.py`, my own 89ef7ccc pins of option i (`test_check_reads_RED_on_a_cycle_and_prints_it` and the LIVE-BYTES plant).
4. Nothing else. `adaptive_apex/alerts/ask.py` pre-runs the plan (`tools/register_order.py` with no flag, exit always 0), not `--check`. None of the order tests is in `tests/live_state_tests.json`.

Two other signals already fire on a cycle, independent of `--check`: the order test `test_a_row_comes_AFTER_every_live_row_it_declares_as_a_blocker`, and `test_the_LIVE_register_declares_no_cycle` (89ef7ccc).

### What the stores show

**The register's history.** In 874 commits, a declared cycle stood in **94**, all ONE episode: `L28 -> L32 -> L28`, from f3d4271 (2026-11-18 19:13Z) to 2c59517 (2026-11-20 10:59Z), **39.8 hours**, ended at 99a4e93 when a session reworded L28's cell after the order test failed. The order test was red on **94 of 94** cycle commits and on **0** commits with no cycle (under the rule of each commit's day: T for 868, D for the 6 since the regeneration at 27ed3e9). So on this record the order test and "a cycle is declared" are the same event.

**A limit, measured and not used.** Re-reading the stored Order column of an old commit with today's tool calls 868 of 868 T-era commits stale. That is today's parser, not the column of its day: CL-928 (90966f23) now reads the one-digit handles D9 and D10, which the tool of those days could not, and they head every sample's stale list (2c59517: 43 stale, D10 and D9 first). So history cannot say on how many cycle commits the column was current; that question is answered by the plant below, where the column is regenerated first.

**The live register now** (vault bb66093, rule D): no cycle, no order-test failure, column current. All four options read 0.

**The plant on live bytes, a scratch copy.** The first two free live rows by Seq, D10 and D9, each given `BLOCKED-BY:` the other, then the column REGENERATED, so only the cycle can make `--check` red. The twin gives only D10 the token.

| World | Option | `--check` | `--write` | Tests red |
|---|---|---|---|---|
| plant: D10 <-> D9 | i | 1 | writes | order test, live no-cycle test, anti-drift pin |
| | ii | 0 (cycle printed) | writes | order test, live no-cycle test |
| | iii | 1 | REFUSED | order test, live no-cycle test, anti-drift pin |
| | iv | 1 | writes | order test, live no-cycle test, anti-drift pin |
| twin: D10 -> D9 only | all four | 0 | writes | none |

### Each option, broken alone

**i, as built.**
- *What it gets right.* Anyone who runs `--check` alone, outside the suite, sees the cycle and a non-zero exit.
- *Where it breaks.* (a) The anti-drift pin goes red on a cycle with a CURRENT column, and its own words then send the reader the wrong way: *"the column was hand-edited or the register moved under it: re-run --write"*. `--write` changes nothing (the plant: 0 stale after the write) and the pin stays red. One cycle reds three tests, two of which already say it in its own words. (b) `F46_fix_order_cell.py` REFUSES a correct one-cell fix whenever any unrelated cycle stands anywhere in the register (*"the check does not read OK after the fix"*); for the 39.8 hours of L28/L32 it would have refused every fix. (c) Earlier detection: none. Nothing runs `--check` on a schedule of its own; the pin runs it inside the same suite as the order test, so the cycle is seen at the same moment either way. On 2026-11-20 the order test alone found it.

**ii, green with a printed warning.**
- *What it gets right.* The exit code answers one question, the one the pin and F46 ask: is the stored column the computed order. The cycle is still printed by `--check`, the plan and `--write`, and still read red by two tests (the order test and the live no-cycle test), each with the rows named.
- *Where it breaks.* (a) A person or script running `--check` alone and reading only the exit code is not told. No such consumer exists today (the grep above), but a future one would have to read the printed lines. (b) It reverses a pin of my own: `tests/test_register_order_cycles.py` `test_check_reads_RED_on_a_cycle_and_prints_it` would change to assert 0 (a pin of the provisional, not an S1 regression, but it must be named).

**iii, red and `--write` refused.**
- *What it gets right.* Nobody can write a column that carries an arbitrary order for the knotted rows.
- *Where it breaks.* (a) The column ALSO goes stale for every other row while the cycle stands: in the L28/L32 episode, 94 commits and 39.8 hours in which rows were added and closed, and the Order column Hussain's dispatch reads could not be regenerated. (b) The anti-drift pin then says *"re-run --write"* and `--write` refuses: the pin's own remedy is forbidden. (c) Only two rows' order is arbitrary in a cycle; refusing the write freezes all 276. This breaks hardest of the four.

**iv, red only when a cycle row precedes its blocker.**
- *Where it breaks.* It is option i under another name. The planner must emit some row of a cycle first, and that row precedes the row it waits on, so the order test fails on EVERY cycle: 94 of 94 in history, the plant included, under both T and D. It has no world in which it differs from i, and carries i's breaks.

**Step 1 finding.** The exit code under i, iii and iv carries a second question (is there a cycle) that two tests already answer with the rows named, and in doing so makes the pin and the fold tool give wrong advice or refuse correct work. ii keeps the exit code to one question and loses nothing measured on our stores; its one break is a consumer that does not exist today.
