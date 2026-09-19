# R-C2 — the component check runner (B-029, B-050, B-030)

*2026-09-19, fourth session (continued). Research → break-test → MC → build.*

## 1. What exists (measured)

- **The health checker's monitors are per component and callable.**
  `adaptive_apex/health/monitors.build_registry()` returns 201 monitors
  keyed `Q<component>.<lens><n>`; `run_all(ctx)` evaluates them all in ~32 s
  (measured 2026-09-19); a single component's subset evaluates in well under
  a second. `MonitorContext(run_on, now, root, health_root)` is the only
  input; the nightly (`scripts/run_health_checker.py`) builds it once at its
  edge. There is no per-component CLI — the nightly runs the whole bank.
- **The test-import index exists** (`l_emitter._test_import_index`, the C9
  rule: an import LINE, never a mention) and pytest runs per file.
- **The executor (C1) maps a command to exactly what runs**, argv as a list,
  `<today>` substituted, VERIFIED only on a witnessed artefact plus a chain
  receipt. Envelopes carry no arguments — every command is parameter-free.
- **The crew page's cards** were `CREWD.parts` (fixture tool names) resolved
  against `APARTS` (six loop rows), so most read "not measured"; the check
  button toasted a pass; the lab's Check signed a receipt for nothing.

## 2. The gap, named

No route existed from a card to the health checker for ONE component, and
no command could carry *which* component. In its absence the page either
lied (a pass toast; a signed receipt for an un-run check) or, after the
2026-09-18 correction, said "not wired".

## 3. Alternatives weighed

1. **Run the whole nightly (CMD-004) from the card.** Rejected: 30+ minutes,
   every component, and the card's question is one component's.
2. **Free-form arguments on the envelope.** Rejected outright: a string
   reaching a subprocess is the injection surface the charter's laws exist
   to refuse. Built instead: `arg_rules` per command — a fullmatch regex per
   named argument, declared in the map, shown on the packet, validated
   before anything spawns, substituted as ONE argv element. Undeclared args
   are refused (nothing rides along).
3. **Grade the module with C9's filesystem grader as the "check".** Rejected
   as the sole check: present+tested is a measurement, not a test run. Built
   instead: pytest over the files that import the module; a module nothing
   imports is *untested*, which is not a pass.
4. **Let the card show a "pass" from the run's exit code.** Rejected: the
   run's result is in its artefact and on the harness ledger; the card shows
   the run STATE (from `L.runs`) and the estate's word (from the receipts),
   never a word the page composed.
5. **A seed for the self-test.** The fixture promised "a fresh seed 4471".
   No seed is drawn: the suite's tests are deterministic by the repo's own
   rule; the summary says so instead of inventing one.

## 4. Built

OneClick: `Runner.arg_rules`, `resolve_args`, `<arg:name>` substitution in
argv and witness path, `args` on run rows and the projection; CMD-007 /
CMD-008; `scripts/run_component_check.py` (receipts marked *manual check
(CMD-007)* on the harness ledger + a summary file, the witness);
`scripts/run_module_selftest.py` (summary file, the witness);
`crew_projection.fold_probes` gains `components` per crew. Pins: 6 + 5 + 1;
MC gate `scripts/mc_command_args.py` (I1 rule-or-refused, I2
nothing-on-refusal, I3 one-element, I4 undeclared-refused; the
no-validate plant RED).

Charter: cards from `L.probes.components`; `opCtxArgs` / `opSignArgs` /
`opRunOfArgs`; the lab's Check → CMD-008; CMDS rows 007/008 marked *signed
from a card*; sweep +10; mc_render PR19 + `--plant-check`; CR-039.

## 5. What the mechanism does that no check requires (R3)

A refused argument is a run row that says which rule it broke; the packet
shows the executor's rule BEFORE the signature; the same runner serves a
manual check and, unchanged, could serve a scheduled per-component re-check;
the manual receipts are on the same ledger as the nightly's, marked, so the
crew probes fold them the next emit.

## 6. Recorded, not built

Try / Experiment (no playground, no experiment registry — B-050's other two
thirds); CMD-005 stays refused; the crew page's `CREWLIVE` pulse (C10).
