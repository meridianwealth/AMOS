# R-F7 — CMD-009: the learner measurement from the run room

*2026-09-20, sixth session. Addendum 21 row F7 (small; the C2 shape). Research
→ break-test → build.*

## 1. What exists (measured, not recalled)

- `scripts/run_learner_measurement.py` (C3) runs the analyzers for one
  `--run-on` day, appends their receipts to the harness ledger with
  `inputs_note` prefixed *manual H32 measurement* and writes
  `data/health/learner_measurements/learners_<day>.json` — a witness file.
  It takes no other bounded input. Since F4 it runs four analyzers.
- `runtime/command_executor.COMMAND_MAP` (C1, C2): eight rows; a `Runner`
  is `cmd, topic, title, argv (a list), artefact (the witness, `<today>`
  substituted), timeout_s, note, [arg_rules]`; VERIFIED needs the artefact
  plus a chain receipt; `runs.map` is the map's own projection
  (`reporting/runs_projection`), so a new row reaches the page by the
  existing wire.
- The page: `CMDS` is the catalogue the run room and the context packet
  read (id, title, sub, risk, reversal, topic, optional `args`);
  `opCtx(id)` stages, `opSign(id)` files the envelope; `opRunOf(id)` reads
  the last run from `L.runs.recent`. The learners shelf on the LIVE parts
  page (`vParts=function`) has no control.
- Two listeners on 8787 (pids 11260, 13204; B-076 / F10): the stale one
  answers POSTs under the page's provisional id — a live POST proof is not
  reliable until F10 is done (Hussain's).

## 2. The gap, named

A same-day learner measurement could be filed only from a shell. In its
absence the operator reading a stale card ("newest heavy run 2026-09-13")
had no signed way to ask for today's answers, and every manual measurement
on the ledger so far was a session's hand act with no run row.

## 3. Alternatives weighed

1. **A per-loop argument** (`--loop creation`). The runner has no such
   flag; adding one is a runner change, and the C2 shape would then bound
   it. Not this act (recorded).
2. **Run the measurement inside the emitter on demand.** The emit path
   never runs analyzers (C3's rule: a measurement is a ledger record
   first). **Rejected.**
3. **A toast on the button.** The B-029 class. **Rejected** — the button
   stages; the signature is the act; the plant is this alternative.

## 4. Proposal (built)

**OneClick:** `COMMAND_MAP["CMD-009"] = Runner("CMD-009", "run.learners",
"Measure the learners", ("scripts/run_learner_measurement.py", "--run-on",
"<today>"), "data/health/learner_measurements/learners_<today>.json", 600,
note)`; pins by function identity in `tests/test_command_executor.py`
(present, arg-less, resolves with no args, refuses an undeclared arg,
projected into the map). No MC gate: a map row is a fact with no
distribution; the C2 gate (`scripts/mc_command_args.py`) still covers the
argument mechanics every runner shares.

**Charter:** `CMDS` + CMD-009; `lrnMeasureRow()` on the learners shelf
(stages `opCtx('CMD-009')`; prints the served runner and the last run);
sweep +5; mc_render PR25 + `--plant-measure`; CR-045 PROPOSED.

## 5. What the mechanism does that no check requires (R3)

A measurement asked for from the page is a signed input with a run row, a
witness file and a chain receipt — the same audit trail as any other
operational command — and the cards that change afterwards can be traced
to the envelope that caused them.

## 6. Recorded, not built

- A bounded per-loop argument (a runner change first).
- The live POST proof, until F10 clears the stale listener.
