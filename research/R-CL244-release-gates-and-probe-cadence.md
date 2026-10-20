# R-CL244 — the release gate's owed simulation clause, and the probe's weekly cadence (CL-244, CL-353)

Session prod-c5, 2026-10-20. Two builds under CL-244, both sent back or raised
by amos-assistant on the cutover's after-read.

## 1. The gaps, named before the build (R3)

**Gap A, ruling 1's owed clause (R-CL244-7 sent back).** Ruling 1 (addendum 717)
makes a release adoptable only with *"each changed module's simulation gate
passing"*. `tools/release.py` `gate` ran the suite only. **Today:** a release
can be adopted with a changed module whose `scripts/mc_*.py` gate is RED, and
nothing records that the gate was never run.

**Gap B, the probe's cadence (CL-353).** Ruling 4 (addendum 717) authorised *"a
GBP 10 Kraken round trip once a week"*. `scripts/weekly_probe.py` runs a cycle
at every process START, then sleeps 604800 s, and reads no record of its last
live send. **Today:** unarmed, nothing is sent. Armed, every restart of the loop
sends a live round trip. That covers an adopt, a crash and a manager relaunch.
The run row is also written after the send returns, so a send that dies
mid-way leaves no row.

**What each mechanism does that its check does not require.** A: it lists every
changed module no gate reaches, and every gate that cannot signal, as names
beside the verdict. A check needs only the RED. B: it writes an attempt row
BEFORE the send, so the cadence survives a crash inside the send. None of the
assistant's plants required that.

## 2. Sources, graded

| Grade | Source | What it says here |
|---|---|---|
| A | Gligoric, Eloussi, Marinov, ISSTA 2015, "Practical regression test selection with dynamic file dependencies" (Ekstazi) | file-dependency test selection is SAFE only when every dependency of a test is tracked; a test is re-run when any file it depends on changed |
| A | Memon et al., ICSE-SEIP 2017, "Taming Google-scale continuous testing" (TAP) | Google selects tests by the TRANSITIVE build-dependency closure of the changed targets; the closure, not direct dependents |
| A | Gray and Reuter, *Transaction Processing: Concepts and Techniques*, 1993, write-ahead logging | the intent is made durable BEFORE the act, so recovery can tell an act that may have happened from one that did not |
| B | Stripe API documentation, idempotent requests | a client that cannot know whether a payment request landed must not blindly resend; it re-tries under a key the server dedupes on — the OTHER WAY for us: Kraken's `cl_ord_id` dedupes over OPEN orders only (CLAUDE.md, F23), so a filled probe cannot be deduped by the venue and the record must do it |
| A | Ruling 1 and ruling 4, ledger addendum 717, verbatim | the two requirements, primary |

## 3. Measured on this tree (2026-10-20)

- **The gates** (`scripts/mc_*.py`, surveyed read-only by a subagent over all 277 and
  re-measured on the release export `r20261020-2cda514`):
  - 275 gates in the export, and 228 import at least one `adaptive_apex` module.
  - Exit codes are not uniform. 46 gates cannot signal through the exit code: there is
    no `exit(main())`, or every `return` in `main` is 0. Another 2 require an argument
    other than a date.
  - `adaptive_apex/governance/gate_report.py` is imported by 82 gates. It is the
    record writer, not a gated subject.
- **Selection on the real change** 556c49d..2cda514 (267 paths, 49 changed
  modules):

  | Rule | Gates selected | Changed modules no gate reaches |
  |---|---|---|
  | direct imports | 80 | 13 |
  | transitive imports | **131** | **10** |

  The median transitive closure is 6 modules per gate. The subagent's guess,
  that transitive selection would take "much more", was refuted by measuring it.
  The ten ungated modules include `adaptive_apex/execution/live_kraken_adapter.py`
  and the three connectors' adapters. They are named on every release's stamp.
- **The probe** (`data/tester/probe_runs.jsonl`): the 12:30 manager tick restarted
  `probe_weekly` at 11:32:31 UTC, and it ran a cycle at once (UNARMED,
  validate-only exit 0). Read by the new guard: on 2026-10-20 there is no live send
  on record, so the guard may send. With the date set to 2026-10-17, the guard
  reads a row dated after "today" and refuses.

## 4. Break test

**A, the release gate (`tests/test_release_gates.py`, 13 tests).** Plants:

- a changed module whose gate is RED fails the release;
- a timeout, or a gate that cannot start, fails the release;
- an unchanged module's RED gate never runs;
- a changed module no gate reaches is named;
- a gate that cannot signal is named and never counted as a pass;
- a module the gate reaches only through another module still selects the gate.

Twins: a GREEN gate passes; the harness changing alone selects nothing.

Seven mutants of the module were each killed by at least one test:

- RED read as GREEN;
- every gate selected;
- an always-zero gate run;
- a timeout passing;
- the harness triggering a gate;
- a change to the gate's own file ignored;
- direct-only selection.

**B, the probe (`tests/test_weekly_probe.py`, 5 → 15 tests).** Plants:

- a restart two days after a live send does not send;
- six days does not send and seven does;
- a send that died mid-way is counted at the next start;
- a failed live send counts as that week's send;
- a missing record fails closed;
- an unreadable or malformed record (not JSON, not an object, bad bytes, a directory) fails closed;
- a clock or timestamp problem (a row after today, a live row with no date, a garbled date, today unparseable) fails closed;
- the arm file removed or malformed never sends.

Twin: eight days after a live send, it sends. One existing twin changed by
function identity: its "no history" premise is now an existing, empty record,
because a missing record fails closed by design.

Five mutants were each killed:

- the week check removed;
- the guard ignored;
- a missing file allowed to send;
- future dates accepted;
- the attempt row not written.

**The real run of A** on 556c49d..2cda514 inside the export is recorded in §6 once
it has run. It needs the export's own suite to finish first, to avoid CPU contention.

**Agreement:** the literature's safe-selection rule (A-graded, two sources) and our
own measurement agree on the selection. Transitive selection covers the changed
modules better (10 ungated against 13), and its cost here is 131 gates, not the
package. The write-ahead source and the venue's dedupe limit agree on B. A send
the venue cannot dedupe must be deduped by our record, and the record must lead
the send.

## 5. Design and self-resolved provisionals

- **R-CL244-7 (now built in full):** the clause as `adaptive_apex/governance/release_gates.py`.
  The selection is transitive. GREEN means exit 0. RED, TIMEOUT (900 s,
  `tools/r24_run_gates.py`'s own default) and ERROR fail the release. NO_SIGNAL,
  NEEDS_ARGS and the ungated modules are named. Gates run inside the release.
  `--no-mc-gates` reads UNRUN, and such a release adopts only with `--interim`.
- **Where the gates run (found by reading, before the first real run).** A gate
  must not run inside the candidate. There, `artifacts/` is a junction onto the
  live tree (R-CL244-2), and 143 gates still rewrite their record in place
  (`gate_report.LEGACY_RECORD_WRITERS`). A release build would therefore rewrite
  append-only records in bulk. The gates run instead in a HERMETIC export of the
  same commit over an estate copy. This is the inventory's own builder, now also
  copying `artifacts/`, with files over 64 MB skipped and named. Measured: three
  files over 20 MB hold 4.07 of the 4.1 GB, and the rest is 0.24 GB. Plant:
  `test_plant_the_gates_never_run_inside_the_candidate_whose_artifacts_are_live`.
- **R-CL244-11 (new, provisional):**
  - `gate_report.py` is excluded as a trigger, a priori, from its measured fan-out.
  - A NO_SIGNAL gate is named and neither passes nor fails.
  - `--run-on`, `--recorded-on`, `--on` and `--as-of` take the build's date.
  - Plant-seen words in an unplanted run are NOT read as RED, because they report
    the gate's internal plants caught.
  - Alternatives rejected: direct-only selection, which literature and measurement
    both call unsafe, and failing every NO_SIGNAL gate, under which a release
    touching any of 46 gates could never adopt.
- **CL-353's fix:** `cadence_decision`, `CADENCE_DAYS = 7` (ruling 4's words), and
  a LIVE_ATTEMPT row before the send. It fails closed. It is not a ruling: it
  implements the ruled cadence and only restricts sending.

## 6. Known gaps, carried

- Selection reads STATIC imports. A dynamic import that no string names, and a
  module reached only through `scripts/`, are not seen.
- A gate whose verdict depends on the day's live stores (77 gates build paths into
  `data/`) can read RED for a reason the release did not cause. The clause still
  reads it FAIL, and `--interim` is the only route past it. That is ruling 1's own
  strictness and is not relaxed here.
- 46 gates cannot signal through their exit code. Making them signal is their
  owners' work, not this build's.
- The probe's first armed cycle sends at once, because no live send is on record.
  It then waits a week by the record, not by the sleep.
