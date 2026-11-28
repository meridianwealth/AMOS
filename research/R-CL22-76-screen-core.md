# R-CL22-76 — the screening CORE: one module, or twenty-three copies that disagree

*Cluster L09 `CR-SCREEN-CORE`. Faults CL-22 and CL-76. Written 2026-10-06.*

**The gap, named before the build (R3).** CL-76's modularity note says the three
proof harnesses "each re-implement the shared core — the Newey-West t, the
direction test, the block bootstrap, the hold screen — so the core exists three
times in the PROOFS and zero times in the estate." What the estate runs instead,
on every cell of every family, is `present = m_on > m_off`: the mean log return
while on-position against the mean while off, with no test statistic, no null,
no threshold and no p-value. **What the system does today in the mechanism's
absence** is spend a counted KC4 trial on a comparison that passes 52% of
planted nulls, and record the result as the English words "edge present".

**What this mechanism does that no check requires.** It returns a CALIBRATED
p-value per look and persists it. No scenario asks for that. It is here because
CL-77 component (5) — "every look's p-value logged, BHY over the vector at
phase end" — is not computable from anything the estate stores today, and a
screen that cannot be aggregated across looks cannot be controlled at a phase
boundary however good its single-look statistic is.

---

## Leg 1 — the estate's own records and code, before any literature (R4 step 1)

Measured by `scripts/measure_screen_core.py`, artifact
`artifacts/measure_screen_core.json`, all figures as of 2026-10-06. **Station 1
restated every figure both rows state. That is nine clusters out of nine.**

| what the row says | what is measured | 
|---|---|
| the core exists "three times in the PROOFS" | **23 implementations of 11 concepts.** 8 concepts are duplicated; **exactly 1 of the 8 is behaviourally identical**; 7 diverge |
| the core exists "zero times in the estate" | **0 — confirmed** by an AST search for every statistic name over all of `adaptive_apex/**/*.py` |
| `present = m_on > m_off` at `loop_background.py` ~:1275-1290 | **:1689.** The row's line numbers had already moved once (L06) and have moved again |
| the screen does not read the shape map | sharper: **`srec.shape` is in scope 18 lines BELOW the comparison.** The key is in hand and ignored |
| `light_scan.py`, `fresh_screen.py` "no caller" | **0 production callers each** — confirmed, with the scope stated: both are referenced only by `mc_edge_screen.py`, a proof harness, and by tests |
| presence store 7,471 records / 7,459 recut / 12 documented / 0 fresh | **7,489 / 7,477 / 12 / 0.** Header's own `record_count` agrees with its list |
| screen kills 3,310 | **4,020** |
| pilot kills 4,189 | **3,436 — see the survival below** |
| judge fails 4,844 of 4,877 | **5,776 of 5,813** |
| — (not on either row) | **0 of 9,542 screen trials carry a p-value.** A phase-end control is not computable today |
| — (not on either row) | **16 effects collapse onto 6 shapes; 10 of 16 inherit another effect's verdict** |

### A defect claim that SURVIVES rather than one answered — R4 clause (b)

CL-22's funnel figure for the pilot cannot be reconciled and I am not explaining
it away. `data/loop_state/bg_progress.jsonl` is proven monotone: at the last
commit that touched it (`e930b43`) it held 92,393 rows with `pilot: killed` at
1,579, and today it holds 206,731 rows with that count at 3,436. Screen kills
(3,310) and judge failures (4,844) both fall INSIDE that range and are
stale-but-sourced. **Pilot kills (4,189) is ABOVE today's count in a store that
only grows**, so it is not a past reading of that outcome; nor is it
`killed + refused` (5,040). Its source is not located. It is CONTEXT on CL-22,
no parameter of this build reads it, and it is recorded here as open rather
than rounded to the nearest number that fits.

### What leg 1 forbids

