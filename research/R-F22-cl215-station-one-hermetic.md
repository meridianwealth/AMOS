# R-F22 (CL-215, CL-218) — station 1 under a planted harness

*F22 `HARNESS-HYGIENE`, second fold, 2026-10-13, session `-63`. Companion to
`research/R-F22-harness-hygiene.md` (the first fold, addendum 681), whose
sources this note does not repeat except where they are re-read here.*

## 1. Station 1 — what the row said, and what was true

CL-215 said *"4 PARKED rows in `data/loop_state/bg_parked.jsonl` (line 5370
on)"*, cells `STALE0..3-USD.CC`, and that `redirect_loop_paths` *"would not have
caught it either"*.

- **The count was half the leak.** Measured 2026-10-13 by `data_gaps.current`
  over the live store: **eight** planted keys — `STALE0..3` (stale_age_days,
  CLEAN_SERIES, VOIDED by F70) **and `SHORT0..3-USD.CC@1d@eodhd`
  (history_floor, MORE_HISTORY), lines 5366–5369, still PARKED** and counted in
  CL-212's open item. The harness's world has four labels (`TRENDY`, `FLAT`,
  `SHORT`, `STALE`); two of them reach station 1's park ledger.
- **The row's mechanism held, and it is wider than the row.** A PEP 578 trace
  of `scripts/mc_loop_stage_noop.py` (the HEAD harness), with the write fence
  armed so nothing live could be written, recorded **every** live file the
  drive opened: writes refused at `data/loop_state` (park ledger and its lock,
  16 attempts) and **`data/health/lineage.jsonl` (4 writes — the loop's
  lineage probe, `LineageRecorder()` at the cwd-relative `data/health`)**;
  reads of the live `bg_progress.jsonl`, `bg_failures.jsonl`,
  `bg_parked.jsonl` and `data/compliance/screening_register.jsonl`. The
  lineage leak is not in the row. Lineage rows carry no symbol and no write
  time, so the planted ones cannot be told from real ones: **not recovered**,
  stated.
- **A second defect, measured, not in the row: the two versions were not
  independent.** `creation_gate._CTX` cached ONE context per run date
  (`ctx = _CTX.get(run_on)` — the `root` argument ignored on a hit), so all
  four drives (two modes × before/after) shared one park ledger, one `tried`
  set and one `spent` count: each live store above was opened **once** across
  four drives, and the gate's baseline read `variants_spent` **0 before and
  16 after on an unchanged source** (`bg_data_gate.json` line 107). The no-op
  gate L13 relies on has been comparing a cold context with a warm one since
  station 1 was wired (addendum 690).
- **R4, step 5:** the 4 live rows that appeared during the fenced run were
  `SPY.US` / `USO.US` history parks — the live daemon's, not the harness's;
  the fence held.

## 2. The R4 route, and what each step returned

1 cached data: the eight rows above. 2 the docstrings: `creation_gate`'s
*"ONE CONTEXT PER SWEEP (`SweepContext`), built lazily on the first call of a
run date"* — per DATE, which is the defect once two estates share a process;
`loop_sandbox`'s *"rebinds every module-level attribute of the loop module"*
— the loop module only, which is why it cannot see station 1. 3 provenance:
station 1 arrived in F03 (addendum 690); the harness predates it (L13,
addendum 618). 4 consumers: the gap fold (`data_gaps.fold`) counts every
PARKED row into an open item's opportunity cost — the planted cells were
read as real. 5 the store: as §1. 6 the ledger: R-15, *"Planted-harness
leak | Fixed on the harness side; no loop file is edited"*, on the ground
that another session holds `scripts/loop_background.py` — **still true
today** (`tools/fold_claim.py status`: held by `test-creation-loop-mechanism`).

## 3. Graded sources

