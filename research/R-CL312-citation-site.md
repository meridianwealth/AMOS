# R-CL312 — a citation has a SITE: the wired-reach checker reads where a token sits, not that it is there

*2026-10-19, F20-HEALTH-ESTATE, its one open row CL-312, session
adaptive-apex-oneclick-prod-2f (the session that logged the fault during F05).
Build: `adaptive_apex/health/spec_requirements.py`; plants
`tests/test_cl312_citation_site.py`; gate `scripts/mc_cl312_citation_site.py`;
record `artifacts/cl312_citation_site_2026-10-19/result.json`. Fault class K05
(two owners disagree: the closure walker's reach is an import, the citation
scan's reach was a token in text).*

## 0. Pre-registration (written before the second measurement; scratchpad `cl312_prereg.md`)

Fixed a priori:

1. A citation SITE in a `.py` file is a **reference** (an identifier the AST
   holds — Name, Attribute, def/class name, argument, keyword, import alias and
   dotted part — the file's own module stem, or a non-docstring string constant
   EXACTLY equal to the token, a key) or a **citation** (a docstring, a comment,
   or a string that merely contains the token). A file that does not parse is
   a citation throughout.
2. A name is **declared** when, anywhere under the code roots (`adaptive_apex`,
   `scripts`, `tools`; never `tests`), it is a module stem or a def/class name:
   the only things an import or a call can reach. An assignment target is
   data, not a declaration.
3. For a node or station: reached by a reference in the closure; or by a
   citation in the closure only when the name is NOT declared; `reach_basis`
   recorded as reference | citation | none. A declared name with only citation
   sites in the closure is not reached and lists them as `prose_in_closure`.
   Tests pin on the same rule.
4. Ruling rows keep the citation channel (a ruling id has no callable form),
   `reach_basis: citation`, stated. LIMIT.
5. Predictions: **P1** the two stations CL-312 was measured on stay TESTED;
   **P2** the twelve prose-named nodes both sessions listed stay MEASURED by
   citation; **P3** no ABSENT or WITHDRAWN row moves; **P4** at least one
   MEASURED node or station DROPS.

**Outcome:** P1, P2, P3 held. **P4 was refuted**: zero live grades move, because
F05 had already re-worded the two sentences that produced the fault. Recorded
as the finding it is (§10); the rule was not edited to make P4 hold.

## 1. Route (R4), the claim with its file and quote

**Claim:** `adaptive_apex/health/spec_requirements.py` `_needles` builds
`re.compile(r'(?<![A-Za-z0-9])' + name + r'(?![A-Za-z0-9])')` and
`scan_citations` runs `pat.search(text)` over the WHOLE file, keeping the first
match, so a station's bare name in a docstring is a `code_ref`, and `grade_all`
reads it as REACHED when that file's module is in the closure.

1. **Own data** — reproduced on the working tree at HEAD 77cabad (scratchpad
   `cl312_station1.py`): 141 requirements; of 42 node and station rows graded
   MEASURED, **11 rest on docstrings, comments or sentence strings alone**
   (no listed file has an identifier or key site). Ruling refs by site: 180
   docstring, 159 sentence-string, 53 comment, 52 key-string, 0 identifier (a
   ruling id cannot be one). prod-e0's independent run agreed (its
   `before_head.json`, same counts).
2. **The failing thing's own docstring** says *"docstrings and comments count
   as citations — PRESENT is a weak grade and says so"* — the weakness was
   declared for PRESENT and silently inherited by WIRED and MEASURED. And the
   estate's closure walker, `governance/import_closure.py`, already said why:
   *"never by grep: grep finds the word in a docstring and calls it an import."*
   **Clause (a): a contradiction between two owners IS the finding.**
3. **Provenance and scope** — I12 HC-WIRED-REACH (2026-10-02, addendum 506)
   narrowed WHICH files count (the closure) and never WHAT counts in a file.
   The vault row's own words: *"WIRED requires reach by call"* — the intent
   was reach by call; the build was reach by token.
4. **Consumers** — `full_assurance.py` reads `meta["line"]` and `meta["absent"]`;
   `fix_loop.py` reads the `CAP.G8.spec-req-` roster; `component_implementation.py`
   reads the PRESENT channel and already calls it WEAK. None reads WIRED or
   MEASURED as a number, so no decision path moved on the fault; what moved was
   a test (`test_the_two_stations_nothing_calls_no_longer_grade_wired`) and a
   session's prose.
