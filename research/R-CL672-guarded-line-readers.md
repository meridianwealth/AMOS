# R-CL672 — a guarded line reader no longer loses the row glued onto a hard stop's NUL residue (F98, CL-672)

Session A2, worktree wt-A2, 2026-11-12. Companion to `research/R-CL544-nul-tail-readers.md`, whose sources this note reuses and does not repeat.

## Route (R4, the defect claim with its file and quote)

**The claim.** A per-line reader whose `json.loads` sits inside a `try` that skips the line loses the row a restarted loop appends straight onto a NUL run. The census passes that form.

**File and quote.** `adaptive_apex/governance/store_read_census.py`, docstring: *"A GUARDED site survives but may stay silent about what it skipped; whether each one names its loss is not asked here."* The finding rule was `findings = [s for s in sites if not s["guarded"] and not s["declared"]]`.

**The route, step by step.**
1. Cached data: a read-only scan of every `.jsonl` under the live data folder on 2026-11-12 found no NUL byte in any of them. Nothing is lost today. The exposure is the next hard stop; November had two (ledger addendum 1069).
2. The failing thing's own docstring: it declares the silence. By clause (c), a declared gap explains why a measurement is ABSENT. It does not bound the loss.
3. Provenance and its scope: the census's GUARDED rule was written to answer "does the loop die?" (CL-544's row). The glued row was never in that scope.
4. Consumers: `scripts/t2_live_run.py` `_book_adopted` scans `live_orders.jsonl` so that it writes an adopted order "once per venue order id". `adaptive_apex/runtime/order_event_log.py` `_last_seq` hands the next order event its sequence number.
5. The store of what happened: the 2026-11-04 and 2026-11-05 tails (addendum 1069) were 7 of 7 NUL runs at a row boundary.
6. The ledger: addendum 1159's gate reads exactly this drop RED (`--plant-drop-line`, I3/I4 in 246 of 1,200 worlds). Addendum 1159's ruling R-CL544-1 made the loop restart ON the residue rather than after a person's cut. The glued row is now the normal shape after a stop.

Clause (a) answered it: the census and the gate contradict each other on the same drop, and that contradiction IS the finding. No external research was needed to establish the defect.

## Differential

1. **The census rule is the gap: a `try` was treated as sufficient.** Evidence for: 132 GUARDED sites, 0 findings. A three-line plant run through both forms on HEAD's `jsonl_rows`: the guarded form returns rows 1 and 3, the shared reader 1, 2 and 3.
2. **The readers are fine and the residue never gets glued.** Evidence against: before R-CL544-1 a person cut the tail before any restart, so nothing was glued. After it, the loop appends onto the residue by design (1159: "The rows the residue destroyed are lost identically under the cut"; the restarted append is not).
3. **Only the money-path readers matter.** Evidence against: the loss is the NEWEST row of every store after a stop, whichever store it is. That includes the KC4 pool's judgement records (`judgement_record`), the creation loop's prior-cell reads, and the run identity record.

Separated by the plant and the gate: the `--plant-guarded` arm reads RED on I7 in exactly the 246 worlds where `--plant-drop-line` loses the glued row.

## Gap (R3)

**What is missing:** the guarded line readers do not use the one rule the shared reader uses (split a line on its NUL run, and keep the object written after it).

**What the system does today in its absence:** after a hard stop, the first row each standing loop appends is read by `jsonl_rows.read_rows` and by every unguarded reader, but skipped in silence by every guarded one. Two of them do worse than drop it:
- `order_event_log._last_seq` walks back to the previous row, so the next order event reuses a sequence number.
- `fabric_ledger.read_all` and `provenance._iter_rows` re-raise inside their handler. The census counted them GUARDED, yet both still RAISE on a NUL line, so they are CL-544's own fault, missed.

**What the mechanism does that the check does not require:**
- It routes every line reader in every loop through one splitter, so a new damage shape is fixed in one place.
- It names residue on stderr wherever a path is given.
- It separates crash residue from corruption on the order journal (`residue_lines`), and counts it in the activity line.
- It classes a re-raising handler as STRICT, not guarded.
- It is the identity on an undamaged store, so no reader's behaviour moves outside a damaged line.

## Classification

Not a HALT class:
- No money, venue order, universe or compliance change. The order journal's READ is corrected, but nothing is sent and no order path changes behaviour on an undamaged journal.
- No §51 or §46.3 amendment, and no append-only rewrite: nothing writes a store.
- No external send, and no new number in a decision path.

Engineering's to build.

