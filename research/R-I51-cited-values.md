# R-I51 — does the ruling a constant cites actually state its value? (the reverse lens)

*Research, break tests, simulation and build, 2026-10-05, under Hussain's
standing instruction for health-checker upgrades this session. Register row
`I51 HC-ARCH-DRIFT`: "a lens that lists 'two owners disagree on X' — the
ruled text and the code's constant/behaviour, both quoted, no presumption of
which is right — in SHADOW".*

## 1. Route — the claim, with its file and quote (R4)

The register row's claim: *"code that contradicts a ruled section or
threshold is seen by no lens"*. R4 step 1, our own data: the ARCHITECTURE
checker (`adaptive_apex/health/checkers/architecture.py`) mechanises
*"orphan citations: every R-FAM-N id cited in the health package must exist
in the register"* and *"enforcement points"* — EXISTENCE, never VALUE. Step
2, the owners' docstrings: the master's H-rules and the register's rulings
are text; nothing reads a module constant against them. The claim survives.

## 2. Gap

**Missing:** a check that the value a module says it took from an owner is
the value that owner states. **What runs today:** a module may write
"ruled", "reused", "nothing new is chosen" beside any number and cite any
owner; if the id exists, the estate is silent.

## 3. Differential

(a) Code values DIFFER from ruled values (a contradiction); (b) code claims
a ruled provenance the owner does not carry (an unbacked claim); (c) the code
cites an id that names a DIFFERENT ruling. Measured on the live tree: (a)
— 0 true of 8 first candidates (each was a unit, a floor or a misread
section); (b) — 6 true; (c) — 1 true, found by reading a (b) candidate. The
lens therefore grades (b) and (c), and (a) is stated as not reached (§10).

## 4. Pre-mortem

It failed in a month — why? (1) It alarmed on every comment that says
"ruled" and was ignored. (2) It read another document's "§23" as ARCH-06 and
called a correct value wrong. (3) It hid a real claim because the value
appeared somewhere else in a long owner text. Each is a break test (§8).

## 5. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Murphy, Notkin & Sullivan, *Software Reflexion Models*, IEEE TSE 27(4), 2001 | the intended model checked against the source model, divergences named — the ARCHITECTURE checker's own basis; this extends it from structure to cited values |
| A | Perry & Wolf, *Foundations for the Study of Software Architecture*, ACM SIGSOFT SEN 17(4), 1992 | architectural DRIFT (insensitivity to the architecture) and EROSION (violation of it) are distinct; an unbacked "ruled" claim is drift made invisible |
| A | Antoniol et al., IEEE TSE 2002; De Lucia et al., ACM TOSEM 2007 | identifier-based traceability recovers links with poor precision; a vetting step is required — the reason a claim must concern THIS constant's value before it is graded |
| A (contrary) | Cleland-Huang, Gotel, Huffman Hayes, Mäder & Zisman, *Software Traceability: Trends and Future Directions*, FOSE 2014 | automated trace checks stay unreliable; practice relies on human-vetted links. Applied: the lens names pairs for a person; it decides nothing, runs in shadow, and leaves prose numbers and inequalities unread rather than guessed |
| D | the live tree, 2026-10-05 | 86 cited constants: 45 AGREE, 6 UNBACKED, 31 SILENT, 4 UNRESOLVED; 7 titled citations, 1 MISNAMED |
| D | `scripts/mc_cited_values.py` | the rule against the naive form and the orphan check on generated modules |

## 6. Reconciliation

Code: the ARCHITECTURE checker grades existence and test coverage of rulings.
Vault: H18 asks for "reflexion-model sync spec↔code" and "orphan
citations"; R1 asks that every figure carry its basis at the moment of use.
Research: a reflexion model is exactly an intended-vs-actual comparison, and
link recovery needs vetting. They agree on what is missing; the reconciled
build is the reflexion model's DIVERGENT class applied to the provenance a
constant asserts, vetted by requiring the claim to be about that constant.

## 7. Classification

Inside the delegation interval: a nightly receipt in shadow. No code value is
changed; which owner is right is not decided. The findings it surfaced are
filed (CL-106) for their owners.

## 8. Break tests, in the order they bit

