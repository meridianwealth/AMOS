# R-CL754: a close submit re-parses the whole tree (F140-CLOSE-COST, session A9, 2026-11-17)

Row CL-754 (vault `05-build/open-items.md`): *"`tools/close_queue.py submit` is documented to return at once, but on
2026-11-17 each submit took about a minute"* (seven resubmits in about 8 minutes, measured by A2). The earlier
measurement note is `research/R-F140-submit-latency.md` (dba19475); this note builds on it and does not redo it.

## Route (R4)

The claim, with its file and quote: `tools/close_queue.py` line 1, *"Submit a hand-off close and be free: it runs
detached"*, against a measured minute per submit.

1. Our own data: `research/R-F140-submit-latency.md` measured 43 to 65 s per submit on 2026-11-16, 89.2 s for
   the pre-flight alone under cProfile, 80.8 s of it in `handoff_check.select_tests`. **Step 1 answered the
   locus.**
2. The docstring: `cmd_submit` calls `HC.verify(..., static_tests=True)` on purpose (F140 / CL-592 (f): *"what T
   can see without running a test is read now, so the queue's submit refuses it"*). The pre-flight is ruled
   behaviour; its COST is the defect, not its existence.
3. Provenance and scope: `test_select.index_for` says *"One Index per root per process"*, so the index never
   outlives a process. Every submit is a new process.

## Differential

- **G1, tree-proportional re-parse per process.** Every submit parses every `.py` file twice over (the index and
  the folder scanners). Evidence for: cProfile below, 30.8 s + 24.8 s of 75.2 s.
- **G2, lock contention on the close queue record.** Evidence against: `CQ.submit` does not appear among the 25
  costliest calls; the pre-flight alone, with no queue write, reproduces the time.
- **G3, per-file git subprocesses in T's static half.** `files_at_head` asks git twice per path: 518 calls,
  14.1 s under profile. Real, and a second share of the same gap.
- **G4, move the pre-flight into the detached runner.** Rejected as the fix: it removes the refusal CL-592 (f)
  put at submit, so a known-bad close would be learnt about after the session cleared. That would re-open a
  settled design (break-test item 6).

## Gap (R3)

**What is missing:** any reuse of a file's parse across processes. **What the system does today in its absence:**
each submit (and the close after it, and each nightly verify) re-derives every file's import edges, string edges
and folder scans from text it already parsed, and asks git two questions per selected test file.

**What the mechanism does that the check does not require:** the cache is keyed by CONTENT (the file's text, the
set of `.py` files a resolution can ask about, and the bytes of the reader code itself), so it serves every
reader of `test_select.scan`, which includes `gate_closure`'s gate keys, the close and `tools/suite_time.py`, and
not only the submit. A reader edited without a version bump cannot serve stale readings.

## Classification

Engineering. Not money, a venue order, the universe or compliance; no amendment; no append-only rewrite; no
external send. `KEEP = 16` and `FILES_AT_HEAD_CHUNK = 150` are chosen a priori housekeeping numbers that no
decision reads (they change time, never a reading).

## Pre-mortem

"Assume this failed in a month — why?"
1. **A reader changed and the cache served its old edges.** Closed: the reader modules' bytes salt every key
   (`test_index_cache.code_salt`); pinned by `test_a_reader_change_misses_every_entry`.
2. **A new file made an edge resolvable, but the cached entry predates it.** Closed: the universe digest covers
   every `.py` path under the four roots at any depth and the top-level folders; pinned by the twin, and by the
   gate's `--plant-no-universe`.
3. **A test wrote the shared cache.** Closed: off under pytest unless a directory is named (`default_dir`).
4. **Concurrent submits tore the file.** A torn file is a miss (`test_a_torn_cache_file_is_a_miss_not_a_reading`);
   the write is a temporary plus `os.replace`.
5. **The batched git call read a path differently.** Pinned path by path against every state by
   `test_twin_files_at_head_reads_every_state`; a failing batch falls back to the per-path loop.

## Research (graded)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Gligoric, Eloussi, Marinov, *Practical regression test selection with dynamic file dependencies* (ISSTA 2015) | A file-level checksum is a sound, cheap key for reuse: a file whose bytes are unchanged need not be re-analysed | the per-file text hash |
| A | Mokhov, Mitchell, Peyton Jones, *Build systems à la carte* (ICFP 2018) — **argues the other way** | A cache is correct only if EVERY input of the cached computation is in its key; an undeclared dependency gives a stale result that looks valid | why the key carries the universe and the reader's own code, not only the file's text |
| B | Bazel remote caching documentation (Google, which sells build and cloud services around it) | An action is keyed by the digest of its inputs and its command; a changed tool invalidates its outputs | the code salt mirrors "the command is an input" |
| A | Shi et al., *Reflection-aware static regression test selection* (OOPSLA 2019) | Static selection misses hidden dependencies | unchanged here: the cache reproduces the selector's readings exactly, it neither adds nor removes edges |

## Reconciliation

Code: `index_for` memoises per process only; vault: the row says the submit should return at once; research: a
content-keyed cache is the standard answer, provided every input is keyed (Mokhov et al.). They disagree in one
place: the drill's W7 (*"it returns at once"*) states intent the code never met. Why: an unbuilt intent. The
pre-flight was added (CL-592 (f)) after the "returns at once" text was written, and its cost was never measured
at submit until dba19475.

## Own measurement

Measured on this tree (wt-A9 at 8abec5fe, uncommitted build), `handoff_check.verify("F140-CLOSE-COST",
run_tests=False, run_gates=False, static_tests=True)`, the submit's exact call:

| Reading | Seconds | Tests selected |
|---|---|---|
| Before, under cProfile | 75.2 (index 30.8, scanners 24.8, 518 git calls 14.1) | — |
| Before, components unprofiled (idle) | scan 11.1, scanners 8.4 | — |
| After, cache off (`AMOS_TEST_INDEX_CACHE=0`) | 23.6 | 250 |
| After, cold (first run writes the cache) | 23.6 | 250 |
| After, warm | **3.2** | 250 |

The three selections are byte-identical (`cmp`). The cache file for this tree's universe is 1.58 MB. A cold run
costs nothing over the uncached run.

## Simulation

`scripts/mc_cl754_index_cache.py`: 40 seeded random repositories per run, each with 6 steps (edit, add, remove
or nothing); after each step the selection is made uncached, then cached twice, through the same `select` and
`scanners` the close runs.

| Run | Verdict | Steps | Mismatches |
|---|---|---|---|
| seed 7 | GREEN | 240 | 0 |
| seed 11 | GREEN | 240 | 0 |
| fresh seed 739937 | GREEN | 240 | 0 |
| `--plant-stale-text` (seed 7) | RED | 240 | 10 |
| `--plant-no-universe` (seed 7) | RED | 240 | 3 |

**Scenarios the research covered, checked:** an edited file (Gligoric), an undeclared input (Mokhov: the
universe and the code salt, both planted), a changed tool (Bazel: the code salt). One scenario is not simulated: a
reading that depends on something outside the three keys. None of the readers reads anything else (each reads
only text and `.py` existence), and that is stated as the module's LIMIT.

## Break-test (seven items)

1. Reused holdout: none. No figure is fitted.
2. Hindsight labels: none.
3. Small N per cell: the plants' RED rates are 10 and 3 of 240 steps. That is enough to detect them. The power is
   stated, not claimed high.
4. Uncounted trials: one design built. The gate and its seeds are listed above.
5. Cost differences: a cold run costs the same as an uncached one, so the cache never makes a submit slower.
6. A settled ruling re-opened: none. G4 was rejected for this reason, and CL-592 (f)'s pre-flight is kept whole.
7. An existing module duplicated: `gate_closure.closure_digest` keys gate VERDICTS by blob ids. This cache keys
   PARSES, so the two keep different things and neither replaces the other. `capability_inventory --check "index
   cache"` found nothing.

**Agreement:** the measurement, the simulation and the research agree that content keying with the universe and
the reader's code in the key reproduces the uncached selection exactly. **Disagreement:** the vault's "returns at
once" is still not literally met. A warm submit spends about 3 s on the pre-flight, plus its other work (the
claim read, the queue append, the dispatcher's hand), which is not measured here.
