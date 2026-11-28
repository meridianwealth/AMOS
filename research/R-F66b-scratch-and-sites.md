# R-F66b — a writer's working files, a record published whole, and the in-place census by write site

*F66 `ARTIFACT-RECORDS-UNGUARDED`, second fold: faults CL-232 and CL-235. Session `prod-8a`, 2026-10-14.
The first fold is `research/R-F66-artifact-records.md` (addendum 684, CL-205). This note was written FRESH from
HEAD `4a86d82`: an earlier session's uncommitted attempt at this fold was left by a machine crash, and on
Hussain's instruction (relayed by `prod-35`, confirmed in this session) it was treated as unverified residue —
copied byte for byte outside the repository, never built on. Section 5 uses that copy once, as a PLANT.*

**The gaps (R3), named before the build.**

- **CL-232.** `scripts/counterfactual_cost_rejudge.py` kept its WORKING files — each worker's scratch pool, its
  isolation proof, and the loop paths its sandbox redirects (`loop_state/bg_regime_dials.json`,
  `bg_regime_lag_live.json`) — inside the record folder `artifacts/counterfactual/<tag>/`, unlinked the last run's
  at each start, streamed its rows into the record's `rows.jsonl` and wrote `summary.json` in place. A folder once
  committed therefore read as record deletions and rewrites. In the gap's absence the nightly
  `HC.arch.artifact_records` names a loss the night after, and nothing prevents the next one.
- **CL-235.** `gate_report.in_place_writers` exempted a WHOLE gate the moment its source named `gate_report`, so a
  gate that migrated one write and kept another in-place write into the folder left the backlog. In the gap's
  absence nothing counts such a gate.

---

## 1. Station 1 — what the rows said, and what is true

Measured 2026-10-14 against HEAD `4a86d82`'s BLOBS (never the working tree, which other sessions were writing):
`scratchpad station1.py`, then each site read by hand.

| Claim | Measured | Method |
|---|---|---|
| CL-232: scratch bound at :144, unlinks at :303-308 | confirmed, as quoted | read |
| CL-232: the 2026-10-08 folder's state is unruled | **RULED** by Hussain 2026-10-14 (note under addendum 665); the restore is commit `2305605`. Only the engineering half is open | ledger, git |
| CL-232 names scratch only | **Wider, three ways.** The driver also streams `rows.jsonl` and writes `summary.json` in place (a re-run REWRITES the record); its sandbox's redirected loop files land in the folder too (**26** `bg_regime_dials.json` and **26** `bg_regime_lag_live.json` are committed there); and `scripts/cost_sensitivity_weekly.py` writes the dated `summary.json` in place on every run | `git ls-tree` over the folder: 2,012 tracked files, 1,415 scratch pools, 176 isolation proofs |
| The mechanism is the re-judge's alone | **No.** `scripts/mc_judge_fill_cost_configs.py` keeps a sandbox under `artifacts/data_requirements_2026-10-08/judge_configs/` and unlinks its pools at two sites; `scripts/mc_cost_wiring_proposal.py` keeps one under `artifacts/cost_wiring_2026-10-08/sandbox/`, committed | read |
| The history shows it | **Yes, and it is the weekly runner.** Of the detector's 46 committed changes, the counterfactual folder's are **3 REWRITEs**, all on 2026-09-19: `rt33/rows.jsonl`, `rt33/summary.json` and the dated `summary.json` — a same-day re-run of the weekly loop | `artifact_records.committed_changes` |
| CL-235: 9 exempt gates, no live instance | **9** name gate_report and would be counted; all **29** sites read: planted vaults and ledgers, a plant yaml under `data/plants`, F22's planted leaks under `data/`, an `emit_seq.txt` under a `mkdtemp` charter root passed in argv, temp worlds and throwaway repositories. **No live instance**, confirmed | read |
| The backlog "may only shrink" | **It had grown:** **133** against `LEGACY_IN_PLACE` 124, so `tests/test_artifact_records.py`'s shrink test was RED on HEAD. Nine joiners, read one by one: FIVE rewrite a dated record with mode "w" (`mc_f03_data_gate`, `mc_f04_provisional`, `mc_f04_shape_map`, `mc_f13_breadth` — on every run — and `mc_f64_return_units`); FOUR are false positives: two `json.dump` to `sys.stdout`, two exclusive creates (mode "x") | HEAD's own `in_place_writers` on the blobs |
| The census sees every writer | **No.** 62 tracked files outside `scripts/mc_*.py` name the folder and carry **99** raw write sites it never reads (35 scripts, 15 tools, 12 library); a record path passed by argv (`mc_f70_data_acts.py --out`) and stdout redirected by hand (`mc_uu_regime_target.py`) are invisible to any source census. **Logged as CL-255**, not changed here (the leftovers rule: it would change the check) | `write_sites` over the blobs |
| Renaming a folder is safe on this machine | **Measured not always.** With a plain reader (no FILE_SHARE_DELETE) looping over files inside, **7 of 300** directory renames failed `PermissionError` WinError 5 (2.3%); with `git hash-object` as the reader, **0 of 300** | `scratchpad dirren.py`, derived from data |
| The detector's false alarms on the two folders that write by design | **0.** `artifacts/health_benchmark`: 10 committed changes, all APPEND. `artifacts/counterfactual`: the 3 REWRITEs above, which are TRUE losses by the mechanism this fold removes | `committed_changes`, by folder |

