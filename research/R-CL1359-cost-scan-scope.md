# R-CL1359 — section 39's T1 scan sees a cost rate named `cost`, and reads source, configuration, fixtures and notebooks

F310 `COST-SCAN-BLIND`, row **CL-1359** (K00:design), session A1, worktree
wt-A1, 2026-12-11. Row logged from audit depth R06 (session A4, W11.01),
measured 2026-12-10. Engineering, no ruling (the row's "Needs a ruling" cell:
`no`). Handed by amos-assistant from batch B-2026-12-11c.

## 1. Route (R4, the defect claim with its file and quote)

**The claim** (vault `05-build/open-items.md`, CL-1359): *"ARCH-06 section
39's T1 conformance test, the closing test for R-002, cannot see a cost rate
whose name uses the plain word `cost`"*, and *"T1 also scans
`adaptive_apex/**/*.py` only"*. File and quote:
`tests/test_cost_registry_conformance.py`, `_COST_STEM`:
`(?:commission|fees?|slippage|spread|taker|maker|transaction_tax|round_trip_cost|entry_cost|exit_cost)`;
`test_t1b_...` walks `(REPO_ROOT / "adaptive_apex").rglob("*.py")`. Vault
`01-architecture/S39-conformance-criteria.md`, T1: *"Static scan for cost
literals across source, configuration, fixtures and notebooks | passes when
no numeric cost constant exists outside the registry"*.

- Step 1 (our cached data): the row's own plants, re-run here (section 8):
  `PLANTED_SIDE_COST_BPS = 80.0` is not matched; a YAML key cannot be.
