# R-CL1043: a build resting on a self-resolved ruling can land without a READY four-step note

F272 / CL-1043, session A15, worktree wt-A15, 2026-12-03. An engineering row with no ruling owed (vault
`05-build/open-items.md`, CL-1043, cell "no"). Handed by amos-assistant at Hussain's "yes do it now".
Hussain, 2026-12-03, as the row quotes him: *"How are builders able to solv the rulings and build on it
without going throughthe four step method?"*

## Route (R4)

**The claim:** a build resting on a self-resolved ruling reading (R-CLn-k, PROVISIONAL) lands with no check
that its four-step note reads READY.

- **File and quote:** `tools/fold_claim.py` at 076131f6, the only readiness check on the claim route:
  `if blocking and a.provisional:` followed by `PB.admit(...)`. `blocking` is non-empty only for a row
  whose Needs-a-ruling cell asks Hussain, so `--provisional NOTE` on a 'no' row was IGNORED without a
  word (the plant `test_p1_plant_...` shows a NOT READY note CLAIMED at 076131f6).
- **And:** `adaptive_apex/governance/handoff_check.py` at 076131f6 never calls `ask_readiness`. Its
  docstring names six checks (R, B, T, A, L, H), and none reads a note's readiness. `tools/assignments.py`
  `_ask_readiness` prints the verdict at the report, and its own docstring says *"It refuses nothing"*.
- **Step that answered:** 2, the failing things' own docstrings. `provisional_build.py`: *"the claim tool
  is fixed FIRST so that a provisional build may start only once its four-step note reads READY"*. That
  covers ruling-HELD clusters only. Steps 4 and 5 confirm it: the consumer is the claim route alone, and the
  claims ledger holds 37 provisional rows among 4,609, all on held rows. Clause (a) does not apply, and the
  owners agree on scope. The gap is that nothing owns the 'no' row's self-resolved reading.

## Differential

1. **The cell is wrong.** The rows should read OWED, so the existing gate would fire. Evidence against:
   the rows are engineering rows. The builder SOLVES the reading under 2026-12-01's direction (memory
   "A ruling never parks a build"), and a cell that asks Hussain would park them, which that direction
   forbids. The cell is right, and the gate keys on the wrong thing.
2. **The gate keys on the cell, not on what the build cites** (taken). Evidence: the seven builds the row
   names each took an ordinary claim. The measurement below finds 24 of 69 addenda since 1480 declaring
   self-resolved readings, none checked.
3. **The check is read once.** Readiness at the claim is a time-of-check. CL-914's note read READY at the
   claim and NOT READY after its results landed. This is a second gap, separable from 2: the plant
   `test_p2_plant_a_claim_note_that_decayed...` holds 2 fixed and fails on 3.

Separating evidence: 2 and 3 fail on different worlds. The gate's P1 (cell-keyed) is wrong on 21.5% of
worlds and P2 (once-at-claim) on 6%, each with the other fixed.

## Gap (R3)

**Missing:** a check keyed on WHAT THE BUILD DECLARES IT RESTS ON. That means the self-resolved reading
named in its addendum's RULINGS or its hand-off's PROVISIONALS, or the note on its provisional claim row,
read at the close against HEAD.

**Today:** readiness is read only for an OWED row, and only at the claim. A 'no' row's self-resolved reading
lands, hands off and closes with no readiness read. The report prints it, refusing nothing.

