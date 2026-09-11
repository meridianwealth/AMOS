# AMOS Architectural Control Standard — v1.0 rev 2, estate edition (ACS)

**Status: RATIFIED by Hussain 2026-09-10 (ledger addendum 251).** (Drafted
2026-09-10, addendum 249; **rev 2 same day, addendum 250**, after two
review passes ran BEFORE any ratification: a web benchmark against
ISO/IEC 15026, GSN/SACM, DO-178C, IEC 61508, UL 4600 and NASA IV&V
practice, and a vault cross-check against all 51 ARCH-06 sections and
every decision record). **A RECONSTRUCTION** of the never-held "Master
Architectural Control Standard v2.1": estate provenance, not original
provenance (H47). The R-002 discipline governs — sections point at the
rulings and modules that own their content; the ruling text wins any
wording difference. Constants verified against live code and pinned by
`tests/test_standards_reconstruction.py`.

## Precedence and citation rules (added rev 2 — the cross-check's top structural findings)

- **Precedence:** ARCH-06 v1.6 governs the estate; THIS document governs
  the assurance estate's architectural control only, beneath it. Where
  wording here differs from an ARCH-06 clause or a ledger ruling, the
  ARCH-06 clause / ledger ruling wins (the R-TB fold-back amendment's
  own pattern). Standing estate rulings win conflicts until Hussain
  rules otherwise. This clause exists because ARCH-06 §29 commands "no
  duplicate source of truth or competing governance authority."
