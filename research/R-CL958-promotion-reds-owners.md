# R-CL958 — the standing promotion reds: census, classes and owners (F74-STANDING-REDS-UNOWNED, CL-958)

Session A6, worktree wt-A6, 2026-11-30. Handed by amos-assistant (F74 rows CL-980, CL-961, CL-958; order confirmed
2026-11-29). The inputs were given in the assistant's messages of 2026-11-21 to 2026-11-29:
- the stable census, which is the reds in all of promotion seq 15, 16 and 17;
- the flicker set;
- the unowned timeouts;
- K2's 17 gates from `research/R-CL946-close-queue-backlog.md` step 3.

Row: vault `05-build/open-items.md`, CL-958, needs-a-ruling **no**. **No gate is re-budgeted here.** A budget is a
ruled number (addendum 984), so any budget change goes as an ask.

Measuring script: `research/measure_cl958_census.py` (read-only, carried in the repo). Its output for this note is
the 2026-11-30 run over the live tree.

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, row CL-958, quoted from the row:
- *"Six promotion reds have no OPEN row, carry or accepted-red entry"*;
- *"Nothing routes a red to an owner, so each stands until someone reads the log by hand"*;
- the locus: *"`adaptive_apex/governance/promotion.py` (the refusal names modules, never an owning row)"*.

1. **Our own cached data, before any literature.** `data/governance/promotion_acts.jsonl` holds seq 15 to 23, and
   every one of them is `promotion_fail`. The census of seq 15 to 17 is **56 stable reds**. 54 of them are still red
   in every seq 18 to 23. The six the row named are among them. **The claim survives, and is about nine times wider
   than the six it named.**
2. **The failing thing's own docstring.**
   - `promotion.py` `attribute`: *"{failing node: the CHANGED modules it reaches}"*. It names modules by design, never
     a row.
   - `adaptive_apex/health/release_promotion.py` (the module docstring) prints *"FAILED with its new failures and
     their attributed modules"*. So the nightly receipt names at most 6 nodes, each with its modules.
   - Neither docstring claims to route to an owner. So the absence is declared, not broken.
3. **The provenance and its scope.**
   - ARCH-06 §28.D (v1.7) attributes a failure to the cluster that owns the changed module.
   - The record's attribution lists 42 to 137 changed modules per node (seq 23: `mc_cl132_sitting_route` reaches 88
     changed modules). So the §28.D key cannot pick one owner on this line. That is the scope limit, measured below.
4. **Who consumes the value.**
   - `HC.release.promotion` reads RED DAY every night, and has since seq 15.
   - The assistant and live-review read the logs by hand: CL-855 (17 reds), CL-956, CL-957 and this row each came
     from a hand read.
5. **The store that records what happened.** Per-gate verdicts are in `data/governance/gate_verdicts.jsonl`:
   - 21,623 rows;
   - rows on or after 2026-11-21 are used;
   - the release-gate rows carry the commit, so a promotion's own runs can be read.
6. **The ledger.** CL-855 (addendum 1349) owned the 17 reds it listed. CL-990 (F118) owns five budgeted timeouts.
   CL-946 K2 routed the 17 default-budget timeouts to F74. None of them covers the 41 found here.
7. **External research:** section "Research (graded)".

**The step that answered: step 1, with step 3 limiting the §28.D route.** Clause (b): the docstrings are silent on
owner routing, and that silence is the defect claim SURVIVING, not one answered.

## Check what exists

- `py -3.14 tools/capability_inventory.py --check "unowned red"` returns *"No module matches"*.
- `--check "red owner"` returns `health/capability.py` only. That is the eighth checker, and it holds no node-to-row
  map.
- `--check "owning row"` returns *"No module matches"*.
- Read in full, and nothing found that maps a failing node to a row:
  - `adaptive_apex/governance/promotion.py`: `attribute`, `judge`, and the carried set in
    `config/promotion_carried.json`;
  - `adaptive_apex/health/release_promotion.py`: `audit`;
  - `adaptive_apex/governance/accepted_reds.py`;
  - `adaptive_apex/governance/release_gates.py`: `select`, `read_run`, `run_gates`.
- What does exist:
  - **carried** (a node plus an OPEN fault id, shrink-only, 28.B);
  - **accepted** (a gate plus a ruling, CL-474);
  - the vault register's prose, which sometimes names a gate file;
  - each gate's own docstring, which usually names the CL rows that made it.
