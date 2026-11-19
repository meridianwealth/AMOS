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
