# R-CL1099-1 — how the release gate reads a gate that died on a MemoryError (four steps)

F118 / CL-1099, session A7, worktree wt-A7, 2026-12-05. amos-assistant, 2026-12-05: *"CL-1099: yes, the
recurrence trigger is met, so take read_run's MemoryError reading through the four steps, PROVISIONAL."*
The trigger was set at CL-1084's close (research/R-CL1084-cl242-memory.md): take the question only if
MemoryError reds recur. They recurred on 2026-12-04 (mc_uu_none_path, mc_f36_stage_report_notes).

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

## 1. Step 1 — each option, broken alone on our stores

### The question

`adaptive_apex/governance/release_gates.py` `read_run`: *"return GREEN if r["rc"] == 0 else RED"*, after
the TIMEOUT, NEEDS_ARGS and ERROR branches. A gate whose process died on an uncaught MemoryError exits
non-zero and reads **RED**: a code red, which fails the promotion and the close, and which
`red_routing` attributes to the gate's owner. Should a MemoryError death read differently?

### Measured (derived from data, 2026-12-05; `research/measure_cl1099_memoryerror.py`, output beside it)

Over every promotion attempt whose record keeps its gate runs (21 attempts, 2,370 gate runs):

| Night | Gate | Last line | Same gate, other runs that day | GREEN runs ever |
|---|---|---|---|---|
| 2026-11-10 | mc_f36_stage_report_notes | MemoryError | GREEN, GREEN, GREEN | 36 of 42 |
| 2026-11-10 | mc_uu_finder | numpy: unable to allocate **8.57 MiB** | GREEN | 33 of 38 |
| 2026-11-11 | mc_cl460_label_drift | MemoryError | GREEN in 15+ runs | 367 of 433 |
| 2026-12-04 | mc_f36_stage_report_notes | MemoryError | — | 36 of 42 |
| 2026-12-04 | mc_uu_none_path | MemoryError | — | 36 of 41 |

Two more are on record outside the promotion. A9's solo run of mc_cl242_sitting_reach (2026-12-04, about
16:00Z) died the same way, and that gate peaks at 233 MB when measured. A15 reported a numpy MemoryError
under memory pressure (undated).

**What the record says:** 5 deaths in 2,370 runs (0.21%). Each is on a gate that passes on most nights,
usually on other runs the SAME day. One died allocating 8.57 MiB on a machine with a 138.2 GB commit
limit. On this record **every death is the machine, none is the gate**: a leaking gate would die on
every run, not one in thirty. The record does not show what exhausted the machine: no store keeps the
commit charge (R4 (b)).

### O1. Keep it: a MemoryError death reads RED

