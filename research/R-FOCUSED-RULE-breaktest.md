# R-FOCUSED-RULE: break test of the focused-test rule (ledger 20690e1e; FIX_DRILL dated rule 3b1e0c61)

Session A1, 2026-11-13, worktree wt-A1. Asked by amos-assistant on Hussain's "do it", because the rule went
live before being break-tested. Research only: nothing is built here.

**The rule under test.** Before landing, a builder runs only its own new and changed tests, its gate and
plants, and `test_select.direct` of each changed path. The close (`handoff_check.select_tests`: the closure
plus the CL-677 folder scanners) stays the full gate.

## 1. Pre-registration (written and committed BEFORE the attribution below is computed)

**What had been seen before this was written:** the record formats, the number of close runs (82), how many
carry a red-cause label (22), and that 25 runs have a failing test line and 27 a failing gate line. No run had
been attributed to its fold, and no focused set had been computed.

**The unit.** One close run in `data/governance/close_runs`.

**A MISS.** A red the close found that:
- (i) is the fold's OWN regression: red at the fold's head, and introduced by the fold's own commits,
  read from the run's own words ("FOLD: GREEN->RED", red-cause OWN), or, where the run carries no label,
  green at the fold's base on re-run;
- (ii) is NOT in the focused set computed from the fold's own changed paths at its base: its new and changed
  tests, the gates it changed, and `test_select.direct` of each changed path.

A red owned by another fault, another session's lines (PEER) or the environment (ENV) is not a miss. It is
counted separately, under (c) below.

**The miss rate.** Close runs with at least one miss, over close runs that reached their test and gate
checks.

**THE THRESHOLD, fixed now:**
- The miss rate is MATERIAL when the lower end of its Wilson 95% interval is at least **5%**. A miss in 1 build
  in 20 is too many for a gate that is the only full check.
- The miss rate is a CONCERN, reported but not acted on alone, when the point estimate is at least **15%** and
  the interval is too wide to call material.
- Basis, chosen a priori: the close's NOT CLOSED rate today is the comparison, and 5% is a third of the
  smallest NOT CLOSED rate a slow queue tolerates without visible backlog. This is a judgement, stated as
  such.

**THE DECISION, fixed now:**
1. Not material: **KEEP** the rule as it is.
2. Material, and at least two thirds of the misses fall in ONE named set that is cheap to run (for example
   the CL-677 folder scanners): **ADD that set** to the focused set.
3. Material and dispersed: **ADJUST** to the closure set for changes to shared infrastructure only (files
   imported by more than a stated number of test files), and focused otherwise.

**Also measured, not part of the decision:**
- (b) the extra close load from misses: misses times the median close duration;
- (c) how often a landed red reached a peer's close before its owner's close reported (PEER labels and "another
  OPEN fault owns" lines);
- the time saved per build: closure-set duration against focused-set duration.

## 2. Results

(to be written after the commit of section 1)
