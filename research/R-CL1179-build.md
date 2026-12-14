# R-CL1179 build: the hunt's bar sizes read through one reader that refuses by name, with 1w and 1mo excluded on evidence (F131 / CL-1179)

Session A11, worktree wt-A11, 2026-12-14. A PROVISIONAL build of R-CL1179-1's recommendation O1'. The four steps are
in `research/R-CL1179-weekly-monthly-arms.md` (READY on `tools/ask_readiness.py` at a8082da2). Hussain rules after.

## Route (R4)

The claim, with its file and quote: `scripts/loop_background.py` (main) builds the hunt's cells
`for iv in hunt_ivs.get(c, ["1d"])` over `config/hunt_config.yaml`'s lists, which hold five sizes and none longer
than 1d. The four-step note's Route section carries steps 1 and 3. The claim survives: no longer size was ever
weighed, and nothing records why none is hunted.

## Differential

- **G1, an unrecorded exclusion (chosen).** The longer sizes are absent from a list, and nothing records that they
  were considered or why. Evidence: the config comment names only the intraday vendor, and the four-step note's
  section 1.0 shows that 0 looks were ever made at 1w or 1mo.
- **G2, a missing arm.** That is, weekly and monthly cells should be hunted. This was tested by the four steps and
  NOT supported: the monthly arm is untestable, and the weekly arm adds no counted power (gate gains under 0.05 on
  every seed).
- **G3, an unguarded reader.** A size that `get_bars` cannot serve is not refused where the loop reads the list. It
  fails cell by cell as a vendor block. This is real and smaller, and it is closed by the same reader.

## Gap

Missing: one reader of the hunt's bar sizes that holds the exclusions with their evidence and refuses an excluded or
unserved size by name. Today, in its absence, the loop reads the bare list. An excluded size has no record, and an
unserved size fails later.

## Classification

The build adds no new arm, changes no grid and touches no money, venue order, universe or compliance. The ruling it
builds past is CL-1179's (the hunt design and its trial accounting). It is built PROVISIONAL under ledger 0766b79b,
with the note READY. The live config's stepped sizes are unchanged (measured: every class keeps its five, with 0
refusals).

## Pre-mortem

Assume this failed within a month. Why?
- **A malformed exclusion block refuses a live size.** It cannot: a malformed entry refuses only its own key, and the
  kept sizes are the listed ones minus the excluded ones.
- **Someone adds 1w to a class.** It is refused, and the refusal is logged, until its exclusion entry is removed.
  That is the intended act.
- **The loop crashes on import.** The reader is imported inside main and has no new dependency. The test suite
  imports it.

## Research

`research/R-CL1179-weekly-monthly-arms.md`, steps 1 to 4, carries the graded sources (step 2).

| Grade | Source | Verbatim | Bears on |
|---|---|---|---|
| B | Sepp & Lucic, arXiv 2607.19497 (2026), https://arxiv.org/html/2607.19497 (LGT Bank and Marex; both sell products) | *"in practice we recommend weekly to monthly rebalancing"* | the cadence observation, carried and not built |
| A | Bailey, Borwein, Lopez de Prado & Zhu, PBO (2017), https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf | configurations include *"holding periods, sampling frequencies"* | every added arm is a counted trial |
| B | Newfound Research, 2019-11-18, https://blog.thinknewfound.com/2019/11/the-dumb-timing-luck-of-smart-beta/ (an asset manager), argues the other way | *"less frequent rebalancing leads to increasing levels of realized timing luck"* | against a coarse cadence |

**Simulation leg:** scripts/mc_cl1179_weekly_arms.py

## Reconciliation

- **Code:** the loop read a bare list.
- **Vault:** the row asks whether the longer sizes should be hunted.
- **Research:** a longer bar size adds no counted power.
- **Where they disagree, and why:** the 2026-09-01 directive says "all timeframes", and the list stopped at a day.
  That gap was an unbuilt intent's edge, not a ruling. The build records the exclusion with its evidence and leaves
  re-admission to one edit.

## Measurement (measured on this tree)

Measured with the live `config/hunt_config.yaml` and the build: 9 classes, each keeping its five sizes, 0 refusals.
`excluded_intervals` holds 1w and 1mo, each with a research/ evidence path that exists.

## Plants

`tests/test_cl1179_hunt_interval_exclusion.py`: 6 nodes, all RED on HEAD a8082da2 (the module is absent), and 6/6 on
the build.

## Break-test before adopting

- **Duplicates a module?** No reader of the hunt intervals existed (`capability_inventory --check "hunt intervals"`:
  none).
- **Re-opens a settled ruling?** No. The 2026-09-01 directive's five sizes are kept.
- **Uncounted trials, cost:** none. No arm is added.

## What the mechanism does that the check does not require (R3)

The row asks whether weekly and monthly sizes were tested. The build records the answer where the loop reads its
arms, and it adds three things the row does not ask for:
- It refuses an exclusion that carries no evidence.
- It refuses an unserved size at the reader instead of cell by cell.
- It logs every refusal by name.

**Agreement:** the store, the literature and the gate agree that no longer arm should be added (four-step note,
section 5). The build and the live config agree that nothing hunted today changes.