- **For:** fail-closed; a real leak reads RED; no new code.
- **Broken on the record:** 5 of 5 deaths were reds no commit caused. Each was charged to the gate's
  owner (CL-1084 was logged as the gate's defect, and refuted by measurement), and each kept that night's
  promotion FAIL on the machine's account. Holds only if leaks are common and machine exhaustion rare.
  On this record it is the reverse.

### O2. Read a traceback ending in MemoryError as ERROR (a non-verdict that still fails)

- **For:** the promotion still FAILS that night (ERROR fails, as TIMEOUT does), so it is fail-closed on
  the outcome. Attribution moves from the gate's code to the environment, which is right for 5 of 5.
- **Broken:** a REAL leak in a gate would also read ERROR, forever, and never name its owner. On this
  record that has not happened, but O2 cannot tell the two apart. Its reading rests on the prior alone.
- Also: numpy's `_ArrayMemoryError` ends "Unable to allocate 8.57 MiB ...", ~~not "MemoryError"~~ *(struck 2026-12-07: its last line names `_ArrayMemoryError`, which contains "MemoryError"; only an ends-with match misses it)*, so a
  last-line match must name both forms.

### O3. On a MemoryError death, run the gate once more, alone; read the second run's verdict

- **For:** it separates the two causes by experiment, not by prior. A leak reproduces alone (RED again,
  correctly charged). Machine exhaustion does not (the second run reads its own verdict). For cl242 this
  is exactly what CL-1084's measurement did by hand.
- **Cost on the record:** 5 extra runs in 21 attempts, about 1 every 4 nights; each gate's own length,
  a few minutes to an hour.
- **Broken:** "alone" has to mean holding a slot, under the cap (CL-423), so the rerun can wait behind
  budgeted gates. If the machine is still exhausted, the rerun dies too and reads RED: the fail-closed
  direction, but charged to the gate. A second MemoryError must therefore not read as a clean RED
  (see O4).

### O4. Record the machine's available commit at the moment of death, and read by it

- **For:** a direct measure. Read ERROR only if the machine's available commit, sampled when the gate
  died, was under the gate's own need.
- **Broken:** the runner samples after the child is dead, by which time the pressure may have passed.
  Sampling during the run needs a watcher per gate. And "the gate's own need" is a NEW NUMBER per gate,
  with no measurement behind it for most gates. It is expensive, and its threshold is a priori.

### What step 1 leaves for the later steps

- O3 is the only option that decides by experiment. O2 is the cheapest and fail-closed on the outcome,
  but blind to a leak. O4 needs a number nobody has measured.
- Candidate for step 3: **O3 with O2 as its fallback.** Rerun once alone; if the rerun also dies on
  memory, read ERROR, not RED: twice on memory, with the record showing the gate passes elsewhere, is
  the machine again. A leak shows instead as a RED or TIMEOUT that reproduces on its own verdict line.
- Step 2 owes graded full-text sources: the MemoryError semantics in CPython and numpy; Windows commit
  accounting; the flaky-test literature on rerun policies (which argues both ways: reruns hide real
  failures); and one source arguing that a resource failure is a test failure.

## 2. Step 2 — every source in full text, graded

Read by a research-leg agent on 2026-12-05, full text unless marked. Grades on addendum 411's scale.

### Sources used

| Grade | Source | What it says (verbatim) | Scope | Used for |
|---|---|---|---|---|
| B | Python documentation, built-in exceptions, `MemoryError`, https://docs.python.org/3/library/exceptions.html#MemoryError (the PSF documents its own language; sells nothing) | "Raised when an operation runs out of memory but the situation may still be rescued ... (C's `malloc()` function), the interpreter may not always be able to completely recover" | CPython; says nothing of WHICH limit failed (system, job, process) | a death on memory is a failed allocation; the exception alone cannot tell machine from leak |
| B | numpy source, `numpy/_core/_exceptions.py`, https://github.com/numpy/numpy/blob/main/numpy/_core/_exceptions.py (the project's own code; sells nothing) | `class _ArrayMemoryError(MemoryError): """ Thrown when an array cannot be allocated"""`, message "Unable to allocate {size_str} for an array with shape..." | numpy | the numpy form is a MemoryError subclass whose last line ~~does NOT say "MemoryError"~~ *(struck 2026-12-07: names `_ArrayMemoryError`; an ends-with match misses it)*; a tail match must name both |
| B | Microsoft Learn, "Introduction to the page file", https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/introduction-to-the-page-file (Microsoft sells Windows) | "The system commit memory limit is the sum of physical memory and all page files combined." "The system commit charge is the total committed or 'promised' memory of all committed virtual memory in the system. If the system commit charge reaches the system commit limit, the system and processes might not get committed memory." | Windows 10 page; "might not" is not a guarantee | commit is shared by the whole machine: an 8.57 MiB allocation fails when OTHER processes have used the commit, so the dying gate need not be the consumer. That last step is an inference from "all committed virtual memory in the system", not a quote |
| B | Microsoft Learn, `VirtualAlloc`, https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualalloc, and "Page State", https://learn.microsoft.com/en-us/windows/win32/memory/page-state (same seller) | MEM_COMMIT "Allocates memory charges (from the overall size of memory and the paging files on disk)"; on failure "the return value is NULL" | Win32 | the mechanism of the failure; the counters `\Memory\Committed Bytes` and `\Memory\Commit Limit` exist to be sampled (O4) |
| B (argues the other way) | Haben et al., "The Importance of Discerning Flaky from Fault-triggering Test Failures: A Case Study on the Chromium CI", arXiv:2302.10594 (preprint, not replicated; authors sell nothing) | "1/3 of all fault-triggering failures are due to tests that have exhibited flakiness behaviour"; "no amount of reruns can guarantee that a test is not flaky" | Chromium CI, 10,000 builds, 1.8 M failures, 2022; does not separate memory exhaustion from other causes | **why a rerun must not simply clear a red**: tests that flake also find real faults, so a pass on rerun is evidence, not proof. O3's rerun reads its own verdict, and a second death on memory is never read GREEN |
| B | Alshammari, Ammann, Hilton, Bell, "230,439 Test Failures Later", arXiv:2401.15788 (preprint) | rerunning "is not guaranteed to detect all flaky failures, since a flaky test may also persistently fail" | Java projects | a failure that reproduces alone is not proof of a code defect either, which is why O3's second memory death reads ERROR, not RED |

No A source exists for this question. No source read separates resource exhaustion from other flakiness, so our own record (5 of 2,370, each on a gate that passes most nights) is the strongest evidence, graded D (our measurement). Decided on the reconciled picture below.

### NOT USED (not read in full text, or second-hand only; nothing above rests on them)

- Luo et al., FSE 2014; Lam et al., ISSRE 2020; Parry et al., TOSEM 2021: PDFs unreadable in this run.
- Russinovich, "Pushing the Limits of Windows: Virtual Memory": the fetch returned empty.
- Google, "Flaky Tests at Google" (2016): only comments were returned.
- Rahman and Rigby, ESEC/FSE 2018 (Firefox crashes after flaky failures were ignored): abstract and second-hand figures only. NOT USED.
- Gruber and Fraser, ICST 2022: abstract only. NOT USED.
- The figures Alshammari et al. quote from Lam and Bell (half of flaky tests persist in isolation; Maven's rerun confirmed 23%): second-hand.

### What step 2 changes in step 1

- O2's tail match must read numpy's "Unable to allocate" as well as "MemoryError" (numpy source).
- O3 is supported by the shared-commit mechanism (Microsoft), and limited by the rerun literature: a rerun is evidence, not proof (Haben et al.). So the rerun's verdict is read as its own, and a second memory death reads ERROR, never GREEN.
- O4's counters exist, but sampled after death they read the machine after the pressure; no source measures that pairing. It is graded E, worth pre-registering, and is not adopted.

## 3. Step 3 — the options refined from steps 1 and 2, and the recommendation

### Where each option stands

- **O1 (keep RED):** broken on the record. 5 of 5 memory deaths were reds no commit caused, each charged to
  a gate that passes most nights.
- **O2 (read ERROR):** fail-closed on the night's outcome, but blind to a leak. It must match numpy's "Unable
  to allocate" form as well as "MemoryError" (step 2).
- **O3 (rerun once alone):** decides by experiment. The shared-commit mechanism says a machine exhaustion
  need not recur alone (Microsoft). The rerun literature says a rerun is evidence, not proof (Haben et al.):
  a rerun that passes may still hide a real fault.
- **O4 (sample commit at death):** graded E. Sampled after death, it reads the machine after the pressure.
  It needs a per-gate number nobody has measured. Not adopted. It is recorded as a pre-registrable
  experiment.

### Refinement: O3', rerun alone once, read by what the rerun shows

1. A gate run whose tail's last traceback line is a MemoryError (`MemoryError`, or numpy's `Unable to
   allocate ...`) and whose rc is non-zero is **not read yet**. It is run once more, in a slot, alone among
   its own selection.
2. **The rerun's verdict stands as the verdict**, with one exception (3). A RED or TIMEOUT that reproduces
   on the gate's own verdict line is charged to the gate as before. A GREEN stands, and the first death is
   recorded beside it (`memory_rerun: {first_tail, rerun_verdict}`) so the record keeps it. Haben's caution
   is answered by keeping the evidence, not by discarding the pass.
3. **A second death on memory reads ERROR** ("died on memory twice; machine commit exhausted or a leak:
   unread"). ERROR fails the night as TIMEOUT does. It is never GREEN, and never charged to the code as a
   RED. Two deaths in a row cannot be told apart from a leak without O4's sample, so the reading says so.
4. A death on any other exception is untouched: it stays RED (CL-997's rule, that a refusal on anything a
   run computed stays RED, is not re-opened).

**What it does that the check does not require:** a memory death becomes an experiment with a record. The
promotion and close records keep every first death with its rerun's verdict, so a gate that dies on memory
again and again shows as a pattern for its owner even when each rerun passes.

### Pre-adoption checklist (addendum 411)

- reused holdout, hindsight labels, small N per cell: the record has 5 deaths. The rule is not fitted to
  them. It is decided on the mechanism, and the gate tests it on planted runs.
- uncounted trials: no figure is fitted.
- cost differences: one extra run per memory death, about 1 every 4 nights on the record; each gate's
  own length.
- a settled ruling it re-opens: CL-997 (a refusal on a computed value stays RED) is untouched. Addendum
  984's cap holds, because the rerun takes a slot.
- an existing module it duplicates: `release_gates.read_run` and the runner own the reading. The rerun
  uses the runner's own slot path; no second runner.

### Recommendation

**O3'**, built PROVISIONAL under Hussain's standing rule of 2026-12-01 (ledger 0766b79b). Its break-test is
the pre-registered gate of step 4.

## 4. Pre-registration (fixed before the gate is written; the gate is `scripts/mc_r_cl1099_1_memory_rerun.py`)

**Worlds.** Each world is 600 gates over 60 nights. Each gate run first draws its truth:
- a **machine death**, with probability p_m = 5 / 2,370 = 0.0021 per run (derived from data, section 1),
  drawn again and independently for a rerun. That is the conservative case: a rerun alone is no less exposed;
- or, for a **leaking gate** (1% of gates, chosen a priori as a fraction larger than anything on the record),
  a memory death on every run, rerun included;
- or a **real RED** (2% of gates a night, a priori), which reproduces on rerun with its own verdict line;
- otherwise GREEN.

A memory death's tail is "MemoryError" or numpy's "Unable to allocate 8.57 MiB ..." with equal chance.
Each policy reads every run: O1 (RED), O2 (ERROR), O3' (section 3).

**Criteria** (every one must hold on every fixed and fresh seed):
- **C1:** under O3', no machine-only death that the rerun clears reads RED. False code-reds come only from
  a machine death drawn twice, and are read ERROR, never RED.
- **C2:** no leaking gate's night reads GREEN under O3' (each reads ERROR).
- **C3:** every real RED reads RED under O3' (charged to the gate as before).
- **C4:** O3"s extra runs are at most 1 per 200 gate runs (cost bound, a priori: about 2.5x the record's
  rate of 1 per 474).
- **C5:** O1's false code-reds are more than zero in every world: the hazard is reproduced, not assumed.

**Plants** (each must turn the gate RED):
- **P1:** a rerun that reads GREEN after a second memory death. It must break C2.
- **P2:** a reader without numpy's form. It must break C1, because numpy deaths read RED.
- **P3:** a rerun that clears a real RED. It must break C3.

**Seeds:** fixed 1099 and 20261205; fresh: the ordinal of `--run-on`.

## 5. Step 4 — results against the pre-registration (8fe48957; gate 5b37d459)

Run 2026-12-05, 20 worlds per seed, seeds 1099, 20261205 and fresh 739955. Records:
`research/cl1099_1/gate_run_2026-12-05.txt`, and `research/cl1099_1/plant_P{1,2,3}_2026-12-05.txt`.
Disclosed: a one-world smoke run was seen before the gate was committed (5b37d459's message). It showed C4
false. No criterion was changed after it.

| Criterion | 1099 | 20261205 | 739955 |
|---|---|---|---|
| C1 (no cleared machine death reads RED) | pass | pass | pass |
| C2 (no leak night reads GREEN) | pass | pass | pass |
| C3 (every real RED reads RED) | pass | pass | pass |
| C4 (extra runs <= 1 per 200) | **FAIL**, 2.417 | **FAIL**, 2.417 | **FAIL**, 2.399 |
| C5 (O1 reproduces the hazard) | pass, 1,503 false reds | pass, 1,501 | pass, 1,438 |

Twice-drawn machine deaths read ERROR: 4, 3 and 4. The plants: P1, P2 and P3 were each **CAUGHT** (the gate
read RED).

**Verdict as pre-registered: RED (C4).** O3' is **not adopted** as registered.

**Why C4 fails, read from the gate's own counts.** The pre-registered 1% of leaking gates is 6 of 600. Each
dies on every run and is rerun every night, which is about 1 rerun per 100 runs from leaks alone. The
machine deaths add about 0.4 per 200 (the record's rate is 1 per 474). The cost bound was set without
counting the leak fraction the same pre-registration planted. That is an error in the pre-registration,
not a property found in O3'. The record holds no leaking gate, so on the record O3"s cost is about 0.4
per 200.

**What returns to step 3** (a dated return, not a change of this verdict): a refinement that bounds a
leak's cost, for example "a gate that died on memory on its previous run is not rerun and reads ERROR at
once". It needs its own pre-registration, with C4 split into machine-death reruns and leak reruns, before
any build. No build is made on this verdict.

## 6. Step 3, returned to after step 4 (dated 2026-12-07) — the leak bound, each refinement broken alone

Step 4 (section 5) read RED on C4. Its own counts show why: 6 leaking gates, rerun every night, cost about
1 rerun per 100 runs. The record holds no leaking gate. This return keeps section 5's verdict, and adds a
leak bound to O3' before a new pre-registration.

### O3''. No rerun for a gate whose previous run also died on memory: read ERROR at once

- **For:** a leak costs one rerun at its onset and none after. It needs no number.
- **Broken:** it needs a record of WHY a gate's previous run ended. `data/governance/gate_verdicts.jsonl`
  (`RECORD_REL` in `adaptive_apex/governance/gate_verdicts.py`) keeps the verdict and the seconds, not the
  cause. O3'' therefore adds a field to a live store's schema, written by every runner that writes
  verdicts. That is a second module and a store migration for a cost the record has never paid. It also
  reads per gate and per night, and a gate that runs in a close and in the promotion on the same day has
  two "previous runs".

### O3b. At most R reruns per release run, across all gates; past R, a memory death reads ERROR

- **For:** stateless, one constant, inside `release_gates` alone. Past the cap the reading is O2's ERROR,
  still fail-closed and never RED, so C1, C2 and C3 hold for every death past the cap as well. The cost is
  bounded by construction: at most R extra runs per release run, whatever leaks.
- **R = 2** (chosen a priori: the record's rate is 5 deaths in 21 attempts as read 2026-12-05 *(2026-12-07: 5 in 22 attempts, 2,568 runs, the store having grown by one attempt)*, about 0.24 a night; 2 is about
  8x that, so on the record the cap is ~~never reached~~ *(struck 2026-12-07: reached, never exceeded; see the dated note at the end)*).
- **Broken:** with many leaks, the first R deaths of a run take the reruns, and a machine death later in
  the same run reads ERROR without one. That costs no correctness (ERROR, not RED), only the experiment
  for that death. Which deaths take the reruns depends on completion order. It is not deterministic across
  runs, but each reading is still one of ERROR or the rerun's own verdict.

### Recommendation, returned

**O3b with R = 2**, over O3''. It bounds the leak's cost without a store migration. Its price is that a
machine death beyond two in one run goes unexperimented, which the record has ~~never reached~~ *(struck 2026-12-07: never exceeded)*. A new
pre-registration (section 7) splits C4, and adds a plant for the cap.

## 7. Pre-registration 2, for O3b (fixed before the gate's O3b arm is written; the same gate file, a new `--policy o3b`)

**Worlds:** exactly section 4's (600 gates, 60 nights, p_m 0.0021, 1% leaking, 2% real RED, both memory
tails). One release run is one night. **R = 2** (section 6).

**Criteria** (every one on every fixed and fresh seed):
- **C1:** under O3b, no machine-only death reads RED (a death past the cap reads ERROR; a twice-drawn
  death reads ERROR).
- **C2:** no leaking gate's night reads GREEN.
- **C3:** every real RED reads RED.
- **C4a:** extra runs from machine deaths are at most 1 per 200 gate runs.
- **C4b:** extra runs are at most R = 2 in every night, leaks included.
- **C5:** O1 reads machine-only deaths RED in every world.

**Plants** (each must turn the gate RED): P1, P2 and P3 as in section 4, applied to O3b. Plus:
- **P4:** the cap ignored (O3' unchanged). It must break C4b.

**Seeds:** fixed 1099 and 20261205; fresh, the ordinal of `--run-on`. Section 4's criteria and section 5's
verdict for O3' are not changed. The gate keeps its O3' arm as registered.

*Dated line, 2026-12-07 (session A7):* the gate this pre-registration names is `scripts/mc_r_cl1099_1_memory_rerun.py`, run with `--policy o3b`; restated by path because the heading says only "the same gate file". No content changes.

## 8. Step 4 — results against pre-registration 2 (6568833a; gate arm cb2348b8)

Run 2026-12-07 with `--policy o3b`, 20 worlds per seed, seeds 1099, 20261205 and fresh 739957. Records:
`research/cl1099_1/gate_o3b_2026-12-07.txt` and `research/cl1099_1/plant_o3b_P{1,2,3,4}_2026-12-07.txt`. No
o3b run was seen before the arm was committed.

| Criterion | 1099 | 20261205 | 739957 |
|---|---|---|---|
| C1 (no machine-only death reads RED) | pass | pass | pass |
| C2 (no leak night reads GREEN) | pass | pass | pass |
| C3 (every real RED reads RED) | pass | pass | pass |
| C4a (machine reruns <= 1 per 200) | pass | pass | pass |
| C4b (<= 2 reruns a night) | pass, max 2 | pass, max 2 | pass, max 2 |
| C5 (O1 reproduces the hazard) | pass, 1,441 false reds | pass, 1,460 | pass, 1,539 |

All extra runs together: 0.667 per 200 runs. Machine deaths read ERROR after two draws: 0, 1 and 2. The
plants P1, P2, P3 and P4 were each **CAUGHT** (the gate read RED).

**Verdict as pre-registered: GREEN.** O3b with R = 2 is adopted, to be built PROVISIONAL.

**Read with it:** in these worlds the cap is reached every night (max 2), because the 6 planted leaks take
the reruns. So most machine deaths here read ERROR past the cap, not by a rerun. That is the section 6 cost,
and it holds C1. On the record (no leaks, about 0.24 deaths a night) the cap is ~~never reached~~ *(struck 2026-12-07: reached on two attempts, never exceeded)*, and every
death gets its rerun.

*Dated note, 2026-12-07 (session A7):* the re-fetch and verify checkers (records beside this note) found two errors, corrected above by strike. (1) numpy's last line names `_ArrayMemoryError`, which contains the word, so only an ends-with match misses it. The gate's reader already matches both forms by search, and plant P2 (no numpy form) is unaffected. (2) The record's busiest attempts are 2026-11-10 and 2026-12-04, with 2 memory deaths each (`research/measure_cl1099_memoryerror.out.txt`). So R = 2 is REACHED there and never exceeded, and every recorded death would still have had its rerun. Neither correction changes a criterion, a verdict or the recommendation. The two step-2 arXiv sources were seen through the fetch model's extraction, not in raw text (re-fetch: SUMMARY-ONLY). They shape the rerun-is-evidence caution; no figure rests on them.
