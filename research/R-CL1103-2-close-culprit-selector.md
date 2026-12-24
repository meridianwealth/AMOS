# R-CL1103-2 — CL-1103 and CL-1390, second round: the close's culprit finder selects commits with a narrower selector than the close's own test run (F140, session A7, 2026-12-23)

Rows: CL-1103 and CL-1390 (vault `05-build/open-items.md`), both OPEN. The first round is
`research/R-CL1103-1104-estate-census-selection.md` (A12, 2026-12-10/11): its R-CL1103-1 gate read RED
(pre-registration 7824fd53, gate c385efad), the recommendation was withdrawn, and three options went to the
sitting: 1a (a recorded read index at B=15 against a lower bar), 1b (cheaper, incremental censuses), 1c (leave the
focused set as ruled and move the catch to the close, attributing a file-reading red to the commit whose paths it
read). A12 recommended (c), then (b) (amos-assistant's queue of 2026-12-10 night). No ruling of R-CL1103-1 is on
the ledger (grep of `MILESTONE_LEDGER.md` for R-CL1103-1 after addendum 1692, 2026-12-23: only addendum 1692 and the
F82 note at line 122854, which says CL-1103 and CL-1390 wait). R-CL1104-1 is RULED (addendum under line 130263,
Hussain's "yes to all provisionals which have been through th four step method"), so CL-1104 is not reopened here.

Base 840f4597 (wt-A7, 2026-12-23 ~23:10Z). Hand: F140-CLOSE-COST, dispatched 2026-12-23, "RESEARCH ONLY to
station 3 (held by the build order, not by a ruling)": F21-GOVERNANCE-TOOLING is ALONE and building. This note
carries the research; nothing is built while the hold stands.

~~**Four-step: step 1 of 4**~~ *(struck 2026-12-23: step 2 landed, section 3)*

~~**Four-step: step 2 of 4**~~ *(struck 2026-12-23: step 3 landed, section 4)*

**Four-step: step 3 of 4** *(2026-12-24: step 4's first gate ran RED on an empty held-out population, section 6; the note stays declared at step 3 until the K3' gate, pre-registered on its own, lands. The first gate's R24 literal declares no fixed seed, so it does not satisfy R-24 (c) as a ratchet; the K3' gate will. Not edited after its run.)*

## 1. Route (R4)

**The claim, with its file and quote.** The close runs a file-reading test it selects by folder scan, and its
culprit finder then looks for the commit that turned it red among commits selected WITHOUT the folder scan:

- `adaptive_apex/governance/handoff_check.py:1063-1064` (check T): `from adaptive_apex.governance import
  test_scanners as TSC` / `got |= set(TSC.scanners(files, REPO))` (CL-677).
- `adaptive_apex/governance/red_cause_probe.py:210-212` (the culprit finder): `if select_tests is None:` /
  `select_tests = lambda paths: TS.select(list(paths), repo)["tests"]`, and line 229 keeps a code commit in a
  red's timeline only when `f in selects(e.sha)`.

1. *Our own cached data.* The close record, `data/governance/close_runs/*-run*.txt` (335 files, live tree, read
   2026-12-23): section 2.
2. *The failing thing's own docstring.* `red_cause.py` LIMITS: "A repo commit is in the timeline only if
   `test_select` selects the test from its paths, so a red caused by data the selector cannot see reads UNKNOWN at
   worst, never a wrong PEER." The narrowness is declared, and its consequence (UNKNOWN) is declared. By clause (c)
   that declares the absence of a located turn, not how often it happens or that it is acceptable: section 2
   measures it.
3. *The provenance and its scope.* CL-677 added the scanners to check T only (`research/R-F140-rerun-pin-and-env-
   label.md` line 118: "The selector and its VERSION are untouched"). CL-609 added `refine_code_turn` for a culprit
   outside the selection, bounded by `REFINE_PROBES`. Neither scoped the culprit finder's selector to the scanners.
4. *Who consumes the value.* The closer (OWN means fix it), amos-assistant (PEER drafts a fault row,
   `red_cause.peer_draft`) and `standing_drafts` (CL-1457: an UNKNOWN red standing on two readings is drafted with
   no owner). An UNKNOWN on a file-reading red is the "red with no owner" CL-1103 and CL-1390 describe from the
   builder's side.
5. *The store of what happened.* **Two owners contradict each other (clause (a)), and that is the finding:** the
   close's check T and its culprit finder read the same change with two selectors. Measured in section 2.
6. *The ledger.* No disposition of CL-1103 or CL-1390; R-CL1103-1 unruled.

The claim survives the routing, answered at step 5.

## 2. Step 1: each option broken alone on our stores

**Measured on 840f4597, 2026-12-23, derived from data.** Script `research/cl1103/measure_close_selector.py`
(read-only: `git show`, the two selectors, the close record). Output `research/cl1103/culprits.out.jsonl`,
`research/cl1103/windows.out.jsonl`.

**(i) What labels file-reading reds get on the close record** (every "red cause: <node> finished in N s, P
probe(s): LABEL" line of the 335 run files; `research/cl1103/measure_label_tally.py`):
312 located reds over 87 test files, ENV 194, UNKNOWN 86, PEER 30, OWN 2. The file-reading tests of the first
round's index read almost only UNKNOWN: `test_cl1104_scheduled_store_writes` 24 of 24, `test_decline_staleness`
12 of 12, `test_single_history_channel` 8 of 8, `test_f199_stepping_view` 6 of 6, `test_cl1382_capability_inlet`
4 of 4, `test_cl1441_bare_key` 4 of 4, `test_cl853_tool_console_utf8` 4 of 5. Their UNKNOWN reasons, from each RED
CAUSE record's `evidence`: "N commits in the window need N probes, over the budget of N" (the window, with no
selected commit, is every commit), "turned red by one of N code commits by <15 sessions>; not refined: N unselected
commits need ..." (CL-609's refinement over budget), "not located: over the 4-red budget", and "the probe at the
window's start could not run". Every reason but the last is the selector selecting nothing.

**(ii) The known culprits, through both selectors** (`culprits`; the index is HEAD's, a stated limit):

| Commit | Red it turned (record) | Narrow (`test_select.select`, the finder today) | Wide (+ `test_scanners`, check T's) |
|---|---|---|---|
| 20bcb62f | test_decline_staleness (CL-1380) | no | yes, by scanner |
| 93347e49 | test_decline_staleness (CL-1599) | no | yes, by scanner |
| ecb017c3 | test_single_history_channel (CL-1381) | no | yes, by scanner |
| d69aa54f | test_cl807_cache_pair_and_staleness | yes | yes |
| 867cf91e | test_f200_append_census (CL-1091) | no | yes, by scanner and STORE_CENSUS |
| 245af6d6 | test_f200_append_census (CL-1091) | no | yes, by scanner and STORE_CENSUS |

Narrow 1 of 6; wide 6 of 6.

**(iii) The record's windows, replayed** (`windows`, 11 distinct UNKNOWN reds of a file-reading test whose RED
CAUSE record lists its candidate code commits; the reds read UNKNOWN "over the budget" carry no candidate list and
cannot be replayed from the record, a stated limit):

| Red | Windows | Candidates per window | Wide selector maps to the red | Probes needed (`red_cause.probes_needed`) |
|---|---|---|---|---|
| test_decline_staleness | 5 | 81 to 352 | 2 to 3 | 5 to 6 |
| test_single_history_channel | 5 | 476 to 511 | 147 to 163 | 12 |
| test_cl1382_capability_inlet | 1 | 153 | 1 | 4 |

All 11 fit `MAX_PROBES` = 14; with the narrow selector none selected a commit. Not measured: whether the culprit is
among the selected commits in each window (the record does not name it); (ii) shows it is for the six known ones.
`test_single_history_channel`'s scan is broad (about 30% of commits), which costs probes, not correctness: each
probe proves its state.

The options:
- **O0, keep both as they are.** Broken on (i): the file-reading reds are the UNKNOWNs, and CL-1457 drafts them
  with no owner.
- **1a, the read index at B=15 against a lower bar.** Not re-broken here; the first round's gate stands (C1 RED).
  It moves a pre-registered bar, which is Hussain's.
- **1b, cheaper censuses.** Not re-broken here: a build per census, unscoped. The first round's dated note (A3's
  d69aa54f) supports it for the slow censuses. Carried, not chosen.
- **1c-wide, the finder selects commits with check T's selector** (`test_select.select` plus
  `test_scanners.scanners`, plus the store censuses' own walks): **survives step 1.** 6 of 6 known culprits
  selected (narrow 1 of 6); 11 of 11 replayable windows within the probe budget. It moves no threshold and reopens
  no ruling: scanners at the close are CL-677's, built; 24e394f9 keeps them off in the BUILDER's set only, which
  this leaves untouched. Attacks to carry into step 2: (1) it labels the reds, it does not prevent them, so CL-1390's
  red still lands once on a peer's close (it does name its owner there, so the owner fixes it rather than nobody);
  (2) a scanner over-selects, so a window can need more probes than today's ENV/UNKNOWN shortcut; (3) the scanner
  index is HEAD's, so a scan the test has since gained can select a commit the test did not read then (the probe
  decides, never the selector); (4) `test_cl1104_scheduled_store_writes` (24 UNKNOWN) walks by import reach, which
  no scanner reads: its reds are the store-census leg's, still to measure.
- **O5, `--scanners` on in the builder's focused set.** Broken as before: it reverses 24e394f9.

## 3. Step 2: sources, fetched and quoted from full text

A research leg (research-leg agent, 2026-12-23) read each row below. The first round's section 6 rows (Zhu et al.
2019, Shi et al. 2019, Legunsen et al. 2016, Rattle, testmon) stand for selecting tests that read files and are
not repeated.