| grade | source | what it says (verbatim) | what it decides here |
|---|---|---|---|
| A | Zhang, Jalali, Wuttke, Muşlu, Lam, Ernst, Notkin, *Empirically Revisiting the Test Independence Assumption*, ISSTA 2014, p.3 | "at least 61% of the dependent tests in the study arise because of side-eﬀecting access to shared static variables. Among 96 dependent tests: 59 (61%) ... 4 (4%) of them arise due to access to the ﬁle system." | The `_CTX` module global is the dominant mechanism class, not the rare one: fix it at its owner. |
| A | Bell & Kaiser, *Unit Test Virtualization with VMVM*, ICSE 2014, p.4 and p.6 | "In any situation where a program reads in some conﬁguration from a ﬁle and stores it in memory, there is the potential for such leakage." / "The only option left to developers is to re-architect their codebase ... or to isolate each test to a separate process." | Exactly `SweepContext` (config, registry, ledger read once, held in memory). Two remedies; this fold takes the first at the owner (the key) and records the second as the alternative not taken. |
| A | Gambi, Bell, Zeller, *Practical Test Dependency Detection*, ICST 2018, p.10 and p.4 | "Test dependencies can also be caused by external resources, such as ﬁles and sockets that are shared between the tests." / on in-process monitors: "if those two ﬁles are the same (e.g., symbolic links), then a data dependency exists" / on reset-style isolation: "This approach effectively masks the effects of poorly designed tests" | The fence and the read trace canonicalise with `realpath` before deciding; and isolation (the cwd move) is NOT taken alone — the cache key is fixed at its owner too. |
| A | Shi, Lam, Oei, Xie, Marinov, *iFixFlakies*, FSE 2019, p.2 | "these tests 'pollute' the state (e.g., global variable, file system, network) on which the victim depends. We call such state-polluting tests polluters." | Names the roles: the before-version polluted, the after-version was the victim, through both channels. |
| A | Python documentation, `os.path.join` | "If a segment is an absolute path ... then all previous segments are ignored and joining continues from the absolute path segment." | Why a root prefix cannot contain an ABSOLUTE path: the I5 plants use one, and only the fence catches it. |
| B | Winters, Manshreck, Wright, *Software Engineering at Google*, O'Reilly 2020, ch. 11 (practitioners, publisher's book; not peer-reviewed) | "All tests should strive to be hermetic: a test should contain all of the information necessary to set up, execute, and tear down its environment." | Shapes the world: its inputs are DECLARED (committed config copied from HEAD), not read from the live tree. |
| B | Feathers, *Working Effectively with Legacy Code*, 2004, ch. 4 (practitioner book) | "A seam is a place where you can alter behavior in your program without editing in that place." | The working directory IS the seam the loop already has for station 1 — the harness alters behaviour there without editing the loop (R-15). |
| B | Hansson, *Test-induced design damage*, 2014 (self-published blog by the author of a framework) — **the source arguing the other way** | "Code that is warped out of shape solely to accomodate testing objectives." | Argues against threading a root through the loop for the harness's sake. Taken: the loop is not edited. The cache-key change is not for testing — it fixes a cache that ignores its own argument. |

Not quoted: Feathers' "Parameterize Constructor" (CITED AND NOT QUOTED —
not found online). The sources were read by a research agent from source
(pypdf on the PDFs); the SWE-book and blog wordings were returned by a web
extractor and are marked for re-check before any of them is relied on beyond
shaping.

## 4. Reconciled picture — code, vault, research