### The R4 route, for the claims this note makes

1 cached data: the git index and history above. 2 the docstrings: `write_record` "never over an existing record
that says something else"; the re-judge's "Outputs: rows.jsonl and summary.json", silent on its scratch. 3
provenance: CL-232's lines still say what the row quotes. 4 consumers: `cost_sensitivity.read_judged_artifacts`
reads `<run_on>/rt<cost>/{summary.json,rows.jsonl}` only; `mc_cl88_pool_witness.py` globs the COMMITTED pools as a
corpus (they remain); `mc_cl118_rejudge_ids.py`'s e2e reads the record's rows and compares summaries less
`elapsed_s` (the commitment added here is pid- and order-free, so two identical runs still agree). 5 the store: the
2026-10-08 folder, restored. 6 the ledger: addendum 684 §7 names CL-232 and CL-235 as its limits. Nothing reached
step 7 unanswered.

---

## 2. Rulings — station 4

`tools/rulings_tickets.py`: no open ticket. CL-232's one ruling is given and applied. CL-235 reads "Needs a
ruling: no". R-F66-1..4 are RATIFIED (addendum 688), and nothing here reopens them — R-F66-2's "no
sanctioned-rewrite route" stands: completing a record set adds only files it LACKS, and only where every file it
holds already agrees. Engineering decisions, self-resolved under the delegation of 2026-10-01 (addendum 477),
~~PROVISIONAL until Hussain's word~~ — *RATIFIED by Hussain, 2026-10-15 (dated note below):*

1. **R-F66b-1** — a writer's working files live OUTSIDE the repository, one scratch directory per run name, emptied
   on entry under an OS lock and kept until that name runs again. The record commits to them by digest.
2. **R-F66b-2** — a record that is a SET of files is published by ONE folder rename, or the folder already there is
   kept WHOLE. A rename still refused after the retry budget sends the set to scratch ("unpublished"), never a raise
   that loses a long run.
3. **R-F66b-3** — the census's unit is the WRITE SITE, keyed by its stripped line text. A site leaves the count only
   by being READ and declared in `NON_RECORD_SITES` with its reason; a `json.dump` to `sys.stdout`/`sys.stderr` is
   not a site; a declaration matching no site is refused.
4. **R-F66b-4** — a publish's temporary is created EXCLUSIVELY with a counter, and a writer never deletes a path it
   did not create in the same call. Debris a real kill leaves stays, harmless, and is never reused.