`dev_frame` is one of the duplicated concepts — and the estate ALREADY OWNS the
dev/holdout boundary. L03 `CR-BOUNDARY-OWNER` consolidated **18 re-derivation
sites across 9 files** onto `adaptive_apex/research/holdout.py`'s
`boundary_for_dated`, whose own docstring says "ONE owner for a figure that had
eighteen (CL-95)". **The core therefore calls that owner and does not implement
a 24th copy.** Building a dev frame here would re-open a cluster this programme
has already folded — the "existing module it duplicates" check, caught by the
check rather than by hindsight.

---

## Leg 2 — the literature, graded, with the contrary case quoted from source

### The adjudication leg 1 forces

Seven concepts diverge, but only one divergence is a *question*. Six are
mechanical and are settled in the design section below (a return arity, a
signature, a guard that never binds). The seventh is the bandwidth of the HAC
estimator, and it is a genuine open question because **all five implementations
use the same rule and the A-grade literature recommends against it.**

Every harness computes `L = floor(4 * (n/100)**(2/9))` and compares the
resulting t to a STANDARD NORMAL.

| grade | finding | source, and what it is |
|---|---|---|
| A | `S = 4(T/100)^(2/9)` is **Wooldridge (2012, sec. 12.5)**'s textbook rule, not a result | Lazarus, Lewis, Stock & Watson, *HAR Inference: Recommendations for Practice*, JBES 36(4), 2018 — peer-reviewed, and itself a synthesis of a replicated literature. Read from source (PDF text extracted locally), not from an abstract |
| A | For Newey-West tests the recommendation is a MUCH larger bandwidth with NONSTANDARD critical values | same |
| A | The textbook rule's size distortion is large in practice — mean 0.077 across 23 regressions with empirical errors | same |
| A | The textbook rule's compensating virtue is POWER, and it sits at the power-maximising end of the size-power frontier | same — **this is the contrary case, and it comes from the same paper that argues against the rule** |
| A | Optimal block length for a dependent bootstrap is estimable rather than assumed; the published default upper bound is `ceil(min(3*sqrt(n), n/3))` | Politis & White 2004, with the Patton, Politis & White 2009 correction (which fixed `D_SB` to `2*g_hat(0)^2` after Nordman 2008 corrected Lahiri 1999). CITED AND NOT QUOTED — read via the correction's abstract and the CRAN `blocklength` documentation, not from the paper's own text, so it SHAPES the refusal bound and decides nothing |

Quoted verbatim from LLSW 2018:

> "If Newey-West tests are used, we recommend the truncation parameter rule
> S = 1.3T^(1/2) and (nonstandard) fixed-b critical values."

> "This rule yields a much larger value of S than the textbook rule. For
> example, for T = 200, the rule (3) yields S = 19 (rounded up), compared to
> S = 5 for the textbook rule."

> "In the 23 regressions with empirical errors and the unrestricted NW
> estimator using the textbook rule, the 95th percentile of size distortions
> ranges from 0.04 to 0.14, with a mean of 0.077."

And the identification of the rule the harnesses use:

> "Wooldridge (2012, sec. 12.5) recommends using the Newey-West estimator with
> either a rule of thumb for the bandwidth ... or using either of the rules,
> S = 4(T/100)^(2/9) or S = T^(1/4)."

**At the estate's own sample sizes the gap is not academic.** A dev frame of
~3,300 bars gives the textbook rule `L = 8`; LLSW's rule gives
`S = 1.3*sqrt(3300) ≈ 75`. Nine times the bandwidth, and different critical
values.

### The source that argues the other way, and it is not a weak one

The contrary case is in LLSW's own figures and I am quoting it against their
headline recommendation:

> "The textbook rule represents an extreme case of low power loss but high size
> distortion."

> "Doubling S (halving ν) results in somewhat better size control but much
> worse power loss, while halving S (doubling ν) has the opposite effect."

So LLSW's own size-power tradeoff says the textbook rule is the POWER-maximising
end of the frontier. That matters here more than it does in their setting,
because **this statistic is a first-stage filter and not a verdict.** CL-76's
own measurement is that the screen's job is to cut judge calls per true edge
from 10.4 to 2.3; a screen tuned for size at the cost of power spends the
estate's scarcest resource — forward calendar time on a judge — on fewer true
edges.