- Neither of the last two is read by any reader on this path.

## Differential

At least two candidate gaps, and the evidence that separates them (Graber 2005):

- **G-a: no owner reading.** A red with an owner gets worked; one without an owner stands.
  - Prediction: the owned reds clear and the unowned ones persist.
  - **Measured (seq 15 to 17 stable, followed to seq 23):** 14 of 15 owned reds are still red at seq 23, and 41 of 41
    unowned.
  - So an owner is **necessary, not sufficient.** The owned ones sit on OPEN rows that are not being worked: CL-958
    itself owns six, and CL-990 owns four.
- **G-b: a red is not one kind of thing.** The promotion reads every non-zero exit as a code red. But the 56 are of
  six measured kinds, below, and three of them are not verdicts on the change at all.
  - Prediction: per-class routing is needed, and one owner field would route all six classes the same way.
  - **Measured:** the class table below. 23 of 56 are step-4 research simulations, or blob-pinned replays, whose RED
    is their recorded result.
- **G-c: load.** The timeouts are contention, not code.
  - **Measured, partly:**
    - The GREEN median across all gates rose from 22 to 25 s (11-12 to 11-19) to 29 to 33 s (11-20 onward), and the
      p90 from about 470 s to 800 to 1,400 s.
    - 8 of K2's 17 were GREEN through 2026-11-19 and never since. That includes their base-side runs on commits
      older than the last GREEN head: `mc_cl607_heavy_gates` and `mc_cl594_cl605_tree_lifecycle` TIMEOUT on
      9f41c6de, d11fdeb3, 9e5049c7, c1b50b01, 91e63856 and 0bebcdd3, all ancestors of 784e31aa, which was GREEN
      in 467.9 s and 774.8 s on 11-19.
    - **The code did not change under those runs, and the verdict did.**
  - So G-c is real for that set. It is not the whole set: 9 of K2's 17 have never been GREEN on the record at all.

**Reading:** G-a and G-b are both true and do not compete. G-c explains part of the timeout class only.

## Gap (R3)

**What is missing:** a reading, at the promotion, that turns each failing node into a routed item.
- **An owner**, chosen by a stated key order:
  1. carried;
  2. accepted;
  3. an OPEN row that declares the node;
  4. the gate's own OPEN row;
  5. otherwise UNOWNED.
- **A class**, the kind of red. The record already holds the class:
  - a RED that is a pre-registered result;
  - a blob pin;
  - a refusal to run;
  - a TIMEOUT that went GREEN on older code;
  - a defect.

**What the system does today in its absence:**
- The promotion FAILs with `76 failing node(s) not carried by name with a fault id`, listing 12 names.
- The receipt shows 6 nodes with their modules.
- The 41 unowned reds stand until a human reads the log, as CL-855, CL-956, CL-957 and this row each did.

**What the mechanism must do that the check does not require:**
- name the owner AND the class for every red, not only for the six in the row;
- keep doing it for reds that arrive after this build;
- say UNOWNED out loud, as a finding, every night it holds.

## Classification

- **The routing build is inside the delegation interval:**
  - a reader and a receipt;
  - no money, venue, universe or compliance touch;
  - no new number in a decision path;
  - it changes no promotion verdict.