**Q: when a culprit finder filters the commits it bisects by what the failing test reaches, what does it save and
what does it miss when the filter cannot see a dependency?**

| Grade | Source | Finding (verbatim excerpt) | Scope |
|---|---|---|---|
| A | An, Hong, Kim, Yoo, "Fonte", ICSE 2023, https://arxiv.org/html/2212.06376v3 (PRIMARY, full text) | Filter: "filtering out any commit that is not related to the evolution of code elements covered by the failing tests." Saving: "the size of search space can be reduced to 7% of its original size using only the coverage of the failing tests". Limit: "Fonte does not generalise to bugs that are caused by non-executable files, such as configuration changes." | Unreplicated, one group. Java, Defects4J, run-time coverage. No count of true culprits the filter dropped. Says nothing of files read by glob or listing. |
| A | Henderson, Dorward, Nickell, Johnston, Kondareddy, "Flake Aware Culprit Finding", ICST 2023, doi 10.1109/ICST57152.2023.00041, https://hackthology.com/flake-aware-culprit-finding.html (PRIMARY, author's full text) | "That set is filtered to remove tests that haven't been affected by a change to themselves or a build level dependency"; distance is a prior, not an exclusion: "the suspects with files closer to the test have a higher probability of being the culprit". | Unreplicated, industry track, one site (Google). Filters which TESTS run; not shown to drop versions from the bisection range. Data files not mentioned. |
| E (preprint, not peer-reviewed; argues the other way on static safety) | Wang, Pradel, Liu, "Names Are All You Need: Effective and Safe RTS for Python", arXiv 2605.25356 (2026), https://arxiv.org/html/2605.25356v1 (PRIMARY, first 100,000 of 106,214 characters read) | "BabelRTS is safe for 76.6% of commits"; cause: "runtime plugin loading via importlib, which BabelRTS's static-only analysis cannot capture." | Python, 500 commits, 10 projects. Ground truth is modified functions only, so a data file or a new file in a folder cannot register as a miss: an upper bound on safety for our case. Test selection, not culprit finding. |