### Why the estate's measurements and the literature DISAGREE, and the reason

This is the reconciliation the method asks for, and the answer is not "one of
them is wrong".

Addendum 464 measured the Newey-West arm at **1-8% false pass** — far better
than LLSW's mean size distortion of 0.077 on top of a nominal 5% would predict.
Both are correct, and the difference is the NULL each is computed against:

* LLSW's distortions are measured on **persistent-regressor designs** — AR(1)
  with rho up to 0.80 and local-to-unity processes — compared against
  **asymptotic critical values**.
* The estate's harnesses plant **random walks and iid resamples** and, for the
  bootstrap arms, compare against an **empirically simulated null**.

The textbook bandwidth behaved on the estate's worlds because the estate's
worlds are the benign case AND because its best arms never used the asymptotic
critical value in the first place. CL-76's own per-shape research found the
dangerous case independently and from the other direction: the ratio/threshold
work hit `rho_hat` 0.995 and had to route it to a null-imposing bootstrap or
IVX, and addendum 492 recorded that the Campbell-Yogo pretest as shipped "has
the WRONG SHAPE". **The literature's warning and the estate's own refusal are
the same finding reached twice.**

### The design this reconciliation implies — and it is better than either source alone

Neither "use the textbook rule" nor "use S = 1.3T^(1/2) with fixed-b" is the
right answer for a screen. The reconciled position:

> **Calibrate the null empirically, and the bandwidth stops being a size
> question and becomes purely a power question.**

If a look's p-value comes from the statistic's own simulated distribution under
a null fitted to that cell's own series, then a bandwidth that biases the
statistic biases it IDENTICALLY under the null and under the alternative, and
the size distortion cancels. What remains is the bandwidth's effect on POWER,
where LLSW's own tradeoff says the textbook rule is the better end.

That is a claim, not a conclusion, and it is falsifiable: it predicts that
textbook-NW with a calibrated null holds its nominal level on a persistent
world where textbook-NW with normal critical values does not. **It is measured
in `scripts/mc_screen_core.py` as invariant I3, on a planted AR(1) world at the
rho LLSW use.** If it fails, the bandwidth moves to LLSW's rule and the power
cost is recorded — the fix is dropped rather than made to look honest.

### Checked before adopting

| check | finding |
|---|---|
| reused holdout | NO. The core calls `boundary_for_dated` and reads `rows[:boundary.index]` only. The holdout is never an input to a screen; an invariant pins it |
| hindsight labels | NO. The null is fitted to the dev frame only, and the statistic is computed on the same frame it is calibrated on |
| small N per cell | the PT guard divergence is the one case; measured immaterial — the dev frame is in the hundreds-to-thousands of bars and the guard binds below 10 |
| uncounted trials | this is the fault being fixed. `open_screen` registers before the statistic; the core REFUSES to compute without a registered trial id |
| cost differences | the cost gate is fail-closed per the registry's own three rules. An absent schedule parks the cell and names the absence; it is never read as zero |
| a settled ruling it re-opens | NONE. Ruling (a)'s 5% level is implemented as given. The decay model (addendum 513) is ratified and untouched. R-CL-05's unsuppliable tier is untouched |
| an existing module it duplicates | FOUND ONE and refused it — `holdout.boundary_for_dated` owns the dev boundary (L03/CL-95). Also checked: `deflated_sharpe.probabilistic_sharpe` exists and is CALLED, not reimplemented; `edge_decay.py` exists (addendum 530) and is not touched |

---

## Leg 3 — two independent measurements of the same quantity

The third leg exists because two independent measurements of the screen's
discriminating power are on record and they agree, which is what makes the
mean-comparison verdict safe to act on:

| measurement | source | false pass | power |
|---|---|---|---|
| estate mean comparison, 1,620 cells, 3 families, 9 planted classes | addendum 464, `scripts/mc_edge_screen.py` | 52% | 50% |
| estate mean comparison, 5 further shapes, 4,200+ cells | addendum 475, `scripts/mc_edge_screen_shapes3.py` | 35-70% | — |
| the live ledger's own pass rate, 14,336 looks | addendum 495 | 0.46-0.97 per cell, drifting 40 points with the CODE | — |