5. **R-F66b-5** — `FOLDER_RENAME_DELAYS_S`: `durable_replace`'s seven delays (Git's, B) and four more doublings to
   about 5.1 s in all, ~~**chosen a priori**: the rename ends a run of minutes to hours, and an on-access scan of a
   large rows file holds its handle far longer than the 2 ms reader measured above.~~ *(struck 2026-10-15: the
   break test refuted the stated ground — see the note below.)* Kept as a **SAFETY MARGIN**: no real hold on this
   machine exceeded 0.031 s, and every budget from 0.5 s to 30 s published 100% of its trials; the margin is cheap
   because the rename ends a run of minutes to hours.

*Dated note, 2026-10-15 — ratification.* Hussain, in session with prod-35, relayed verbatim: *"okay ask f66 to
finish it as well as im ratifying the provisional rulings"*. R-F66b-1..4 are RATIFIED as worded above. R-F66b-5 was
ratified the same day in addendum 715 WITH A RESTATED REASON: the break test (pre-registered in
`artifacts/breaktest_provisionals_2026-10-14/thresholds/prereg-rename.md`, results in the `rename_*.json` files
beside it) refuted the stated ground — no holder condition, including a plain reader on 20 MB files, held a folder
past 0.031 s — and found every budget from 0.5 s to 30 s published 100%, so the value is kept as a margin and the
code comment on `FOLDER_RENAME_DELAYS_S` says so. The ledger record is the dated note under addendum 707.

---

## 3. Research — graded sources, each read from the source

| Grade | Source | What it says (quoted from source) | What it decides here |
|---|---|---|---|
| A | Pillai, Chidambaram, Alagappan, Al-Kiswany, Arpaci-Dusseau & Arpaci-Dusseau, *All File Systems Are Not Created Equal*, OSDI 2014 (PDF extracted with pypdf) | §2.2.1: "Directory operations such as rename() and link() are seemingly atomic on all file systems that use techniques like journaling or copy-on-write for consistency"; §3.2: "all operations are atomic, except file writes and truncates, which are split at block-granularity" | a record is created by `link` (a file) or `rename` (a folder), never by writing in place; a kill leaves no record or a whole one. **Limit:** the study is of six LINUX file systems, not NTFS — which is why the Windows behaviour was measured here |
| A | Microsoft, *[MS-FSA] File System Algorithms* §2.1.5.15.11 FileRenameInformation (the spec Windows file systems implement) | "If Open.File contains open files as specified in section 2.1.4.2, the operation MUST be failed with STATUS_ACCESS_DENIED" | the 2.3% measured above is the SPEC, not flakiness: a folder rename must be retried, bounded, and must not lose the run when the budget runs out (R-F66b-2, -5) |
| A | Noble, *A Quick Guide to Organizing Computational Biology Projects*, PLoS Comput Biol 2009 | "create each output file using a temporary name, and then rename the file after it is complete. This allows you to easily make your scripts restartable and, more importantly, prevents partial results from being mistaken for full results" | rows stream to scratch and the record appears complete or not at all. **It also argues the other way:** "If I want to rerun selected parts of the experiment, then I can delete the corresponding output files" — a rerun-by-deletion workflow, which is exactly what the standing rule forbids for a record. Reconciled: the record is never deleted; a differing re-run goes to scratch and `keep` makes it a NEW record |
| A | Sandve, Nekrutenko, Taylor & Hovig, *Ten Simple Rules for Reproducible Computational Research*, PLoS Comput Biol 2013, Rule 5 | "As a minimum, archive any intermediate result files that are produced when running an analysis (as long as the required storage space is not prohibitive)" | **argues against discarding the scratch.** Reconciled, not ranked: the scratch is KEPT (until that run name runs again), and the record COMMITS to it by a pid- and order-free digest. 1,415 committed pools show what keeping them in the record folder costs |
| A | Hu, Wang, Rubin & Pradel, *An Empirical Study of Suppressed Static Analysis Warnings*, FSE 2025 (PDF extracted) | "50.8% of all suppressions do not affect any warning"; "When a suppression covers a line, block, or file, it may unintentionally hide warnings introduced after the suppression itself. Among 1,537 histories of suppressions, we identify 59 cases" | CL-235 is that defect at FILE scope: the unit becomes the SITE, and a stale declaration fails a test |
| A | Sadowski, van Gogh, Jaspan, Söderberg & Winter, *Tricorder*, ICSE 2015 (PDF extracted) | "We still enforce a very low effective false positive rate here (< 10%)"; "A rate ≥ 10% puts the analyzer on probation" | **argues the other way on the census:** a check that cries wolf is ignored. Four of nine joiners (44%) were false positives, so counting harder would not do; the stdout rule removes two by construction and the two exclusive creates are declared, each read |

