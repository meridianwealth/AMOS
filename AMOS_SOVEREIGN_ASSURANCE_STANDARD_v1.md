# AMOS Sovereign End-to-End Assurance Standard — v1.0 rev 2, estate edition (SAS)

**Status: RATIFIED by Hussain 2026-09-10 (ledger addendum 251).** (Drafted
2026-09-10, addendum 249; **rev 2 same day, addendum 250**, after the
web benchmark — ISO/IEC 15026, GSN/SACM, Assurance 2.0,
Littlewood–Wright, DO-178C, UL 4600, NASA IV&V — and the vault
cross-check against ARCH-06 v1.6 and every decision record, both run
BEFORE any ratification). **A RECONSTRUCTION**: estate provenance, not
original provenance (H47); the content is the ratified rulings H46–H65
plus the v9 posture decisions, all built and pinned. R-002 discipline:
sections point; ruling text wins; constants verified against live code
and pinned by `tests/test_standards_reconstruction.py`.

## Precedence, citation, and glossary (added rev 2)

- **Precedence:** ARCH-06 v1.6 governs the estate; THIS document governs
  the assurance estate's standard of proof only, beneath it; where
  wording differs, the ARCH-06 clause / ledger ruling wins; standing
  estate rulings win conflicts until Hussain rules otherwise (ARCH-06
  §29: no competing governance authority).
- **Citation form:** sections here are cited **SAS-§NN**, never bare
  `§NN` (bare numbers mean ARCH-06 — SAS-§12 and ARCH-06 §12 would
  otherwise collide inside a single sentence of this very document).
