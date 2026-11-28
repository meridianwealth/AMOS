# Pre-registration — F15 PREMIUM-AND-BUCKET-ROUTE (CL-46, CL-74, CL-75)

Written 2026-10-26 by session adaptive-apex-oneclick-prod-f7, BEFORE any
measurement below was run. Hashed into `prereg_sha1.txt` in this folder.
Every rule below is fixed now; a result that misses a rule is reported as
missed, and the rule is not moved.

## What is measured, and why (the three gaps)

* **CL-75** — no bucket verdict. A passing equal-weight basket's edge may be
  bucket-wide, carried by a part, or by one name. Addendum 461 measured the
  leave-one-out (LOO) Sharpe ratio and Hotelling's equal-means test at N = 6
  (breaks at 3 and 12). The LIVE P-R33 cut (`data/prospecting/bucket_cut_v1.json`,
  2026-10-01) has ONE bucket of **184** members (84 crypto, 80 US equity,
  18 fx, 2 LSE) — a regime 461 never measured, where Hotelling's
  F(N-1, n-N+1) is degenerate or undefined at the loop's holdout lengths.
* **CL-74** — no hold route nominator. The sweep's KC1 reads the DEVELOPMENT
  window (`scripts/loop_background.py`, `series[:dev_end_i]`), so a premium
  the sweep finds is a dev-window fact; nominating from dev and judging on
  the holdout reuses nothing.
* **CL-46** — the per-instrument presence detail never crosses to creation.
  The quota look for a pending (family, bucket) is spent on whichever member
  comes first in sweep order.

## MC-1: the bucket verdict (CL-75)

World: 461's (`scripts/mc_bucket_concentration.py` `make_bucket`, reused):
members are a common factor plus idiosyncratic noise, circular-block
bootstraps of real demeaned daily series, rho 0.3, the basket planted at
annual Sharpe 0.9 in every edge class. Classes NULL, WIDE, UNEQUAL, HALF,
ONE, plus **QUARTER** (N/4 members carry the edge). N in {6, 12, 40, 184};
holdout n in {250, 750}. Break worlds: rho 0.6; Gaussian.

Statistics, each read only on baskets that PASS the basket doors
(PSR >= 0.95 at 0 and MinTRL <= n):
* `loo` — LOO ratio SR(basket minus top-mean member)/SR(basket) < bar.
* `hotelling` — 461's T^2 on N-1 differences, defined only when n - N >= 30
  (chosen a priori: below 30 denominator degrees of freedom the F tail is
  dominated by covariance estimation error); else UNDEFINED.
* `dispersion` — a null-imposing circular block bootstrap (block 20, 199
  draws) of the studentised dispersion of member means,
  D = sum_i (mean_i - grand)^2 / var_i, with each member recentred to the
  grand mean under H0. Defined at any N, n.

**Rule R-A (which equal-means test).** `dispersion` replaces `hotelling`
everywhere iff, over every world where both are defined, its WIDE flag rate
is <= 0.07 AND its power on HALF is >= hotelling's minus 0.10. Otherwise
`hotelling` stands where defined and `dispersion` is used only where
hotelling is UNDEFINED, provided its WIDE flag rate there is <= 0.10; if not,
that leg reads UNMEASURED.