## Pre-mortem — "this fix failed in a month: why?"

1. A migrated reader changed behaviour on clean data. Guarded against: `lines` yields a NUL-free line unchanged. The test `test_lines_is_the_identity_on_a_clean_store` covers it, and the closure suite runs every reader's own tests.
2. A reader used its loop index as a POSITION and the split moved it. Found before landing: `scripts/loop_fabric.py` skips `before` raw lines, and `reporting/receipts.py` compares the index to its list's length. Both were rewritten by hand: the skip goes before the split, and the torn check counts the list it walks. Six `enumerate` loops were inspected; the other four use the index in messages or a soft limit only.
3. A script imported the module before its `sys.path` setup. Found before landing in `scripts/weekly_probe.py` and moved after the setup. Every changed script's import line was checked against its path setup.
4. A new guarded reader lands tomorrow without `lines`. The census now fails on it by name.
5. A fragment between two NUL runs parses as a JSON object (a nested object cut out of a row) and is read as a row. That is the shared reader's own rule and its own limit: CL-544's I2 checks it on drawn rows with nested objects, and `lines` inherits exactly the same behaviour (I7).

## Research, graded

The sources are R-CL544's: Pillai et al. OSDI 2014 (A), OSR 2015 (B), LevelDB `log_format.md` (B), RFC 8259 §7 (B) and RFC 9413 (B, the source that argues the other way). What each decides here:

| Grade | Source | Finding | Weight here |
|---|---|---|---|
| A | Pillai et al., OSDI 2014, §4 | Recovery code that does not expect a size-atomicity violation loses or misreads data; 60 vulnerabilities across eleven applications, several in "best-effort" readers that skipped what they could not parse | Decides: a reader that skips the damaged line is not crash-correct merely because it survives |
| B | LevelDB `doc/log_format.md` (Google; open source, nothing sold) | The reader resyncs at the next record boundary after a zeroed region | Decides where the reader resumes: the end of the NUL run, not the next newline. A newline-resync reader is exactly the guarded form, and it loses the glued record |
| B | RFC 8259 §7 (IETF; nothing sold) | A raw control character never appears inside JSON text | The split on a NUL run never cuts a row |
| B | RFC 9413 §4.2 (IETF informational; nothing sold) — **argues the other way** | "Tolerating unexpected input instead conceals problems" | Limits the design: the guarded readers' existing silence about GARBAGE is left as each reader's own policy (not widened), and residue is named on stderr where a path is passed and nightly by `adaptive_apex/health/row_integrity.py` regardless |
| C | "A try/except around json.loads makes a reader robust" (common practice) | Survival is treated as correctness | Not leaned on: survival is what CL-544 asked of these readers, and correctness is what this row asks |
| E | How often a glued row is a row a decision reads first | Worth pre-registering: count `jsonl_rows` stderr residue lines per loop per quarter against the decision that read the store next | Recorded, not decided on |

## Reconciliation (code, vault, research)

- **Code.** One shared reader keeps the glued row (`jsonl_rows.parse_lines`), while 132 per-line sites in loop reach did not use it. Two of those re-raise and were counted as guarded.
- **Vault.** CL-544's row asks for readers that do not die. Addendum 1159's gate says that dropping the glued row is wrong. Its ruling R-CL544-1 makes the loop restart onto the residue. The R-CL544 note's own count of "56 sites … none guarded" counted only the UNGUARDED sites; the guarded ones were never in the count. That is the WHY of the disagreement: **an unbuilt intent** (the census rule stopped at "survives") plus **a document read too narrowly**, not a changed check. The census always computed `guarded`.
- **Research.** It agrees with the vault's gate: resync after the zeros, not at the next newline.

## Own measurement (on this tree's stores)

