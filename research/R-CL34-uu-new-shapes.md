# R-CL34 — the UU tier as a new-shape finder: the NONE path, the proposer's budget, and operator cues

*2026-10-07. Written in the rulings sitting at Hussain's request on CL-34. Engineering research and break-tests
only: **nothing here is a ruling.** The formulations in §7 are offered for his words, and the sitting records his
words, not these.*

> Hussain, verbatim: *"UU hasnt been spawned because it hasn't been built. I dont remember clearly but this has to
> do with screening and hunting edge. because currently we capture edge per defined shape. UU has to find shapes we
> dont currently screen or hunt in so we can have a more diverse list of shapes and then strategies per shape. see
> if im right on this and then put this in research and break testing to see if the ruling holds and helps our edge
> screener improve"* — and, later the same sitting: *"also see in cl34 if i can help it look by giving it cues as
> well in the uu finder so we can validate what my eyes are seeing and break tests it by looking there if it hasnt
> already. for example if i need to capture the top gainers i ask it that so it can then see if theres a shape there
> which we dont have"*

---

## 1. Is his reading right? — YES on purpose, with three corrections

**Code, vault/ledger and research agree on the PURPOSE.** `adaptive_apex/research/shape_family_map.py` is a
CLOSED vocabulary of eleven shapes (`SHAPE_TO_FAMILY`, `MAP_VERSION = "shape-family-map-1"`), and extending it is
*"a new map version — a governance act with a ledger record"*. Addendum 529 (the finder) states the routing in its
own words: *"a shape lead goes to CL-34's proposer and CL-76's shape screen; a NONE lead to governance as a
new-shape candidate."* `scripts/mc_uu_finder.py` repeats it: *"a NONE lead goes to governance as a new-shape
candidate (a map version bump)."* So: the UU tier exists to find structure the eleven shapes do not screen or
hunt for, and its NONE output is exactly "a shape we don't have". His reading is the record's.

**Correction 1 — "hasn't been built" is two different things.** The FINDER is designed and break-tested
(addendum 529, `scripts/mc_uu_finder.py`) but lives only in a script: `capability_inventory --check "unknown
unknown"` finds no module under `adaptive_apex/` that runs it, and `data/loop_state/bg_tier_rerule.json`
(2026-10-06) reads `unknown_unknown: spawned 0`. The PROPOSER (CL-34's subject) does not exist at all.

**Correction 2 — the finder could not say NONE.** Addendum 529, limit 4: *"Attribution names a cluster and cannot
say NONE"* — the hidden 11-bar cycle was filed under the lag cluster. That is the nearest-neighbour filing the
shape map forbids by name (*"Wedging an unknown shape into the nearest family is the 74-collapse"*). Without a NONE
path the UU tier cannot do the job Hussain describes: it would file every new shape under an old one. §3 builds and
measures that path.

**Correction 3 (a finding, not a ruling) — UU's survival count is zero BY CONSTRUCTION, built or not.**
`edge_screen.py`: a UU record is `spawnable=False` and *"becomes a strategy by re-entering as a known_unknown with
the mechanism stated"*; `spawn.py` `_derive_tier` makes a lab-found strategy with a stated mechanism
`known_unknown`. So every strategy that ever comes from a UU lead is spawned and counted as KU, and
`tier_budget.re_rule`'s floor of 30 UU forward strategies (CL-21's deadlock) can never be met even after the finder
and proposer exist. **The re-ruling can only ever learn UU's worth if survival is credited by ORIGIN (the lead id
in `origin_reference`), not by spawn tier.** That is a change to how R-CL-14's re-ruling counts — Hussain's, stated
here so the budget formulation in §7 can carry it.

## 2. Literature, graded