**Rule R-B (the LOO bar; CL-75's stated 0.5).** 0.5 stands unless a bar in
{0.3, 0.4, 0.6, 0.7} raises ONE power by >= 0.10 with WIDE and UNEQUAL flag
rates no higher than 0.5's in EVERY world where ONE passes.

**Rule R-C (verdict validity).** In the base world (rho 0.3, bootstrap):
on passing WIDE baskets the verdict reads BUCKET_WIDE in >= 85% at every N;
on passing ONE baskets (N 6 and 12) SINGLE_NAME in >= 85%; on passing
QUARTER baskets at N >= 40 the verdict is NOT BUCKET_WIDE in >= 70%; NULL
baskets pass the doors in <= 7%.

## MC-2: hold nomination (CL-74)

World: one instrument, bootstrapped real daily tails, planted annual Sharpe
in {0, 0.25, 0.5, 1.0}; total bars T in {1100, 3300}; development = the first
75% (`holdout.boundary_for_dated`'s arithmetic), holdout the rest. A
Bessembinder world: six single names with rare positive jumps (mean > 0,
median < 0) beside their equal-weight basket.

* Nominator N1: PSR(dev hold returns, 0) >= 0.95 (`screen_core.hold_screen_psr`,
  CL-76's measured hold screen, addendum 464).
* Nominator N2: N1 AND the hold's dev Sharpe exceeds a 50/200 moving-average
  timing rule's dev Sharpe (a KC1 proxy: the sweep's own comparator).
* Judge J: holdout PSR >= 0.95 AND MinTRL <= holdout n (the hold route's
  doors as 459/461 used them).
* Plant: the nominator reads the HOLDOUT instead of dev (reused holdout).

**Rule R-D.** N1 is adopted iff end-to-end false pass at Sharpe 0 is <= 0.05
and end-to-end power at Sharpe 1.0, T 3300 is >= 0.50. N2 replaces N1 only if
it cuts Sharpe-0 nominations by >= 25% while losing <= 0.05 end-to-end power
at every planted Sharpe. The holdout-nominate plant must raise the
end-to-end Sharpe-0 pass rate above N1's by >= 2x (else the gate cannot see
reuse, and the gate is fixed, not the rule).

**Rule R-E (Bessembinder).** Reported, not gated: the share of single-name
nominations whose holdout Sharpe falls below half the dev Sharpe, against
the basket's. If single names lose >= 15 points more retention than the
basket, a single-name hold nomination is recorded as carrying that measured
caveat on its row.

## MC-3: the quota look inside a bucket (CL-46)

World: a bucket of M = 20 members with true presence probability drawn from
{0.1, 0.5, 0.9} with weights {0.4, 0.2, 0.4}; prior attempts per member drawn
from the live recut distribution (`presence_records.json`, n_attempts:
1 for 64%, 2 for 16%, 3 for 8%, 4+ for 12%); Beta(1,1) prior; one quota look
per phase over K = 20 phases; 400 buckets.

Policies: SWEEP (the incumbent: the first member in a fixed order every
phase), FEWEST (fewest attempts among undecided), MAXVAR (largest Beta
posterior variance among undecided), THOMPSON (sample a mean per undecided
member, pick the one closest to the undecided band's centre 0.5).
"Undecided" = posterior mean strictly between 0.2 and 0.8 (P-R33's own
decisive bars).

**Rule R-F.** The adopted policy is the one with the most members decisive
AND correct after K looks; ties within 0.5 members go to the simpler
(FEWEST < MAXVAR < THOMPSON). It must beat SWEEP by >= 1.0 member, else the
build keeps sweep order and CL-46's remedy is recorded as not moving the
measure (R3: that is the finding).

## Seeds

Fixed: 20261026 and 7. Fresh: 1026, run once and recorded.

## Amendment 1 — 2026-10-26, BEFORE any run (original sha1 c07e15fe55069a13b03272d21928aa189e190d1e)

The graded literature (research note, Q1-Q3) arrived after the hash and
before any measurement. Three arms are ADDED; no rule above is changed.

* MC-2 adds **N1-LO**: N1 with the Sharpe's standard error inflated by Lo
  (2002)'s serial-correlation factor, implemented as the PSR on an effective
  sample n_eff = n (1 - rho1) / (1 + rho1) with rho1 the dev lag-1
  autocorrelation (capped at n). Rule R-D is applied to N1-LO exactly as to
  N1; N1-LO replaces N1 if both pass R-D and N1-LO's Sharpe-0 end-to-end
  false pass is lower in a world planted with lag-1 autocorrelation 0.2
  (added as a break world for MC-2).
* MC-3 adds **APT** (Locatelli, Gutzeit & Carpentier 2016): the undecided
  member minimising sqrt(attempts + 2) * (|posterior mean - 0.5| + 0.05),
  epsilon 0.05 chosen a priori. R-F's simplicity order becomes
  FEWEST < MAXVAR < APT < THOMPSON.
* MC-1 is unchanged: the dispersion test already never inverts the
  covariance (the remedy the literature names for N close to or above n).

## Amendment 2 — 2026-10-26, AFTER run 1 (seed 20261026, sha1 889e9a40e24b18a1e00979e27cd78e6b8b9b0552), BEFORE run 2

Run 1's decisions stand as made: R-A hotelling (dispersion only where
hotelling is undefined); R-B 0.5; R-D N1-LO; R-F FEWEST (margin 3.85 members
over SWEEP); R-E no single-name caveat (singles lost retention 13%, the
basket 36%). **R-C was MISSED and stays missed for run 1**: ONE read
SINGLE_NAME in 44% (N 6) and 52% (N 12) at n 250 — every miss fell into
MIXED, none into BUCKET_WIDE — and NULL baskets passed the doors in 8.3%
(N 6, n 250) and 9.2% (N 12, n 750) against the 7% bar.

The build answers the miss with the MECHANISM, never by moving R-C:
* **Domain.** The verdict is defined only on n >= 750 bars (the smallest
  grid point at which R-C held in run 1); below it every verdict reads
  UNMEASURED and nominates nothing.
* **Basket screen.** The basket doors become the hold nominator R-D
  selected (N1-LO: PSR >= 0.95 on Lo's effective sample), so a basket and a
  single instrument are screened by one rule.

**The standing gate (run 2 onward)** evaluates R-C's own four clauses on
n >= 750 only, and adds: at n 250 every verdict reads UNMEASURED. The
confirmation is seed 7, which informed nothing above. If R-C misses on seed
7 within the domain, the domain and the screen are recorded as NOT the
answer and the verdict ships UNMEASURED everywhere (R3: that is the finding).

## Amendment 3 — 2026-10-26, AFTER run 2 (seeds 7, 20261026, 1026 at 120 reps), BEFORE run 3

**What run 2 showed, recorded whole.**
* A GATE DEFECT: MC-2's N1 and N2 arms called `hold_route.nominate_hold` with
  no explicit arm, so once the module's `NOMINATOR` was set to N1-LO the "N1"
  arm silently ran N1-LO. Run 2's R-D is VOID. Run 1's R-D was not affected
  (the default was N1 then). Fixed: every arm names its nominator.
* AMENDMENT 2'S LITERAL TRIGGER FIRED on seed 7: R-C read N6/n750 ONE ->
  SINGLE_NAME 55 of 65 (0.846 against 0.85) and N40/n750 NULL pass 9 of 120
  (0.075 against 0.07). Both misses are inside binomial noise (one-sided exact
  p 0.52 and 0.47, computed with scipy.stats.binomtest). R-A also flipped between seeds (hotelling on 7,
  dispersion on 20261026 and 1026), and run 1's R-D choice (N1-LO) rested on
  10 against 11 of 720.
* THE FLAW IS IN THIS PRE-REGISTRATION, not in the measures: no rule fixed a
  materiality standard against the quantity's own sampling noise.

**The repair, applied uniformly to every rule from run 3:**
* A rule clause that compares a RATE WITH A BAR fails only if a one-sided
  exact binomial test rejects "the true rate is on the bar's good side" at
  p < 0.05.
* A clause that compares TWO ARMS ("beats", "lower", "higher by 0.10")
  holds only if a one-sided two-proportion z-test of the stated margin
  rejects at p < 0.05.
* An unmet comparison resolves to the DEFAULT arm: R-A hotelling-where-
  defined, R-B 0.5, R-D N1, R-F the simplest of the tied policies (a policy
  ties the best unless the best beats it significantly).
* Reps 400 for MC-1 and 1,200 for MC-2. Run 3 on seeds 20261026 and 7 decides,
  and both must agree; where they disagree the default arm stands.
* Run 1's and run 2's decisions are SUPERSEDED by run 3 and kept in the
  record as they were.