5. **Store** — the receipt is `H35a.requirements`, written by the checker
   itself. **The row names `HC.wired_reach`; no such receipt exists** (grep of
   `adaptive_apex`, `scripts`, `tools` and the yaml masters: zero hits). Station
   1 restated the row's own name.
6. **Ledger** — addendum 781 §8 records both instances and the rewording;
   addendum 506 records I12.
7. External research — §6.

## 2. Check what exists

`tools/capability_inventory.py --check` on docstring (71 modules, none a site
classifier), tokenize, "site kind", citation_site, ast_symbols, identifier_sites:
no module classifies where a token sits. `import_closure.py` resolves imports by
AST and is reused unchanged (the closure); `r24_conformance.py` and
`gate_report.write_sites` read AST and tokens for their own questions, not this.
Newest-mtime glob of `adaptive_apex/health/` and `adaptive_apex/governance/`:
nothing newer touches citation sites.

## 3. Differential

| Candidate gap | Evidence that separates it | Verdict |
|---|---|---|
| The CLOSURE is too wide (a prose-heavy module is in it) | both instances were in modules the loop genuinely imports (`spawn.py`, `creation_route.py`) | refuted — the files were right, the sites were wrong |
| The NEEDLE is too loose (bare name, underscore-permissive boundary) | the token rule is the same for references and prose; tightening it would lose `run_spec_ensemble`-style references and change WHAT matches, which R3 forbids here | refuted — the question is WHERE, not WHAT |
| Pure AST reach: only identifiers and imports count anywhere | over-corrects: twelve prose-named nodes (`not_ready_remedy`, `family_conventions`, …) have NO code reference anywhere and would read unreached although the checker's own docstring invites their citation; prod-e0 found the same twelve | refuted as the whole rule; adopted for DECLARED names |
| Negation heuristics ("not wired", "does not") on prose | C-grade: a sentence can say anything; Potdar & Shihab's 62 patterns were read by hand | refuted |
| **Site kind by AST, declaration by stem or def, the citation channel kept for undeclared names and stated on the row** | the two instances stop reaching by rule (both names are module stems); the twelve prose nodes keep their channel and say so; the oracle in the gate is a four-line truth table | **adopted** |

## 4. Gap (R3)

**Missing:** any distinction, in the citation scan, between a token used by
code and a token mentioned in prose. **What the system did in its absence:**
graded a station MEASURED on a sentence saying it was not reached, and a
session re-worded two true sentences to keep a check green (addendum 781 §8).
**What the mechanism does that the check does not require:** every reached row
carries `reach_basis` and its reference and citation refs apart, so the twelve
MEASURED grades that rest on prose are visible for the first time
(`meta["citation_reached"]`); a declared name with prose in the closure is
LISTED (`prose_in_closure`, `meta["declared_prose_only_in_closure"]`) rather
than silently TESTED; the ruling channel's basis is stated on every ruling
row; and `meta["site_rule"]` says the rule in words a reader of the JSON sees.

## 5. Classification

Not money, not an order, not the universe or compliance, not a §51 or §46.3
act, not an append-only rewrite, not an external send, and no NEW NUMBER in a
decision path: no consumer reads WIRED/MEASURED as a figure (§1 step 4). A
health-checker upgrade under Hussain's standing permission of 2026-10-05
(build once research is break-tested, triangulated and simulated; do not stop
to ask). The fault row's own cell: Needs a ruling **no**. No ruling raised.

## 6. Research, graded (primary sources, quotes from source)

