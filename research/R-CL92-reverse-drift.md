# R-CL92 — code that contradicts a ruling WITHOUT citing it, and behaviour against a ruled section (F20 / I51's two open parts)

Session A8, worktree wt-A8, 2026-11-19. RESEARCH, in progress; nothing claimed.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, CL-92: *"code whose constant or
behaviour CONTRADICTS a ruled section is seen by no lens"*, and its fold note: *"NOT reached, and named on
I51: a constant contradicting a ruling WITHOUT citing it, and BEHAVIOUR contradicting a ruled section."*
Step 2, the lens's own docstring (`adaptive_apex/health/cited_values.py`): *"It reads module-level
constants only, and only those whose comment cites an owner."* The absence is declared; clause (c): the
declaration places no bound on how much uncited drift exists. The claim survives.

## Check what exists (S3)

`tools/capability_inventory.py --check cited_values` (2026-11-19): `health/cited_values.py` (I51, the
cited direction), `scripts/mc_cited_values.py` (its gate). The ARCHITECTURE checker's governance
conformance checks orphan citations and that a binding ruling is cited by a TEST (enforcement points).
`governance/ruling_register.RULINGS` (116 rulings) has fields ruling_id, ratified_on, ratified_by, text,
basis, status, superseded_by, pending_reason, trigger_condition, text_provenance: **no field binds a
ruled figure to the code that carries it.**

## Own measurement (drill step 10) — derived from data: the live tree's code and `RULINGS`, 2026-11-19

- `cited_values.scan(<live tree>)`: 183 constant–owner pairs: AGREE 54, SILENT 52, UNRESOLVED 69,
  UNBACKED 7, CONDITIONAL 1.
- In-force rulings: 109. Rulings whose text holds a number token: 45. **Of those, 37 are cited by NO
  constant**, so a constant contradicting them is invisible to the lens by construction.
- Hand-read of the 37 (dates, addendum, section, row and option numbers stripped): most numbers are
  list numbering ("option (1)", "Break-test 3", "Section 5"). The REAL ruled figures with no citing
  constant are about seven: R-EST-10 `MIN_DIAGONAL = 0.80`; R-EST-11 `MIN_SD_RATIO = 1.5`; R-REG-2
  effective-N floor 80; R-REG-3 ICC ceiling 0.4000; R-COV-9 round-trip cost 160.0 bps (80 per side);
  R-COV-12 0.10; R-TB-1 (60, to be read).
- Rulings that NAME a constant with its value: **3** (R-EST-10, R-EST-11, R-KILL-4 `ALPHA 0.05`).
  Matching the name over module constants of `adaptive_apex/` and `scripts/`: R-EST-10 and R-EST-11
  AGREE at `research/regime_fit.py:89` and `:107`; R-KILL-4 AGREES at three sites and "DIFFERS" at
  `series/series_clock.py:131` (`ALPHA = 0.001`), which is a different alpha that shares the name: a
  false hit. **Name-matching is both rare (3 of ~7 real figures) and false-hit prone.**

## Differential (drill step 4)

- **D1, a search problem:** scan every constant whose value is NEAR a ruled figure, or whose name shares
  words with the ruling's text. Against: the name collision above, and a value equality says nothing
  about meaning (0.05 is everywhere).
- **D2, a missing binding:** the register carries figures as prose and no record says which constant
  implements which ruled figure, so the reverse direction has nothing to read. For: the measurement
  (7 real unanchored figures; 3 named, one of them colliding).
- **D3, behaviour drift is a different object:** a ruled section that constrains BEHAVIOUR (not a
  number) needs an executable check, which is what a binding ruling's enforcement test is (the
  ARCHITECTURE checker already checks that one exists). The open part is whether that test still
  asserts the ruled behaviour, which is the CL-812 aimed-plant question asked of enforcement tests.

Working reading: D2 for the constant part, D3 for the behaviour part. To be tested before any build.

## Next (owed before the build)

Gap and Classification; Pre-mortem; graded research (provenance and traceability matrices, e.g.
requirements-to-code tracing literature, with one source arguing the other way); reconciliation; a
pre-registration; plants. A binding table is a NEW record that names which code carries a RULED figure:
whether a session may draft it, and who signs each binding, may be a governance question (S10) and is
checked against the ledger before it is asked.