- **Glossary, disambiguating three loaded words (web benchmark):**
  **criticality bands** is the precise name for M0–M4 (15026-3's
  integrity levels); "materiality" is kept as the ruled H50 name but
  NEVER carries its finance/audit sense here — in a trading estate that
  collision is live, so state the band, not the word, in any document a
  regulator might read. **VERIFIED** as a truth level means
  independently confirmed against reality (not IEEE
  verification-vs-validation's spec-conformance sense). **Closure
  record** is the precise name for what H59 calls a certificate — it is
  self-issued estate evidence, not third-party certification.

---

## SAS-§0 — The top claim (added rev 2; the web benchmark's largest finding)

The estate rejected the overall NUMBER; practice replaces it with an
overall ARGUMENT, not with nothing (ISO 15026's assurance-case apex).
The kernel's standing top claim, which §§2–15 exist to argue:

> **"Every verdict the assurance kernel publishes is evidence-grounded
> at a stated truth level, honestly bounded (UNMEASURED where
> unmeasured), independently challengeable, and reversible — so the
> estate's operators can trust its words at the authority ceilings
> ARCH-06 §12/§28 set, without any overall score."**

How the sections compose into the argument: §§2–5 make claims
WELL-FORMED (truth level, status, non-event class, unknown object);
§6 scales EVIDENCE WEIGHT to stakes; §§7–8 make conclusions SURVIVE
CHALLENGE; §§9–10 make fixes PROVE THEMSELVES and closures REVERSIBLE;
§11 makes the kernel's own speed and honesty MEASURED; §§12–13 make its
BLIND SPOTS EXPLICIT; §§14–15 bound what it may CLAIM and DO. Validity
conditions: the estate's suite green, the drift pins green, and the
ARCH-06 environment/stage ceilings in force. This claim is itself held
at truth level FUNCTIONING (planted worlds pass), deliberately not
higher — its EFFECTIVE grade accrues from the TTC ledger (SAS-§11).

## SAS-§1 — Layer model and residence

Four placement layers: `BODY, BODY_BRAIN, ASSURANCE_KERNEL, SHADOW`;
ratified with membership tests and the residence-not-usage modularity
clause (addendum 239); rows derive nightly. **Reconciliation with
ARCH-06 §10's SEVEN functional layers (vault cross-check finding):
the two models answer different questions — §10 stacks FUNCTIONS
(layer 6 "Assurance and Learning" includes improvement and
retirement); the four-layer map assigns RESIDENCE (the kernel is
forbidden to edit). No conflict in force: improvement/retirement ACTS
are governance/Body-Brain acts that the kernel may only propose
(H38a), exactly as COMP-012's actions route through owners. A one-line
anchor in ARCH-06 §10 naming the placement map is an open vault item.**
*(Owned by: the one-pager; `coverage_closure.py LAYERS`.)*

## SAS-§2 — Truth hierarchy (H46)

Eleven levels, `DECLARED → VERIFIED_AND_CHALLENGED`, each promotion
carrying its level's evidence ticket; violations travel the GROUNDED
halt path; the inventory derives the axis capped at CONNECTED.
*(`vocabulary.py`.)*

## SAS-§3 — Claim status (H47)

Eleven statuses; absent evidence says UNKNOWN; incomplete
PARTIALLY_DETERMINED; conflicting CONTRADICTED; VERIFIED without
evidence is malformed. *(`vocabulary.py`.)*

## SAS-§4 — Non-events (H48)

`CANT / DIDNT / WASNT_ALLOWED / UNKNOWN`; veto wins; UNKNOWN never
scores as failure without a NAMED rule — four-way corroborated by
ARCH-06 §15/§18/§39. *(`vocabulary.py`.)*

## SAS-§5 — Unknown objects (H49)

Twelve fields; no next-best-test = malformed; SKIPs upgrade.
*(`vocabulary.py`.)*

## SAS-§6 — Criticality bands and evidence legs (H50–H51)

Bands M0–M4; M4 categorical-only (five ruled classes); mapping on
factors, never the severity product. Evidence legs (the literature's
"multi-legged arguments" — quorum is the ruled H51 name): M0/M1 one leg
+ reversibility; M2 two materially independent; M3 three including
adversarial; M4 three + explicit authority + TESTED rollback or named
containment. Independence TESTED on six fingerprint axes; blank axes
conservatively shared; full verification remains the floor.
**Rev 2 reconciliations (vault cross-check):** (a) ARCH-06 §16's
"perspectives and lenses do not vote" stands — legs gate a finding's
ACTION-WORTHINESS, they never out-vote verification or decide truth;
(b) ARCH-06 §21's signal-correlation test governs MARKET-evidence
independence and this section's fingerprints govern CONFIRMATION-PATH
independence — two predicates, two tests; a confirmation set built on
market evidence must pass BOTH; (c) band edges stay provisional until
the named act: **quorum_calibration, from measured finding streams —
that sim/measurement act is the de-provisionalization trigger** (web
benchmark gap 6). *(`materiality.py`.)*

## SAS-§7 — Diagnosis (H52–H53)

Ranking: bands gate the set; score = causal_prior × evidence_quality
(an evidence PRODUCT, not a tunable weighted blend — the no-weights
rule refuses free parameters, not multiplication); VoI-per-cost
tie-break; irreversible-probe veto inside ties. Sim-validated, figures
quoted only with their bundle. Escalations carry the eleven-field human
package — the estate's one ask template. Causal grading on six evidence
kinds; correlation never sets a root cause; falsification line
mandatory; unfalsifiable marked. *(`diagnostics.py`.)*

## SAS-§8 — Challenge (H54–H55)

Three-loop confirmation; disagreement objects, never forced consensus;
the judge challenges on an INDEPENDENT path (fingerprint-disjoint;
disconfirmation may not ride a shared path); no proposer is sole
verifier of its own material change (DO-178C with-independence shape;
partially discharges DR01's solo-operation problem and is worth citing
there). Sim-validated: power exactly zero at full overlap.
*(`adversarial_judge.py`.)*

## SAS-§9 — Remediation proof obligations (H56–H58)

Eight counterfactual lines at M2+, prediction-scored at close; rollback
records TESTED-with-receipt or M2+ legs unsatisfiable; learning
revocation with the full sequence; irrevocable learners are findings;
REVOCABLE column on the report cards. *(`remediation_v9.py`,
`learning_health.py`.)*

## SAS-§10 — Closure records (H59)

Nine terminal states; the closure record (internally "certificate")
carries ten fields today and **gains two by this standard (SPEC LEADS
CODE, the estate's own pattern — grade E until the landing act):
`argument` (why THIS evidence warrants THIS closure — 15026's inference
justification) and `assumptions` (first-class, enumerated). At M2+ the
argument line must also state evidence APPROPRIATENESS (the confidence-
argument line: is this evidence the right KIND for this claim). A
standing DEFEATER register joins the honesty surfaces: known-but-
unrefuted doubts against a closed claim are enumerated and explicitly
accepted as residual, never summarized away (Assurance 2.0's
eliminative discipline). **LANDED 2026-09-11 (the v10 build act,
addendum 252): the `argument` and `assumptions` fields are live on the
closure record, M2+ closures without the argument line are FALSE-CLOSED
in code, and the defeater register is live on the honesty surface —
spec led code by one day, exactly as this section declared.**
Reopen triggers (five, reusing ratified conventions
by name) are event-driven; **periodic revalidation of closed records
beyond event triggers is an OPEN ITEM** (dynamic-safety-case practice;
locator freshness and matured re-scoring cover parts of it today).
FALSE-CLOSED stands as ruled. *(`remediation_v9.py`.)*

## SAS-§11 — Temporal intelligence (H60)

TTC ledger with reader-enforced floors P50/N≥10, P80/N≥25, P95/N≥100.
**Rev 2 honesty note (vault cross-check vs Disposition-46-7 and §39
T10): these N are NOMINAL counts of findings from ONE estate, one
codebase, one operator — the clustered case the estate's EFFECTIVE
ruling exists for. Until a deflation basis for TTC samples is ruled
(the quorum_calibration act), every reported percentile carries
"clustering unadjusted" beside it, and the floors are understood as
floors on nominal N — stated here so the ruled EFFECTIVE discipline is
honoured by disclosure until it can be honoured by deflation.**
Prediction registration + Brier + timing error; open predictions
visible; foresight only from trending measured signals.
*(`temporal.py`.)*

## SAS-§12 — Architecture honesty (H61–H63)

Blind-spot register; observability ledger; complexity-debt ledger with
symmetric over-simplification; external-discovery penalty with standing
ratio. **Rev 2 (web benchmark, NASA IV&V shape): the kernel currently
audits itself — assurance-of-assurance surfaces are self-generated.
A periodic ORGANIZATIONALLY-DISJOINT audit of the kernel (external
reviewer, other machine, or at minimum a session with no authorship of
the audited acts) at M3+ cadence is added as a standing OWNER ASK —
only Hussain can arrange true independence.** *(`honesty.py`.)*

## SAS-§13 — Coverage closure (H64–H65)

NINETEEN miss causes (V-appendix D3) over the ACS-§57 traces; veto
causes route to WASNT_ALLOWED; per-API eight-way status; six ownership
questions; crossing metadata; the unified ask template. *(`coverage_
closure.py`.)*

## SAS-§14 — Scorecards (posture, ruled)

The original's 13-dimension /100 scorecards and SYSTEM SCORE: **carried
as the record of the override, not as content** (rev 2 fixes rev 1's
"adopted-but-nonexistent" wording) — words on top, per-domain
percentages reporting-only, no overall number **on any assurance
reporting surface** (scope clause: ARCH-06 §46.5's ratified aggregate
GATE criterion is a gate, not an assurance report, and is untouched).
*(Ruling 1/H19/H44.)*

## SAS-§15 — Autonomy (posture; rev 2 rewording — the cross-check's sharpest finding)

Level-1 autonomous correction is scoped to EXACTLY the H38b shadow set
(3 consecutive to earn readiness, 6 to re-earn, 28-day phase, D/R only,
severity-capped, counterfactual-scored), and the ratified A3 mapping
(addenda 240, 246) fixes the CEILING of what graduation could ever
unlock — **it does not confer A3.** Wording made vault-conformant:
graduation REPORTS readiness (`ready_for_graduation_ruling`);
`live_authority` is structurally False; any live grant is a FUTURE GATE
ACT under ARCH-06 §12's conferral discipline, subject to §28-D5's
environment ceilings (LOCAL/DEV → A1, SHADOW/PAPER → A2, A3 only at
MICRO_LIVE+), §14/REQ-009's no-self-promotion rule, and D7's
no-application discipline. The code has always said this
("Nothing here EVER applies"); rev 1's prose overstated it; the vault
half of the mapping (an ARCH-06 anchor note) is an OPEN ITEM carried to
the ask list. *(`remediation_controller.py`.)*

---

## Verification appendix

- **D3** — miss causes: nineteen in code, not the nominal sixteen;
  deliberate; code wins.
- **D4** — M4's legs count three (like M3); its extra weight is
  authority + tested rollback, recorded against the natural misreading.
- **Rev 2 changes on the two review passes (all BEFORE ratification):**
  added SAS-§0 (top claim + composition), precedence/citation/glossary
  block, §1 seven-vs-four layer reconciliation, §6 vote/correlation
  reconciliations + de-provisionalization trigger, §7 product-vs-
  weights note, §10 argument/assumptions/appropriateness/defeater
  obligations (spec-leads-code, landing act named) + revalidation open
  item, §11 clustering disclosure per the EFFECTIVE ruling, §12
  external-audit ask, §14 wording + scope clause, §15 vault-conformant
  rewording, fixed the ACS-§54 cross-reference. All other constants
  matched live code (see the pin test).

## Ratification

Ratifying this document: (1) closes R1b for the Sovereign standard;
(2) settles the rename referent (the kernel is the ratified LAYER; the
package keeps its name); (3) supersedes nothing; ARCH-06 v1.6 stays
senior. **Travelling open items:** the §51-route vault anchors (layer
map in §10, A3 mapping note in §12/§28); the SAS-§10 field landing act;
the SAS-§12 external-audit arrangement; sectiongraph and
governance-register visibility (with ACS, same acts).

**Ratification line (Hussain):** ratified in session — "ratified", 2026-09-10, after both review passes (rev 2) · recorded: MILESTONE_LEDGER.md addendum 251.