| Grade | Source | What it says, verbatim | Bears on |
|---|---|---|---|
| A | Salis, Sotiropoulos, Louridas, Spinellis & Mitropoulos 2021, ICSE, *PyCG* (arXiv 2103.00587, read in PDF) | *"Prior work uses a field-based approach that correlates attributes of the same name with a single global location without taking into account their namespace [14]. This leads to false positives."* §I | correlating by NAME alone is the known source of false edges; the text rule correlated a name in prose with a call |
| A, the other way | same, §IV.C | *"Depends shows high precision (98.7%) and low recall. The high precision of Depends can be attributed to its conservative nature."*; Pyan *"ignores such calls which in turn leads to a 7.6% recall"* | a purely structural reader buys precision with recall — which is what a pure-AST rule did on the twelve prose nodes. Shaped the build: the citation channel stays for names nothing declares |
| A | Antoniol, Canfora, Casazza, De Lucia & Merlo 2002, IEEE TSE 28(10) (abstract, OpenAlex; 968 citations) | *"A premise of our work is that programmers use meaningful names for program items … the analysis of these mnemonics can help to associate high-level concepts with program concepts"* | text matching IS a legitimate way to link a documented concept to code — the other way, from the field that owns the question; it is why an undeclared node's docstring citation is kept as its channel |
| A | Hayes, Dekhtyar & Sundaram 2006, IEEE TSE 32(1) (abstract, OpenAlex; 482 citations) | *"dynamic candidate link generation for the requirements tracing process … we implement analyst feedback in the tracing process"* | a text-recovered link is a CANDIDATE that an analyst vets; the checker had read a candidate as a verified link and graded on it |
| A | Marcus & Maletic 2003, ICSE (abstract, OpenAlex; 446 citations) | *"a low cost, highly flexible method to apply with regards to preprocessing and/or parsing of the source code"* | the other way again: text recovery needs no parsing. The price paid here is one AST parse per file; measured, the run got faster (37 s against about 80 s), because blobs replace whole-file regex scans |
| A | Potdar & Shihab 2014, ICSME (read in PDF) | *"developers knowingly commit code that is either incomplete, requires rework, produces errors, or is a temporary workaround"*; *"self-admitted technical debt exists in 2.4% - 31% of the files"*; Table II: *"// TODO this is such a hack it is silly"* | comments and docstrings routinely say what is NOT done; a reader that cannot tell a comment from a call reads a confession as a wiring |
| A | Strathern 1997, European Review 5(3), p. 308 (read in PDF) | *"When a measure becomes a target, it ceases to be a good measure."* | the measure (a token in a closure module) had become a target: a session edited prose to satisfy it |
| B | Vulture (jendrikseipp/vulture, MIT; open source, sells nothing) | *"Vulture uses the `ast` module to build abstract syntax trees for all given files."*; *"Due to Python's dynamic nature, static code analyzers like Vulture are likely to miss some dead code."*; *"code that is only called implicitly may be reported as unused."* | shaped one choice: an exact key string in code is a reference, because a name reached through a string is a real dynamic reach an AST reader would otherwise miss |
| E | — | **Pre-register:** of the declared names reached only by an EXACT KEY in a closure module, what share are vocabulary literals (a tuple of names) rather than a wiring? Measured today on `health/benchmark.py:821` (`"spec_ensemble"` in a FAULT_CLASS tuple, a module in no closure); the question is live the day such a module enters a closure | the permissive limit, bounded and named |

CITED AND NOT QUOTED: none. Antoniol's precision/recall figures were not
reached and are not claimed.

## 7. Reconciliation

- **Code (what runs):** reach was a token anywhere in a closure file's text.
  The closure walker beside it already refused that reading for imports.
- **Vault (what was ruled):** I12's row says *"WIRED requires reach by call"*;
  the checker's own docstring says a prose-named node is cited by its
  implementing module's docstring and that citation is designed. Both are
  right about different names: a call reaches what can be called; a prose
  name can only be cited.
- **Research (what is known):** name-based correlation gives false positives
  (PyCG); text-recovered links are candidates to be vetted (Hayes; Antoniol);
  conservative structural readers lose recall (Depends, Pyan); comments carry
  admitted absences (Potdar & Shihab).
- **Why they disagreed:** the vault's intent ("by call") was built as a
  narrower FILE set, not a narrower SITE set — unbuilt intent, not a stale
  document. The research resolves the remaining tension: structure where a
  structure exists (declared names), text where none does (prose names), and
  the basis stated on the row so the candidate is never read as verified.

## 8. Pre-mortem — "assume this failed in a month: why?"

- *A station was declared by a `def` in a one-off script and its closure
  docstring stopped reaching it, silently.* The row lists the prose sites and
  `declared` is True on it; the gate's I1 is the pin. Visible, not silent.
- *A vocabulary tuple in a reached module made a station WIRED.* The E item
  above; bounded to exact keys; the benchmark instance is named.
- *The underscore-permissive boundary makes `run_spec_ensemble` a reference
  to `spec_ensemble`.* True, and unchanged: it is the token rule of 2026-09-18
  (`T-R8_exchange_rates`), WHAT matches, not WHERE — R3 forbids changing it
  here. Named as a LIMIT.
- *The ruling channel still flips on prose.* It does, by design and stated on
  every ruling row; an id→code map is G12's finding, a governance act.
- *The oracle in the gate was wrong and the gate read GREEN.* It was, once:
  it read `declared` from the world's draw alone and missed that a planted
  `def` declares; the first run went RED on I3/I4 and the oracle was corrected
  to the pre-registered rule (§9). A plant stayed GREEN once too (§9).

## 9. Simulation and break-test (`scripts/mc_cl312_citation_site.py`)

