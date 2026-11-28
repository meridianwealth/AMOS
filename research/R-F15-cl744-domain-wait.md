# R-F15-CL744 — a bucket verdict below its domain is not a look (CL-744)

Session A10, worktree wt-A10, 2026-11-16. Cluster F15-PREMIUM-AND-BUCKET-ROUTE,
handed by amos-assistant the same day. Found during the F115 research
(`research/R-F115-basket-paper-route.md`, section "Found on the way").

## Route (R4)

**Claim, with its file and quote.** `adaptive_apex/research/premium_stage.py`
`sweep_end`: the screen id is `f"BUCKET-SCREEN-{bucket}-{cls}-{self.cut_version}-"
f"{HOLD_INTERVAL}"`, registered before `bv.read`, and `if sid in self._ids:
continue` skips it ever after. `adaptive_apex/research/bucket_verdict.py`
`read`: below `MIN_BARS` (750) it returns UNMEASURED with the reason *"N bars
is below the verdict's domain of 750: a single-name bucket is not told apart
there"* and no verdict statistic.

1. Own data: the live `data/loop_state/bg_bucket_verdicts.jsonl` holds two
   rows, both UNMEASURED, 2026-10-29 (crypto 674 development bars, equity
   648). Nothing has been written since.
2. Docstrings: `bucket_verdict` says *"Below it every verdict reads
   UNMEASURED and nominates nothing"*, which describes a wait. The stage says
   the screen is *"registered first"*, and nothing says it is spent below the
   domain.
3. Provenance and scope: the 750-bar domain is pre-registration amendment 2
   of `mc_f15_premium_bucket_route` (addendum 892). It is a floor on where
   the verdict is valid, not a once-ever refusal.
4. Consumer: `sweep_end` nominates only from a verdict, so a spent id
   nominates nothing for the rest of the cut.
5. Store: as in 1. The cut is `ebkt-2026-10-01`, and a re-cut is a
   boundary act with no schedule.
6. Ledger: no rule on re-reading an UNMEASURED bucket (searched for
   BUCKET-SCREEN, UNMEASURED with bucket, and *"domain of 750"*).
7. Not needed.

**R4 (b): the routing returned silence, so the defect claim survives.**

## Differential

* **G-a, a look was spent that read nothing.** Registering before `read`
  counts the call as a look, but below the domain `read` computes only the
  basket Sharpe, which nothing gates on, and cannot nominate.
* **G-b, intended: one look per cut whatever the bars**, to stop fishing by
  re-reading. *Evidence against:* fishing needs a reading that can pass.
  Below the domain nothing can pass, and the domain was declared so the
  verdict would WAIT until it is valid, not so it would refuse for the cut's
  life.

**G-a.** The once-per-cut rule stands for every in-domain look (the twin
test pins it).

## Gap (R3)

**Missing:** a distinction between a look and a below-domain non-look in the
stage's trial accounting. **Today:** the first sweep after a cut spends the
bucket's id whatever its length. On the live cut both groups were spent at
648 and 674 bars, so the bucket-verdict route 533 R4 opened can nominate
nothing until a re-cut.

## Classification

Not a STOP class. No money, venue, universe or compliance change. No
amendment or append-only rewrite. **No new number:** the domain is the
existing `MIN_BARS`, and the successor rule allows exactly one look, the
count the design already had. The deflation pool loses nothing: the two
legacy trials stay registered and counted. A below-domain sweep newly adds
no trial, and it read nothing to count.

## Pre-mortem

If this failed in a month, why?
(1) A re-read became a fishing loop: guarded, because the look is taken at
most once per cut (the successor also at most once).
(2) A reader of the bucket record chokes on a row with no trial id: the only
reader (`judgement_record`) reads `basket_judged` rows only.
(3) The bucket record grows one `domain_wait` row per sweep per group: at
most three groups a sweep, and the rows stop at the first in-domain sweep.
(4) The live groups are still below the domain after the stage's own label
restriction: then they wait, which is now visible, where before it was
silent.

## Research, graded

| Source | Grade | Says | Use |
|---|---|---|---|
| Harvey, Liu & Zhu (2016), *RFS*, "...and the cross-section of expected returns" | A | Multiple-testing corrections count the tests actually TRIED | A call that cannot reject or accept is not a test to count. Counting it is harmless to rigour but wrong as accounting; here it was also fatal to the route |
| Bailey & López de Prado (2014), *J. Portfolio Mgmt*, deflated Sharpe ratio | A | Deflation charges the number of independent trials that produced a selectable result | A below-domain read produces nothing selectable |
| Lo (2002) / the estate's MinTRL, sample-length floors | A | A statistic has a minimum length below which it is not informative | The domain is such a floor, so waiting at it is the literature's posture |
| **Against:** Simmons, Nelson & Simonsohn (2011), *Psych. Science*, "False-positive psychology" | A | Optional stopping, i.e. peeking and continuing until significant, inflates false positives | Why the look stays once per cut, and why the below-domain path reads NO statistic that gates. Optional stopping needs repeated looks at a testable statistic, and here there is one look |

## Reconciliation

The code spent the id; the vault and the pre-registration intended a wait
below the domain; the research says count only real tests. **Why they
disagree:** register-before-look was written for screens that always read a
statistic, and the domain floor was added later (pre-registration amendment
2) without revisiting it. An unbuilt intent.

## Own measurement — derived from data

The live store (two UNMEASURED rows, 648 and 674 bars, none since
2026-10-29), and `scripts/measure_cl401_basket_conventions.py` on the same
cut and the loop's data gate of 2026-11-16: 852 equity and 890 crypto common
development bars on the members' cache files (the stage further restricts
to labeller dates). The groups are now near or in the domain.

## Simulation

**None owed:** no figure, threshold or policy value moves. The domain stays
750, and the look count stays one per cut. The plant and its twin cover the
behaviour on the stage's real path.

## Break-test

Reused holdout: none, since the verdict still reads the development window
only. Hindsight labels: none. Small N: not applicable. Uncounted trials:
none, because every look is registered before it reads. Cost: unchanged. A
settled ruling it re-opens: none; R-F15-1/2/3 and 533 R4 are untouched.
An existing module it duplicates: none; it is a branch in the one seam.

## Agreement

**Agreement:** all three legs agree the domain is a WAIT, not a refusal (the
verdict's own docstring, the pre-registration's reason for it, and the
sample-length literature). They disagree only where the code spent the id,
which this fix removes. The once-per-cut rule all three support is kept.

## The build (R3: what it does that the check does not require)

`premium_stage.sweep_end` reads the domain before it registers. Below it, it
writes a `domain_wait` row (bars, domain, members) and registers nothing.
At the first sweep in the domain it registers and reads once. `_look_id`
gives a screen spent below the domain before this fix (the live pool's two)
ONE successor look, `-INDOMAIN`, and leaves the spent trial counted. **Beyond
the check:** the record now SAYS a bucket is waiting and how far it is from
the domain, where before it went silent. An UNMEASURED reading for any other
reason stays a spent look (pinned).

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Harvey, Liu & Zhu (2016), *RFS*, "...and the cross-section of expected returns" (line 85) |
| A | Bailey & López de Prado (2014), *J. Portfolio Mgmt*, deflated Sharpe ratio (line 86) |
| A | Lo (2002) / the estate's MinTRL, sample-length floors (line 87) |
| A | **Against:** Simmons, Nelson & Simonsohn (2011), *Psych. Science*, "False-positive psychology" (line 88) |