**NOT USED (full text not readable this session; asked for through amos-assistant):** An & Yoo, ESEC/FSE 2021,
doi 10.1145/3468264.3473129 (ACM 403; Semantic Scholar lists it closed). **This matters:** `research/R-CL599-close-
results-reach.md` line 32 grades it A- and rests the narrow filter on it ("code commits enter the timeline only when
`test_select` selects the test from their paths"); its 87.6% figure reaches this note only second-hand, through
Fonte. Najafi, Rigby, Shang, ESEC/FSE 2019, doi 10.1145/3338906.3338944 (PDF did not decode).

**Decided on A:** filtering a culprit search by what the failing test reaches saves most of the search (Fonte, 93%
of the commit space), and the filter is only as safe as its view of the test's dependencies: Fonte states it does
not reach non-executable files. Henderson's design ranks suspects by distance rather than dropping them, which
leans against an exclusion the filter cannot justify. No source read measures culprits missed through glob or
listing reads: that leg rests on our own measurement (section 2 (ii), 5 of 6 known culprits dropped by the narrow
filter). The opposing preprint (E) says static-only selection is unsafe in Python where loading happens at run
time; it is shaped, not decided on.

**Reconciliation, so far.** Code (what runs): the finder filters by import closure; check T selects by closure plus
folder scans. Vault (what was ruled): CL-599's design cites a coverage filter (An & Yoo) and declares the UNKNOWN
consequence; CL-677 widened check T only; 24e394f9 keeps scanners off in the builder's set. Research: a reach filter
is right in kind and must see what the test reads. The disagreement is an **unbuilt intent**: CL-599 meant the
filter to be "what the failing test reaches" (its own source's criterion), and built it as import closure, which
for a census is not what the test reaches; CL-677 then built the folder reach for T and not for the finder.

## 4. Step 3: options refined, and the recommendation

**The seam already exists.** `red_cause_probe.close_causes` takes `select_tests` as a parameter and defaults it to
`test_select.select` (lines 174, 210-212). `adaptive_apex/governance/handoff_check.select_tests` (line 1041) is check
T's own composition: closure, then `test_scanners.scanners` under `SCANNER_RULE` (CL-677), with its own fallbacks.
The caller, `tools/handoff_check.py:47`, passes no selector. So the fix is a wiring, not a new selector.

**Options, refined and broken.**
- **C0, keep.** Broken in step 1.
- **C1, the finder selects with check T's selector:** `tools/handoff_check.py` passes
  `select_tests=lambda paths: HC.select_tests(list(paths))` to `close_causes`. One selector serves both the run and
  the search, so a red check T selected by folder scan has the commit that put a file in that folder in its
  timeline. `red_cause_probe` stays free of `handoff_check` (CL-601's purity: the import stays at the tool's edge).
  Survives: 6 of 6 known culprits, 11 of 11 replayable windows within 14 probes.
- **C2, C1 plus the census walks** (`suite_time.STORE_CENSUS` and the loop reach) per commit. Broken on cost: the loop
  reach is "about a minute" (`suite_time.loop_reach_files` docstring) and the finder runs the selector once per
  commit, up to several hundred per close. The CL-1104 test's reds (24 UNKNOWN) are the case it would serve; they
  are named as a leftover, not built.
- **C3, no filter: bisect every first-parent code commit.** Broken: the merged windows the record names exceed 1,024
  states ("N commits in the window need N probes, over the budget of N"), and it drops the saving the sources
  measure (Fonte: 93%).
- **C4, rank by selection instead of excluding (Henderson's prior).** Broken on scope: it is a Bayesian search in place
  of the deflaked bisection, which `research/R-CL599-close-results-reach.md` section 6 already carries as an E item.
  Not this row.

**RECOMMENDATION (CL-1103, CL-1390): C1, PROVISIONAL as R-CL1103-2.** What it does that the check does not require:
CL-1103 and CL-1390 ask for the BUILDER to select whole-tree tests; C1 does not prevent the first red. It gives every
file-reading red an owner the moment it lands: the closer whose close runs it is told PEER with the commit, the
session and its cluster, and `red_cause.peer_draft` drafts the row, so the culprit's session fixes it rather than
every queued close reading UNKNOWN until someone re-reads it by hand (CL-1380 and CL-1599 were each re-read by hand).
That is A12's option 1c made concrete, with no read index and no new number. **It does not close CL-1390 by
itself:** the builder's set still misses `test_decline_staleness`. CL-1390 stays OPEN with C1 as its route-around,
unless Hussain rules that an owned red on the close is enough (that question is R-CL1103-2's second part, (ii)).
If Hussain says no to (i), the revert is to drop the one keyword argument.

**Break-test before adopting (addendum 411's seven), on C1.**
1. *Reused holdout:* the six culprits and eleven windows are the step-1 measurement; the gate scores on the record's
   other reds (the PEER and OWN ones, located today) as the twin, and on windows the step-1 run did not read.
2. *Hindsight labels:* the culprits are the commits the record or a fix commit names (CL-1380, CL-1381, CL-1599,
   c774030d, CL-1091), not read off the tests.
3. *Small N per cell:* 6 culprits, 11 windows. No rate is claimed beyond the counts.
4. *Uncounted trials:* C0 to C4 counted here; the gate's arms are fixed in the pre-registration.
5. *Cost differences:* the wide selector adds `test_scanners.scanners` per commit (cached by `test_index_cache`,
   CL-754) and can add probes (single_history_channel: 12 against today's 0 located). Measured in the gate, in probes.
6. *A settled ruling it re-opens:* none. 24e394f9 keeps scanners off in the builder's focused set; this leaves that
   set unchanged. CL-677 put scanners in check T. CL-599's filter is kept, widened to its own source's criterion.
7. *An existing module it duplicates:* none; it reuses `handoff_check.select_tests` instead of writing a third
   selector. `capability_inventory --check culprit` names `red_cause`, `batch_close`, `standing_drafts` and two gates:
   none selects commits.

**Agreement:** (steps 1 to 3; re-read against the gate in section 6) the stores (5 of 6 culprits dropped) and the sources (a reach filter must see
what the test reads; Fonte's stated limit) agree that the finder's filter is the gap. They disagree on one point: no
source measures glob or listing reads, so that leg rests on our own 6 of 6.

## 5. Step 4: pre-registration (committed alone, before the gate)

Simulation leg: scripts/mc_r_cl1103_2_culprit_selector.py (the gate below, committed alone; results in section 6)

**Gate:** `scripts/mc_r_cl1103_2_culprit_selector.py`, committed ALONE after this pre-registration and before any
scored run. It imports nothing from the build (the build is one keyword argument in `tools/handoff_check.py`); it
composes the two selectors itself from the modules pinned here:
- `adaptive_apex/governance/test_select.py` at blob 495d3cda7421920efdf5ee840620d4f6245f96d5
- `adaptive_apex/governance/test_scanners.py` at blob 70c25fcb69b3f8a948e845243b4ab65398bbb6af
- `adaptive_apex/governance/red_cause.py` at blob 808d8a75edb40ad3972470874ccbfbe71e66c414
- `adaptive_apex/governance/handoff_check.py` at blob 5c021c62d4fb84aae8a84c67d3b8c2e5ebab8e02

The gate refuses to score if any pinned blob differs from the tree it runs on.

**Arms on the same path (R-24).** NARROW (RED, today's finder): `test_select.select(paths)["tests"]`. WIDE (GREEN,
C1): NARROW plus `test_scanners.scanners(paths)`, which is `handoff_check.select_tests` with `SCANNER_RULE` True and
the regex retired. Inputs: `git show --name-only` of each commit; the close record
`data/governance/close_runs/*-run*.txt` (live tree, read-only), every `RED CAUSE` JSON line.

**Populations, fixed now.**
- PLANTS: the six culprit commits of section 2 (ii), with the red each turned.
- LOCATED: every distinct (red file, named commit) of a RED CAUSE record labelled PEER or OWN whose `commit` is a
  code commit (the twin: reds today's finder already locates).
- WINDOWS: every distinct (red file, candidate list) of a RED CAUSE record of ANY label carrying a non-empty
  candidate list, EXCLUDING the eleven step-1 windows (their keys are printed and dropped by the gate).

**Criteria, fixed now (each with its materiality):**
- **K1 (plants).** WIDE selects the red file at 6 of 6 plants; NARROW at most 1 of 6 (materiality: the arms must
  differ on at least 5).
- **K2 (twin, no loss).** For every LOCATED pair, WIDE selects the red file at the named commit wherever NARROW does
  (a superset, so 100%); and WIDE selects it at least as often as NARROW over all LOCATED pairs. Any loss fails.
- **K3 (budget).** Over WINDOWS, the share whose WIDE selection for the red file needs at most `MAX_PROBES` = 14
  probes (`red_cause.probes_needed`; 0 selected counts as within) is at least 0.90. The 0.90 is a priori: below it
  C1 would trade UNKNOWN for over-budget on more than one red in ten.
- **K4 (selector cost).** The median wall seconds of one WIDE selection per commit over PLANTS and a fixed sample
  (the first 50 distinct commits of WINDOWS in file order) is at most 5 s. A priori: the finder selects once per
  commit, hundreds per close, so 5 s at 300 commits is 25 minutes, the order of one probe budget.

**Randomness.** None: every population is the record or git, read in file order. So there is no seed to vary; the
fresh-seed requirement is met by K3's held-out population (windows the step-1 run did not read). A failed K1, K2 or
K3 is recorded as found and C1 does not land on it; a failed K4 is recorded and the build is reconsidered for cost.

## 6. Step 4: results (against the pre-registration 38f540eb)

Simulation leg, first gate: scripts/mc_r_cl1103_2_culprit_selector.py (gate fbf28262, committed alone after 38f540eb), run
once, 2026-12-24, at fbf28262 over the close record as it stood (335 run files). Exit 1. **Verdict: RED.** Record
`artifacts/mc_r_cl1103_2/run_20261224.json`; console `research/cl1103/gate_run.out`.

| Criterion | Result |
|---|---|
| K1 plants | **held.** WIDE 6 of 6, NARROW 1 of 6. |
| K2 located twin | **held.** 26 distinct (red file, located code commit) pairs; WIDE selects the red file at the named commit in 20, NARROW in 17; none lost. The 9 NARROW misses were located today only through CL-609's refinement. |
| K3 held-out windows | **FAILED: empty population.** Every candidate-bearing RED CAUSE record of the close record is one of the eleven step-1 windows (11 dropped, 0 left). The record writes a candidate list only for the refined "turned red by one of N" UNKNOWN; the over-budget UNKNOWNs carry none. The share is undefined, which the pre-registration reads as a fail. |
| K4 selector cost | **held.** Median 2.03 s per commit over 6 commits (the sample came only from PLANTS, as WINDOWS was empty), bar 5 s. |

**What the RED says (R3: where the result does not move the verdict, that is the finding).** The pre-registration
was mis-specified in the same way as the first round's twin: it assumed a held-out population the record does not
hold. C1 selects every known culprit and loses nothing it sees today, but whether it stays within the probe budget
on windows it was not designed on is NOT MEASURED. **Nothing is built for CL-1103 or CL-1390 on this note**, and K3
is not redefined here: redefining it in this act would change the check to admit the build.

**Next, for its own pre-registration (not this one):** reconstruct held-out windows from git rather than the record.
For each record UNKNOWN red of a file-reading test without a candidate list, the window is the closer's hand-out day
(board) to the close's pinned head (run file), and the gate counts WIDE's selection over its first-parent code
commits. That is a new population and a new criterion (K3'), pre-registered and committed before its run, and the
results go in a section of their own.

**Agreement:** the stores (5 of 6 culprits dropped, file-reading reds UNKNOWN), the sources (a reach filter must see
what the test reads; Fonte's limit) and the gate's K1, K2 and K4 agree that C1 closes the selection gap at a cost of
about 2 s per commit. They DISAGREE on readiness: the budget leg (K3) had no held-out data, so the recommendation
stands untested on its cost in probes, and R-CL1103-2 is not READY to build or present.

## 7. Step 4, second gate: pre-registration of K3' (committed alone, before its gate)

Section 6's K3 stands as recorded (FAILED, empty population). K3' is a NEW criterion on a NEW population, written
before any run of it, so the budget leg is measured rather than assumed. Nothing is built in between.

**Gate:** `scripts/mc_r_cl1103_2_k3_windows.py`, committed ALONE after this section and before any scored run. It
pins, besides section 5's four blobs:
- `adaptive_apex/governance/red_cause_probe.py` at blob fdb0da14adf9c3fe98bb35909c4d1b021f6f4883
- `adaptive_apex/governance/assignments.py` at blob 7448f7098481d6e6c6dd0d9a75992a4f0431dd5f

**Population W', fixed now.** Every distinct (run file, red file) of a `RED CAUSE` test record in
`data/governance/close_runs/*-run*.txt` labelled UNKNOWN with NO candidate list, whose red file is one of the nine
file-reading tests named in this note: `test_cl1104_scheduled_store_writes`, `test_decline_staleness`,
`test_single_history_channel`, `test_f199_stepping_view`, `test_cl1382_capability_inlet`, `test_cl1441_bare_key`,
`test_cl853_tool_console_utf8`, `test_cl807_cache_pair_and_staleness`, `test_f200_append_census`.

**The window, reconstructed as the finder builds it.** From the run file: the cluster, the session and the pinned
HEAD of its `HANDOFF CHECK <cluster> (session <S>, HEAD <sha>)` line, and the run's instant from its file name. The
hand-out day is the newest board hand (`assignments.load` over the live tree, read-only) of that cluster to that
session handed on or before the run's day. Code events: `red_cause_probe.history(repo, head, day_start(handed_on),
"code")`. Vault events: the vault's first-parent commits with commit time from the hand-out day's start to the
run's instant (the vault head of the time is not in the run file; a stated approximation). A window whose cluster,
session, head or hand cannot be read is COUNTED as unreadable and excluded, and the count is reported.

**The arms, as in section 5.** For each window, n = (code events whose WIDE, resp. NARROW, selection holds the red
file) + (vault events), and the head is counted once if not selected (`ending_at_head`). Probes needed =
`red_cause.probes_needed(n)`.

**Criteria, fixed now:**
- **K3'a (budget).** The share of readable W' windows whose WIDE probes needed is at most `MAX_PROBES` = 14 is at
  least 0.90 (the bar of K3, unchanged).
- **K3'b (materiality).** WIDE selects at least one code commit for the red file in at least 0.90 of readable
  windows (a window whose red was turned by a code commit must offer one); NARROW's share is reported beside it.
- **K3'c (coverage of the population).** At most 0.25 of W' is unreadable; above that the result is reported and
  not scored (the reconstruction failed, not C1).

**Randomness.** None. The R24 literal lists a fixed seed only so the ratchet has a fixed run; no draw uses it.
A failed K3'a or K3'b is recorded as found and C1 does not land; K3'c failing records the reconstruction as the
finding.

## 8. Step 4, second gate: K3' results (against the pre-registration 7c4a2f61)

Simulation leg, second gate: scripts/mc_r_cl1103_2_k3_windows.py (gate 477db65b, committed alone after 7c4a2f61;
its vault path routed through `vault_path.vault_root()` at 7c980652 during the run, the same folder, checked).
**Disclosed:** the first scored run was stopped by the session's own 7,000 s wall limit with no verdict
(`research/cl1103/k3_run_stopped_at_7000s.out`); the same pre-registered gate was then run once to completion
(`research/cl1103/k3_run.out`, record `artifacts/mc_r_cl1103_2/k3_windows_20261224.json`). Exit 1. **Verdict: RED.**

| Criterion | Result |
|---|---|
| K3'c population | scored: 56 of 56 windows readable |
| K3'a budget | **FAILED.** WIDE 0.732 within `MAX_PROBES` (41 of 56), NARROW 0.750; bar 0.90 |
| K3'b materiality | held: WIDE and NARROW both offer at least one code commit in 56 of 56 |

**What it says (R3).** The rebuilt windows hold 1,000 to 5,000 code commits (median per red 1,221 to 4,953). The
reason: a close's run file is REUSED by later runs of the same close, so its `HANDOFF CHECK ... HEAD` line is the
newest run's head while the hand-out day is the first hand's: the approximation section 7 stated, and larger than
assumed. At that length both selectors already pick hundreds of commits and both sit at the 14-probe limit, so
**C1 does not move the over-budget class.** That class is the window's length and the probe budget, which
CL-878 and CL-1540 (`research/R-CL1540-close-localisation-budget-four-steps.md`) own. C1 does move the other
class: the reds the finder REACHED but could not refine (section 2 (iii), K1, K2). Nothing is built on this note.

**Agreement:** the stores and the sources agree that the finder's filter misses file-reading culprits (5 of 6),
and K1 and K2 agree that C1 fixes the selection without loss. K3' DISAGREES with C1 as a fix for the UNKNOWNs
CL-1103 and CL-1390 carry on the record: most of those are over budget for window length, which C1 leaves as it
is. **R-CL1103-2 is not READY.** The honest recommendation narrows to C1 as a selection fix only, with the budget
class routed to the close-localisation budget rows. It goes to the sitting with this record, unbuilt.
