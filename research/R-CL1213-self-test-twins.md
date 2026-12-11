# CL-1213: the authority ladder's mutation recall cannot read below 1.0 for four of six suites

Cluster F20-HEALTH-ESTATE, engineering row (no ruling). Session A10, worktree wt-A10, 2026-12-10.

## Route (R4, with file and quote)

The defect claim, vault `05-build/open-items.md`, CL-1213: *"`drill_correct` drills only a gate that passes
everything and never the CORRECT checker, so it reads 1/1 even when mutation detection catches nothing;
`drill_grounded`, `drill_alive` and `drill_productive` plant with no healthy twin, so a check that fires on
every input also reads 1.0"*.

Step 2, the failing thing's own docstring, `adaptive_apex/health/self_test.py` `drill_correct`: *"The drill of
the drill: a deliberately blind gate must be reported as missing everything; a seeing gate must catch
everything."* The code runs only the blind half. The module's own later drills state the rule the early ones
lack: *"Each drill runs the SHIPPED check and counts a plant caught only while its healthy twin on the same
path reads GREEN: a check that reds on everything scores zero."* Contradiction between two owners in one file
(clause (a)): that is the finding.

## Differential

- **D1, the drills cannot discriminate** (no twin, half a control): predicts a degenerate check scoring full
  recall. **D2, the drills discriminate and the checks are simply good**: predicts a degenerate check scoring
  below 1.0. Separated by planting degenerate checks (the plants below): on HEAD they score 4/4 and 1/1, so D1.
- **D3, recall is computed wrongly downstream** (`authority.py`): ruled out by reading `run_self_test`, which
  divides the drill's own (caught, planted).

## Gap

What is missing: a healthy twin in three drills, and the seeing and refusing controls in the fourth. What the
system does today: `data/health/authority_ladder.json` records `mutation_recall` 1.0 on all six suites,
whatever the checks do, and the L report prints it beside each suite.

## Classification

Health-checker self-test. No money, venue order, universe, compliance, s51 or s46.3 amendment, append-only
rewrite or external send. No new number: `drill_correct` now returns (k, 3), three controls named in its own
docstring; the other drills keep (k, n). Health-checker upgrades need no ruling (F20 cluster note, Hussain
2026-10-05).

## Pre-mortem

Assume this failed in a month. (1) A twin was chosen so close to the plant's threshold that a healthy check
flickers and the suite reads 0 on a good night: answered by twins at the baseline itself (age 1.0 on a 1.0
baseline; a point equal to the chart's centre; a citation that matches its record exactly). (2) A suite's
recall drops from 1.0 to 0.75 and quarantines a checker that was fine: not possible from a twin alone, since
a twin failing scores the whole drill 0, which is the intended reading of a check that cannot tell healthy
from broken. (3) The oracle "seeing" gate passes a mutation that changes nothing: `plant_defect` is
non-equivalent by construction (its docstring), and the control asserts every defect is caught.

## Own measurement (derived from data, live tree, 2026-12-10)

`data/health/authority_ladder.json`: mutation_recall 1.0 on all six suites (alive.deadlines,
architecture.append_only, correct.mutation_drill, double_loop.reask, grounded.deterministic,
productive.charts); three QUARANTINED, three AMBER_ONLY.

## Sources (graded)

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | Jia and Harman (2011), "An Analysis and Survey of the Development of Mutation Testing", IEEE Transactions on Software Engineering 37(5) | (paraphrase, not a quote) the mutation score is killed mutants over non-equivalent mutants | a score is a ratio against mutants that a healthy program SURVIVES; without the healthy run, "killed" has no meaning |
| A | Papadakis et al. (2018), "Are Mutation Scores Correlated with Real Fault Detection?", ICSE 2018 (argues the other way) | (paraphrase, not a quote) the correlation between mutation score and real fault detection weakens once test-suite size is controlled | a perfect recall on planted breaks says little about real faults: the fix makes the recall honest, it does not make it a measure of real-fault detection |

Both are paraphrased from memory of the papers, not fetched in this run, and are marked so; neither decides the build, which
rests on the module's own rule (Route) and the plants.

## Simulation

None owed: no figure, threshold or policy moves.

**Simulation leg (planted run):** tests/test_cl1213_self_test_twins.py

## Reconciliation

Code: four drills without the twin rule the same module states for its newer drills. Vault: the row, and the
ruled authority ladder (H12: *"a suite that misses one planted break cannot hold RED"*). Research: a mutation
score is defined against a healthy baseline. All three agree; the code is behind its own rule.

**Agreement:** code, vault and research agree on the rule; they disagree with the four drills as written,
which is the defect. Papadakis et al. bound what the repaired recall means.

## Plants (run on HEAD and seen to fail)

`tests/test_cl1213_self_test_twins.py`: a citation check that reds everything, an alive check that ambers
everything, a chart that ambers everything, and a mutation drill that reports every defect missed. On HEAD
they score full recall (4 < 4, 1 < 1 fail: 4 failed, 2 passed); with the build, 6 passed. The GREEN twin
asserts the shipped checks still score full recall.