## Research, graded (drill step 8) — FIRST PASS, depth stated

Read depth: NOT re-read this session. Each row is from prior knowledge of the paper and must be read in
full text before the build leans on it (the 2026-11-19 lesson: an A row read at abstract depth was sent
back).

| Grade | Source | Finding (as known, to be verified) | Bearing |
|---|---|---|---|
| A | Gotel & Finkelstein (1994), "An analysis of the requirements traceability problem", ICRE '94 | most trace failures are pre-requirements-specification: the link from the source to the artefact was never recorded | D2: the register never recorded which code carries a ruled figure |
| A | Cleland-Huang, Gotel, Huffman Hayes, Mäder & Zisman (2014), "Software traceability: trends and future directions", FOSE '14 | trace links decay unless maintained as part of change; "ubiquitous" tracing is a goal, not a state | a binding table must be checked both ways nightly, or it rots like the docstring CL-824 fixed |
| A — **argues the other way** | Antoniol, Canfora, Casazza, De Lucia & Merlo (2002), "Recovering traceability links between code and documentation", IEEE TSE 28(10) | information-retrieval methods RECOVER links without declared bindings, with usable precision/recall | D1 (search) is not hopeless; but its errors are of the series_clock.ALPHA kind measured above, so recovered links need a reader |

## Agreement (draft)

**Agreement:** the code (cited_values reads the cited direction only), the vault (I51 names the
uncited direction open) and the measurement agree that uncited contradiction is invisible today. They
DISAGREE on the cure: the traceability literature splits between declared links (Gotel 1994) and
recovered links (Antoniol 2002), and the measurement (3 named, 1 colliding) favours declared links for
the ~7 real figures. Not settled until the sources are read in full.

## Research, second pass (2026-11-19, research leg; SUPERSEDES the first pass's grades)

*Dated correction, 2026-11-19 (A8):* the first-pass table above graded three papers A from prior
knowledge. The research leg could NOT reach their full text (PDFs unrenderable on this machine; the
TSE abstract is null on Semantic Scholar), so none is graded A: the three A grades in the first-pass table
above are WITHDRAWN (left as written, superseded by this table). No quote from them is verbatim.

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| E | Gotel & Finkelstein (1994), ICRE, doi 10.1109/ICRE.1994.292398 | abstract (paraphrase) | 100+ practitioners: most trace problems are PRE-specification (where a requirement came from) | a ruling's figure-to-code link is that kind; not leaned on until read |
| C | Cleland-Huang et al. (2014), FOSE, doi 10.1145/2593882.2593891 | abstract | an invited roadmap: tracing is ad hoc and after the fact; IR is the main recovery route | context only |
| — | Antoniol et al. (2002), TSE 28(10) | NOT REACHED | precision and recall UNSOURCED | not used |
| B (light review; sells nothing) — **argues against recovery** | Zhao et al., in "Grand Challenges of Traceability: The Next Ten Years" (2017), arXiv:1710.03129 | full text (first 100k of 153k chars) | verbatim: "acceptable recall levels above 90% can often only be achieved at extremely low levels of precision" | recovery by name/text at small N yields false links, as series_clock.ALPHA did |
| B (same volume) | Rahimi & Cleland-Huang, same volume | full text | verbatim: "the quality of existing trace links ... can dramatically degrade over time as the system evolves" | a declared table must be re-verified nightly in both directions |
| B (single study, venue unconfirmed) | Florez, Moreno, Zhang, Wei & Marcus, arXiv:2107.04720, data-constraint implementations in Java | full text (first 100k of 119k chars) | 187 constraints in 8 systems; 71 of 159 (44%) enforced in more than one statement | one ruled figure may live at several sites: a binding is one-to-MANY |
| B (single study) | Mills, Escobar-Avila & Haiduc, arXiv:1807.06684 | full text | link-repair classifier: precision 74.70%, recall 76.00% over 32,616 candidates | a repaired link is wrong ~1 time in 4: at ~7 figures, not a grader |
| C, worth pre-registering (E) | Schlathölter, "ReqToCode", arXiv:2603.13999 (2026) | abstract | requirement ids embedded in code, checked at build time | the declared-table design; E: test whether a declared table catches a contradiction name-matching misses |

