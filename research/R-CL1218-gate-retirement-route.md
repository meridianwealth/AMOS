# R-CL1218 — the gate estate's census and its governed retirement route

F118 / CL-1218, session A4, worktree wt-A4, 2026-12-23. Base 00460923 (synced). The register row's own
classification: *"no for the census and the retirement route; retiring any gate that stands on a ruled
pre-registration stays Hussain's per gate, through that route"*. The first per-gate retirement is already ruled:
R-CL1153-1, RULED by Hussain in addendum 1863, option D, his words *"can we not just retire those two stale
checks?"* and then *"retire the old checks"*, of `scripts/mc_rcl616_7_tracker.py` and
`scripts/mc_rcl616_7_tracker_v2.py`, *"until CL-1218's retirement route removes them, A' accepts exactly their
known RED clauses"*.

## Route (R4, in order)

**The claim, with its file and quote.** `adaptive_apex/governance/release_gates.py`, `gate_index`: every
`scripts/mc_*.py` on disk enters the index (*"for p in sorted((root / "scripts").glob(GATE_GLOB))"*, and the
`imports` path through `gate_closure.gate_indices` the same), and `select` selects every indexed gate whose closure
a change reaches. Nothing between the glob and the selection can take a gate out: the only `exclude` in the file is
CL-416's series-clock one, empty and unrelated (the comment at line 137).

1. Our own data: `data/governance/gate_verdicts.jsonl`, live tree, read 2026-12-23 (section Own measurement):
   the two ruled-retired trackers read RED 26 of 26 each, through 2026-12-23, nine days after the ruling's
   evidence and one day after the ruling. They are still selected and still run.
2. The failing thing's own docstring: `gate_index` documents the closure only; `accepted_reds`' docstring says an
   entry *"is removed when its gate is GREEN again"*: neither names a retirement, and the R-CL1153-1 ruling names
   CL-1218's route as the thing that removes the two entries.
3. Provenance and scope: the row's own figures (2026-12-09, 830767de). They are re-measured below on today's
   store; the scope is unchanged (head side, the store begins 2026-11-06).
4. Who consumes the index: `release_gates.gate_release` (the nightly promotion and the release build),
   `handoff_check` (the close, three call sites), `tools/batch_close.py` and `red_cause_probe`. All four go through
   `RG.gate_index`; so a filter there reaches every selector, and a filter anywhere else misses one.
5. The store that records what happened: as step 1. **Step 1 answered**: a ruled retirement has no mechanism, and
   the estate has no census.

## Differential

| Candidate gap | Evidence that separates | Verdict |
|---|---|---|
| G1. No route takes a gate out of selection with a recorded authority, and no census says which gates earn their place | `gate_index` has no filter; the two ruled-retired gates still run; no module reads the verdict store per gate across the estate (`gate_budgets` reads only budgeted gates' TIMEOUTs, `gate_verdicts` reads one key's GREEN) | **this** |
| G2. Deleting the file is the route (`git rm`) | 7 deletions ever (the row); a deleted gate takes its four-step note's gate leg with it (`ask_readiness` reads the gate file at the note's commits), and the sitting asked to RETIRE, not to destroy evidence; 15 modules glob `mc_*.py` for other purposes (r24 conformance, record shield, census tools) and read history from the file | refuted as THE route: deletion stays possible, but it is not governed and loses the record |
| G3. Each failing gate is its own row (the status quo, CL-1148..CL-1153) | it handles a gate that fails; it cannot handle a gate that is right to stop running (superseded, answered), and nothing measures the estate as a whole | refuted: per-row handling is what produced the 282 never-GREEN gates |
| G4. The accepted-reds list is the route (add every stale gate as accepted RED) | an accepted RED still RUNS (cost), still FAILS on any new clause, and the ruling explicitly calls A' an interim *"until CL-1218's retirement route removes them"* | refuted |

## Gap (R3)

**Missing:** (a) a governed retirement route: one list, read by the ONE index every selector uses, that takes a
gate out of selection while keeping its file, and that refuses an entry without authority; (b) a census of the
gate estate from the verdict store, per gate and in total, with its cost.
**Today, in its absence:** a gate once written is selected forever unless someone deletes the file by hand; the
ruled retirement R-CL1153-1 is carried as two accepted REDs that still run every night; nothing says how many gates
never give a verdict or what they cost.

