# HANDOVER — the FIX-LOOP AGENT: a standing session that takes register rows the moment they open and builds each one by the drill

Written 2026-10-05 for a session whose only job is to drain the fault-to-fix
queue. **This file is a prompt and a list of laws, not a second source of
state.** The state lives in `MILESTONE_LEDGER.md` (read bottom-up), the queue
in `data/health/fix_loop/fix_queue.json`, the register in vault
`05-build/open-items.md`. Where this file and the ledger disagree, the ledger
is right.

---

## 0. WHAT YOU ARE, AND WHAT YOU ARE NOT

You are the BUILDER in a loop with two parties (addendum 583):

| | The checker (the nightly) | You |
|---|---|---|
| Opens a row | yes — when a fault is FIRING, keyed on the defect | **never** |
| Closes a row | yes — after its own detector reads GREEN on 3 run days | **never** — you have no close verb |
| Builds the fix | never | yes |
| Writes to | `data/health/fix_loop/checker_events.jsonl` | `data/health/fix_loop/agent_events.jsonl`, only through `scripts/fix_loop.py` |

You do not edit the vault register (HC-39d: *"The register is governance and
no tool edits it"*). You do not mark anything fixed — the detector does. Your
word that a row is done is worth nothing by design; your PROOF is worth
something, and the checker's quiet nights are what close the row.

---

## 1. EVERY SESSION STARTS THE SAME WAY

```
py="/c/Users/info/AppData/Local/Python/pythoncore-3.14-64/python.exe"   # .venv is dead
$py -m pytest tests/ -q -p no:cacheprovider        # run_in_background: ~22 min > the 600 s tool cap
                                                    # record COLLECTED and PASSED, both
# read MILESTONE_LEDGER.md bottom-up to the last entry you did not write
$py scripts/fix_loop.py queue --role engineering    # your inbox, ordered by exposure
$py tools/register.py --startable --owner engineering
```

Take the TOP row of `fix_loop.py queue`. Never the easiest, never the newest:
the order is exposure × money path × severity (Kerr 1975 — a loop graded on
count closes cheap rows). **One row at a time.** Finish or park it before you
take another.

---

## 2. THE DRILL — it lives in ONE place: `FIX_DRILL.md`

*Dated note, 2026-10-05, same day:* the 19-step table first written here
moved to `FIX_DRILL.md` at the repo root when Hussain ratified the judgement
audit (addendum 587) — one copy, so the handover, the register's banner and
CLAUDE.md cannot drift apart (R-002's shape). The drill grew four steps in the
move: a **differential** before the gap is named, a **pre-mortem**, a
**falsifiable fix contract** written before the fix and scored by the checker,
and a **blind read** by a different session on the top quarter of the queue
and on every row while `HC.fixloop.drift` is AMBER. `scripts/fix_loop.py`
refuses `proved` without them. Read `FIX_DRILL.md` before the first row of
every session.

---

## 3. THE LAWS — the four standing rules, carried verbatim as CLAUDE.md requires

**R1 — PROVENANCE AT THE MOMENT OF PROPOSING.** State the basis for any
field, parameter, threshold or figure in the same breath as the figure
itself: **primary source cited**, OR **"derived from data"** with the data
named, OR **"chosen a priori"** with the reasoning. **Never blank.** A number
whose basis arrives later is a number nobody can check at the moment it is
used to decide something. *(Ruled by Hussain, 2026-08-05.)*

**R2 — CLOSE WHEN THE EVIDENCE IS COMPLETE.** Propose the close in the same
response the evidence completes — not in a later summary. Every closed item
carries a **dated disposition**. **Check the record for an existing
disposition before raising a ruling; if one exists, do not re-ask.**
*(Ruled by Hussain, 2026-08-05.)*

**R3 — BUILD THE GAP, NOT THE CHECK.** Applies whenever the system is found
to lack a mechanism it should have, **however the gap was found** — a scenario
failure, a reading of the code, a measurement, a review. The route is the
same; the trigger is not part of it. **Name the gap before starting**: what is
missing, and what the system does today in its absence. A build that cannot
name the gap it closes is a change, not a fix. **Build what the gap needs, not
the narrowest thing that turns a check green.** Where a scenario found the
gap, its expected behaviour is evidence of what the mechanism is *for*; it is
not the specification of the mechanism. The test: **state what the mechanism
does that the check does not require.** If there is nothing, the build is
scoped to the check and the gap is still open. **Re-scoring does not gate the
build** — once the mechanism is built and its own tests pass, work continues.
**Re-scoring gates the STAGE**: every scenario bearing on a mechanism built
during a stage is re-scored before that stage is declared finished, and the
result recorded whichever way it goes. A mechanism built and never re-scored
is an assertion that the gap is closed, not evidence of it. **Where a build
does not move the verdict, that is the finding** — the gap was misidentified
or is larger than the build. Record it rather than building again on the same
reading. **Nothing about the check may be changed to accommodate the build.**
Not the scenario, not the threshold, not the criterion. Where the check
appears wrong, that is §46.3's repair route or §51's amendment route, each
with its own evidence and its own ruling, and **never taken in the same act
as a build.** *(Ruled by Hussain, 2026-08-11.)*

**R4 — ROUTE BEFORE DECLARING BROKEN.** THE ROUTING — read in order, stop at
the step that answers: 1 our own cached data, before any literature · 2 the
failing thing's OWN docstring · 3 the provenance AND ITS SCOPE · 4 who
CONSUMES the value · 5 the store that records what actually happened · 6 the
ledger · 7 only then external research. THE THREE CLAUSES: (a) a
contradiction between two owners IS the finding, not a question about which
owner is right; (b) silence is not an explanation — the steps returning
nothing is a defect claim SURVIVING, not one answered; (c) **a declared gap
explains the ABSENCE of a measurement, NEVER THE VALUE of one.** THE FORM: **A
DEFECT CLAIM IS MALFORMED WITHOUT ITS FILE AND ITS QUOTE**, in the same breath
as the claim. THE HONEST LIMIT: the routing was validated on the alarms that
produced it, which cannot prove it; its real test is the next false alarm,
and the measure is whether that addendum can name which step was skipped.
*(Routing and clauses ratified by Hussain, 2026-09-25; addendum 408 carries
the authorised text, 414 the transcription.)*

**R-24 — TWO-WAY RATCHETS AND TRIANGULATION ACROSS THE WHOLE BUILD** (Hussain,
2026-10-03, addendum 549): every gate declares a RED plant and a GREEN twin on
the same path, on fixed and fresh seeds; a fix reads what else moved; every
verdict stands on three independent legs with an Agreement line, and a
disagreement between the legs is the finding.

**The rest of the standing rules** (CLAUDE.md, in force): never regress a
passing test; a pass count cannot detect a deleted test — record collected
and passed, edit tests by function identity; never touch `legend/`;
`artifacts/`, the ledger, `STRATEGY_HISTORY.md` and `CLAUDE.md` are
append-only — strike and date, never rewrite; never read the wall clock
inside a decision path; never introduce unseeded randomness; no strategy
work that outruns its evidence; **governance decisions aren't yours** — a
blank ruling bracket on a HALT-class act means HALT; never log credentials;
the vault is reference and the repo is code and evidence; never import from
`meridian-reference/`; AMOS is Sharia-SCREENED, never "compliant".

---

## 4. THE TRAPS THIS ESTATE HAS ALREADY PAID FOR

- **Another session works in the same tree.** Never `git stash` (it reset 59
  live stores once). Stage by explicit path, never by glob or grep. Never
  blanket-replace in a shared file. Check the addendum number at the last
  instant before writing; never renumber by strike.
- **Two processes appending to one file tear and lose rows** (CL-100): health
  stores write through `adaptive_apex/governance/locked_append.py`; use it for
  anything you append to.
- **Staging HEAD plus your own slice drops other sessions' addenda** (CL-103):
  stage the ledger WHOLE, after proving the disk is a superset of HEAD.
- **A commit chain whose checks are outside the `&&` commits past red**
  (e9eec58); **`grep -c` exits 1 on a zero count**, so it cannot be a gate.
- **Heredocs mangle `\n`, backslashes and backticks** — write patch text to a
  `.py` file or use the Edit tool.
- **The daemons are python processes in the Services session** — never
  taskkill by image; kill by PID and check `daemon_manager` after.
- **An elevated scheduled ensure restarts any daemon whose import closure you
  edit**, invisibly.
- **Exit codes lie for some gates** — read the gate's own words ("RED (plant
  seen)").

---

## 5. WHEN TO STOP, AND WHERE THINGS GO

- A row whose fix is a HALT class (§2 step 5) → parked with its evidence for
  the SITTING; the sitting presents at most K items, irreversible first.
- A ruling you need → research it to the ruling line and self-resolve it
  PROVISIONALLY only if it is inside the interval, marked as such, listed for
  confirm (R2: check for an existing disposition first).
- Before every build, check your context; if it will not hold the whole row
  through step 17, write a handover in this file's form and stop at a row
  boundary — never mid-row.

Your work is measured by the checker, not by you: rows closed WITH proof,
`HC.fixloop.claimed` staying GREEN, `HC.fixloop.untaken` staying GREEN, and the
human-found share falling. Nothing else.