- **Citation form:** sections of THIS document are cited **ACS-§NN**,
  never bare `§NN` — bare section numbers in this estate mean ARCH-06
  (CLAUDE.md's §43 note stays true). The concordance below maps every
  legacy token (`v2.1 §NN`, and the bare `sNN` tokens inside
  `amos_health_checker_v9.yaml`) to its ACS section; legacy citations
  therefore resolve and no code changes. The collision this rule
  prevents already fired twice in this estate (addendum 243 C4; the
  §26/§27 divergence in V5 below).
- **Identifier hygiene:** gap classes are written **GC-0..GC-12** when
  ambiguity is possible (ARCH-06 §43's governance gates own bare
  G0–G8); this document's verification findings are numbered **V1..**
  (the vault's D1–D7 are ratified decisions and keep that namespace).

---

## The concordance — every legacy citation, reconstructed

One row per cited legacy number. "v9" = `amos_health_checker_v9.yaml`.

| Legacy | ACS | Content (verified against live code) | Owned by |
|---|---|---|---|
| §2, §3, §4, §10 (via §§2–10) | ACS-§2 | **Capability assessment mandate**: the eighth checker grades whether the right architecture exists — necessity, sufficiency, ownership, placement, overlap, duplication, connection. | H34; `health/capability.py` |
| §5 | ACS-§5 | **Lifecycle statuses.** Original declared FIFTEEN; the estate holds EIGHT (`current, proposed, shadow, deprecated, missing, required, optional, experimental`), seven UNHELD by dated note. Divergence V1. | H35; `capability.py LIFECYCLE_STATUSES` |
| §6 | ACS-§6 | **Per-component sufficiency test** (necessary? sufficient for its requirement?). *Not ARCH-06 §6 (architectural principles).* | H34; `question_bank.py` |
| §7 | ACS-§7 | **Gap classes GC-0..GC-12** (13). *Not ARCH-06 §43's gates G0–G8 — different vocabulary, overlapping tokens; write GC- where ambiguous.* | H35; `finding.py GAP_CLASSES` |
| §8 | ACS-§8 | **Overlap resolution** — five choices: `merge / separate / redefine / route / retain-with-boundary` (v9:1396). *Not ARCH-06 §8 (Rejected/Deferred) — the token that caused addendum 243 C4.* | H36; v9 master |
| §9 | ACS-§9 | **Independent-assurance duplication protection** — assurance re-implementations are explicitly protected from the duplication rule (v9:1398). | H36; v9 master |
| §10 | ACS-§10 | **Ownership rule**: one primary owner per material function; zero or 2+ owners is a GC-5 finding from MEASURED lineage. *Reconciliation note: ARCH-06 §11's capability map assigns some capabilities 2–3 COMPONENTS — component-sharing is not function-ownership; where a single FUNCTION genuinely has two owners, ACS-§10 flags it and ARCH-06 §6's one-owner-per-concept clause agrees.* | H35; `capability.py ownership_pass` |
| §14, §15, §16 (ss14–16) | ACS-§14 | **Component necessity assessment** (MetaBrain, Remediation Engine): `NOT-CURRENTLY-REQUIRED` / `FUNCTIONAL-GAP`, exact missing functions, never "build X". **Constraint added rev 2 (V4): ARCH-06 §8 records MetaBrain as REJECTED (concentrates authority) and §51.7 closes the list to a recorded exclusion — so a FUNCTIONAL-GAP status on MetaBrain is an OWNER ASK for a §51 amendment, never a re-entry; the checker reports, the governance route decides.** | H43; `capability.py` |
| §16 | ACS-§16 | **SHADOW-first entry**: a justified new component enters shadow (observe, analyse, propose) before authority (v9:1528). | H43; v9 master |
| §18 | ACS-§18 | **Minimum-information principle** — a component reads only what its function requires; violations are KNOWLEDGE BOUNDARY findings (AMBER, GC-3) (v9:1482). *Not ARCH-06 §18 (edge validation / pre-registration — an M14 load-bearing section).* | H40; `interface_questions.py` |
| §19 | ACS-§19 | **The nine interface-sufficiency questions** per material joint (v9:1479, enumerated). | H40; `interface_questions.py NINE_QUESTIONS` |
| §20 | ACS-§20 | **Boundary test** — undeclared reads / information-sufficiency gaps (AMBER, GC-3) (v9:1482). | H40 |
| §§24–25, §29 (via §§24–29) | ACS-§24 | **Capability change-control frame** around the gates below. | H36 |
| §26 | ACS-§26 | **Proposed-component test** — the necessity screen H43 cites (v9:1524). | H43 |
| §27 | ACS-§27 | **The creation gate** — nine mandatory non-blank answers (`gap_proven, existing_insufficient, composition_insufficient, configuration_insufficient, interface_change_insufficient, minimum_capability, authority, tests, rollback`) (v9:1390). **V5: rev 1 folded this into §26 and declared §27 uncited — the sources disagree (fold-in block says §26; v9 master hangs the nine answers on s27). Resolved by the v9 master (the governing spec); recorded here instead of smoothed.** | H36; `capability.py CreationGateAnswers` |
| §28 | ACS-§28 | **Retirement** (the quarterly question). *Not ARCH-06 §28 (D5 environment authority ceilings).* | H36 |
| §30 | ACS-§30 | **Preferred sequence** before any new build: existing → composition → interface → configuration → small extension → new capability → architectural change (v9:1393). | H36; v9 master |
| §§35–36 | ACS-§35 | **Known-opportunity ground truth** (operator-supplied list, never self-scraped) and coverage reporting. *Not ARCH-06 §35 (the run-record contract).* | H37; `opportunity_replay.py` |
| §36 | ACS-§36 | **Strategy coverage** surface (v9:1408). | H37 |
| §37 | ACS-§37 | **Gate integrity.** No gate weakened to generate trades; no floor lowered by a checker or to make a result pass. **Rev 2 precision (V6): "evidence parameters remain outside every envelope" means no TUNABLE evidence threshold sits where an envelope actor could relax it — ARCH-06 §12's mandated `evidence state` envelope FIELD records state and is untouched by this clause.** | H44/H45; `gate_measurement.py` |
| §40, §41 | ACS-§40 | **Escalation levels 3–4**: level 3 = architectural review (GC-7/9/10); level 4 = meta-capability analysis (GC-12). **Rev 2 (web benchmark): level-4 findings are addressed to HUSSAIN, outside the estate machine — meta-capability absence is the class self-assessment cannot see.** | H41; `learning_health.py` |
| §43 | ACS-§43 | **Predictive signal set** (`dependency_growth, interface_complexity, unverified_components, knowledge_gaps`), measuring mode. ***Maximum-collision warning: bare §43 in this estate means ARCH-06 governance gates (G6-2 = the formal definition of edge). Always write ACS-§43.*** | H42; `predictive_signals.py` |
| §44 | ACS-§44 | **Remediation-load trigger** → level 3. *Not ARCH-06 §44 (risk register R-001..R-015).* | H41 |
| §47 | ACS-§47 | **Overall assurance percentage — REJECTED**; carried as the record of the override, not as content. **Scope (V7): the rejection governs assurance reporting surfaces; ARCH-06 §46.5's ratified aggregate gate criterion (suite pass-rate lower bound) is a GATE criterion outside this scope and untouched.** | Ruling 1/H19/H44 |
| §48 | ACS-§48 | **Capability matrix** — a projection rebuilt each run, carrying the SAS-§2 existence axis. | H35/H46; `capability.py write_matrix` |
| §49 | ACS-§49 | **Decision taxonomy** — 13 choices + `what/why/how/next_test`; bare "review required" malformed. | H43; `finding.py` |
| §52, §53 | ACS-§52 | **Degraded mode** — a missing capability never aborts the assurance run; the limitation is stated in plain words and the run continues (v9:1544). | H44; `full_assurance.py guarded()` |
| §54 | ACS-§54 | **Closure state machine** — eleven states, no skips, evidence per transition, fresh-seed re-probe at close; v9's certificates layer on top (SAS-§10). *(Rev 2 fixes rev 1's broken cross-reference to "Sovereign §11".)* | H38a/H39; `remediation_controller.py CHAIN` |
| §56 | ACS-§56 | **Acceptance matrix** — twenty planted cases mapped to real pytest nodes; this document is now the named referent for the `S56_UNCONFIRMED` markers. | H44; `full_assurance.py` |
| §57 | ACS-§57 | **Opportunity pipeline** — ten stages, quantified state per transition, `passed=None` is UNMEASURED never a pass. | H37; `opportunity_replay.py STAGES` |

## Sections not reconstructable

Legacy §1, §11–§13, §17, §§21–23, §25 (beyond the frame line), §§29,
§§31–34, §§38–39, §42, §§45–46, §§50–51, §55: no estate artifact cites
them (rev 2 re-verified this list against every `sNN`/`§NN` token in the
v9 master and the fold-in block — rev 1's list was WRONG about nine
sections, which is finding V3 and the reason the citation-resolution
pin now exists). Not invented here; if the original surfaces, uncited
sections join by their own ratification act.

## Verification appendix — findings V1..V7 (rev 2; numbered V to avoid the vault's D1–D7 decision namespace)

- **V1** — §5: fifteen declared, eight held (dated UNHELD note; addendum 219). Code wins.
- **V2** — §47 rejected; carried as override record with the rev-2 scope clause.
- **V3** — rev 1's "never cited" list falsely omitted §8, §9, §18, §19, §20, §27, §30, §§52–53 — all cited in the v9 master, five carrying live checker semantics. Corrected rev 2; pinned by the citation-resolution test so it cannot regress.
- **V4** — MetaBrain: ARCH-06 §8 REJECT + §51.7 closed-list constraint added to ACS-§14.
- **V5** — creation gate §26 vs §27 source divergence, recorded in ACS-§27.
- **V6** — ACS-§37 wording vs ARCH-06 §12's `evidence state` envelope field, reconciled.
- **V7** — "no overall number" scoped to assurance surfaces vs ARCH-06 §46.5's gate criterion.
- All constant counts matched live code (see the pin test for the full list).

## Ratification

Ratifying this document: (1) closes R1b for the Control Standard —
every legacy citation extracted from the estate's artifacts resolves in
the concordance (now PINNED by test, not asserted); (2) gives the §56
markers a real referent; (3) supersedes nothing — every ruling retains
its own authority, ARCH-06 v1.6 remains senior per the precedence
clause. **Open items travelling with ratification, not blockers:** the
vault knows neither standard yet (a §51-route anchor note in ARCH-06 is
its own act); `tools/sectiongraph.py` reads only the vault (extending it
to these documents is its own act); `config/governance_register.yaml`
gains an `adaptive_apex/health` row citing this document (same act as
ratification).

**Ratification line (Hussain):** ratified in session — "ratified", 2026-09-10, after both review passes (rev 2) · recorded: MILESTONE_LEDGER.md addendum 251.