The CODE ran station 1 against the working directory and cached it by date;
the VAULT (I06, R-15, CL-85's fold) intended a planted run to move EVERY store
and to fix leaks harness-side; the RESEARCH says shared in-memory state is the
majority mechanism and that isolation alone masks a design defect. They
disagree because station 1 (2026-10-12) was built after the harness and after
I06, and nothing re-proved the harness hermetic when a new writer arrived —
the fence had been armed around `judge_survivor` only, and this harness was
never fenced at all.

Decision, by the three together:
1. **At the owner:** `creation_gate` keys its context by (run date, resolved
   root). Production is unchanged — the loop calls it with `'.'` and with
   `str(REPO)` from a daemon whose working directory is the repo
   (`daemon_manager` starts it with `cwd=ROOT`), and both resolve to one key
   (pinned by a test).
2. **Harness-side, by construction:** each drive runs with the working
   directory set to its own world, so every cwd-relative store — station 1,
   lineage, and any added tomorrow — lands in the world without being named.
   Its committed inputs are copied from HEAD (`git show`).
3. **Harness-side, proved:** the write fence is armed around the whole drive
   (allowed root: that world only) and a read trace records the estate's
   files; invariant **I5 HERMETIC** is RED on any refused write, any
   unmediated child, or any read of an UNTRACKED estate file.
4. **The record:** the four `SHORT*` rows are VOIDED through a new
   `data_gaps.Ledger.void` (append-only, reason required).
5. **The class, guarded:** a test finds every script that drives a station-1
   stage (`prepare_instrument`, `run_cell_pipeline`, a loaded loop's `main`)
   and requires it to arm the fence or shim station 1.

**What the mechanism does that the check does not require (R3):** it covers
every cwd-relative store and every absolute write, not the park ledger the
row names; it makes station 1's writes part of the no-op proof (30 ledgers
compared, was 24); it removes the cross-version state sharing the row never
mentions; and `Ledger.void` serves any future retraction.

## 5. Measured and simulated

`scripts/mc_loop_stage_noop.py --all-plants` (seed 20261007), 2026-10-13:
**6 of 6 plants RAN and were caught** — the four existing plus
`--plant-live-write` (an absolute write under the live `data/`, inside the
loop's own swallowing `except`) and `--plant-live-read` (an absolute read of
the live progress ledger). The leak target file did not exist after the run.
**I5 HOLDS** on the unplanted baseline; `--twice`: digest `dd6e341ad7416f58`
both runs. The gate now compares 223 calls and **30** ledgers (24 before
this fold, because station 1's park ledger and gap fold now land in the world).

**The read check was refined by measurement before it was relied on.** The
first draft of I5 counted any read under `data/`, `config/` or `artifacts/`;
the first fenced run named four GIT-TRACKED `artifacts/` feeds the rule
engine's `load_aux` reads by an absolute path (and caches per process, so
only the first version to run read them). A tracked file is a versioned input,
identical for both versions — not the Mystery Guest. I5 now reds on untracked
reads and NAMES tracked ones.

**Break-tests of this fold's own tests:** with `creation_gate._key` reverted
to the date alone, all four context tests read RED.

**CL-218, found by this measurement and logged through the door:** after the
fold the baseline's ONLY difference was `{'code': ('07bbcad7d4efb959',
'5a01d82e32cca8ce')}` on `bg_events.jsonl` — F09's `run_start` stamp of the
loop file's own digest, which differs whenever the two sources differ, i.e.
on every real use of the gate. A CHECK defect, so (R3) it is repaired in its
own commit after the build, never in the same act.

## 6. Before adopting — the seven checks

Reused holdout: none (no data selection). Hindsight labels: none. Small N per
cell: n/a. Uncounted trials: the harness registers trials only in its world's
pool; nothing reaches the live KC4 pool (the fence would refuse it). Cost
differences: none. A settled ruling re-opened: **R-15 kept** — no loop file is
edited; the cache key lives in station 1's own module, which R-15 does not
name. An existing module duplicated: none — the fence (`write_fence`), the
sandbox (`loop_sandbox`) and the gate are reused; `Ledger.void` is new because
the store had no retraction and F70's was an uncommitted one-off.

**Agreement:** the three legs agree — the sources rank shared in-memory state
as the majority cause of order dependence and files as a channel needing
canonical paths; the measurement found both (the shared `_CTX`, the
cwd-relative stores) in this harness; and the simulation (the gate's six
plants, two of them new) reds on each channel. They disagree on one point,
recorded: the literature's process isolation would also have fixed the shared
cache, and was not taken because the gate's two versions must share a process
to share a trace.

## 7. Limits

1. The planted lineage rows (4 per historical harness run) are not
   recoverable: lineage rows carry no symbol and no write time.
2. The rule engine's aux store caches per process, so only the first version
   reads the tracked feeds; harmless while the bytes are identical.
3. The live daemon's in-memory context for 2026-10-13 still holds the four
   `SHORT*` rows as PARKED until its next context build (a new run date); the
   disk record is VOID now.
4. PEP 578 does not mediate C-level writes or children; children are counted
   (none ran in the drive).
5. The harness-guard test reads source; a harness that reaches station 1 by a
   name it does not list is not seen.

## 8. Self-resolved, PROVISIONAL until Hussain's confirm

- **R-F22-1:** R-15's "no loop file is edited" does not extend to station 1's
  own module (`research/creation_gate.py`): the key fix lives where the
  defect is and changes no production behaviour.
- **R-F22-2:** I5 reds on reads of UNTRACKED estate files only; tracked files
  read from the tree are named, not red (measured, §5).
- **R-F22-3:** CL-218's repair normalises exactly each version's own source
  digest in the gate's comparison, as the gate already normalises its world
  root; any other difference in the stamp still fails.
