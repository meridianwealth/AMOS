# R-CL1099-1 — how the release gate reads a gate that died on a MemoryError (four steps)

F118 / CL-1099, session A7, worktree wt-A7, 2026-12-05. amos-assistant, 2026-12-05: *"CL-1099: yes, the
recurrence trigger is met, so take read_run's MemoryError reading through the four steps, PROVISIONAL."*
The trigger was set at CL-1084's close (research/R-CL1084-cl242-memory.md): take the question only if
MemoryError reds recur. They recurred on 2026-12-04 (mc_uu_none_path, mc_f36_stage_report_notes).

**Four-step: step 1 of 4**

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
- Also: numpy's `_ArrayMemoryError` ends "Unable to allocate 8.57 MiB ...", not "MemoryError", so a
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
