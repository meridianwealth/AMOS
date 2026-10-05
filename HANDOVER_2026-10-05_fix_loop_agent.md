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

## 2. THE DRILL — every row, every step, in order, each leaving an artefact

A step without its artefact did not happen. The artefacts are what the
checker, the pins and the sitting read; your summary is not.

| # | Step | The artefact that proves it |
|---|---|---|
| 1 | **TAKE** the row | `$py scripts/fix_loop.py take <ROW>` |
| 2 | **ROUTE** the defect claim through R4's seven steps, in order, before calling anything broken | the claim, with its FILE and QUOTE, in your working notes; which step answered |
| 3 | **CHECK WHAT EXISTS** | `$py tools/capability_inventory.py --check <term>` for every noun in the fix; a Glob by newest mtime before any absence claim |
| 4 | **NAME THE GAP** (R3): what is missing, and what the system does today in its absence | the first paragraph of the research note |
| 5 | **CLASSIFY** against the delegation interval | if the fix touches money, a venue order, the universe or compliance, an architecture or ruling amendment, an append-only rewrite, an external send, or puts a NEW NUMBER into a decision path: **STOP — park the row for the sitting** with the evidence; do not build it |
| 6 | **RESEARCH**, graded | `research/R-<ROW>-<slug>.md`: primary sources first; **A** peer-reviewed and replicated · **B** practitioner-measured, self-published (say what they sell) · **C** marketing or anecdote · **E** worth pre-registering. **At least one source that argues the other way.** Decide on A; let B shape; never lean on C |
| 7 | **RECONCILE** code, vault and research | the note's reconciliation section: what runs (code), what was intended and ruled (vault), what is known to work (research); where two disagree, WHY (stale document, unbuilt intent, an overturned assumption) |
| 8 | **MEASURE ON OUR STORES** | the note's own-measurement leg — the words "measured on this tree" or "derived from data", with the store named |
| 9 | **PLANT FIRST** | a RED plant test (the fault) and a GREEN twin test (the same path, healthy) written BEFORE the fix; run the plant on HEAD and see it fail |
| 10 | **SIMULATE** where a figure, threshold or policy is involved | `scripts/mc_<slug>.py` with an `R24 = {...}` literal; its plants go RED, its healthy run green, on a FIXED seed AND a FRESH one (the run day); then check the simulation does not MISS a scenario the research covered |
| 11 | **BREAK-TEST BEFORE ADOPTING** | in the note: reused holdout · hindsight labels · small N per cell · uncounted trials · cost differences · a settled ruling it re-opens · an existing module it duplicates. Fix what breaks; **drop the fix if it cannot be made honest** |
| 12 | **TRIANGULATE** | the note's `**Agreement:**` line — where the three legs (graded source, own measurement, simulation) agree, and **where they disagree, because the disagreement is the finding**. `tests/test_r24_proposal_legs.py` reads it |
| 13 | **BUILD THE GAP, NOT THE CHECK** (R3) | the change; state what the mechanism does that the check does not require — if nothing, the build is scoped to the check and the gap is still open |
| 14 | **PROVE** | `$py scripts/fix_loop.py prove <ROW> --plant <node> --twin <node>` (it RUNS both); `scripts/fix_blast.py` (nothing else moved); the FULL suite, collected and passed recorded before and after; the only delta is your tests |
| 15 | **RECORD** | an addendum (append with the locked helper; one number, checked at write time) with `RULINGS:` and `FILES.` seams; `$py tools/verify_citations.py` PASS; the register row's Status and Verified-by cells; `$py tools/register_order.py --write` |
| 16 | **COMMIT** | explicit paths only; the ledger staged WHOLE after proving the working tree is a line-for-line superset of HEAD (CL-103); every check INSIDE the `&&` chain before `git commit` |
| 17 | **LINK** | `$py scripts/fix_loop.py record <ROW> --commit <sha> --addendum <N>` |
| 18 | **WATCH, DON'T CLOSE** | the checker closes after 3 GREEN nights. `HC.fixloop.claimed` AMBER on your row means your proof was wrong — reopen your research at step 2, never argue with the detector |
| 19 | **LEARN** | if a HUMAN found the fault, propose a benchmark planter class for it (`adaptive_apex/health/benchmark.py`) so the next one is found by the checker; if your own work needed a correction, write in the addendum WHICH STEP of this drill or of R4 was skipped |

A row parked at step 5 or dropped at step 11 is a correct outcome, recorded as
such. A row built with a step missing is not.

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
