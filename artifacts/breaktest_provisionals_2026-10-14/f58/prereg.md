# Pre-registration — break test of R-CL237-1/-2/-3 and R-CL240-1 (2026-10-14)

Written after reading the research note and the three modules' source, BEFORE any
measurement (no history read, no writer grep, no timing run). Rules are fixed here;
the report may add observations but not move these thresholds.

Class semantics used (from live_stores.py and the CL-167 ruling text, read):
- W write-once: written once, never appended or rewritten after first write.
- E evidence ledger: append-only rows, each a record a decision may be taken on;
  existing lines never change; leaves git; snapshotted.
- K control: a file a runtime path reads to decide whether it may act.
- S derived: rewritten whole, fully re-derivable from another record (losing it loses nothing).
- M memory: state the system reads back to resume or restore; not re-derivable cheaply.

## R-CL237-1 (ask_plants.jsonl is E)
Basis of rule: E's two defining properties (append, lines never change) and W's one.
- REFUTED if ANY writer (production, script, tool, or test that targets the real path)
  rewrites, truncates, rotates or deletes-and-recreates the real file, OR if any earlier
  copy (git history, evidence snapshot) has a line that does not appear verbatim, in
  order, as a prefix of the current file (excluding a final partial line).
- REFUTED (the other way) if observed history shows exactly one write ever (it is W after all).
- HOLDS WITH LIMIT if append-only holds but the rows are not read by any decision
  (then E vs a lesser class is a naming question), or if an "append-only" store is
  re-derivable from another record.

## R-CL237-2 (ask_rung K, execution_delay S, bg_trusted_prefix M, register_snapshots M)
Per store:
- K refuted if no runtime decision path reads it before acting.
- S refuted if its content cannot be regenerated from a named record by a named
  command (i.e. losing it loses information), or if it is appended rather than rewritten.
- M refuted if nothing reads it back (then it is S/L/W), or if it is append-only
  history (then E/D), or if a writer rewrites history the reader depends on.
- Any store: refuted if a second writer exists that behaves against the class.
- Also refuted if the observed file (mtime count, size history) contradicts the
  declared writer cadence (e.g. a "written whole at sweep end" file that grows by appends).

## R-CL237-3 (drift receipt AMBER, never RED)
Basis: what RED would do under authority_gate / freeze_board.
- MOOT (stated as HOLDS, distinction moot) if RED from this receipt's suite could
  not freeze anything today (suite has not earned RED_TRIGGER under H12, or the
  receipt is shadow, or the freeze policy does not scope it to any loop).
- REFUTED if receipt history shows a drift finding that was a REAL evidence-loss
  exposure (an E/D store exposed or deleted) that persisted >= 7 run days without a
  work order or fix, AND RED would have frozen something that stops it.
- HOLDS WITH LIMIT if AMBER is right but the persistence-to-work-order rule leaves
  an evidence ledger exposed to `clean -fd`/`stash -u` for a stated number of days.
- If the receipt has no history (note says it "starts with no history"), the
  measurement is of the ANALOGUE (the 12 exposed files' days-exposed, from mtime/
  first-birth) and that is stated as such.

## R-CL240-1 (LOCK_TIMEOUT = 30 s, fail-open on timeout)
Measured in scratch with the real Floors class and real pair_lock on scratch paths.
- False timeout: a timeout raised while the holder is ALIVE and doing legitimate work.
- REFUTED if, under realistic contention (all guard callers + a concurrent git-status-like
  reader + a simulated slow/AV-held file), p99.9 of legitimate hold time > 3 s
  (10% of the timeout) OR any false timeout at 30 s occurs in >= 200 trials.
- REFUTED if a wedged (alive, hung) holder at 30 s causes a caller to START a loop
  whose floor would have refused (fail-open on a store that actually went backwards),
  AND a different finite timeout or behaviour would not; i.e. the fail-open on timeout
  is the defect, not the number — then the verdict names the behaviour, not the value.
- HOLDS WITH LIMIT if 30 s gives zero false timeouts but a wedged holder blocks
  each caller 30 s and then fails open (stated as the limit, with what the caller does).
- Sweep 5/30/120/inf: report false timeouts and time blocked per caller. Preferred value
  = smallest with zero false timeouts and a margin >= 10x the observed p99.9 hold.
- A KILLED holder: OS release latency measured; refuted only if > 30 s ever observed.