**Agreement:** the measurement (the history's 3 REWRITEs, 1,415 committed pools, 7 of 300 refused renames), the
simulation (`scripts/mc_f66b_scratch_and_sites.py`, section 4) and the sources agree that a record must appear whole
or not at all, that working files do not belong in an append-only folder, and that on Windows the publishing rename
can be refused by a reader and must be retried and never lose the run. They DISAGREE on keeping intermediates
(Sandve keeps them; the history shows keeping them IN the record folder destroyed them) and on deleting outputs to
re-run (Noble deletes; the standing rule never does) — both reconciled above, by keeping elsewhere and committing.
The census sources pull in opposite directions (Hu et al. against blanket suppression, Tricorder against false
alarms), and the per-site unit with read declarations answers both. **Where the code and the vault disagree:**
CLAUDE.md says the folder is append-only; the driver's docstring never mentioned its scratch, and the weekly
runner's dated summary was a record nobody had classed as one. The intent was ruled and the code never carried it.

---

## 4. Designs compared — `scripts/mc_f66b_scratch_and_sites.py`

The REAL driver (HEAD's, read with `git show`, and the shipped one) in throwaway git repositories; only the worker
pool, initialiser and per-cell judge are stubbed. Every path ever committed under the artifacts folder is scored,
commit by commit and against the final working tree, by the SHIPPED `architecture.record_change`, plus a PARTIAL
record and a summary folding FOREIGN proofs.

| design | what it is |
|---|---|
| HEAD | the committed driver |
| A1 | the build with the record written a file at a time, in place — what moving the scratch alone buys |
| A2 | the build with the scratch lock removed — what the lock buys |
| BUILD | the shipped driver and `gate_report` |

**Results, three seeds (20261014, 7 fixed; 739538 fresh), 30 worlds each — 90 worlds per design:**

| design | defective worlds | committed records lost | partial records | foreign-proof summaries |
|---|---|---|---|---|
| HEAD | **84 / 90** | 712 | 36 | 39 |
| A1 | **43 / 90** | 86 | 0 | 0 |
| A2 | **13 / 90** | 0 | 0 | 15 |
| **BUILD** | **0 / 90** | **0** | **0** | **0** |

Each piece earns its place: moving the scratch alone (A1) still loses a committed record on every differing
re-run; without the lock (A2) a second live run of one tag folds foreign proofs into the first's summary.

**REAL-KILL arm** (a child process killed by TerminateProcess while it holds the publish's temporary; the debris is
swept into a commit; the next publish runs as the KILLED pid and thread id, since Windows reuses pids). Twin, the
shipped `gate_report`: published whole, debris left untouched, **0** losses, in both the folder and the file case.
Plant, the crash residue's `gate_report` (pid.tid temporary names, a pre-existing one cleared as "this thread's own
debris"): **2 committed files DELETED** in the folder case, and **FileNotFoundError** in the file case — the run
crashes.

**SHARING arm** (a reader holds a plain handle on a file inside the temporary folder while it is renamed; 26 holds,
two forced past the budget): BUILD **21 published, 5 kept in scratch, 0 lost** — the 5 are exactly the holds
longer than the 5.1 s budget; A4 (no retry) **0 published, 26 in scratch**; plant (the residue's single rename,
raising) **26 lost**.

**CENSUS arm:** C1 (a raw write beside gate_report), C2 (an edited declared site), C3 (a stale declaration) all
RED under the build; W0, the pre-fold rule, misses C1 and counts the stdout twin. Twins (a commented write, a
stdout dump, an unchanged declared site) count nothing. **REPLAY:** the live census equals `LEGACY_IN_PLACE`
exactly, 124 = 124, with no stale declaration.

---

## 5. Break-testing — what came back false, including the gate's own checks

- **The prior attempt's simulation could not see a real kill.** Its kill was a Python exception, so every
  `finally` ran and the temporary was always cleaned. A real TerminateProcess runs none. Built here as the
  REAL-KILL arm, it showed that design deleting committed debris on pid reuse and crashing on a single file. Hence
  R-F66b-4.
- **The publish's folder rename was assumed safe.** Measured: 2.3% refused under a plain reader, and the spec says
  it must be. Hence R-F66b-2's retry and its scratch fallback, and R-F66b-5.
- **My own gate's first sharing arm was vacuous for the fallback.** Ten trials drew no hold past the budget, so
  "BUILD loses nothing" was GREEN without the unpublished path ever running. Two holds past the budget are now
  forced, and the invariant requires at least two sets kept in scratch.
- **My own gate's first real-kill arm looked for single-file debris in the wrong folder**, reading `[]`, so the
  file twin's "debris untouched" was untested. It now lists both levels, and requires debris present in both twins.
- **My own gate's replay was not hermetic.** It gave its verdict on the whole live census, so two gates F73 committed
  while it ran (`mc_cl230_kill_switch_missing_file.py`, `mc_cl251_switch_observers.py`) turned this fold's first record
  RED: CL-156's defect, inside the gate meant to check this. Both gates were then READ (every site writes into a temp
  directory or is an exclusive create) and declared; the replay now holds this fold to its OWN claims (no stale
  declaration, none of its migrated or declared gates counted) and names every other joiner with its commit.
- **The census found what the row said did not exist.** CL-235 recorded "no live instance", and on HEAD that held.
  While this fold waited to land, two gates committed today joined the per-site census:
  `scripts/mc_cl225_containment_fidelity.py` and `scripts/mc_f77_breadth_schedule.py` route their default record
  through `write_record` and write an explicit `--out` in place - under the artifacts folder too. The whole-file rule
  exempted both. Fixed in this fold with their owners' word: every `--out` goes through `write_record`, resolved from
  the cwd first so a relative path lands where it did (prod-7a's catch).
- **A test of mine expected a raise on PermissionError(EPERM).** `durable_replace.is_sharing_refusal`, reused
  rather than duplicated, treats any PermissionError without a WinError as a refusal, so a persistent denial ends
  "unpublished, in scratch". That is the reused rule's documented, bounded behaviour and keeps the run; the test
  now asserts that an error no reader explains (WinError 87) raises at once.
- **The adoption checklist.** Reused holdout, hindsight labels, uncounted trials and cost differences do not apply:
  this is record plumbing, and no strategy, holdout or cost figure moves. Small N: 90 worlds per design and 26
  sharing trials per design, with every defect class exercised (named above). A settled ruling it re-opens: none
  (R-F66-2 kept). An existing module it duplicates: none — `durable_replace` (retry schedule, sharing test),
  `locked_append` (the non-blocking OS lock), `write_record`, `record_change` and `pool_witness` are reused.

---

## 6. What was built

| file | what |
|---|---|
| `adaptive_apex/governance/gate_report.py` | `_publish` (exclusive temporary, fsync, `link`; never over a record; a sharing refusal retried; the old exclusive create where links are unsupported), used by `write_record`, `write_report(record=)` and `keep`; `write_record_set`; `ScratchRun` / `scratch_dir` / `ScratchBusy`; `write_sites`, `stale_site_declarations`, `NON_RECORD_SITES` (15 gates, four of them other sessions' (F73's two, F70's one, F77's one) committed while this fold ran; generated from `write_sites`, never typed); `MIGRATED_F66B`; `in_place_writers` by site |
| `scripts/counterfactual_cost_rejudge.py` | works in `ScratchRun("counterfactual/<tag>")`; rows and summary published as one set at the end; `scratch_commitment` (pid- and order-free, with `rows_sha256`); no `unlink` remains |
| `scripts/cost_sensitivity_weekly.py` | the dated summary through `write_record`; each point carries its record's status |
| `scripts/mc_judge_fill_cost_configs.py`, `scripts/mc_cost_wiring_proposal.py` | their sandboxes in a `ScratchRun`, out of the record folders |
| five gates (`mc_f03_data_gate`, `mc_f04_provisional`, `mc_f04_shape_map`, `mc_f13_breadth`, `mc_f64_return_units`) | their dated record through `write_record`, byte-identical text |
| `scripts/mc_f66b_scratch_and_sites.py`, `tests/test_f66b_scratch_and_sites.py` | the gate and its 27 tests |

**What each does that its check does not require (R3).** `_publish` and `write_record_set` serve every writer of a
record: every gate already on `write_record` now gets a record that cannot be torn by a kill, which no row asked
for. The scratch lock refuses a concurrent same-tag run, which no fault named. The census now removes false
positives as well as catching the hidden write, so the backlog it pins is truer in both directions. The two
sandbox gates and the weekly runner close the same mechanism where the rows did not look.

---

## 7. LEFTOVERS

- The census reaches only `scripts/mc_*.py`; 62 files and 99 sites elsewhere, argv record paths and shell
  redirects are unseen — `CL-255`
- 124 tracked gates still write in place, a backlog that may only shrink — `LIMIT — by design: the backlog L49
  has named since addendum 684, pinned by test to shrink only`
- `HC.arch.artifact_records` stays in SHADOW; arming it is the detector gate's own prospective act, and this fold
  measured its false alarms on the two by-design folders as 0 — `LIMIT — by design: a detector earns its
  authority under H12, never in a build`
- Debris a real kill leaves (a dot-named `.partial` beside the record) stays on disk, and a commit sweep can
  carry it — `LIMIT — by design (R-F66b-4): debris is never a loss and is never reused; deleting it is the hazard`
- The committed scratch pools, proofs and redirected loop files under the 2026-10-08 and earlier folders stay —
  `LIMIT — a ruled id: append-only, and CL-232's ruling kept the 2026-10-08 folder as committed`
- R-F66b-1..5 are self-resolved readings — ~~LIMIT — self-resolved under addendum 477, provisional until Hussain
  confirms~~ *RESOLVED 2026-10-15: RATIFIED by Hussain (R-F66b-5 with its restated reason, addendum 715; R-F66b-1..4,
  the dated note under addendum 707)*
- *(added 2026-10-15)* This fold's own gate was untracked while it was built, so the tracked-only census first read
  it at the commit that landed it, as 13 undeclared sites; the fold's suite comparison by test name hid the new
  reason under the backlog test's old one — `FIXED CL-262` (the sites read and declared in `NON_RECORD_SITES`)
- *(added 2026-10-15)* The gate's HEAD plant read `git show HEAD:`, so once the fold landed the plant was the fix
  and `W_head_red` went RED — `FIXED CL-263` (pinned to `PRE_FOLD` 6868339)
- The re-judge arms no write fence of its own — `CL-233`
- Two write sites with IDENTICAL text share one declaration, so a new site copying a declared line verbatim is not
  counted — `LIMIT — by design: the text key; any edit to either line makes it a new, undeclared site`
- `scripts/mc_f70_data_acts.py`'s working copy counts (a peer's uncommitted edit names the folder) — `LIMIT —
  another session's uncommitted file; its owner was told the fix, and at HEAD it is invisible (CL-255)`
