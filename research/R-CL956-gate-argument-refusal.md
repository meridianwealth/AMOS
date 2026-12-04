# R-CL956 — a gate that refuses on its own arguments reads RED at the release gate (route, differential, gap, build)

Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-12-04. Row: vault `05-build/open-items.md` CL-956
(**[RELEASE]**, eng, no ruling, OPEN; logged 2026-11-20 by session live-review). Built on d14956c1 + the sync to
f873ca73.

## Route (R4, in order)

**The defect claim, with its file and quote.** `adaptive_apex/governance/release_gates.py` `read_run` reads an
exit 2 as NEEDS_ARGS only when its tail carries argparse's usage text:
*"if r.get("rc") == 2 and "usage:" in str(r.get("tail") or ""): return NEEDS_ARGS"*, else
*"return GREEN if r["rc"] == 0 else RED"*. `scripts/mc_cl697_basket_selection.py` `main` checks its own arguments
after parsing: *"if not (a.quick or a.plant_snoop) and not a.prereg: print("REFUSED: a full run names its
pre-registration commit with --prereg"); return 2"*. The promotion runs a gate bare (plus its date flags), so the
gate refuses, and the release gate counts a gate that never ran as a failing gate.

1. **Our own cached data**: the promotion record answers. `data/governance/promotion_runs/2026-12-04.log` lines
   197-205: *"gate scripts/mc_cl697_basket_selection.py: RED rc 2 in 2.0 s"*, and the same for `_r_legs`,
   `_selection_b3`, `_size_decide` and `_us_basket_size`. **The step that answered: 1.** The defect is live today.
2. The failing thing's own docstring: `read_run`'s CL-543 comment names the gap exactly, *"A gate that checks its
   own arguments after parsing (`ap.error`) is invisible to `signal_of`, which reads only `required=True`"*. CL-543
   closed the `ap.error` half, whose output carries "usage:". A post-parse `print` + `return 2` was never covered.
3. Provenance and scope: CL-543 (FIXED 2026-11-04) scoped itself to argparse usage exits. Not a declared gap for
   this shape, so clause (c) does not apply.
4. Who consumes the value: `run_gates` → the promotion's verdict (28.B: no PASS while a selected gate is RED) and
   `gate_verdicts` rows. `red_routing.kind_of` (F74 / CL-958) already reads *"REFUSED exit 2 with a REFUSED line:
   the gate declined to run, so there is no verdict on code"*, but by its own docstring *"It changes no verdict,
   excuses nothing and carries nothing."*
5. The store: measured below (Own measurement).
6. The ledger: no ruling covers rc-2 refusals beyond CL-543 and CL-997 (below). Not re-asked.

## Differential (at least two candidate gaps, and what separates them)

- **G1, the release gate cannot tell "refused to run" from "ran and failed" for a post-parse refusal.** Evidence for
  it: the five gates exit 2 in under 12 s on every promotion with no verdict printed (store, below).