| Grade | Source | What it says | Read |
|---|---|---|---|
| A | Brock, Dechert, Scheinkman & LeBaron 1996, *Econometric Reviews* 15 | BDS is a specification test applied to a fitted model's RESIDUALS; "rejection by itself does not identify a particular alternative" | via addendum 529's reading; full text CITED AND NOT QUOTED this session |
| A | Hinich & Patterson 1985/2005 | pre-whiten, then test what is left; nonlinear dependence is episodic | CITED AND NOT QUOTED |
| A | Clark & West 2007, *J. Econometrics* 138 (NBER t0326) | a larger model nesting a smaller one "introduces noise into its forecasts by estimating parameters whose population values are zero" — the nested-gain test must adjust for it | abstract read from source (nber.org) |
| A | White 2000; Harvey, Liu & Zhu 2016, *RFS* | a search over K is K trials; HLZ: a newly discovered factor should clear t > 3.0, "most claimed research findings in financial economics are likely false" | HLZ: abstract via search summary — CITED AND NOT QUOTED |
| A (single study) | Kozlowski, Puleo & Zhou 2020, *Applied Economics Letters* | 200 coins 2015–2019: "a significant return reversal effect that holds at the daily, weekly, and monthly rebalancing frequencies" | abstract read from source |
| A (working paper/ journal unverified) | Ammann, Burdorf, Liebi & Stöckl 2022 | 3,904 coins: survivorship and delisting bias 62.19%/yr equal-weighted; "no evidence of a positive relationship between average returns, one-week momentum…" | abstract read from source |
| A | Jegadeesh 1990; Lehmann 1990; Jegadeesh & Titman 1993; Liu, Tsyvinski & Wu 2022 *J. Finance* | short-term reversal; 3–12 month momentum; crypto momentum at 1–4 weeks | CITED AND NOT QUOTED — shapes nothing below |

**The source that argues the other way — HLZ 2016 / the "factor zoo".** Hussain's goal is MORE shapes. The zoo
literature's warning is that a wider vocabulary is the classic route to false discoveries: every new shape needs a
HIGHER bar, not the same one. This shapes §7: a NONE lead is a *candidate* for a map bump, never a shape by itself,
and every look and every cue is a counted trial.

## 3. The NONE path — built and break-tested (`scripts/mc_uu_none_path.py`)

Two rules, compared on 16 planted worlds × 30 reps (K = 199 residual-shuffle resamples; seed 20261007):

* **A RESIDUAL** — project the series on the IN-VOCABULARY clusters only (walk-forward, out of sample, ridge +
  random forest averaged), then run the model-free battery on what is left. Structure surviving every known shape
  = outside the vocabulary. Vocabulary-free: it can see a structure nobody wrote a feature for.
* **B TOP-CLUSTER** — NONE when the clustered MDA's top cluster is not an in-vocabulary cluster. Can only name
  structures for which a feature was already written (VOL, PARTNER, VOLUME, INTERACT).

Vocabulary (a priori, from the map's own comments): TREND, MA (ma_cross, stretch), OSC, BRK, CAL. Out: VOL
(inverse_volatility is sizing, not a mean predictor), PARTNER, VOLUME, INTERACT.

| Share of the battery's detections filed NONE | rule A | rule B | A AND B | A OR B |
|---|---|---|---|---|
| outside-vocabulary worlds (should be NONE) | 47% | 48% | 17% | 79% |
| in-vocabulary worlds (FALSE new shape) | **29%** | **8%** | **1%** | 36% |
| null worlds (any NONE) | 11% | 30% | 4% | 37% |

Per world (artifact `artifacts/mc_uu_none_path.json`): rule A files the hidden **cycle NONE 97%**, two-lag 56%,
volume-reversal 65% — and leaks breakout 47% and AR1 22% into NONE. Rule B files vol-conditioned and two-lag 100%
(features exist for them), the cycle only 23%. **SKEW-COND (new) is a design flaw, stated:** its skew is mostly
positive, so it is largely a drift, and the sweep's hold door catches it 97%. **LEADLAG** (a partner's structure)
is invisible to a single-series residual test (A 18%), as stated in the harness.

**Plants — both RED.** Shuffle: NONE on 128 shuffled cells 1.6% against a bar of 10.8%. Drop-trend: with TREND
removed from the vocabulary, AR1's detections flip to NONE 96% (bar 80%) — rule A answers to the VOCABULARY, not to
the world.