1. **The first form read every "ruled" as a claim**: 8 of 14 first flags
   were false — a possessive about another figure ("H2's 0.80" ninety words
   before 3,300), declared bases ("MEASURED", "Prior:", "above … floor of
   250"), a superseded id cited beside the agreeing one, a dated "Ruled by
   Hussain" quote for which the cited § is only context, and a value written
   as a word ("ONE"). Fixed by cause: the claim must stand within 100
   characters (a clause, **chosen a priori**) of THIS constant's value, or in
   its inline comment; a declared basis exempts; one agreeing owner backs it;
   a dated quote is checked against the ledger verbatim.
2. **A raw three-line window bled one constant's comment into the next**
   (LOW_CONFIDENCE inherited PERSISTENCE's "superseded"). Fixed: the comment
   block is the contiguous comment lines above the constant and its inline
   comment.
3. **"AMOS §23" was read as ARCH-06 §23.** Fixed: a § preceded by AMOS, ACS-,
   SAS-, a research path or "note" is another document (CLAUDE.md, 2026-09-10).
4. **Unit forms hid agreement**: 0.8 against "0.80", 0.015 against "1.5
   percentage points", 28 days against "4-week", 156 a year against "3 per
   week". The only conversions added are weeks→days and per-week→per-year,
   **chosen a priori** and listed in the module.
5. **The value rule could not see the worst finding.** R-EST-9's haircut
   declares "derived from data", so it reads SILENT — correctly — while the
   id names another ruling. A second, number-free check was added: a titled
   citation sharing no word with its ruling's text. **Its first form flagged
   two mid-sentence clauses** ("under R-CL-20, ZERO new trials"); fixed by
   requiring a heading's shape (the id opens its line).

**Checked before adopting:** no holdout; **hindsight, stated** — every rule
was shaped on the live tree's first flags, so the live reading is not
out-of-sample, which is why the change is registered with its prospective
check FAILED and runs in shadow; N stated (86 and 7, small); no uncounted
trial; no cost change; settled rulings — none re-opened, and none of the six
values is changed; duplicate module — none: it extends the ARCHITECTURE
checker's orphan check from existence to value and reads the register,
master and vault directly.

## 9. Simulation — `scripts/mc_cited_values.py` (R24; both plants RED)

200 modules × 12 cited constants, seed 20261005:

| reader | precision of UNBACKED | recall | flagged |
|---|---|---|---|
| **RULE (this build)** | **1.00** | **1.00** | 182 |
| NAIVE (the first form) | 0.27 | 1.00 | 688 |
| ORPHAN (what ran before) | — | **0.00** | 0 |

Without the confound forms the naive reader is as precise as the rule (plant
1 RED); with every claiming owner stating its value the rule flags nothing
(plant 2 RED).

## 10. Result on the estate, and what it does not reach

`HC.arch.cited_values`, nightly at step 6t, in SHADOW. **Six unbacked:**
`double_loop.py` AMBIGUITY_FLOOR 0.10 ("H19's threshold" — H19 states only a
measured 0.20); `closure_chain.py` and `gap_escalation.py` 28-day windows
("H33's window" — H33 states no window); `tablesim.py` MOVER_RATE 3 ("ruled
… H37 list rate" — H37 says the list is the owner's input, still awaited);
`deflated_sharpe.py` and `drawdown_limit.py` 0.95, each quoting R-CL-16 as
saying "the 95% confidence is the same level used for MinTRL and PSR" — a
clause the register's R-CL-16 text does not carry. **One misnamed:**
`regime_forecast.py` "R-EST-9 — THE CALIBRATION HAIRCUT. Ruled by Hussain,
2026-08-25" (ledger addendum 82), while the register's R-EST-9 is the
2026-08-14 statsmodels-oracle ruling — one id, two rulings, and the haircut
absent from the register. **Not reached:** a DIFFERENT value for the same
quantity (contradiction proper) — 0 true among the first candidates, and
reading it needs quantity matching this rule does not attempt; prose numbers
and inequalities in the owner.

**Agreement:** the three legs agree. The literature (A) frames the check as a
reflexion model's divergence and warns — contrary — that automated tracing
needs vetting; the measurement on the live tree finds six claims and one id
the owners do not support, every flag hand-checked true; the simulation
shows the vetted rule at precision 1.00 where the naive form manages 0.27
and the existence check sees nothing. **Where they disagree, the finding:**
the register row asked for contradictions, and the record shows almost none
— the drift that exists is in PROVENANCE, not in values, which the row's own
wording did not anticipate.