No source measures number-to-number agreement between a ruling and code, or a register of this size
(searched; the leg's query list is in its report). At ~7 figures one false link is ~14% of the set.

**Agreement:** the measurement (3 named, 1 colliding) and the only full-text sources (Zhao 2017 on
precision at high recall; Rahimi & Cleland-Huang on decay; Florez 2021 on one-to-many) agree on a
DECLARED, one-to-many binding of ruled figure to code sites, verified both ways nightly, over
recovered links. They disagree with nothing measured; the A-grade literature that would decide it was
not reachable, so the design rests on B and our own measurement, and says so.

## Sites, measured (2026-11-20, A8; derived from data: this tree at ff02173d and `RULINGS`)

Where each real ruled figure lives, found by reading (grep on module constants, then each site's own line):

| Ruling | Ruled figure, in the ruling's words | Site(s) that carry it | By the ruling's own name? |
|---|---|---|---|
| R-EST-10 | "MIN_DIAGONAL = 0.80" | `adaptive_apex/research/regime_fit.py` `MIN_DIAGONAL = 0.80` | yes |
| R-EST-11 | "MIN_SD_RATIO = 1.5" | `adaptive_apex/research/regime_fit.py` `MIN_SD_RATIO = 1.5` | yes |
| R-REG-2 | "The effective-N floor stands at 80" | `adaptive_apex/scenarios/gate_review.py` `MIN_EFFECTIVE_N = 80` AND `adaptive_apex/scenarios/gate_scorer.py` `MIN_EFFECTIVE_N = 80` | no name in the ruling; TWO sites |
| R-REG-3 | "The ICC ceiling is pinned at 0.4000" | `adaptive_apex/scenarios/gate_review.py` `PLANNING_ICC = 0.40` | no |
| R-COV-9 | "the round-trip cost basis is 160.0 bps" | `config/system.yaml` `round_trip_cost_bps: 160.0` | no |
| R-COV-12 | "total variation >= 0.10" | `adaptive_apex/runtime/regime_events.py` `TOTAL_VARIATION_THRESHOLD = 0.10` | no |
| R-KILL-4 | "ALPHA = 0.05 ... block length 5.0 periods; 10,000 resamples; seed 20260821" | `adaptive_apex/research/hansen_spa.py` `KC4_SIGNIFICANCE_LEVEL = 0.05`, `KC4_BLOCK_LENGTH = 5.0`, `KC4_RESAMPLES = 10_000`, `KC4_SEED = 20260821` | NO: the ruling says ALPHA, the code says KC4_SIGNIFICANCE_LEVEL |

- **Name-matching finds the wrong sites and misses the right one for R-KILL-4.** Module constants named
  `ALPHA` exist at `research/forward_edge_check.py:101`, `research/sesoi.py:95`, `testing/containment.py:98`
  (0.05, other tests' levels) and `series/series_clock.py:131` (0.001); KC4's own level is under another
  name. Of the 7 rulings, 2 are found by name, 1 is found wrongly, 4 are not found at all.
- One figure in two sites (R-REG-2), four figures under one ruling (R-KILL-4): the binding is many-to-many
  in small numbers, as Florez et al. measured (44% of constraints in more than one statement).
- R-TB-1's "60" is an example in the ruling's prose (a spacing with no unit), not a ruled figure: no binding.
- Seen while reading, NOT yet routed (R4): `regime_events.py`'s comment over `TOTAL_VARIATION_THRESHOLD`
  reads *"PROPOSED 2026-08-13, awaiting ratification"* while R-COV-12 (2026-08-14) calls the 0.10 criterion
  *"EVT-013's ratified criterion"*. Two owners disagree on whether it is ratified; to be routed before any
  claim, and named here so it is not lost.

## Gap (R3)

**Missing:** no record says which code carries a RULED figure, so nothing can compare the two unless the
code's own comment cites the ruling. **Today, in its absence:** `cited_values` reads 183 constant-owner
pairs and is silent on the 37 number-bearing rulings no constant cites; a change of
`KC4_SIGNIFICANCE_LEVEL` to 0.10, or of one of the two `MIN_EFFECTIVE_N`, would be seen by no lens (the
tests that pin some of them pin the code's value against itself, not against the ruling's text).

**What the mechanism does that the check does not require.** The check is "a constant that contradicts a
ruling without citing it is named". The mechanism (a) binds each ruled figure to EVERY site that carries
it, so two sites of one figure cannot drift apart silently; (b) reads the binding in BOTH directions
nightly: the ruling must be in force and its text must still state the figure in the quoted words (a
re-ruled or superseded figure turns the binding stale), and each site must exist and hold it; (c) reports
its own coverage: how many in-force rulings carry a number token and have no binding, so a new ruled
figure nobody bound is counted, never invisible; (d) refuses a binding whose quote is not in the ruling's
text, so the table cannot be extended by assertion.

## Classification (drill step 6)

Not a HALT class. A health lens in SHADOW that reads code and the register and writes a receipt: no money,
venue, universe or compliance; no amendment; no append-only rewrite; no external send. **No new number in a
decision path:** every figure in the table is quoted from an in-force ruling and compared for equality; the
lens changes none. The table itself is a NEW RECORD of trace links, and whether engineering may declare a
link is checked against the ledger (2026-11-20: no addendum rules on a figure-to-code binding; the
`cited_values` addendum, ledger line 71525, built the cited direction with no ruling). A link is a
checkable fact (the ruling's quote, the site's value), not a decision, so it is self-resolved under
Hussain's 2026-10-05 word on health-checker upgrades and goes to the sitting as provisional **R-CL92-1**:
"engineering declares the bindings; each carries the ruling's own words; the lens stays in shadow until the
detector gate adopts it".

## Pre-mortem (drill step 7)

Assume this failed in a month:
1. A ruling is re-ruled with a new figure, the code follows, the binding is not updated and the lens reads
   RED on correct code. That is the lens working (the table is stale); the receipt names the binding and
   both values. Mitigation: direction (b) names WHICH side moved.
2. A bound constant is renamed and the lens reads "site missing" nightly until someone edits the table.
   Accepted: a rename of a ruled constant is rare and the alarm is cheap to check (Wickens 2009's reading in
   R-CL824: a checkable flag is cheap).
3. The table rots because nobody adds new rulings' figures. Mitigation: (c), the unbound count, with the
   ruling ids named when the count RISES against the last receipt.
4. The lens duplicates `cited_values`. Checked: that lens starts from the code's comment and asks whether
   the owner states the value; this one starts from the ruling. A pair both see is reported by both under
   different questions; no code is shared except the constant reader, which is reused.
5. A site holds the figure in another unit (0.4000 against 0.40; 160.0 bps against 0.016). Mitigation:
   equality is numeric with the binding stating the site's unit scale explicitly; no tolerance is invented.

## Reconciliation (drill step 9)

- **Code:** `cited_values` reads the cited direction; seven ruled figures live at eleven sites, nine of them
  with no citation the lens can read.
- **Vault:** I51 names the uncited direction and the behaviour part OPEN; CL-92's row.
- **Research:** declared links over recovered ones at this size (Zhao 2017, Rahimi & Cleland-Huang, Florez
  2021, all B, full text), and our own measurement (name-matching: 2 right, 1 wrong, 4 missed of 7).

**Where they disagree, and why:** an unbuilt intent. The register was built to hold what was ruled, the
lens to hold what code says about its owner, and nothing was built to hold the link from the first to the
second.

## The behaviour part (D3) — scoped, not built here

A ruled section that constrains BEHAVIOUR has no figure to bind. What exists: the ARCHITECTURE checker's
enforcement-gap check (a binding ruling must be cited by a test). What is open is whether that test still
ASSERTS the ruled behaviour, which is a plant question: break the behaviour in a copy and see the citing
test fail. That is the aimed-plant mechanism of CL-812 asked of enforcement tests, and it is sized by the
number of binding rulings (to be measured), not by this lens. It is carried as CL-92's remaining part and
is NOT claimed closed by the constant lens.

## Simulation leg (drill step 13) and pre-registration (2026-11-20, A8; before any code)

No figure, threshold or policy moves, so no mc_ gate is owed for a threshold. What is owed is the E row of
the second-pass table: does a DECLARED table catch a contradiction that name-matching misses, without
alarming on the name collision? Pre-registered here, before the lens is written:

- **Arms.** D = the declared table (the seven rulings above, eleven sites). N = name-matching (a module
  constant whose name appears in a ruling's text with a value; the baseline measured above).
- **Plants, on a temporary copy of the eleven site files (never the live tree):** for each of the eleven
  sites, change the value (multiply by 2). **Twins:** (t1) the untouched copy; (t2) change
  `series/series_clock.py` `ALPHA` (a same-named constant that is NOT KC4's level); (t3) re-format a value
  without changing it (0.80 to 0.8, 10_000 to 10000).
- **Pass, chosen a priori:** D names 11 of 11 plants, each by its own binding and no other; D is silent on
  t1, t2 and t3. N is run on the same plants and its hits and false hits are REPORTED beside D's, never
  graded. Anything less than 11 / 0 for D is a FAIL and the lens is not wired.
- **Register direction:** three more plants on a copy of the register rows: a bound ruling marked
  superseded; a bound ruling's text with its figure changed; a binding whose quote is absent from the text.
  D names each. Twin: an unbound ruling edited: silent.
- No seed: the plant set is the whole population (11 sites, 3 register plants), not a sample.
- The run is a test file (plants and twins as test nodes), committed with the lens; its counts go in the
  note's Build section. N per cell is 1 by construction and is stated as such: this proves the mechanism on
  these eleven sites, and says nothing about ruled figures nobody has bound.

**Agreement:** the code (no lens reads from the ruling), the vault (I51 open on exactly this) and the
research with our measurement (declared links; name-matching wrong or silent on 5 of 7) agree on a declared,
many-to-many, both-ways binding in shadow. They DISAGREE on nothing measured; the behaviour part is agreed
to be a different object and stays open.

## Build (2026-11-20, session A8; pre-registration 1d2f5434; claim at 03df9020)

`adaptive_apex/health/ruled_figures.py` (new): `BINDINGS` (7 rulings, 10 figures, 11 sites), `check` (both
directions), `unbound`, `receipt_from`, `ruled_figures_receipt`. Wired at step 6t-b of
`scripts/run_health_checker.py`, registered in `detector_changes.CHANGES` (born in SHADOW: no unseen
instance yet), named in `amos_health_checker_v10.yaml`'s closure section.

**Result of the pre-registered plants (`tests/test_cl92_ruled_figures.py`, 25 nodes, 25 passed):**
- D, the declared table: **11 of 11** site plants named, each by its own binding and no other; silent on
  t1 (untouched), t2 (`series_clock.ALPHA` changed) and t3 (0.80 as 0.8, 10_000 as 10000). PASS.
- Register direction: a superseded bound ruling, a re-ruled figure and a quote that is not the ruling's
  words are each named; an unbound ruling that changes is silent. PASS.
- N, name-matching, REPORTED and not graded: it sees 2 of the 11 plants (the two sites R-EST-10 and
  R-EST-11 name) and raises a false hit on all 11 runs (the constants called ALPHA that are not KC4's).
- Beyond the registration: a removed or renamed site reads SITE_MISSING (never agreeing), and the two sites
  of R-REG-2 cannot drift apart silently.

Live read, 2026-11-20, this tree: GREEN, *"11 of 11 bound sites hold their ruled figure, over 10 ruled
figure(s) of 7 ruling(s); 39 in-force ruling(s) carry a number and have NO binding (reported, not graded)"*.
The 39 is the coarse reader's count (it over-counts by design; the hand-read of 2026-11-19 found about
seven real figures among 37).

**Limits, stated.** N per cell is 1: the mechanism is proven on these eleven sites and on nothing unbound.
The binding to R-COV-12's 0.10 binds a figure that ruling STATES; whether the criterion itself is ratified
is disputed between owners and is logged as its own fault. Behaviour against a ruled section is not read.

**Provisional R-CL92-1 (self-resolved; health-checker upgrades need no ruling, Hussain 2026-10-05):**
engineering declares the bindings, each quoting the ruling's own words; the question stays in shadow until
the detector gate adopts it. Break test: the plants above, and the name-matching arm's 2 of 11 with 11
false hits.