Measured 2026-11-12 in wt-A2:
- At b7a988a3, `store_read_census.census()` reported 136 per-line sites across the 15 LOOPS members: 0 findings, 4 declared, 132 GUARDED. Of the 132, 95 were `json.loads(line)` over a store's lines.
- After the build, at the same reach, 136 sites with 0 findings and 0 stale declarations:
  - 105 loops were migrated mechanically (106 before `read_vintages` went back to A3): `X` wrapped as `_jsonl_rows.lines(X)`, only where the loop variable is the parsed value (directly or through `.decode`, `.strip`). The rewriter refused every other shape.
  - 6 were migrated by hand: `loop_fabric`, `receipts`, `close_queue.read`, `pool_witness.witness`, and the two loops in `testing/intake.py` once A3 released it (the CL-663 block in `intake.verify` untouched).
  - The order journal's two reads were rebuilt.
  - 2 sites are STRICT through `lines` (`fabric_ledger`, `provenance`).
  - 21 are declared, each with its reason: whole documents per file, the benchmark's planters, a close's own printed output, the reader itself.
  - 1 is PENDING: `market_data.read_vintages`, whose function A3's F96 (CL-483) build holds; it goes through `jsonl_rows.lines` there or after it lands, and its census entry is removed then.
  - Found by running the closure suite: `scripts/t2_live_run.py` defines its own `_jsonl_rows` function, which shadowed the import alias of the same name and broke every T2 run in eight tests. The alias there is now `_jsonl_lines_mod`, and the census no longer counts a name rebound at module level as the module (plant: `test_census_plant_an_alias_shadowed_by_a_later_def_is_not_lines`).
- Read-only over the live data folder: 0 `.jsonl` stores hold a NUL byte today.

## Simulation

`scripts/mc_cl544_nul_tail_readers.py` gains **I7**: in every world, the guarded per-line reader through `jsonl_rows.lines` reads exactly the rows `read_rows` reads. It uses the same six damage models and 0 to 3 appends, on the shipped reader over real files.

| Arm | Verdict | Violations | Worlds |
|---|---|---|---|
| shipped, seeds 20261111, 544, 98 | GREEN | none | 1,200 |
| shipped, fresh seed 20261112 | GREEN | none | 1,600 |
| `--plant-guarded` (the guarded reader over plain lines) | RED | I7 246 | 1,200 |
| `--plant-drop-line` | RED | I3 246, I4 246 (unchanged from 1159) | 1,200 |
| `--plant-raise` | RED | I1 1,005 (unchanged) | 1,200 |
| `--plant-cut` | RED | I4 426, I3 351 (unchanged) | 1,200 |
| `--plant-scan` | RED | I2 162 (unchanged) | 1,200 |
| `--plant-lenient` | RED | I6 328 (unchanged) | 1,200 |

The new plant fails in exactly the 246 glued-row worlds, the same worlds as the drop-line plant, so I7 is the CL-544 loss seen through the form the census used to pass. The research's other scenarios are still covered: the size-atomicity mid-row run, the interior run, the torn tail and garbage. All are among the six damage models, and I7 holds on all of them.

Records: `artifacts/cl544_nul_tail_readers/mc_cl672_2026-11-12.json`, `artifacts/cl544_nul_tail_readers/mc_cl672_2026-11-12_fresh.json`, `artifacts/cl544_nul_tail_readers/mc_cl672_2026-11-12_plant_guarded.json`.

## Break-test before adopting (the seven items)

1. **Reused holdout.** Nothing is judged. A row a guarded reader used to drop and now keeps is a row that was written. If it is a creation progress row, the loop no longer re-runs that cell, which is one FEWER second look.
2. **Hindsight labels.** None: the gate's truth is each world's own draw.
3. **Small N per cell.** 246 glued-row worlds per 1,200, and 1,600 on the fresh seed. The live evidence is 7 of 7 tails, all of this shape.
4. **Uncounted trials.** No trial is run or re-run by this change.
5. **Cost differences.** No figure or schedule moves.
6. **A settled ruling it re-opens.** None. R-CL544-1 (read past residue, name it) is applied to more readers, not changed. The cut stays a person's act.
7. **An existing module it duplicates.** None: `lines` is added to `jsonl_rows` and reuses `parse_lines`' rule (the same NUL split, objects only). I7 proves the two agree world by world.

**Agreement:** code, vault and research agree that the row written after a NUL run is a row. They disagreed only on whether surviving the line was enough: the census said yes, while the gate and the research said no. The simulation sides with the gate in every one of 2,800 shipped worlds, and the two re-raising readers the census mislabelled show the census's own rule was not measuring what its name said.

## Limits

- A guarded reader still skips a newline-ended line of GARBAGE in silence. That is each reader's own policy, unchanged. No crash leaves that shape (CL-544's I6), and `row_integrity` names it nightly.
- Most migrated sites pass no `path` to `lines`, so they do not name the residue on stderr themselves. The nightly `row_integrity` names it, and `jsonl_rows.read_rows` callers in the same loops still say it.
- The order journal's line numbers in `corrupt_lines` are unchanged, and a damaged line is now listed in `residue_lines` instead. `scripts/mc_two_log_register.py` and `scripts/measure_execution_delay.py` print `corrupt_lines` only. They are reports, not decision paths, and are left as they are.
