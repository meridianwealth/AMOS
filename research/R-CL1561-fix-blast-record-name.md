# R-CL1561: fix_blast replaces a same-day committed record

Session A2, F66-ARTIFACT-RECORDS-UNGUARDED, 2026-12-23. Row: vault `05-build/open-items.md`, CL-1561 (logged by A2
through the door, 5d42af43, vault 3a870751). Claim: `tools/fold_claim.py claim F66-ARTIFACT-RECORDS-UNGUARDED
--session A2 --file scripts/fix_blast.py --file adaptive_apex/governance/gate_report.py` at 5d42af432; tree synced to
ad1423ee8 before the edit.

## Route (R4)

**The claim, with its file and quote.** `scripts/fix_blast.py` (HEAD ad1423ee8), `main`:

    out = args.out or os.path.join(REPO, "artifacts", "fix_blast", f"{args.run_on}.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:

The record is named by RUN DAY only and opened with `"w"`, which truncates. A second blast on the same day (another
commit, another session) replaces the first day's record, which S6 makes append-only.

**Steps, in order.**
1. *Own cached data.* Measured 2026-12-22 (A2): `--commit e2fbe9d1` with no `--out` replaced
   `artifacts/fix_blast/2026-12-22.json`, which A13 had committed in b3dc8413 (`--commit 05ecb155`). It was restored
   from HEAD before any commit; A2's run was kept as `2026-12-22_e2fbe9d1.json` (bdb2e74f).
2. *The docstring.* `fix_blast.py`: *"Usage: ... [--out artifacts/fix_blast/<run_on>.json]"* and *"Writes the
   diff"*. It names one record per day and says nothing of a second run that day. Silence, not an explanation (R4 (b)).
3. *Provenance and scope.* `gate_report.write_record`'s rule (CL-205, CL-232): *"never over an existing record that
   says something else"*. `fix_blast.py` is in `gate_report.LEGACY_RECORD_WRITERS`, the backlog of writers that do
   not yet go through it. So the defect is a known backlog member, and nothing in its scope excuses it.
4. *Consumer.* `tests/test_fix_blast.py::test_the_newest_blast_readings_moved_questions_are_named_in_the_newest_addendum`
   reads the newest record, and every addendum that cites a blast cites its record by path. A replaced record leaves
   that citation pointing at another commit's blast.
5. *What happened.* `artifacts/fix_blast/` holds 26 records at ad1423ee8, and only 3 carry the default day name. 23
   were named by hand with `--out` (`cl<row>_<day>.json`, plus `_r2` and `_noop` suffixes), which shows sessions
   working around the collision by hand.
6. *The ledger.* Addendum 1864's dated note (bdb2e74f) records the replacement and its restore.

Step 1 answered. The defect survives.

## Differential

* **(a) The write site truncates.** Fix: route the write through `gate_report.write_record`. On its own, a second
  same-day blast of ANOTHER commit is then kept out of the artifacts folder and sent to scratch, so every session's
  second blast of the day needs a hand `keep`. That is the record kept but the blast lost by default.
* **(b) The default NAME collides.** Two blasts of different commits are two different records, and the day alone
  cannot tell them apart. Fix: name the record by day AND both sides.
* **(c) Both together. Chosen.** The name separates different blasts. `write_record` still guards the cases a name
  cannot: a re-run of the same pair, and an `--out` that names an existing record.
* **(d) Arm `record_shield` around fix_blast.** Rejected: the shield is for RUNNERS executing gates they do not own
  (CL-1010). fix_blast owns its one write site, and the backlog's stated route is that writer moving to
  `write_record`.

Evidence that separates (a) from (c): the 23 hand-named records. Sessions blast several commits a day, so (a) alone
would turn each of those into a scratch file and a stderr line.

## Gap

**Missing:** a record name that tells one blast from another, and a write that cannot replace an existing record.
**Today:** the second blast of a day silently truncates the first record. The only defences are a session
remembering `--out`, or noticing the diff before committing (as on 2026-12-22).

## Classification

Inside the delegation interval. No money, no venue order, no universe, no compliance, no §51 or §46.3 amendment, and
no new number in a decision path. A tool's record name and write route change. It touches an append-only folder
only to STOP rewriting it, and every existing record is left as committed.

## Pre-mortem

Assume this failed within a month. Why?
1. A session passes `--out` naming an existing record and expects it replaced. Now the run goes to scratch with a
   stderr line. That is intended: S6, and the `keep` route is printed.
2. The newest-record pin sorts by NAME (`sorted(folder.glob("*.json"))[-1]`). The new default names
   (`<day>_<base>-<after>.json`) still sort by day among the day-prefixed names, but hand names `cl<row>_...` sort
   after every digit-prefixed name. That is true already at HEAD and is not made worse. LIMIT stated, not fixed here:
   the pin's choice of "newest" is a check, and R3 keeps checks out of a build.
3. Two blasts of the same pair with different `--run-on` days get different names. Correct: they are different
   readings.
4. The timing fields (`seconds`) make any re-run differ from its record, so a same-pair re-run always goes to scratch.
   Intended: the first run is the record. Pinned by
   `test_a_differing_rerun_of_one_pair_keeps_the_record_and_goes_to_scratch`.

## Research

The method question (how a tool keeps a record from being replaced) is the one `gate_report.write_record` and
`_publish` already answer, with graded sources quoted in their own docstrings (CL-205, CL-232). Those sources are
**not re-read for this note** (addendum 1833). No claim here rests on more than the scope already quoted in that code.

| Grade | Source | Quote (as carried in `gate_report.py`) | Scope here |
|---|---|---|---|
| A | Pillai et al., OSDI 2014 §3.2 / §2.2.1 | file writes are "split at block-granularity"; "rename() and link() are seemingly atomic" | Why the record is created by `_publish` (whole or absent), not by an `open("w")`. Reused, not rebuilt. |
| A (normative) | POSIX Shell Command Language §2.7.2 (in `redirect_records`) | a `>` redirect truncates the file it names | The same failure in shell form. `open(..., "w")` is its in-process twin. |
| A | Noble, PLoS Comput Biol 2009 (cited in `_publish`) | a temporary name "prevents partial results from being mistaken for full results" | Why `_publish` goes through a temporary and a link. Reused. |
| **argues the other way: NO SOURCE READ** | the counter-position, argued from the estate's own record | version control keeps every committed version, so replacing a record is recoverable and harmless | No external source was read for it (addendum 1833: none is leaned on). It fails on this tree's own measurement: the replacement lands UNCOMMITTED in a shared folder, and a commit of that folder would commit it. git keeps the old bytes, but every addendum citing the path now names another commit's blast. |

No figure, threshold or policy moves, so there is no `mc_` gate. The planted run drives `main()` end to end with the
nightly stubbed.

**Simulation leg (planted run):** tests/test_cl1561_fix_blast_record.py

## Reconciliation

* **Code:** `write_record` exists and guards records. `fix_blast` does not call it and sits in the backlog
  (`LEGACY_RECORD_WRITERS`, which "may only SHRINK").
* **Vault:** CL-1561 asks that a same-day blast not replace a committed record. F66's cluster is the backlog's home.
* **Research:** create whole, never replace (as carried in code).

All three agree. The vault row did not name the second half, the default name. The cause is an unbuilt intent: the
docstring's one-record-per-day assumption predates the drill's step 18 owing a blast per build.

## Measured on this tree's stores

Measured on this tree at ad1423ee8 (derived from data: `artifacts/fix_blast/`, `git log` per file):
* 26 records. 3 are day-named (`2026-10-03`, `2026-12-04`, `2026-12-22`). 23 are hand-named through `--out`.
* The one measured replacement is A13's `2026-12-22.json` (b3dc8413), replaced in the working tree by
  `--commit e2fbe9d1` on 2026-12-22 and restored before commit. `2026-10-03.json` shows 3 commits, but their subjects
  are the original commit and the 2026-10-22 base rewrite and its repair. They were not examined beyond their subjects.

## Build

* `scripts/fix_blast.py`: new `record_name(run_on, base_sha, after_sha)` returns
  `<run_on>_<base8>-<after8|wt>.json`. New `write_result(result, out)` writes through `gate_report.write_record`.
  `main` calls `write_result`, so the `open(out, "w")` is gone.
* `adaptive_apex/governance/gate_report.py`: `scripts/fix_blast.py` LEAVES `LEGACY_RECORD_WRITERS` (the set
  shrinks, as its pin requires). Its one other write site, the git-archive tarball inside the blast's own
  `tempfile.mkdtemp` copy, is declared in `NON_RECORD_SITES`.

**What the mechanism does that the check does not require:** the row asks only that a same-day blast not replace a
committed record. The build also (1) makes an identical re-run write nothing; (2) sends a differing re-run of the
SAME pair to scratch with the `keep` route printed; (3) guards an explicit `--out` under the artifacts folder,
which names an existing record by hand; (4) removes a writer from the census backlog, so the census now holds
fix_blast to `write_record` for good. A new unguarded site fails `tests/test_cl255_census_reach.py` as "grown".

**Plants:** `tests/test_cl1561_fix_blast_record.py`, 5 tests. Run with HEAD ad1423ee8's `scripts/fix_blast.py`:
the plant `test_plant_a_second_blast_the_same_day_does_not_replace_the_first_record` is RED for the defect's own
reason (`assert len(recs) == 2`, one record left). The twin
`test_twin_an_identical_rerun_of_one_commit_leaves_one_record_unchanged` is green. The other three are RED: two for
the defect (no guard) and one because `record_name` does not exist. With the fix: 5 collected, 5 passed.
Neighbours `tests/test_cl255_census_reach.py`, `tests/test_fix_blast.py` and the new file: 49 collected, 49 passed.

**Agreement:** code, vault and research agree on the write route. The row and the measurement disagree on scope: the
row names the overwrite, while the 23 hand-named records show the default NAME is the larger half. The build
follows the measurement and does both. The newest-record pin's name sort is left as a stated limit (a check, not
this build's).