**Reading.** NONE can be made to fire, and on a structure nobody imagined (the cycle) only rule A sees it — but a
single rule leaks one in three (A) known-shape detections into "new shape". **A AND B** is nearly clean (1% false)
at 17% recall. A false NONE costs a governance review (Hussain's time), not capital, so the recommended filing is
two lanes: **A AND B = NONE-strong; A alone or B alone = NONE-weak, held for a second look on a later window** —
never a map bump on one look.

## 4. Does it improve the screener? (Q4)

Pooled over the 12 structured worlds (`summary` in the artifact): **the estate's sweep alone finds 43%; sweep OR
the battery finds 75%.** On the five outside-vocabulary worlds: **43% → 80%.** The finder's false-alarm rate on iid
and GARCH nulls is 3% and 7%; bid-ask bounce reads 33% (the cost gate's case, addendum 529) and the real-series
block bootstrap 47% (real dependence, not a planted null). The sweep itself reads 17%/10%/13% on NULL/GARCH/REAL in
this run — it is the less calibrated of the two. **Yes, it improves recall; it is the NONE filing, not the
detection, that is the weak step.**

## 5. Real-data legs (read-only, LEADS ONLY — never strategies)

**Finder** (`scripts/mc_uu_none_path_real.py`, 32 of 626 cached daily series with ≥ 3,301 bars, every k-th by name,
blind to results): battery p ≤ 0.05 on **10 of 32**, all 10 BH-10% discoveries. **Seven of ten have PARTNER (SPY's
lagged return) as top cluster, and six of those are foreign ADRs** (ESLOY, EXPGY, HTHIY, MKKGY, SGPYY, SSDOY) — the
nonsynchronous-trading signature (Lo & MacKinlay 1990, A, CITED AND NOT QUOTED): stale home-market prices, mostly
not tradeable. Rule A and rule B agree on **none** of the ten. This is the first real reading of the finder, and it
says the first thing a UU phase will produce is a pile of microstructure leads — **a pre-proposer stale-price /
cost gate is needed before any proposer budget is spent.** Limits: the CAL cluster reads a synthetic calendar on
real series; no volume; partner fixed to SPY.

## 6. Operator cues (Q6) — `scripts/mc_uu_cue.py`

**What exists.** No cue input exists to the finder (it is a script). `prospecting/creation_universe_sync.py`
`attention_order` reorders the hunt by the fabric's attention (and records "20 of the week's 21 top movers were
never tried") — an ordering, not a conditioning set. `prospecting/light_scan.py` has a pre-registered feature
screen. Nothing takes "look after top gainers".

**Design.** A cue is a CAUSAL conditioning set registered before the look: a selector that at each rebalance bar t
picks instruments from data at or before t ("top decile by trailing 20-bar return AS OF t"); the finder reads the
returns AFTER t (early bars 1–3, late 4–20). The null re-runs the WHOLE pipeline — selection included — on
residual-shuffled columns. A cue says WHERE, never WHAT: no direction, no mechanism. The lead is
continuation → `cross_sectional`, reversal → `stretch`, opposite-signed halves → NONE.

**Where it sits.** A cue without a direction is still UU (hypothesis-free about the OUTCOME); `edge_screen.py`
refuses a UU screen that cites an inventory effect, and a cue that names one ("gainers continue — Jegadeesh-Titman")
is a known_known or known_unknown and must be registered as such. **"Top gainers" is not itself a new shape: the
cross-sectional rank is `cross_sectional` (xs_momentum), already in the eleven.** The NEW shape, if any, is the
post-cue PATH.

**Break tests** (60 reps per world, four amplitudes; artifacts `artifacts/mc_uu_cue_amp*.json`):

* **(a) look-ahead cue — RED.** "The ones that went up most over the NEXT 20 bars" is REFUSED in 100% of cells by
  the truncation check (the finder's `assert_causal`, lifted to selectors); the honest cue is refused 0%. Bypassed,
  its false lead rate on iid panels is **18% — 3.6× nominal even though the null re-ran the same hindsight
  selection.** The null is not the defence; the structural refusal is.
* **(b) planted post-gainer HUMP (+ then −), not in the eleven** — at full amplitude NONE 100%; at ×0.35 NONE 27%,
  and **50% filed `stretch`** (the stronger late half wins: a sub-floor hump is wedged into its nearest shape —
  NONE needs both halves significant).
* **(c) shuffle — RED** at every amplitude: lead rate 3.3–6.7% against 13.4%.
* **Calibration found by the break test (kept on record):** the first null scaled resamples by the OBSERVED sd; the
  residual shuffle inflates resample variance, so the test was 16× conservative (size 0.3% at nominal 5% on 300 iid
  panels; a plain permutation read 5.3%). Each panel is now standardised by its own sd: size 3.7%.
* **Power cost of many cues** (Bonferroni over m cues, ×0.35 amplitude): HUMP detection **85% → 63% → 45% → 15%**
  at m = 1, 5, 20, 100; NONE 35% → 12% → 2% → 0. CONT holds better (100% → 90%). **An operator issuing twenty cues
  loses half the power to see a weak new shape; a hundred loses nearly all of it.**
* **(d) real "top gainers" cue, read-only:** 189 crypto survivors, 1,500 days to 2026-10-05, 5,548 events: early
  −0.055 sd/bar (p 0.002), late −0.032 (p 0.028) → **lead `stretch` (reversal) — a shape we HAVE, not a new one.**
  Consistent with Kozlowski et al. 2020 (A); against the 1–4-week momentum of Liu-Tsyvinski-Wu (A) — the literature
  disagrees and so the lead settles nothing. **Survivors only:** Ammann et al. 2022 put survivorship at 62%/yr
  equal-weighted; gainers that later died are absent. At ~5% daily crypto sd, −0.055 sd ≈ 0.3%/day for three days
  against 160 bps round-trip at Kraken's registered 80 bps/side: **not net-positive at registry cost even if real.**

## 7. Recommended formulations (engineering's; Hussain's words govern)

**Budget (CL-34's bracket).** *"No new budget share for the proposer. The UU finder's looks (one per instrument
per phase, BH-controlled within the tier) and the proposer's registrations draw on UU's ruled 15% (R-CL-14). A lead
that re-enters as known_unknown has its screen and every registered side-prediction counted as trials in k_eff and
charged to UU by ORIGIN, and its survival is credited to UU by origin — otherwise the re-ruling's UU floor is
unreachable by construction. Leads go to the proposer in p-order until the phase's UU share is spent; the rest wait
by name. A NONE lead is a candidate for a map version bump, never a strategy, and needs two independent looks (rule
A and rule B, or a second window) before it reaches the sitting."*

Evidence: counting side-predictions in k_eff is cheap — `expected_max_sharpe` moves +0.03% for 30 extra trials on
the current 5,851, +0.34% for 300; what costs power is multiplicity INSIDE a family (cues, below). One full-universe
finder phase is 626 looks; if looks were counted as rule trials they would consume ~73% of the ~861 trials UU would
have been owed over the loop's whole recorded history — so looks are BH-controlled screens, not rule trials.

**What would change it:** UU leads that survive the KU screen at a rate well above KU's own (then UU deserves more
than 15% — the re-ruling's job once credit is by origin); or the real-data leg's microstructure share staying above
half after a stale-price gate (then the 15% is mostly spent on noise and the gate, not the share, is the fix).

**Cue mode (Q6, separate).** *"An operator cue is a causal conditioning set registered before the look, stated
without a direction; the selector is refused unless its selection at t is unchanged when the bars after t are
removed. Each cue is one counted trial in the UU tier's BH family and in k_eff; a cue that names a direction or a
published effect is registered as known_unknown or known_known, not UU. The output is a lead (continuation,
reversal, or NONE) and never a strategy. Operator cues are capped per phase [N — his number] because power to see a
weak new shape halves by twenty cues."*

## 8. The honest limits

* 30 reps a world for the NONE path, one amplitude per structure; 60 reps a world for the cue mode; planted worlds
  are iid resamples of six real series.
* The vocabulary-to-cluster mapping is a priori (§3); a different mapping moves the false-NONE rate.
* The real finder leg is 32 series, one seed, synthetic calendar, SPY partner; the real cue leg is survivors only.
* HLZ, BDS, Hinich-Patterson, Lo-MacKinlay and the crypto momentum literature are CITED AND NOT QUOTED this
  session; Clark-West, Kozlowski et al. and Ammann et al. were read at abstract level only.
* No module was built in `adaptive_apex/`; these are harnesses. Building the finder module, the NONE lanes, the
  cue selector and the proposer is the work CL-21 and CL-34 own.

**Agreement:** the three legs agree on the NONE path and disagree on nothing load-bearing. The graded sources (BDS on residuals; Clark-West on nested models) say test what is LEFT after the known structure; the simulation (`scripts/mc_uu_none_path.py`) measured that a residual rule finds out-of-vocabulary shapes but over-files known ones unless a second rule agrees; the own-data leg (`scripts/mc_uu_none_path_real.py`) measured that real leads are mostly a stale-price effect the cost/stale gate must take before the proposer. Agreement added 2026-10-07 for the R-24 conformance contract; no finding changed.

## Files

`scripts/mc_uu_none_path.py`, `scripts/mc_uu_none_path_real.py`, `scripts/mc_uu_cue.py` (new);
`artifacts/mc_uu_none_path.json` (+ `.rows.jsonl`, `.log`), `artifacts/mc_uu_none_path_plant_shuffle.json`,
`artifacts/mc_uu_none_path_plant_drop_trend.json` (+ logs), `artifacts/mc_uu_none_path_real.json`,
`artifacts/mc_uu_cue_amp1.0.json`, `artifacts/mc_uu_cue_amp0.35.json`, `artifacts/mc_uu_cue_amp0.2.json`,
`artifacts/mc_uu_cue_amp0.12.json`, `artifacts/mc_uu_cue_real.json` (new); this note.