**What the mechanism does that the check does not require:** it re-reads the claim-row notes at the close (a
note that decays is caught, which the row's first clause does not ask). It names which id lacks which note.
It fails closed when the claims ledger is unreadable. It exempts a ruling Hussain gave ("RULED by Hussain"),
so it does not demand four steps of his own word.

## Classification

Not money, a venue order, the universe or compliance; no §51 or §46.3 amendment; no append-only rewrite;
no external send; no new number. A first draft carried a cut-over date (`SELF_RESOLVED_FROM`), a judgement
about which past builds go unjudged that would itself have needed four steps: it was DROPPED. The leg runs
where the hand is OPEN (the pre-check and the close, the act it guards), and a CLOSED hand's nightly
re-verify does not re-apply it, so no past close is reopened. Consequence, stated: closes QUEUED today are
judged by it, so the measured failures below whose clusters are still queued may come back RED to their
builders (the row's own ask: "handoff_check and the close re-read readiness"). Within the delegation
interval; nothing self-resolved.

## Pre-mortem

Assume this failed in a month. Why?
- **Restatements pay a tax.** An addendum that only repeats "R-CL588-1 stays PROVISIONAL" must cite the
  note. Measured: 2 of 24 (1513, 1534). The cost is one path in the addendum, and the failure line says
  which.
- **The cue reads a negation as a declaration.** "nothing self-resolved here" names no id, so it owes
  nothing. An id in a negated clause would be read; none was seen in 69 addenda.
- **A builder writes no RULINGS cue and claims ordinarily.** Then nothing is declared, and the build stands
  as an engineering build. The claim tool now tells every ordinary claim the route, and the addendum
  seam reader (`alerts.rulings`) still raises an undeclared provisional to the sitting. This is the named
  limit: a reading nobody declares is not seen by this gate.
- **The close reads a note at HEAD that a peer later edits.** That is the point: the verdict is the
  note's NOW.

## Research (graded)

Research leg run 2026-12-03 (subagent; every source fetched in that run, quoted from full text).

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | MITRE CWE-367, TOCTOU, https://cwe.mitre.org/data/definitions/367.html (A: standard taxonomy, sells nothing) | *"The product checks the state of a resource before using that resource, but the resource's state can change between the check and the use in a way that invalidates the results of the check."* and *"Recheck the resource after the use call to verify that the action was taken appropriately."* | gap 3: read once at the claim; remedy: re-check at use |
| A | SEI CERT C FIO45-C, https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/input-output-fio/fio45-c (A: standard, sells nothing) | *"This check and subsequent open is performed without creating a race window."* | bind the check to the act it guards (the close) |
| A | Saltzer & Schroeder 1975, Proc. IEEE 63(9), https://www.cs.virginia.edu/~evans/cs551/saltzer/ (A: classic, sells nothing) | *"Every access to every object must be checked for authority."*; *"proposals to gain performance by remembering the result of an authority check be examined skeptically."*; *"Base access decisions on permission rather than exclusion."* | gap 3 (remembering the claim's verdict) and gap 2 (grant on shown permission, not on a cell's exclusion) |
| A | same paper, economy of mechanism and psychological acceptability | *"Keep the design as simple and small as possible."* | against over-gating: one leg inside check A, not a new check |
| C | Manheim & Garrabrant, arXiv:1803.04585 (C: preprint, argued not measured, sells nothing) | *"Adversarial, where an agent with different goals than the regulator causes the collapse."* (Campbell's law quoted second-hand there, NOT USED as Campbell's own) | gap 2: a gate keyed on a field the gated party sets |
| B | DORA, "Streamlining change approval", https://dora.dev/capabilities/streamlining-change-approval/ (B: Google Cloud's programme; Google sells cloud and DevOps tooling) (ARGUES THE OTHER WAY) | *"no evidence was found to support the hypothesis that a more formal, external review process was associated with lower change fail rates."* | a heavier gate need not catch more; DORA recommends automated checks per change |

Not fetched (unreadable PDFs): Bishop & Dilger 1996, Wei & Pu 2005, Campbell 1979 (NOT USED). Not
reached: Ancker et al. 2017 on alert fatigue (cookie wall). No source gives a cost or catch rate for
re-checking a process precondition, so that is left to our own measurement.

## Reconciliation

- **Code:** the gate reads the register cell, at the claim, once.
- **Vault and ledger:** Hussain's direction (0766b79b) and the row: no ruling-based build without the four
  steps, whoever resolves it. The 2026-12-01 direction made builders resolve readings themselves, which
  moved the readings off OWED rows.
- **Research:** check at the use and grant on shown permission (A).

They disagree because of an unbuilt intent. The claim-gate was built (F247, 2026-11-20) before the
2026-12-01 direction moved the readings to 'no' rows, so the gate's key went stale. DORA's objection is to
external human approval boards. This is an automated check at an act that already runs (the close), in
line with what DORA recommends.

## Own measurement (measured on this tree, 2026-12-03)

The live ledger (`MILESTONE_LEDGER.md`, live root), addenda 1480 and later dated 2026-12-02 or 12-03 by
heading or git landing: 69 addenda. 24 declare self-resolved readings by the shipped
`self_resolved_ids`, and 6 would fail `readiness_owed` at HEAD:
- 1521 R-CL286-2 / R-CL797-1: note UNREADABLE, no step headings. This is the row's own measurement,
  reproduced.
- 1515 R-CL825-2: C1, results cite no pre-registration.
- 1500 R-CL987-1: note IN PROGRESS.
- 1488 R-CL920-1, 1513 R-CL987-1, 1534 R-CL588-1: no cited note carries the id (restatements or
  verify-and-close acts; 1488 is mine, F246). The close also reads the hand-off's sections, so some may
  pass there.

R-CL914-1 (1525) reads READY now; the row's NOT READY was cured since. The script is
`research/cl1043/measure.py` and its output `research/cl1043/measure.txt`. The reader `ruling_sentence` was
first tried and read "PROVISIONAL R-CL989-2" SILENT, because it reads raises put to Hussain. The cue is now
read directly.

## Simulation

**Simulation leg:** `scripts/mc_cl1043_four_step_enforcement.py`, on the shipped `self_resolved_ids` and
`readiness_owed` over generated addendum text, with the R24 literal in the script. It runs 600 worlds per
seed: cell OWED or not, a self-resolved id or not, a ruling of his or not, the note READY at the claim and
decaying before the close or not, cited or not, and claimed provisionally or not.
- **Fixed seed 1043 and fresh seed 20261203:** GREEN, C1 = 1.0 on both.
- **P1 CELL-KEYED (the code at 076131f6):** wrong on 21.5% and 22%, RED.
- **P2 ONCE-AT-CLAIM:** wrong on 6% and 7.17%, RED.
- **P3 ANY-MENTION** (his rulings demand notes too): wrong on 6.67% and 6.17%, RED.

The first run read C1 = 0.97. All 18 disagreements were one world: a note on the provisional claim row
(READY now) that the addendum did not cite. The shipped reading counts the claim row as a citation on the
record. The planted truth was corrected to say so, and the plants were given the same carrier rule. The
check was not changed to fit; recorded here as found.

Scenario check against the research: the time-of-check gap (CWE-367) is P2's world, the
permission-versus-exclusion gap (Saltzer & Schroeder) is P1's, and over-reach (DORA, economy) is P3's.
Not simulated: a reading nobody declares (the named limit).

## Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell:** nothing is fitted. The live measurement is the
  whole population of 69 addenda in the window, and is reported, not tuned against.
- **Uncounted trials:** one design. The two alternatives (cell-keyed, once-at-claim) are scored as plants,
  plus over-reach. The first gate run (C1 0.97) is counted above.
- **Cost differences:** one `ask_readiness` per cited note at the close, which runs git per note (seconds).
  The cheap pre-check (`--no-tests`) runs it too.
- **A settled ruling it re-opens:** none. 0766b79b's kept kinds and claim admission are unchanged, and
  `--provisional` on a held row takes the same path as before. 2026-12-01's direction (builders
  self-resolve) is kept, and this adds the READY note it always required.
- **An existing module it duplicates:** `ask_readiness` is reused, not copied. `provisional_build.admit`
  is reused for kept kinds. `alerts.rulings`'s `_clauses` and provisional cue are reused. Checked with
  `tools/capability_inventory.py --check readiness` (24 modules, read).

**Agreement:** the three legs agree that readiness must be read at the act it guards (the close) and keyed
on what the build cites. The A sources prescribe the re-check at use, the gate shows the cell-keyed and
once-at-claim rules wrong on 21.5% and 6% of worlds, and our ledger shows 6 of 24 declaring addenda
failing. Where they DISAGREE: DORA argues a heavier gate need not catch more. The answer is one leg in an
existing check, not a new approval step, and our own count, 3 of the 6 failures being restatements whose
cure is one cited path, is the cost DORA warns about, measured.

## Rulings

none yet; none needed (engineering row, no reading self-resolved: the cut-over date was dropped).

### Break test F272-FOUR-STEP-ENFORCEMENT-GAP#1
- attack the check's own claim :: `scripts/mc_cl1043_four_step_enforcement.py` (plant P3 ANY-MENTION: demanding notes of his own rulings is wrong on 6.67% and 6.17% of worlds, so the exemption is load-bearing)
- include files I did not write :: `research/cl1043/measure.py` (the shipped reader over 69 live addenda by other sessions: 24 declare, 6 fail)
- vary the world size :: NOT PERFORMED (600 worlds per seed only; the live 69 is the one other size)
- try the obvious fix and show it is wrong :: `research/R-CL1043-four-step-enforcement.md` Own measurement (the sitting's `ruling_sentence` read "PROVISIONAL R-CL989-2" SILENT, so reusing it misses every bare declaration)
- run it where I did not write the tests :: `py -3.14 -m pytest tests/test_f247_claim_route.py` (36 passed with this build's tests, after sync)
- reproduce on the unchanged code first :: 076131f6 (the plants run on that commit's code: 11 of 13 fail, the P1 plant CLAIMED a NOT READY note, the P2 plants passed check A)
- walk it on the AST, not on a string :: NOT PERFORMED (the reading is of ledger prose by design; no code is parsed)