Worlds: planted repositories, 4–9 names each, declared by a 0.6 draw, placed
in and out of a two-module closure by site kind (import, identifier, def,
exact key; docstring, comment, sentence), tested by reference, by prose or not.
The oracle is the §0 rule over the draws. Seeds 7 and 312 fixed, 20261019
fresh; 120 worlds each.

- **GREEN:** I1–I6 at 0 fails on 3 × 120 worlds (2,328 cells; 377 declared
  names with prose only in the closure; 247 reached by citation, every one
  undeclared; 1,100 by reference); the digest identical on a rerun of seed 7.
- **Plants, each RED on its own invariant:** `--plant-text-reach` (the rule
  before: I1, I4); `--plant-no-declared` (I1, I4); `--plant-first-match` (the
  old scan's shape, first site in file order: I2, I4); `--plant-contains-string`
  (I1, I3, I4, I5).
- **Two of the gate's own defects, found by running it:** (1) the oracle read
  a `def` outside the closure as not declaring — RED on I3/I4 on its first
  run, corrected; (2) the contains-string plant was UNFIREABLE as first
  written: a sentence string has whitespace and never reached the key blob the
  plant searched, so it stayed GREEN — the reader now keeps sentence strings
  as their own sub-kind and the plant goes RED. A plant that cannot fire is a
  false invariant.
- **Break-test checklist:** reused holdout — none (no fit); hindsight labels —
  the oracle is the pre-registered rule, not the checker's output; small N —
  2,328 cells over 360 worlds; uncounted trials — one rule, one redesign
  (the string sub-kind), both recorded; cost differences — none; a settled
  ruling re-opened — none (I12 stands, its intent now built); an existing
  module duplicated — none (the closure walker is reused, not copied).
- **Scenarios the research covered that the build does not:** dynamic reach
  through `getattr`/`eval` (PyCG §III) is not a site — a name reached only so
  reads as cited, not referenced. Named, not solved.

## 10. Measured on our stores (the real leg; derived from data, the tree at HEAD e49d264 + this build)

- 141 requirements; grades unchanged: ABSENT 9, MEASURED 118, PRESENT 6,
  TESTED 5, WITHDRAWN 3. **Grade moves against the text rule of before: 0.**
- Reach basis of the 118 MEASURED: node reference 21, node citation 11; station
  reference 9, station citation 1; ruling citation 76.
- `citation_reached` (12, all undeclared): `creation.node.family_conventions`,
  `forward_results`, `known_knowns_inventory`, `not_ready_remedy`,
  `regime_detect` (node and station), `prospecting.node.edge_family_buckets`,
  `edge_search_frontier`, `evidence_density_floor`,
  `performance_ranking_prohibition`, `universe_layer`,
  `testing.node.post_test_outcomes`.
- `declared_prose_only_in_closure`: empty today. Replanting either 2026-10-17
  sentence lists it and moves no grade (the plant tests).
- The two stations: TESTED, `reach_basis` none, declared True; their
  references are their own modules and `fit_arms.py:94`'s import, none in a
  closure; their tests reference them as identifiers.
- Declared names under the code roots: 9,628. Runtime of the report: 37 s
  (about 80 s before).

**Agreement:** the three legs agree that a token in text is a candidate link
and a reference in code is a verified one (research: PyCG, Hayes, Antoniol;
code: the closure walker's own rule; measurement: eleven MEASURED grades
rested on prose and every one of them is a prose-named node). They disagree on
what to do with a candidate: a purely structural rule (Depends, Pyan) would
drop the twelve prose nodes to unreached, and the vault's "by call" read alone
would too; the traceability literature keeps the candidate and vets it. The
build follows the literature where no structure exists and the structure where
it does, and the row says which — so our own measurement agrees with both: the
grades do not move, and what each grade stands on is now written down.

## 11. Leftovers

- the ruling channel reaches by prose and always will without an id→code map —
  `LIMIT — a ruling id has no callable form; G12 is the governance finding`
- an exact key string in a reached module is a reference even when it is a
  vocabulary literal — `LIMIT — the permissive direction, measured on
  health/benchmark.py:821 which is in no closure; the E item above`
- the token boundary admits an underscore, so `run_spec_ensemble` references
  `spec_ensemble` — `LIMIT — the token rule of 2026-09-18 (WHAT matches), not
  this build's (WHERE); unchanged by R3`
- a name reached only through getattr or eval reads as cited — `LIMIT — PyCG
  §III: dynamic constructs hinder any static analysis`
- the fault row names a receipt `HC.wired_reach` that does not exist; the
  receipt is `H35a.requirements` — `FIXED` in the row's fold note, not in code