**What the mechanism does that the check does not require.** The check is "the two trackers are not selected".
The mechanism (i) applies to every gate, present and future, through one list; (ii) keeps the gate's file, so a
four-step note's gate leg still reads; (iii) refuses an entry whose gate cites a ruling or a pre-registration
unless the entry's authority is a ruling id RULED in the ledger addendum it names — the row's own line that such a
retirement is Hussain's per gate, enforced in code; (iv) refuses a gate both accepted RED and retired (one list
accepting what another retires); (v) refuses a successor that is missing or itself retired; (vi) counts the estate
— NEVER_VERDICT, NEVER_GREEN, ALWAYS_GREEN, MIXED, UNSEEN, RETIRED — with gate-hours, and names candidates without
retiring any.

## Classification

Engineering, by the row's own cell ("no for the census and the retirement route"). Not money, a venue order, the
universe or compliance; no §51/§46.3 amendment (no gate's criterion, threshold or scenario changes; a retired gate's
bytes are untouched); no append-only rewrite; no external send; no NEW NUMBER in a decision path (the census's
classes are counts of a store, and it decides nothing). The one retirement it carries is ruled (R-CL1153-1,
addendum 1863). Every other candidate it lists stays a candidate until its own authority exists.

## Pre-mortem

Assume this fix failed in a month. Why?
- **A retirement hid a regression.** A retired gate was the only one covering a module, and a later change broke
  that module silently. Answer in the build: a retired gate needs a successor or an explicit reason; the census
  reports modules whose ONLY covering gates are retired (`orphaned_by_retirement`), so the loss is named, and the
  release reading's `ungated` list already names a changed module no gate covers.
- **The list became a dumping ground.** Sessions retire inconvenient REDs instead of fixing them. Answer: the
  authority test — a gate citing a ruling or pre-registration needs a RULED ruling id found in the named addendum;
  an engineering authority needs a register row id, and the tool prints every entry with its authority on every run.
- **A different selector kept running retired gates.** Answer: the filter is in `gate_index`, which all four
  consumers call (Route step 4); a test pins that `gate_index` drops the entries on the `imports` and `legacy` paths.
- **The close read the retired list from the wrong tree.** The close builds an index of the HEAD tree
  (`GC.tree_at`), but imports this module from the running code. Accepted: the same is true of `accepted_reds`, and
  a retirement landing in a commit applies from that commit's code on; recorded as a LIMIT.
- **The census over-counts.** A gate older than the store (2026-11-06) may have read GREEN before it; a gate run
  only on the base side is UNSEEN. Stated in the output; the census names, it does not retire.

## Research (graded)

Read in full by a research leg on 2026-12-23 (texts through a PDF-to-text proxy; every quote is verbatim-pending
until the R1/V1 checks run on this note). Scale of addendum 411; PR-1 = peer-reviewed, one study (not A).

| Source | Read in full | Grade | Finding, scope | Bears on |
|---|---|---|---|---|
| Graves, Harrold, Kim, Porter, Rothermel, "An Empirical Study of Regression Test Selection Techniques", TOSEM 10(2) 2001, doi:10.1145/367008.367020 | yes | A (direction, replicated by Shi 2014); figures PR-1 | ARGUES AGAINST removal: minimised suites found a median 16% of the faults retest-all found (§4.3.1, *"On the median, minimization test suites found 16% of the faults that would have been found by retest-all"*); small C programs | no retirement by redundancy; the census retires nothing |
| Shi, Gyori, Gligoric, Zaytsev, Marinov, "Balancing Trade-offs in Test-suite Reduction", FSE 2014, doi:10.1145/2635868.2635921 | yes | A (direction); figures PR-1 | ARGUES AGAINST: coverage reduction lost up to 20.5% of killed mutants, growing as code evolves (§1, *"the removed tests could detect faults that the remaining tests ... would not detect as software evolves"*); 18 Java projects | deselection must be reversible: the file stays |
| Memon et al., "Taming Google-Scale Continuous Testing", ICSE-SEIP 2017, doi:10.1109/ICSE-SEIP.2017.16 | yes | PR-1 | 91.3% of targets never failed; never-failing tests are run LESS OFTEN, not removed (p.232); one company, one month | ALWAYS_GREEN is never a retirement class here (REASONS has none) |
| Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014, doi:10.1145/2635868.2635920 | yes | PR-1 | ARGUES AGAINST: 24% of flaky-test fixes changed the code under test, 94% of those a real bug (Table 1, *"Flaky tests should not simply be removed or disabled"*) | NEVER_GREEN / MIXED are not retired for failing: a RED is a cure route, not a retirement reason |
| Kim, Yang, Yang, Chen, "How Disabled Tests Manifest in Test Maintainability Challenges?", ESEC/FSE 2021, doi:10.1145/3468264.3468609 | yes | PR-1 | 41% of disabled tests never resolved; only 32 of 131 re-enabled after the fix; *"many disabled tests are not referenced in issue reports and are not tracked by any software artifact"* (§6.1) | every entry carries authority, date, reason and successor, and the census prints them on every run |
| Bhatta, Kendemah, Jha, "Understanding Test Deletion in Java Applications" (MSR 2025, venue unconfirmed) | yes | PR-1 | 91.4% of deletions obsolete, 7% redundant (20% of those lost mutation score), 1.6% failing placeholders; 7 Java projects | SUPERSEDED / ANSWERED is the dominant safe class in practice |
| Parry, Kapfhammer, Hilton, McMinn, "A Survey of Flaky Tests", TOSEM 31(1) 2021, doi:10.1145/3476105 | yes (tail unread) | secondary | removal is *"not a true repair"* (§6.2.1) | as Luo |
| Rothermel et al. ICSM 1998 and STVR 2002 (doi:10.1002/stvr.256); Pinto, Sinha, Orso FSE 2012; Yoo and Harman survey | no | NOT USED (abstract only or unreachable) | — | — |