- Step 2 (the failing thing's own docstring): the test's docstring adapts T1
  into two tiers (decision path; frozen inventory) and says nothing of
  scripts, configuration, fixtures or notebooks.
- Step 3 (provenance and its scope): section 39's T1 text names all four
  scopes. **Answered here, by clause (a):** the architecture and the test,
  two owners of T1's scope, disagree; the code changes (G1).

## 2. Differential

- **Candidate A, the stem.** The name list misses `cost` itself, so the
  natural name for a per-side rate reads green. Evidence for: plant 1 passes
  on HEAD. Evidence against it being the whole gap: widening the stem alone
  still reads nothing outside `adaptive_apex/`.
- **Candidate B, the scope.** T1 walks one directory and one file type, so
  `scripts/t1_paper_run.py` (the tester runs it) and `config/*.yaml` are
  unread whatever the stem. Evidence: plants 2 and 3 pass on HEAD with the
  old stem and would still pass with a widened one.
- **Candidate C, the registry is not one source** (family_convention's
  `COST_ROUND_TRIP` is a live second source and the defect is the rate, not
  the detector). Evidence against: addendum 1075 rules that rate a priori for
  a revalidation measurement and names it "a known gap of the ruling"; it
  prices no decision. Moving it is a ruled-figure change, not this row.
- Separating evidence: the plants. A alone leaves plants 2-3 green; B alone
  leaves plant 1 green. Both are the gap; C is out of scope (section 4).

## 3. Gap (R3)

**What is missing:** a T1 scan whose name test and scope match section 39's
own wording. **What the system does today in its absence:** T1a and T1b
pass while a cost rate is declared as `*_cost*` on the decision path, in a
loop-run script, in configuration, in a fixture or in a notebook, so a
second cost source (R-002's shape) can be added green.

**What the mechanism does that the check does not require.** The row's
plants ask for one Python name and one YAML key. The build also: reads JSON
configuration and notebook CODE cells (not markdown); excludes a declared,
pinned set of RATIO shapes (`x_to_cost`, `cost_to_x`, `amplification`) so
the decision path's edge-to-cost ratios do not force an allowlist onto T1a;
freezes every newly seen declaration in an inventory WITH ITS REASON, read
line by line (one real rate, eight zeros, two named-for-cost non-rates,
three design-sim parameters); and gives T1's scope one function,
`_t1_scope_files`, by tier, so a later tier is one line.

## 4. Classification

Engineering, a detector. No money, venue order, universe or compliance act;
no section 51 or 46.3 amendment (T1's own text is applied, not changed); no
append-only rewrite; no external send; **no new number in a decision path**
(no rate is added or moved; `COST_ROUND_TRIP` stays where addendum 1075 put
it). Exposure today: one ruled, declared flat rate in a measurement.

## 5. Pre-mortem

"This fix failed in a month: why?"
- Every new `mc_` script with a cost assumption now fails T1c, and builders
  respond by bumping the inventory count without a reason. Mitigation: the
  failure text names the two routes (read the registry, or list the file
  with its reason); the inventory is reviewed at the close like any test.
- The word `cost` floods with accumulators. Measured: 16 newly seen library
  lines across 14 files; eight are zeros. Small enough to read, and read.
- A cost rate is written as a ratio name (`cost_to_notional = 0.002`):
  `cost_to_` is excluded. Accepted and stated (section 11); the decision-path
  ratios it protects are `edge_to_cost` shapes.
- A synonym still missing (`haircut`, `bps` alone). Stated (section 11).

## 6. Research, graded

### 6a. Graded source table

Research leg run 2026-12-11 (research-leg agent); every quote was fetched in
that run. Secrets detection is the nearest studied relative of a name-keyword
constant scan; no study of numeric cost constants was found.

| Grade | Source | Finding (verbatim) | Scope / depth |
|---|---|---|---|
| A | (peer-reviewed, ASE 2022) Saavedra & Ferreira, "GLITCH: Automated Polyglot Security Smell Detection in IaC" | §5.3.3: *"the precision values for the smells Hard-coded secret and Suspicious comment are low due to the use of more keywords."* §6.3: *"These rules are heuristic-driven and can result in false positives and false negatives."* | primary, full text; secrets in IaC, not numerics; **argues the other way: more keywords, lower precision** |
| A | (peer-reviewed) Rahman, Rahman, Parnin & Williams, "Security Smells in Infrastructure as Code Scripts" (extension of ICSE 2019) | §VIII: *"We acknowledge that the constructed rules are susceptible of generating false positives and false negatives."* Oracle precision 0.8-1.0 | primary, full text; small authors' own oracle; contradicts GLITCH on the same rule family |
| A | (peer-reviewed) Basak, Cox, Reaves & Williams, "A Comparative Study of Software Secrets Reporting by Secret Detection Tools" (ESEM 2023, venue unconfirmed) | §V-A: *"The regex treats any string having a "key" or "token" at the end as an API key or token."*; *"ggshield does not scan HTML files to prevent false positives"* | primary, full text; nine tools; skipped file types are a named false-negative cause |
| A | (peer-reviewed, ICSE 2022) Feng et al., "Automated Detection of Password Leakage from Public GitHub Repositories" | Abstract: *"a naive detection scheme based on regular expression performs poorly"* | abstract only; argues the other way, for context models |
| B | (Wiz, which sells cloud-security and secret-scanning products) "Leaking Secrets in the Age of AI" | *"ipynb files are by far the most leak-prone file type."* | primary; no counts; notebooks in scope |
| E | precision and recall of a name-stem scan over numeric cost constants | — | none found; measured on our own tree instead (section 8) |

Not retrieved, so not quoted: Meli et al. (NDSS 2019, PDF binary; read only
second-hand), Saha et al. (2020), Sharma et al. (MSR 2016, abstract only).

### 6b. What the sources settle, and what they leave

Settled (A): name-keyword rules give both false negatives (a missing keyword,
a skipped file type) and false positives (a generic keyword), and a wider
list lowers precision. That is why the build widens by ONE word and reads
every new hit by hand, rather than adding many synonyms. GLITCH and Rahman
disagree on precision for the same rule family (0.10-0.42 against 0.8-1.0):
by R4 (a) that is the finding, namely precision is a property of the corpus,
so it is measured on ours (section 8), not quoted. Left open: no source
measures numeric constants; the E item is answered by our own census.

## 7. Reconciliation

- **Code (what runs):** T1 reads `adaptive_apex/**/*.py` with a ten-stem
  name test.
- **Vault (what was ruled):** section 39, T1, names source, configuration,
  fixtures and notebooks, with "no numeric cost constant outside the
  registry".
- **Research (what is known):** keyword scans miss what their list and their
  file types miss; a wider list costs precision.
- **Why they disagree:** an unbuilt intent. The test's own docstring adapted
  T1 to two tiers in Milestone 4 because the literal claim "is not true of
  Apex today"; it froze an inventory for the library and never extended the
  same posture to the other three scopes. The reconciled picture: apply T1's
  scope with T1b's frozen-inventory posture, and widen the name test by the
  single word the row proves missing, measuring precision on our tree.

## 8. Own measurement (measured on this tree, 2026-12-11)

Derived from data: `research/measure_cl1359_cost_scan.py` over the tree at
84e805e5 plus the build, written to
`artifacts/cl1359_cost_scan/measure_20261211.json`.

| Tier | Files | Old scan | Widened |
|---|---|---|---|
| library (`adaptive_apex/`, registry excluded) | 895 | 30 | 46 |
| scripts (`scripts/`, `tools/`) | 1,084 | 26 (never read by T1) | 108 in 62 files |
| config (`config/`, registry schedule file excluded) | 23 | 0 | 4 (`system.yaml`) |
| fixtures | 3 | 0 | 0 |
| notebooks | 0 | 0 | 0 |

- 16 library lines are newly seen, in 14 files; each was read and labelled:
  1 real rate (`family_convention.COST_ROUND_TRIP = 0.0020`), 8 zeros
  (accumulators, defaulted fields, a gross call, a model-call `cost_usd`),
  2 named for cost but not rates (`COST_SHARPE_LIMIT`, `COST_MARGIN`), 3
  design-sim parameters. All are frozen with their reasons.
- 12 lines are removed by the ratio exclusion; all 12 are edge-to-cost ratios
  or `cost_amplification` (11 in `economics.py` and `order_race_harness.py`,
  one inside a struck docstring). 0 of 12 are rates.
- 30 of the 62 script files with a hit are inside a standing loop's static
  import closure (`governance/import_closure.closure_relpaths` over
  `health/reach.entries`, one pass, 20 s, 1,194 files reached). So loop reach
  does not separate "simulation" from "run", and the scripts are frozen, not
  exempted.
- The row's three plants, re-run on HEAD 84e805e5 through the new plant file:
  all RED, as the row measured.

## 9. Simulation

**Simulation leg (planted run):** tests/test_cl1359_cost_scan_scope.py

No figure, threshold or policy in a decision path moves; the build widens a
detector. So no MC is owed (drill step 13). The whole-tree census of section
8 stands in its place. Scenario coverage, the research's cases (6a), against
the plants:
- a missing keyword: `test_plant_a_rate_named_with_the_plain_word_cost_is_seen`,
  `test_plant_the_paper_steps_own_parameter_name_is_seen`;
- a skipped file type: `test_plant_a_yaml_cost_key_is_seen`,
  `test_plant_a_json_cost_key_is_seen`, `test_plant_a_notebook_code_cell_is_seen`;
- a skipped directory: `test_plant_a_script_rate_breaks_the_scripts_inventory`,
  `test_plant_scope_covers_every_tier_section_39_names`;
- a generic keyword's false positive: `test_twin_ratios_of_edge_to_cost_are_not_cost_rates`,
  `test_twin_reads_and_edge_figures_are_not_declarations`.

## 10. Break-test, the seven items

- Reused holdout: none.
- Hindsight labels: the 16 labels were assigned after reading each line, and
  none of them gates anything; every hit is frozen whatever its label.
- Small N per cell: N/A; the scan is a census of the tree.
- Uncounted trials: none.
- Cost differences: none; no rate moves.
- A settled ruling it re-opens: none. Addendum 1075's `COST_ROUND_TRIP` is
  inventoried, not moved; CLAUDE.md's pinned `round_trip_cost_bps` limitation
  is inventoried with its pinning test named.
- An existing module it duplicates: none. The scan stays the conformance
  test's one copy (CL-829's test and the plants load it by path); reach was
  measured through `governance/import_closure`, not a new walker.

**Agreement:** the three legs agree that T1's name test and scope were both
too narrow: the vault names four scopes, the code read one, and the research
names a missing keyword and a skipped file type as the two causes of a missed
secret. Where they part: the research says a wider keyword list costs
precision, which argues against widening at all; the build widens by one word
and pays the precision cost by reading and freezing each of the 16 new hits
by hand, and measures 0 false exclusions among the 12 ratios.

## 11. Stated limits, carried

- Synonyms still unmatched: `haircut`, a bare `bps`, `charge`, `friction`.
- `cost_to_*` names are excluded as ratios, so a rate written as
  `cost_to_notional = 0.002` would read green.
- Notebook OUTPUT cells are not read (a value can sit there, per the B source);
  a notebook output declares nothing a loop reads.
- A YAML number nested in a flow mapping (`{fee: 0.1}`) or a multi-line value
  is not matched; `config/` holds none today.
- Tests outside `tests/fixtures` and `tests/*fixture*.py` are not read: test
  bodies plant costs on purpose.

### Break test F310-COST-SCAN-BLIND#1
- attack the check's own claim :: `tests/test_cl1359_cost_scan_scope.py::test_twin_the_decision_path_stays_clean` (T1a's own strong claim re-run under the widened stem; it holds only because the ratio shapes are excluded, which the ratio twin pins)
- include files I did not write :: `artifacts/cl1359_cost_scan/measure_20261211.json` (the whole tree's five tiers, 2,005 files, nearly all written by other sessions)
- vary the world size :: `research/measure_cl1359_cost_scan.py` (tiers of 0, 3, 23, 895 and 1,084 files)
- try the obvious fix and show it is wrong :: `research/R-CL1359-cost-scan-scope.md` section 8 (the obvious fix, exempting simulation scripts as never run, is false for 30 of 62: they are in a standing loop's import closure)
- run it where I did not write the tests :: `tools/suite_time.py focused --scanners` (19 test files, 404 collected, 404 passed, ledger addendum 1737)
- reproduce on the unchanged code first :: commit 84e805e5 (plants 8 RED on HEAD before the build)
- walk it on the AST, not on a string :: NOT PERFORMED (T1 is a line scan by design, and YAML, JSON and notebooks have no Python AST; an AST walk of Python declarations is the stronger detector and is left as a stated limit, section 11)