- **G2, the five gates are wrong to refuse a bare run; they should run `--quick` or pass.** Separating evidence:
  each gate's refusal is its pre-registration discipline (a FULL run must name the commit it was pre-registered at;
  the `--quick` run is a smaller world count, not the registered study). Making a bare run pass would let the
  promotion record a GREEN for a study it did not run, and editing the five gates changes bytes their artifacts
  record (`"script_sha256"` in `mc_cl697_basket_r_legs.py`'s artifact). G2 is rejected.
- **G3, any exit 2 with a REFUSED line is a non-verdict (the `red_routing` reading).** Separating evidence: 13 gate
  scripts print `REFUSED:` and exit 2, and most of them refuse on an INTEGRITY check, not on arguments:
  `mc_cl396_g4_accounting.py` *"REFUSED: preregistration sha1 {sha} != declared {declared}"*, likewise cl409,
  cl410, cl415, cl416, cl430, cl476; `mc_cl246_loss.py` *"the loss pre-registration on disk differs"*;
  `mc_cl516_registration.py` *"live labeller is ..."*; `mc_f03_data_gate.py` refuses a root without its stores, and
  `tests/test_cl997_f03_gate_stores.py` pins that *"a refusal must stay a failing RED there"*. Reading every
  REFUSED line as NEEDS_ARGS would hide those. Also `mc_cl697_basket_r_legs.py` exits 2 on *"CONSTRUCTION CHECK
  FAILED"*, so the exit code alone separates nothing. G3 is rejected; the gap is G1 narrowed to refusals argv alone
  decides.

**Agreement:** the code (the five branches read only `a.*`), the store (74 rc-2 reds from exactly those five, every
one under 12 s) and CL-997's pinned stance (an environment refusal stays RED) agree on G1-narrowed. They disagree
with `red_routing`'s wider REFUSED class, which is a reading for ownership, not a verdict, and is left as it is.

## Gap (R3)

**Missing:** a way for the release gate to know that a gate's exit 2 is the gate refusing on its OWN ARGUMENTS
(decided by argv alone), as opposed to a refusal on something the run computed. **Today, in its absence:** every
such gate reads RED on every promotion that selects it, so no PASS is reachable while it is selected (28.B), and
the five reds hide which reds are real.

**What the mechanism does that the check does not require:** it reads every gate in the tree, not the five; it
recognises a local fixed by argv (`planted = a.plant_x or a.plant_y`), f-string messages and messages to stderr; it
keeps every integrity refusal RED by construction (a condition reading any computed local, or any call, is never
an argument refusal); and it names the refusing line on the gate's result (`why`), so the promotion record says why
a gate gave no verdict.

## Classification

Not money, a venue order, the universe or compliance; not a §51 or §46.3 amendment (no scenario, threshold or
criterion changes); no append-only rewrite; no external send; **no new number in a decision path** (the rule is a
syntactic one: argv-only condition, print, `return 2`). It extends CL-543's eng fix along the line CL-543's own
comment drew. The row is eng, ruling "no". Built.

## Pre-mortem

Assume in a month this fix failed. Why?
1. **A gate refusal on arguments hides a real problem.** Only if argv itself is the problem, which a bare promotion
   run cannot cure; and the reading is NEEDS_ARGS, which CL-543 already treats as "not run", never as PASS.
2. **An integrity refusal is misread as an argument refusal.** Prevented by construction: the condition must read
   only the arguments namespace, module constants and argv-fixed locals; any call or other local disqualifies it.
   Pinned by the census test (no listed message mentions a hash, blob, store or labeller) and four twins.
3. **A gate prints the refusal text inside a verdict line** ("S3 RED: plant expected REFUSED..."). Whole-line match
   only; pinned by a twin.
4. **A gate's refusal message is built at run time** (a variable, `%` formatting). It is then not recognised and
   stays RED: the fail-closed direction. Recorded as a limit.
5. **Promotion now has fewer reds and someone reads that as more passing.** NEEDS_ARGS is counted separately
   (`needs_args` in the run summary); a release where every selected gate is NEEDS_ARGS is already handled by the
   existing "every selected gate is NO_SIGNAL or NEEDS_ARGS" rule.

## Research (graded)

| Grade | Source | What it says | Scope | Used for |
|---|---|---|---|---|
| B | Python documentation, `argparse.ArgumentParser.error` (the PSF documents its own library; sells nothing but Python's adoption) | `error` prints a usage message including the message to standard error and terminates the program with a status code of 2 | argparse only; says nothing about a script's own post-parse checks | why CL-543 could key on "usage:", and why that key cannot see a `print` + `return 2` |
| B | BSD `sysexits.h` (the BSD project's own header; sells nothing) | `EX_USAGE` (64): the command was used incorrectly, e.g. with the wrong number of arguments or a bad flag | a convention, not universally followed; this estate's gates use 2, not 64 | that "used incorrectly" is a distinct outcome from "ran and failed" in long practice |
| B (argues the other way) | POSIX `exit` / shell exit-status convention (The Open Group; a standards body) | an exit status carries only zero (success) versus non-zero; no meaning is standardised for a particular non-zero value | the whole of POSIX | **why the exit code alone must not decide**: the fix keys on the gate's own declared message, never on rc 2 alone (r_legs exits 2 on a real failure) |

No A source exists for this (a harness convention, not an empirical question). Decided on the reconciled picture
below, with B shaping it; the opposing source is the reason the design is message-keyed.

## Reconciliation

- **Code (what runs):** `read_run` keys on "usage:"; the five gates refuse with `print` + `return 2`; 13 gates print
  REFUSED, most on integrity checks.
- **Vault / ledger (what was ruled):** CL-543 (argparse usage → NEEDS_ARGS), CL-997 (an environment refusal stays
  RED, pinned by test), CL-958 (`red_routing` classifies REFUSED for ownership and changes no verdict; its Q1 says
  the distinction *"is not readable from words"* for step-4 results and asks for a declared one).
- **Research:** an exit code carries no portable meaning beyond zero/non-zero.
- **Why they disagree:** CL-543 was scoped to the shape it was found on (an unbuilt intent: its own comment names
  post-parse checks). `red_routing` and CL-997 look contradictory (REFUSED = no verdict vs REFUSED = failing) but
  are not: one routes ownership, the other judges. The reconciled design takes the **declaration from the gate's
  own code**, as CL-958's Q1 asks for, rather than from words: the branch's condition shows that argv alone decided
  it.

## Own measurement (measured on this tree's live stores, 2026-12-04, read-only)

`data/governance/promotion_runs/*.log`, 32 logs: every `RED rc 2` line, grouped by gate (count, slowest seconds):
- `mc_cl697_basket_selection.py` 15 (6.0 s), `_basket_size_decide.py` 15 (5.7 s), `_basket_selection_b3.py` 15
  (4.3 s), `_us_basket_size.py` 15 (3.2 s), `_basket_r_legs.py` 14 (11.8 s): **74 reds from a refusal, first
  2026-11-18, last 2026-12-04.**
- `mc_f14_lookahead_latency.py` 13 (24.4 s): its exit 2 is *"I2 RED: blob pins differ"*, a real red.
- `mc_cl106_cited_owners.py` and `_r2.py`, 2 each: *"GATE ERROR:"* in an except handler, a real red.

After the build, `signal_of` over every `scripts/mc_*.py` lists argument refusals for 12 gates: the five basket
gates, `mc_cl430_daily_join` (`--out` without `--evidence`), `mc_cl584_one_point_station`, `mc_cl639_cl640_claims`,
`mc_cl788_fault_rows_and_loss_page`, `mc_f247_wait_reserves` (each a `--worlds` floor), `mc_rcl958_1_...` and
`mc_rcl978_1_walk_forward_basis` (a fresh seed equal to a fixed one). Every one is a refusal argv alone decides; f14
and cl106 list none, so their reds stand.

## Simulation leg

**Simulation leg (planted run):** tests/test_cl956_gate_argument_refusal.py

A Monte Carlo is not owed: no figure, threshold or policy moves (drill step 13 applies "where a figure, threshold or policy moves").
The classification is syntactic and its whole domain was enumerated above (every gate in the tree), which is
stronger than a sample.

## Break-test (step 14)

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: not applicable (no
  estimate).
- **A settled ruling it re-opens:** CL-997's "a refusal must stay a failing RED" — kept: F03's refusal sits in an
  except handler on a computed exception and is listed by nothing; its test passes unchanged. CL-543 — extended,
  not changed (`read_run` without refusals behaves exactly as before, pinned by a twin).
- **An existing module it duplicates:** `red_routing.kind_of` reads REFUSED for routing; it changes no verdict, so
  nothing is duplicated, and its wider class is not narrowed.

## Build and proof

`adaptive_apex/governance/release_gates.py`: `_module_names`, `_argv_locals`, `_reads_only_arguments`,
`_message_pattern`, `_arg_refusals` (static, from the gate's source); `signal_of` returns `arg_refusals` beside
`date_flags`; new `refused_on_arguments(r, arg_refusals)`; `read_run(r, arg_refusals=())` reads an exit 2 whose
tail has a line that IS one of them as NEEDS_ARGS; `run_gates` passes each gate's refusals and records
`why: refused on its own arguments: <line>`.

`tests/test_cl956_gate_argument_refusal.py`: 7 plants (each basket gate from its real source, an f-string seed
refusal, `run_gates` end to end) RED on d14956c1; 10 twins and the census hold. 17 passed after.
Focused (`tools/suite_time.py focused --paths adaptive_apex/governance/release_gates.py
tests/test_cl956_gate_argument_refusal.py --run`, at f873ca73 + the change): focused: 449 collected, 449 passed.
The sync to 8fb2f701 did not touch `release_gates.py` or `red_routing.py`.