### The graded legs, in the grade-first form R-24 (c) reads (the sources above, restated, none new)

| Grade | Source (read in full; the table above) | Bears on the build |
|---|---|---|
| A | Graves, Harrold, Kim, Porter, Rothermel, TOSEM 2001, doi:10.1145/367008.367020 (direction replicated by Shi 2014) | removing tests loses fault detection: the route deselects, keeps the file, and retires nothing automatically |
| A | Shi, Gyori, Gligoric, Zaytsev, Marinov, FSE 2014, doi:10.1145/2635868.2635921 (direction replicated by Graves 2001) | a removed test's value moves as code evolves: retirement is reversible (remove the entry) |
| B | Kim, Yang, Yang, Chen, ESEC/FSE 2021, doi:10.1145/3468264.3468609 (peer-reviewed, one study; sells nothing) | untracked disabled tests rot: every entry carries authority, date, reason, successor |
| B | Luo, Hariri, Eloussi, Marinov, FSE 2014, doi:10.1145/2635868.2635920 (peer-reviewed, one study; sells nothing) | failing is not a retirement reason: no REASON admits it |
| B | Memon et al., ICSE-SEIP 2017, doi:10.1109/ICSE-SEIP.2017.16 (one company's own measurement; sells nothing named) | always-passing tests are run less often, not removed: ALWAYS_GREEN is never retired |

Decided on A: the direction that removing tests loses fault detection (Graves, Shi) is why the route DESELECTS and
keeps the file, and why no class is retired automatically. B-shaped by Kim (records) and Bhatta (superseded as the
common class). **E (worth pre-registering):** whether a sample of the 190 NEVER_VERDICT gates, repaired, would give
verdicts; no source measures that class, so it is not decided here.

## Reconciliation

- **Code** (what runs): no retirement; the two ruled trackers run nightly; `accepted_reds` carries them as A'.
- **Vault** (what was ruled): the row says the route is engineering and per-gate retirement on a ruled
  pre-registration is Hussain's; R-CL1153-1 (addendum 1863) rules two retirements and names this route as the one
  that removes them.
- **Research**: removal loses detection (A); untracked deselection rots (PR-1); superseded is the common safe class (PR-1). It agrees with the vault's line that retirement is a governed, per-gate act, and with keeping the gate file.
- **Where they disagree, and why:** the code and the vault disagree on the two trackers — ruled retired, still
  running. Cause: an unbuilt intent (the ruling names a route that did not exist). The accepted-reds docstring's
  removal rule (*"removed when its gate is GREEN again"*) does not cover a retirement: a stale document for this
  case, extended by a dated note in the build.

## Own measurement

Derived from data, `data/governance/gate_verdicts.jsonl` in the live tree (43,378 rows, head side 41,179, 42 run
days 2026-11-06 to 2026-12-23), against `scripts/mc_*.py` on this tree at 00460923 (836 files), read 2026-12-23
(`research/cl1218/census_2026-12-23.txt`):
- 816 gates have a head verdict, 20 on disk have none (UNSEEN).
- NEVER_VERDICT (only NO_SIGNAL or NEEDS_ARGS) 190; NEVER_GREEN (some RED, TIMEOUT or ERROR, no GREEN) 92 (90 once the two retired trackers read RETIRED);
  ALWAYS_GREEN 371; MIXED 163.
- Head gate-hours 3,543.6 over the 42 days; the 282 never-GREEN gates (both classes) took 238.4 (6.7%).
- The ruled pair: `mc_rcl616_7_tracker.py` RED 26/26, `_v2` RED 26/26, both last run 2026-12-23; the successor
  `_v3` GREEN 22/22.
- The CL-1094 note's D3 set (superseded or answered research gates): cl780 RED 45, rcl978_1 walk-forward RED 31,
  rf193 RED 25, r_cl1021_1 RED 25, cl993 RED 34, cl994 RED 31 — each with a GREEN successor or an answered record,
  none ruled retired: CANDIDATES for the route, each Hussain's per gate where it stands on a ruled pre-registration.

## Simulation leg

**Simulation leg (planted run):** tests/test_cl1218_gate_retirement.py

No figure, threshold or policy moves (the census counts a store; the route moves no criterion), so no Monte Carlo:
the plants are the simulation. 12 tests, 8 plants and 4 twins. Before wiring (`research/cl1218/plants_prewire_00460923.txt`)
the two plants that read the wiring were RED: `gate_index` kept a retired gate, and the committed list was refused
for the trackers being accepted RED as well; on 00460923 itself the module does not exist, so every test errors on
import. After: 12/12, with `tests/test_cl1153_1274_f149.py` and `tests/test_cl474_accepted_reds.py` 50 collected,
50 passed before and after (`research/cl1218/s2_counts_before.txt`, `..._after.txt`; 62 with the new file), the
A' tests now carrying the interim entries explicitly (edited by function identity). The real index:
834 of 836 gates, the two trackers out, v3 in (`research/cl1218/gate_index_after.txt`); the census tool on the live
store: refusals none (`research/cl1218/gate_census_2026-12-23.txt`).
Scenario coverage against the research: reversibility (file kept, entry removable), records (authority, date,
reason, successor printed), never-pass not retired for failing (no such REASON), always-pass never retired (no
such REASON), superseded as the admitted class: each is a plant or a refusal above.

## Break-test (step 14)

- Reused holdout, hindsight labels, small N per cell, uncounted trials: none apply; no fitted figure, the census is
  a count of the whole store.
- Cost differences: none; no cost enters.
- A settled ruling it re-opens: none. It carries R-CL1153-1 (addendum 1863) out as ruled, and removes the A' entries
  the ruling called interim ("A' meanwhile"); R-CL616-7 (addendum 1630) stands on v3, which stays selected.
- An existing module it duplicates: no. It reads the ledger through `ruling_record.addendum_block` /
  `ruled_segments` and the store through `gate_verdicts.read`; `gate_budgets` reads only budgeted gates' TIMEOUTs
  and decides a different question; `accepted_reds` keeps a gate RUNNING and is the opposite act.
- What broke and was fixed: the first build let an accepted RED and a retirement stand on one gate; the refusal
  was added and the two A' entries removed.
- LIMIT carried: the close imports the list from the running code (as with `accepted_reds`). The D3 candidates
  (cl780, rcl978_1, rf193, r_cl1021_1, cl993, cl994) cite rulings or pre-registrations, so each needs Hussain's
  per-gate ruling; asked through amos-assistant, not taken.

**Agreement:** the store (the two trackers RED 26/26 each, still selected after the ruling), the code (no filter in
`gate_index`, every selector through it) and the vault (the row's route is engineering, per-gate retirement on a
ruling is Hussain's; R-CL1153-1 ruled two) agree on the gap; the research agrees on the shape (deselect, keep,
record, never retire for failing or for always passing). Where they disagree: the research measures unit tests on
code, not Monte Carlo gates, so the transfer is unmeasured; and the NEVER_VERDICT class has no source at all (the E
item above), which is why the route admits it only under an authority and the census names it without retiring it.

## Contract (step 11) and diagnosis (step 4), written here

`fix_loop.py diagnose CL-1218` refuses (*"CL-1218 is not a live row in the queue (state absent); only the checker
opens rows"*), so, as before for rows outside the queue, both are written in the note.
**Diagnosis:** class K00:design (benchmark FAULT_CLASS's entry for CL-1218); locus
`adaptive_apex/governance/release_gates.py` (`gate_index`); gap as section Gap; alternatives G2-G4 of the
Differential.
**Contract:** by 2026-12-30, WILL GO QUIET: no head row in `data/governance/gate_verdicts.jsonl` for
`scripts/mc_rcl616_7_tracker.py` or `_v2.py` dated after the first release built on the landing commit.
MUST NOT MOVE: every other gate stays in `gate_index` (834 = 836 - 2 on this tree), `tools/gate_census.py` reads
`refusals: none`, and `mc_rcl616_7_tracker_v3.py` stays selected and GREEN.