- **Two questions here are NOT inside the interval.** Both go as asks, not builds:
  - **Q1: should a step-4 research simulation be a release gate at all?** `release_gates.select` selects every
    `scripts/mc_*.py` that reaches a changed module (ruling 1, addendum 717: *"each changed module's simulation gate
    passing"*). Excluding a class from that is an amendment of a ruled selection.
  - **Q2: the K2 timeouts' budgets.** A ruled number (984), and the assistant's instruction.

## Pre-mortem

Assume the routing failed in a month. Why?
- **(1) It named owners nobody works.** That is already measured: 14 of 15 owned reds persisted.
  - So the receipt must carry the age of each owned red too, and an owned red older than N nights is itself a
    finding.
  - N must be chosen a priori. It would be a new number, so it is reported, not gated.
- **(2) The prose matcher mis-owned.** That is measured here too:
  - a name match on the register text missed three cl697 basket gates that CL-956 owns, because the row writes
    `_basket_selection_b3`;
  - it found `mc_cl242_sitting_reach` under CL-958 only because CL-958 names it.
  - So the key must be **declared**, never inferred from prose: either a row's own `Where` cell naming the node, or a
    carried-style entry.
- **(3) The class reading drifts.** A gate's RED can be a result in one run and a defect in another.
  - So class is read per run, from the run's own words: the `REFUSED:` line, the `blob pins` line, and the R24
    literal's step-4 marker.
  - A RED that matches none of these is a DEFECT by default (fail-closed).

## Research (graded)

**How the sources were found and checked:**
- **Found** by a research leg on 2026-11-30.
- **Every quote below was re-checked** by this session: each page was downloaded with curl, its tags stripped and its
  whitespace normalised, and each quote was then matched by script (`C:/t/a6cl958/verify_quotes.py`).
  - 16 of 17 quotes were FOUND verbatim.
  - Not found, and **NOT USED:** Meta's *"engineers quickly learn to ignore it"*.
- **Not used because no full text was read:** Memon et al. 2017 and Lam et al. 2020 (the PDFs were unreadable), and
  Microsoft's devblog (404).
- **Also used:** the timeout sources graded and quoted in `research/R-CL946-close-queue-backlog.md` section 20. They
  are reused here, not re-researched: Henderson et al. ICST 2023, and Berndt et al. ICSE-SEIP 2024 (SAP HANA).

| Grade | Qualifier | Source | Used for |
|---|---|---|---|
| A | partly (ICST 2022; interviews, 14 people plus 38 grey-literature articles) | Habchi, Haben, Papadakis, Cordy, Le Traon, "A Qualitative Study on the Sources, Impacts, and Mitigation Strategies of Flaky Tests", ar5iv.labs.arxiv.org/html/2112.04919 | unowned reds are ignored; the contrary source on quarantine |
| A | partly (ICST 2022; survey, n=335) | Gruber, Fraser, "A Survey on How Test Flakiness Affects Developers", ar5iv.labs.arxiv.org/html/2203.00483 | trust in failures erodes |
| A | partly (ICST 2023 industry track; Google, 13,000+ breakages) | Henderson et al., "Flake Aware Culprit Finding", hackthology.com/flake-aware-culprit-finding.html | ownership by project; flakes confound attribution |
| B | Google practitioner book; Google sells cloud build services | Winters, Manshreck, Wright, *Software Engineering at Google*, ch. 23, abseil.io/resources/swe-book/html/ch23.html | build cop: an owner keyed on the project, not the breaker |
| B | Meta engineering blog; Meta sells no CI tool, but the post promotes its own practice | Meta Engineering, "Probabilistic Flakiness", 2020-12-10, engineering.fb.com | the key is the declared owner |
| B | Atlassian, which sells Jira and Bitbucket | Malik, "Taming Test Flakiness", Atlassian engineering blog, 2025-12-08 | a ticket to the owning team, with a due date |
| B | secondary (Microsoft, which sells Azure DevOps; read through a third-party page carrying the English original) | Thummalapenta, "Improving developer productivity via flaky test management", 2022-02-01, nk-ty.github.io | the declared owner, with a fallback heuristic |
| C | GitLab, which sells GitLab; a working issue | GitLab quality issue #3990, gitlab.com | shared ownership leaves reds unassigned; the backlog counts |
| C | preprint, EA | Marini et al., arXiv 2406.07084 | against: the suspect "may not correspond to the truth" |

**At each break, with the quotes:**

- **Unowned reds get ignored (G-a's premise):**
  - Habchi P1: *"if you do not fix flaky tests, people will start ignoring them and then they will introduce real bugs
    in the product"*.
  - Gruber and Fraser: *"developers lose trust in the signaling power of test failures more than in the signaling
    power of passing tests"*.
  - Google: *"some teams don't have time to even try, so they just disable them"*.
- **Which key picks the owner (pre-mortem 2):**
  - Meta: *"we create a ticket for the declared owner of the test, whether it's a person or a team"*.
  - Atlassian: *"a Jira ticket is created for the owning team with pre-decided due dates"*.
  - Microsoft: *"If no owner is explicitly specified for the test, we use a heuristic of identifying the owner as the
    developer who made recent frequent changes to the test"*.
  - Google: *"Tests are grouped into logical projects by the teams that own them."*
  - **Every practitioner source keys on a DECLARED owner first.** None keys on the changed code, which is §28.D's key.
- **Shared ownership leaves reds unassigned (our 41):** GitLab: *"Some of the tests have 'shared' responsibility,
  making it unclear which team should address the flaky test"*, and the remedy it files: *"Add fallback assignment
  logic for tests without clear ownership"*.
- **The contrary sources:**
  - Habchi P6, against quarantine: *"You move the problem from the developer, who will not see the flaky failures
    anymore"*, and *"many flaky tests remain unaddressed or removed"*.
  - Marini et al., against inferred culprits: *"the user gets a suggestion of the most likely suspect that may not
    correspond to the truth"*.
  - **So the routing must not hide a red**, which it does not: it adds an owner and a class and never changes the
    FAIL. And it must not infer an owner from code: it uses declared keys only.
- **Owner and timeout interact:** Henderson: *"Locating them is complicated by flaky tests that pass and fail
  non-deterministically."* That is the case for the TIMEOUT class's own label.
- **The measured effect of owned against unowned reds:** no source reports one, so it is grade **E**. Our own record
  (Differential, G-a) is the first measurement: 14 of 15 and 41 of 41 persisted over 6 nights. That is too short and
  too small to separate the two; it is stated as such.

## Reconciliation

- **Code** (what runs): the promotion and its receipt name modules. Carried and accepted are the only declared owner
  keys, and they are read only to EXCUSE a red, never to route one.
- **Vault** (what was ruled):
  - §28.D attributes a failure by changed module;
  - 717 selects every gate that reaches a changed module;
  - 984 makes budgets ruled numbers.
- **Research** (what is known): the owner is keyed on a declaration, and a red is kept visible, not quarantined.
- **Where they disagree, and why:**
  - **§28.D's key is the module, the practitioners' key is a declaration, and our record shows the module key
    breaking:** 42 to 137 modules per node. The cause is **an assumption the line has outgrown**: §28.D assumed few
    changed modules per promotion. The line has gone 12 nights without a PASS (since r20261118), so every promotion
    diff is wide.
  - The routing here does not amend §28.D. It adds the declared key in front and leaves §28.D's attribution in the
    record.
  - **717 selects research simulations as gates. That is an unbuilt distinction, not a stale document:** 717 was
    ruled on 2026-10-20, when the step-4 gates were few. Q1 asks it.

## Measured on our stores

Derived from data: `data/governance/promotion_acts.jsonl` seq 15 to 23, and `data/governance/gate_verdicts.jsonl`
rows on 2026-11-21 to 2026-11-30, both read from the live tree. Also the vault register, read through
`id_registry.build_index`. Each of the 26 reds that were RED or ERROR and unowned was **re-run once** in wt-A6
(HEAD 1ee50071) through `release_gates._default_runner`, 4 wide, on 2026-11-30. The output is in
`C:/t/a6cl958/reds.json`.

**Counts:**
- 58, 69 and 105 new failures in seq 15, 16 and 17.
- Stable across all three: **56**. Of those, 54 are red in every seq 18 to 23.
- Flicker: **62** (47 of them only in seq 17; 59 of the 62 have no owner).

**The 56 by class** (an owner is as found; ★ marks the gate's OWN docstring row, which is OPEN):

| Class | Nodes | Owner today |
|---|---|---|
| **R: step-4 result.** A pre-registered simulation whose RED or FAIL is its scored outcome, reproduced 2026-11-30 | `mc_cl697_fold_refit` (verdict RED), `mc_cl742_disk_watch_redo` (VERDICT (a) RED), `mc_cl743_final_read` (rule 1 RED), `mc_cl762_delay_sweep` (VERDICT RED), `mc_cl767` (NOT CONFIRMED), `mc_s13_neff` (NOT CONFIRMED), `mc_cl910_fresh_step4` and `mc_cl910_registration_options` (FAIL), `mc_cl917_reused_symbols` and `_v2` (FAIL), `mc_cl946_verdict_first` (FAIL), `mc_cl955_turnover_basis` (VERDICT RED) | CL-958 (cl697_fold_refit, cl767, s13_neff); ★CL-910 (F243), ★CL-946 (F257), ★CL-955 (F260); **none** for cl742, cl743, cl762 x2 and cl917 x2 (their rows are closed) |
| **P: blob pin.** The gate pins module blobs and reds whenever the module moves | `mc_cl762_redo` (*"I2 blob pins RED"*), `mc_f14_lookahead_latency` (*"I2 RED: blob pins differ"*) | none |
| **A: refuses to run.** rc 2 with a REFUSED line, or no input yet | `mc_cl697_basket_selection`, `_basket_r_legs`, `_basket_selection_b3`, `_basket_size_decide`, `_us_basket_size` (*"REFUSED: a full run names its pre-registration commit with --prereg"*); `mc_cl946_slot_trial` (*"the trial reader is built with the trial's own build"*) | CL-956 (all five cl697 baskets: its row names them, and the prose matcher missed three); ★CL-946 |
| **T: timeout** on the 900 s default (K2, 17 gates, 16 of them in the census) | `mc_cl226_inflight_poll`, `mc_cl245_weekly_cadence`, `mc_cl368_nightly_backup`, `mc_cl482_forward_trusted_prefix`, `mc_cl486_forward_aux_replay`, `mc_cl584_one_point_station`, `mc_cl594_cl605_tree_lifecycle`, `mc_cl607_heavy_gates`, `mc_cl616_robust_szz`, `mc_cl616_szz_challenges`, `mc_cl880_forward_label`, `mc_cl894_world_inputs`, `mc_f12_station_four_step`, `_refined`, `_rejudge`, `mc_meta_plants_fire` (and `mc_cl490_whole_window`, CARRIED CL-588, not in the census); outside K2, `mc_s28f_worktree_tool` (TIMEOUT 33, GREEN 26 since 11-21: a near-limit flake, not red through seq 23) | ★CL-616 (F149) for its two; **none** for the other 14 and for s28f |
| **T-b: timeout on a declared budget** | `mc_f12_station`, `mc_f100_vault_readers`, `mc_f102_averaged_trading`, `mc_hunt_by_shape`, plus `mc_bar_latency_edge` (900 s, GREEN 5 and TIMEOUT 17 since 11-21) | CL-990 (four of them); CL-958 (bar_latency_edge) |
| **D: a defect reading** in the gate or the code it tests | `mc_build_sandbox` (*"holes: secret_credentials, egress ... the seal FAILS"*), `mc_cl132_sitting_route` (*"8 of 8 plants RED; shipped reader MISROUTES"*), `mc_cl577_rule_programme` (I1 checked 0, I4 nr7_close wrong, I5), `mc_cl780_regime_stall` (crash: *"LedgerMisuse: component_no 0 is outside 1-50"*; its `_r2` is GREEN), `mc_f03_data_gate` (*"FileNotFoundError ... data\\loop_state\\bg_passes.jsonl"*: reads a live store relative to the repository), `mc_barclose`, `mc_cl242_sitting_reach`, `mc_f10_cost_input`, `mc_f10_cost_knowledge_and_bounds`, `mc_f53_milestone_score`, `tests/test_cl894_noop_gate_data_layer.py::test_plant_a_series_the_world...` | CL-957 (barclose), CL-958 (cl242, f10_knowledge), CL-913 (f10_cost_input), CL-828 (f53); ★CL-780 (F211); ★CL-616 for build_sandbox (~~its docstring cites CL-616, but CL-616 is the SZZ row, so this is **unowned in substance**~~ *(retracted 2026-11-30, same session: wrong, found before any door act. The gate is F149 / CL-616 RP-BUILD-1, and its RED is CL-616's own recorded state. Commit 46bca5dc: "the live .env and the Claude credentials are readable and egress is open, so scripts/mc_build_sandbox.py reads FAILS and no replay case runs until the OS act Hussain chooses closes them (research/R-CL616-builder-replay.md section 6)". The holes are a READ of the credentials file and network egress at LOW integrity, not a write. It is owned and known, and it waits on Hussain's OS act. R2: a disposition exists, so it is not re-logged. The R4 step skipped was step 3: the provenance was not read before the claim.)*); **none** for cl132, cl577, f03_data_gate and the cl894 test |
| **not reproduced** in wt-A6 | `mc_loop_stage_noop` (GREEN 249 s; its ★CL-19 is F19, pooled). Inconclusive under the 4-wide load: `mc_cl409_g4_intraday` and `mc_cl460_label_drift` (TIMEOUT here; RED 13 and 37 times in promotions since 11-21, GREEN 13 and 228) | none |

**The timeout class, measured** (derived from `gate_verdicts.jsonl`):
- **Of K2's 17, 8 were GREEN through 2026-11-19 and TIMEOUT on every run since,** base-side runs of older commits
  included. Their GREEN medians were 61 to 730 s.
  - The verdict moved while the code under test did not. Code is ruled out for those 8, and load and store growth are
    not.
  - `mc_cl607_heavy_gates` is a replay over the live `close_queue.jsonl` and `gate_verdicts.jsonl`, which grow every
    day. Its own docstring: *"THE RECORD, NOT A SIMULATION"*.
- **9 of K2's 17 were never GREEN on the record:** `mc_cl245_weekly_cadence`, `mc_cl490_whole_window`,
  `mc_cl616_robust_szz`, `mc_cl880_forward_label`, `mc_cl894_world_inputs`, the three `mc_f12_station_*` step-4 gates
  and `mc_meta_plants_fire`.
  - These have never fit in 900 s. That is a budget question (Q2) or a fix by their owners. It is not load.
- **The whole machine slowed from 2026-11-20:** the GREEN p90 went from 457 to 550 s (11-12 to 11-19) to 585 to
  1,406 s (11-20 to 11-29). That is consistent with CL-946's trial E (three-wide closes). The record carries no
  per-run load, so this stays grade E (CL-946 section 19).

**The owner reading, summed over the 56:**
- **declared and OPEN:** 18 (CL-958 6, CL-990 4, CL-956 5, CL-957 1, CL-913 1, CL-828 1);
- **owned only through the gate's own OPEN docstring row:** 11 (★: CL-616 x3, CL-910 x2, CL-946 x2, CL-955, CL-780, CL-15
  for cl460, CL-19 for loop_stage_noop);
- **no owner at all:** 27.

**Simulation leg.** This note proposes no figure, threshold or policy that moves. The routing is a reader. Its proof
is planted tests: a RED plant for each class, and a GREEN twin with the class's word absent. The two ruling questions
(Q1, Q2) would each owe a four-step note with their own simulation before any build. No `scripts/mc_` gate is written
for this note.

**Agreement:**
- **Code, vault and research agree** that no owner is read today, and that a declared key is the right first key.
- **They disagree on §28.D's key.** The record shows it failing at 42 to 137 modules per node, so the declared key
  goes in front and §28.D stays in the record.
- **The record disagrees with the premise that an owner suffices:** 14 of 15 owned reds persisted. So the routing
  also reports each owned red's age.

## Options (for the build, and the two asks)

- **O1 (build, no ruling): owner-and-class routing.** At the promotion's record, and in `HC.release.promotion`, every
  failing node gets an owner and a class.
  - **Owner, by key order:** carried, accepted, an OPEN row whose `Where` cell names the node's path, the gate's own
    OPEN docstring row, else UNOWNED.
  - **Class:** R, P, A, T or D, read from the run's own words and the R24 literal. A run matching no class reads D
    (fail-closed).
  - **Reported:** UNOWNED nodes as findings, and owned nodes with their age in nights.
  - **Changes no verdict.**
  - **Break:**
    - it needs per-run tails in the record (today `run_gates` keeps `tail`, but the promotion's record keeps only the
      names), so the record grows by the tails;
    - a `Where` cell names paths in prose, so the match is by exact path token, never by stem.
- **O2 (the routing only, by hand):** log one fault per unowned class through the door, as CL-855 did.
  - **Break:** this is what has been done four times (CL-855, 956, 957, 958). The 62 in flicker and every later red
    arrive unowned again. It closes the instance, not the gap.
- **Q1 (ask): should a class-R or class-P gate stand as a release gate?**
  - Options to put through the four steps:
    - (a) keep 717 as it stands, and route only;
    - (b) a step-4 gate is selected only until its row is ruled, then reported, not failing;
    - (c) a step-4 gate declares a `kind` in its R24 literal, and the release reads RESULT for it.
  - 12 class-R and 2 class-P nodes, 14 of 56, ride on it.
- **Q2 (ask): the 9 never-GREEN default-budget timeouts.** Owners or budgets, per gate. The 8 load-flipped ones are
  CL-946's (contention) and are not re-budgeted.

**Recommendation:**
- Build **O1** in F74 as CL-958's mechanism.
- Log the class-D reds with no owner through the door: ~~`mc_build_sandbox` (a seal hole: the first to log),~~
  *(struck 2026-11-30: CL-616's recorded state, see the class table)* `mc_cl132_sitting_route`, `mc_cl577_rule_programme`, `mc_f03_data_gate` and the cl894 test.
- Send **Q1** and **Q2** as asks through the four steps, after the build.
- The class-R reds stand red until Q1 is ruled. That is the honest reading, because the promotion's FAIL on them is
  ruled behaviour.

**Simulation leg (planted run):** tests/test_cl958_red_routing.py

(The O1 build's plants: a RED plant per class and per owner key, each with a GREEN twin; this note lands with that test, CL-888).

## Built, and read on the record (2026-11-30, the same session)

**The build.** `adaptive_apex/governance/red_routing.py`, wired into `HC.release.promotion`
(`adaptive_apex/health/release_promotion.py` `route_day`, called from `audit` on a FAILED day).
- **Owner, by key order:** carried > accepted > DECLARED > OWN ROW > UNOWNED.
  - DECLARED: an OPEN row whose `Where` or `Fault` cell names the node's exact path.
  - OWN ROW: the ids in the gate's file name, or on its docstring's first line, when that row is OPEN.
- **Kind:** TIMEOUT, REFUSED, BLOB_PIN, CRASH or RED, read from the run in `record.mc.runs`. RED is the fail-closed
  default, so a step-4 result and a defect are not told apart (Q1).
- **Reported:** every UNOWNED red is a finding. Each owned red carries its age in failed attempts.
- **Changes no verdict.**
- **The register is read on the live tree only** (`live_open_rows`), so a worktree or a test reads none.
- CL-770's Status reading is carried inside the package, pinned equal to `tools/fold_clusters.py`'s by test.

**The plants.** `tests/test_cl958_red_routing.py` has 28 nodes, all passing.
- Run on HEAD 0e6cf665's bytes (a `git archive` export), with only the new module added, the three receipt nodes
  FAIL. Without the module, every node fails at import.
- A real defect the receipt plant caught during the build: the first wiring bound the routing line to `head`, which
  shadowed `audit`'s own chain head, and the receipt raised TypeError. It was renamed before landing.
- The `.py.bak` plant caught the path matcher reading a longer file name as the path. It was fixed so that only a
  full stop followed by a non-word character ends the path.

**Read on seq 23** (commit ac8dccde, 76 new failures), with the live vault register and the live tree's gate
sources (derived from data, 2026-11-30):
- **25 owned, 51 UNOWNED.**
  - Owned: 9 DECLARED, 15 OWN ROW, 1 ACCEPTED.
  - Kinds: RED 36, TIMEOUT 33, REFUSED 5, BLOB_PIN 2.
- **Ages:** the oldest owned red is `mc_build_sandbox`, 11 nights, CL-616. Most of the census's reds are at 9 to 11
  nights, which is every failed attempt since seq 13 or 15.
- **Where the strict key differs from the hand reading above, and why:**
  - `mc_cl245_weekly_cadence` is ACCEPTED (R-CL245-1) in the record's `accepted_entries`. The hand census read only
    the `accepted` list and missed it.
  - **The routing is right there and the hand census was wrong.**
  - CL-990's four budgeted gates read UNOWNED. CL-990's `Where` cell names `release_gates.py` and
    `gate_verdicts.jsonl`, and names the gates only in prose (*"mc_f12_station 18 runs"*). `mc_hunt_by_shape` reads
    owned through its own row, CL-77.
  - Four of CL-956's five basket gates read UNOWNED, because its `Where` cell names them by suffix
    (*"and the same refusal in mc_cl697_basket_r_legs, _basket_selection_b3, ..."*).
  - **Both are declarations a row must make, not matches the reader should guess** (pre-mortem 2, and the
    practitioner sources' declared key). The cure is the row naming its paths, which the finding's own text tells
    its owner.
  - A blind stem match would have owned them, and would also have owned `mc_cl242_sitting_reach` through the row
    that merely REPORTED it.