**Agreement:** the three agree that the live screen does not discriminate, and
they agree it is not even a STABLE non-discriminator — the drift followed the
code rather than the markets. They disagree with CL-22's single "52%" figure
only in giving it a range, which is the honest form. Nothing in leg 3 is used
as a parameter; it is the warrant for replacing the comparison at all.

---

## The design — one core, each divergence adjudicated and recorded

`adaptive_apex/research/screen_core.py`. One shared core; a shape owns only its
statistic and its bar. Every one of the seven divergences leg 1 found is
settled HERE, in the open, rather than by whichever copy was read first.

| concept | copies | divergence | adjudication, and its basis |
|---|---|---|---|
| `hac_t` | 5 | return arity (t vs t+beta), signature | ONE function returning a named result carrying BOTH t and the slope. The callers that wanted the slope were not wrong; they were working around a return type. Bandwidth `4(T/100)^(2/9)` kept and DECLARED as Wooldridge's textbook rule with LLSW's objection recorded beside it, because the p-value is calibrated — chosen on leg 2's reconciliation and measured as I3 |
| `direction_test` | 3 | short-sample guard, signature | the guard is KEPT (refuse below n=10). Basis: Pesaran-Timmermann is an asymptotic normal test and the two copies lacking the guard would hand back a p-value from a 9-observation normal approximation. Measured immaterial at the estate's n — so this is the cheap safe branch, not a behaviour change |
| `normal_tail` | 2 | none — byte-identical | one copy, trivially |
| `on_off` | 2 | return arity, guard | ONE function returning the difference AND the sufficiency flag. The flag is not optional: the live loop's own `undecidable: one side has no sample` branch exists because a screen with an empty side must not return a verdict |
| `hold_screen_psr` | 2 | guard, signature | one wrapper over the EXISTING `deflated_sharpe.probabilistic_sharpe`. Not reimplemented — it is already in the estate and already called |
| `bll_bootstrap` | 2 | signature (`cost_per_flip`) | the parameter is KEPT and made required-with-a-default-of-zero. A copy that cannot charge a cost per flip cannot screen a shape whose edge dies at 160 bps round trip, which addendum 492 measured for reversal |
| `rank_test` | 2 | guard, signature | one each of the rank-sum and the row-wise Spearman; they are different statistics that my concept map grouped, and the artifact records them separately |

Beyond the consolidation, the core adds the four stations CL-76 and addendum 492
name, and each is the reason the module is more than a de-duplication:

1. **The dev frame** — via `boundary_for_dated`, holdout never touched.
2. **Registration before the look** — the core will not compute without a trial
   id from `open_screen`.
3. **One calibrated null** — seeded, per cell, and the source of the p-value.
4. **The cost gate** — fail-closed, per shape, before the look is spent.

**Shape routing** is a declared table keyed off `shape_family_map`'s closed
eleven-shape vocabulary, carrying per shape its statistic, its bar, and its data
requirement. A shape the table does not cover returns the same refusal
`shape_family_map` already uses rather than a nearest-neighbour statistic — the
74-collapse's lesson, applied to statistics instead of families.

## What is NOT in this cluster, stated

* **The eleven per-shape statistics.** The core is the mechanism; the shapes are
  what it enables. Building all eleven here would be two mechanisms in one act.
* **The fabric's two callers.** CL-76 says "wires both callers"; the fabric's
  screens have zero production callers today and wiring them is a second act.
* **The screen-id collision.** Logged as its own fault — 10 of 16 effects
  inherit a verdict computed on another rule's positions. It is logged and not
  folded here, because it repairs the IDENTITY of a look rather than its
  statistic, and because R3 forbids riding a second mechanism along with a
  build.
* **CL-76's and CL-77's row shapes.** Both are declared in
  `id_registry.MISSHAPED_ROWS` by L08 and the ratchet holds in both directions.
  Not repaired, not touched.
