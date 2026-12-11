# R-CL1142-1 — the governor's dual prices never move: how a price is computed, fed and kept, per kind of budget line (F245-AUTHORITY-LADDER-NEVER-STEPS, CL-1142, with CL-1424 and CL-1425): four steps

Session A8, worktree wt-A8, 2026-12-11. Handed by amos-assistant ("F245 ... is handed to you").
Scripts and outputs: `research/R-CL1142-gate/` (committed). Live tree read: `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\`.

## Route (R4, in order; the claim with its FILE and QUOTE)

The claim (CL-1142): **no tick or sweep moves a dual price, so the reserve can never bind.**
`adaptive_apex/prospecting/budget_governor.py:128` reads `self.dual_prices = {k: 0.0 for k in BUDGET_TYPES}`;
`authorise_look` reads `if cost > 0 and self.dual_prices[k] > 0:`; `pre_screener.py:91` reads
`binding = {k: p for k, p in governor.dual_prices.items() if p > 0}`. A grep for `update_dual_price`
finds only `tests/test_budget_governor.py` and a comment in `adaptive_apex/health/benchmark.py`.

1. **Our own cached data.** `research/R-CL1142-gate/measure_spend.py` over the live fabric ledger
   (160,692 rows, output `measure_spend.out.json`): lifetime data_fetch_cost 903.0, max day 414.0
   (2026-09-18); pilot_capital 0.1512; every other line spends 0 or is unbound; 0 rows ever carry a
   "reserve:" refusal; 976 FOCUS_DECISION rows, all authorised. Universe 1,187 nodes.
2. **The module's own docstring** claims: *"A look proceeds only if expected gain per unit cost
   exceeds the current dual price for every budget type it spends"* and *"Dual updates are smoothed
   and rate-limited"*. The claim is vacuous while the price is 0 — it answers nothing.
3. **Provenance and its scope.** The envelope (`data/prospecting/envelope_phase1.json`, Hussain
   2026-09-02, addendum 166) binds two lines: data_fetch_cost `100000.0`
   `"eodhd_api_calls_per_day"` and pilot_capital `1000.0` GBP. **The update rule's scope does not
   fit the first line**: `update_dual_price` prorates `line.ceiling * phase_elapsed`, a lifetime
   reading, and its only input is realised `spend`.
4. **Who consumes the value.** `authorise_look` (allocator `focus_allocator.py:377`, acquisition
   `emission.py:288`) and the pre-screener's yield (`pre_screener.py:91`). The allocator passes a
   zero cost vector (`next_level_cost` is never given), so on that path no price can bind either way.
5. **The store of what happened**: no reserve refusal in 102 days of ledger. Answered: the claim
   survives as stated.
6. **The ledger**: addendum 598 (I54 blind reads, 2026-10-06) lists *"the resource governor's dual
   prices never updated (the reserve is a fixed zero)"* among seven spec gaps. No ruling on how.
7. External research: step 2.

**Clause (a), a contradiction between two owners**: `emission.governed_series_provider` reads the
per-day line against TODAY's spend (*"compares against TODAY's ledgered spend ... not lifetime"*),
while `run_prospecting.py:370` hands `spend_from_ledger` (lifetime) to the allocator and the
pre-screener. Logged as **CL-1424** (door, 2026-12-11, 2ae03ebf, vault 6ef0818c).
**Clause (c)**: a failed acquisition fetch is ledgered at `data_fetch_cost` 0.0 although the vendor
charges it (`fetch_memory.py:15`: *EODHD's own limits page says "Failed lookups are charged"*):
24,646 failed rows vs 775 charged. Logged as **CL-1425** (75138bc7, vault c6831e38).

## Differential

- **G1 — no caller.** Nothing calls `update_dual_price`; prices stay at 0.0. Separates: a grep.
- **G2 — the rule cannot price a renewing line before its ceiling refuses.** The hinge
  `max(0, utilisation - 1)` is positive only after realised spend has passed the pro-rata allowance;
  for a per-day line the ceiling refuses the overspend first, so realised spend never exceeds it.
  Separates: step 1's replay (O2 below is blind at every scale).
- **G3 — the governor is rebuilt three times per tick** (`run_prospecting.py` 369, 445, 466) and
  once per creation sweep (`loop_background.py`), so any smoothed price state dies with the object.
  The module forbids a second store (*"Spend is computed from the fabric ledger's cost vectors, never
  tracked in a second store"*), so a price must be REPLAYED from the ledger. Separates: code read.
- **G4 — the inputs a price would read are wrong** (CL-1424 window, CL-1425 missing charges).
  Separates: step 1's O1 arm, which prices a per-day line from a lifetime sum.

G1 alone is the narrow reading; wiring the existing rule (G1 only) is the build-the-check failure R3
names, because of G2 and G4. The gap is G1+G2+G3+G4.

## Gap (R3)

**What is missing:** a dual price per budget line that (i) is computed every tick by the loops that
spend, (ii) is fed by DEMAND (what was asked for, refused and failed calls included), not by the
spend a ceiling has already truncated, (iii) paces against the line's OWN period (a per-day line
renews; a phase line spreads over the phase), and (iv) is a pure function of the fabric ledger, so a
governor rebuilt three times a tick reads the same price.
**What the system does today in its absence:** every price is 0.0; the only refusal is the ceiling
breach; the pre-screener never yields on budget; the module's "reserve price" design claim is
unexercised. At today's demand that is the RIGHT price (no line is scarce: 2.4% of the per-day line
on its busiest day), so the defect is the mechanism's inability to price scarcity, not a wrong price
today.

## Classification (drill step 6)

Not money, not a venue order, not the universe or compliance, not a §51/§46.3 amendment, not an
append-only rewrite, not an external send. **A number in a decision path:** the price's step size and
move cap already exist (`DUAL_STEP 0.25`, `DUAL_MAX_MOVE 0.5`, chosen a priori, research lane, "a
mid-phase change is a phase re-ruling"); a build that REUSES them adds no new number. Any option that
needs a new constant (a threshold, a horizon) is a NEW NUMBER and is built PROVISIONAL with its
four-step note (ledger 0766b79b), never resolved silently. The envelope's ceilings are not touched:
*"the governor may NEVER raise it"*.

## Pre-mortem — "this was built and failed within a month: why?"

1. Wired as-is (lifetime spend, quarter proration), the price on the per-day line went positive on
   the first day of a quarter and banked every acquisition fetch and the pre-screener for weeks,
   with the line 2% used. (Step 1 shows this is what O1 does on the live record.)
2. The price never moved because the feed was realised spend, which the ceiling truncates.
3. Three governors in one tick read three different prices (state in the object).
4. The price moved on failed-lookup charges after CL-1425 was fixed and nobody had re-measured the
   per-day demand, so a 230-a-day retry storm looked like scarcity.
5. With every acquisition's expected gain fixed at 1.0 a priori, a price ≥ 1 refused ALL fetches,
   i.e. a price acted as an on/off throttle, not a ranking.

## 1. Step 1 — each option broken alone, on the live record (2026-12-11)

Replay: `py -3.14 research/R-CL1142-gate/replay_options.py <live root>`, output
`research/R-CL1142-gate/replay_options.out.json`. Daily demand on the data_fetch_cost line =
charged + refused + failed fetches (CL-1425; the 404 rows certainly reached the vendor, the
'returned nothing' rows may not have — stated as an upper bound). 102 tick days, 2026-09-01 to
2026-12-11; demand lifetime 25,549, max day 2,416 (2026-09-09); charged lifetime 903, max 414. The
live record never binds the line, so each option is also run on the same demand SHAPE scaled by k
until it does (k = 41.4 is the first scale where the busiest day reaches 100,000). Every option uses
the module's own DUAL_STEP and DUAL_MAX_MOVE; an acquisition's gain/cost is 1.0 (a priori, as
`emission.py` ships it), so a price ≥ 1 banks every fetch.

| Option | k = 1 (the live record) | k = 41.4 / 60 / 100 |
|---|---|---|
| **O1** wire as built: hinge on lifetime spend, prorated over the quarter (what `run_prospecting` would pass) | price **positive on 72 of 102 days, from 2026-10-01**: the quarter restarts the proration while the lifetime sum does not, so at 1/92 of Q4 the line reads 23x "over pace"; within 2 days the price passes 1.0 and banks every acquisition fetch and stops the pre-screener, with the line 2.4% used. **BROKEN: a false price.** | first refusal at k=10 on 2026-11-19 (lifetime passes 100,000) and 50,900 calls refused although no day overspent; 0.5–1.3 M refused at higher k |
| **O2** hinge on today's realised spend, elapsed = 1 at day end | 0 days positive | **0 days positive at every scale**; 22 / 44,960 / 141,600 calls refused by the ceiling. **BROKEN: blind** (G2: realised spend can never exceed the ceiling that truncates it) |
| **O3** dual mirror descent on DEMAND, per-day pace ρ = ceiling (μ ← max(0, μ + η(d/ρ − 1)), η = DUAL_STEP, move capped) | 0 days positive (correct: no scarcity) | positive from the first over-quota day (2026-09-09), 1–2 days; refusals equal to O2's. Prices the day AFTER the spike: on this record's spike-shaped demand, never before the first refusal |
| **O4** per-tick knapsack: price = gain/cost of the marginal admitted item when the tick's demand exceeds the room | 0 days positive | positive on the spike day only; same refusals. Exact within a tick, but with uniform gains it ranks nothing |
| **O5** smoothed threshold at 80% of pace (0.8 chosen a priori for this break only) | 0 days positive | positive 94–95 days after the first spike (it stays up), price before first refusal only at k = 100 |

**What step 1 breaks, and what it leaves.**
- O1 is not a candidate: on today's real demand it would halt acquisition and the pre-screener. Wiring
  the existing method as it stands is worse than leaving it unwired.
- O2 is not a candidate: structurally blind for a renewing line (G2, shown).
- On this record no option prices BEFORE the first refusal, for two measured reasons: (a) the
  pressure comes as a one-day spike (2,416 on 09-09 against ~230 on a typical day), which no
  backward-looking price foresees; (b) every acquisition has the same gain/cost (1.0), so a price
  can only switch all fetches on or off — it cannot rank them. Neither is the price's fault; both say
  what the price can be FOR on this estate: pacing a sustained pressure, and yielding the pre-screener.
- O3 and O4 read 0 today, which is the correct dual of a slack line (complementary slackness), and
  move on the first over-quota day. O5 needs a new number (0.8) and stays up long after the pressure
  goes.
- pilot_capital (the other bound line, lifetime, £1,000): 0.1512 spent on 2026-09-03; every option
  reads 0 on it. It is not reached by `authorise_look` at all (`authorise_pilot_commitment` reads no
  price), so a price on it has no consumer today.

## Reconciliation (code, vault, research)

- **Code** runs no price (G1) and, if wired, carries a rule whose input (realised spend) and period
  (the phase) do not fit the one line that binds (G2, G4).
- **Vault / ruled**: the envelope (addendum 166, ratified 209) makes the EODHD line PER DAY; the
  module docstring's P-R11/P-R18 design (reserve = dual price; smoothed, rate-limited updates) is the
  intended mechanism; addendum 598 already named the gap. The design was written for a lifetime
  budget and was never re-read when the binding line turned out to renew daily — an UNBUILT INTENT
  plus a stale assumption.
- **Research** (step 2): the standard rule is fed by the chosen (intended) consumption before the
  budget check, and paces against ρ = budget per period.

### Source rows this step already leans on (graded; step 2 fetches and quotes them in full)

| Grade | Source | What it is used for |
|---|---|---|
| A | Balseiro, Lu & Mirrokni, "Dual mirror descent for online allocation problems", arXiv 2011.10124 (Operations Research); peer-reviewed, with a matching lower bound | the dual step is fed by the chosen action's consumption before the budget check, against a per-period pace ρ |
| B | EODHD limits page, quoted in `adaptive_apex/data_vendors/fetch_memory.py:15`; the vendor's own page, and it sells the data plan whose quota this is | *"Failed lookups are charged"* (the demand measure counts failed fetches) |

Simulation leg: a Monte Carlo over demand worlds, its gate pre-registered in step 4 and committed alone after the pre-registration.

**Four-step: step 3 of 4** (restated in section 5)

**Agreement:** code and record agree that no price moves and that the line is slack today; the vault's design (P-R11/P-R18) and the code disagree with the envelope's per-day unit, because the rule was written for a lifetime budget; research (step 2) is expected to side with a demand-fed, per-period pace.

## 2. Step 2 — the sources, fetched and quoted from full text, graded (2026-12-11)

Fetched by a research-leg agent in this session (it informs and decides nothing). Full text was read
for two sources (arXiv HTML); every other source was read at abstract depth only and is marked
**NOT USED** below: it shapes no decision in step 3. No PDF could be decoded in the run.

| Grade | Source | Depth | Quoted (verbatim) | Scope, as the source states it |
|---|---|---|---|---|
| A | Balseiro, Lu & Mirrokni, "Dual mirror descent for online allocation problems", arxiv.org/html/2011.10124v3 (Operations Research); peer-reviewed, proves a matching lower bound (Lemma 1) | FULL TEXT (HTML) | the action x̃_t maximises f_t(x) − μ_tᵀb_t(x) and is taken *"if its consumption fits the remaining budget"*, else the void action; the dual step uses g_t = −b_t(x̃_t) + ρ; *"By design, they target to consume a constant number of resources per period."* | budget is a horizon total Tρ; *"Our model assumes that the number of requests T in the horizon is known in advance"*; with unknown T, ρ = B/E[T], otherwise *"it is not possible to attain vanishing regret even when the input is stochastic"*; periodic inputs of cycle q give O(√(qT)) and *"require that the dual variables are stable"* |
| A | Bernasconi, Castiglioni, Celli & Fusco, "Bandits with Replenishable Knapsacks" (ICLR 2024), arxiv.org/html/2306.08470; peer-reviewed conference | FULL TEXT (HTML) | dual payoff ⟨λ, c_t(x_t) − ρ⟩ by online gradient descent from λ₀ = 0; when a resource's budget is below 1 the algorithm plays void, which *"ensures that the budget will never fall below 0"* | replenishment is a negative cost and the constraint is still a horizon total; NOT a hard reset each day |
| A | Badanidiyuru, Kleinberg & Slivkins, "Bandits with Knapsacks", arXiv 1305.2545 (FOCS 2013) | abstract only | — | **NOT USED** |
| A | Immorlica, Sankararaman, Schapire & Slivkins, "Adversarial Bandits with Knapsacks", arXiv 1811.11881 (FOCS 2019, JACM 2022) | abstract only | — | **NOT USED** |
| A | Agrawal, Wang & Ye, "A dynamic near-optimal algorithm for online linear programming", arXiv 0911.2974 | abstract only | — | **NOT USED** |
| A | Balseiro & Gur, "Learning in repeated auctions with budgets", Management Science 65(9) 2019 | abstract only | — | **NOT USED** |
| A | Jasin & Kumar, Operations Research 61(6) 2013 (the source arguing the other way: re-solving bid prices does not cut asymptotic loss) | abstract only | — | **NOT USED** |
| A | Chen et al., "Dynamic Budget Throttling", arXiv 2207.04690 (AAAI-24) (partly the other way: throttling optimal under adversarial values) | abstract only | — | **NOT USED** |
| E | "Bandits with Anytime Knapsacks" (SUAK), arXiv 2501.18560 | abstract only | — | **NOT USED** (an anytime constraint that under-uses on purpose: worth pre-registering as an arm only if a per-day line ever binds) |
| C | Talluri & van Ryzin 1998 static bid price, O(√T) | search snippet; the publisher page refused the fetch | — | **NOT USED** (unsourced) |

**Not found by any fetched source:** that the fractional-knapsack dual equals the value-per-cost of the
marginal admitted item (O4's price). Stated as textbook LP duality, unsourced here; O4 does not lean on
a source.

### 2.1 What the two full-text sources settle, and what they do not

1. **The price is fed by INTENDED consumption, before the budget check.** DMD's gradient is
   ρ − b_t(x̃_t), and x̃_t is chosen before *"if its consumption fits the remaining budget"*. Demand
   that the ceiling refuses still moves the price. Our rule reads realised spend, which the ceiling
   truncates: this is G2, now with an A source behind it. **O2 is refuted by the source, not only by
   our replay.**
2. **The price is an integrator that moves both ways and keeps state**, projected onto μ ≥ 0, from
   λ₀ = 0. It is not a hinge recomputed from the cumulative ratio. Our module's P-R18 smoothing and
   rate limit have no source in the fetched texts beyond DMD's step-size trade-off and its need for
   dual variables that are *"stable"*: the existing constants stay as the module's a-priori choice.
3. **The pace is per period: ρ = budget per period.** For a phase line that is the ceiling over the
   phase's days; nothing in either source fixes ρ for a budget that RESETS each day. The nearest
   reading is DMD's periodic case (cycle q = one day) with ρ = the daily quota per day.
4. **Neither source covers a hard per-day reset with one burst per tick**, nor uniform gains. Inside a
   day the horizon is a few ticks, so the √T guarantees say nothing there. Step 1's finding stands:
   on this record no price can lead the ceiling on a spike, and with uniform gains no price can rank.
5. **The source that argues the other way** (Jasin & Kumar; Chen et al.) was read at abstract depth
   only and is NOT USED; recorded so step 3 does not claim the opposing view was answered.

## 3. Step 3 — the recommendation, stated before any pre-registration (2026-12-11)

**RECOMMENDATION: O3 refined (O3r), a demand-fed, per-period dual price, replayed from the fabric
ledger, with the two input faults fixed under it (CL-1424, CL-1425).** Each clause, with its basis:

1. **Fed by demand, not realised spend** (step 2, DMD, A: the gradient is taken on the chosen action
   before the budget check). Demand on a line for a day = what was charged that day + what was asked
   and refused that day. A failed fetch is charged one call (CL-1425; the vendor's page, B). Refused
   acquisition fetches carry a zero cost vector by design (nothing was spent) and are counted as
   asked from their own entry (one call each: `emission.py` asks exactly one call per fetch).
2. **Per period** (DMD, A: *"consume a constant number of resources per period"*): the pace ρ of a
   line whose unit ends `_per_day` is its ceiling, per day; of any other bound line, its ceiling over
   the phase's days, the price restarting at the phase's first day (`phase_calendar`, the governor's
   own phase). Unbound lines (ceiling null) keep price 0, as today.
3. **The update** μ ← max(0, μ + clip(DUAL_STEP · (d/ρ − 1), ±DUAL_MAX_MOVE)) once per COMPLETED
   tick day, from 0. **No new number**: the step and the cap are the module's own P-R18 constants,
   unchanged. The integrator replaces the hinge only on the production path; `update_dual_price`
   stays for its tests and is marked not to be wired to a per-day line (step 1, O1 and O2).
4. **Replayed, never stored** (G3, and the module's single-source rule): a governor built for date
   `on` reads the ledger's days strictly before `on` and sets its prices; three governors in one tick
   read the same prices. No clock: `on` is the tick's date, already a parameter everywhere.
5. **Spend per line by the line's unit** (CL-1424): `spend_so_far` for a `_per_day` line is today's
   spend; for other lines the lifetime sum, as shipped. One reader, used by the allocator, the
   acquisition lane and the pre-screener.
6. **Reported**: the tick prints each bound line's price and its day's demand/pace, so a positive price
   is seen, not inferred.

**What it does that the check does not require (R3):** the row asks that prices move; this makes them
move on the right input (demand), in the right unit (per day vs per phase), identically for every
governor a tick builds, and fixes the two spend readings a price or a ceiling depends on. It also
refuses, by construction, the false price O1 would show today.

**What it will NOT do, stated (from step 1):** it cannot price BEFORE the first refusal on a one-day
spike, and with every acquisition's gain at 1.0 a positive price ≥ 1 is a switch, not a ranking. The
ceiling remains the within-day backstop (DMD's void action). Ranking fetches by gain needs a measured
acquisition gain, which does not exist (`emission.py`: *"Expected gain of an acquisition is
UNMEASURED"*); that is not this build.

**Refined options, broken again against step 2:** O2 is refuted by the source; O1 is refuted by the
record; O4 (per-tick knapsack) is exact inside a tick but ranks nothing with uniform gains and leans on
no fetched source; O5 adds a new number (0.8) and holds the price up for weeks after pressure ends.

### 3.1 The seven-item break test of O3r

- **Reused holdout:** step 1's replay and the gate's live-record arm read the same ledger; the gate's
  deciding worlds are simulated, seeded, and none is tuned on the record. The record arm is reported,
  not deciding.
- **Hindsight labels:** none; the price reads only days strictly before `on`.
- **Small N per cell:** the record has 0 binding days, so the record cannot decide anything about
  scarcity; that is why the gate decides on simulated pressure worlds.
- **Uncounted trials:** none; no strategy trial is spent.
- **Cost differences:** failed fetches counted as charged (CL-1425) raise measured demand from 903 to
  25,549 lifetime; still 2.4% of the line on the busiest day. Reported both ways in the gate's record arm.
- **A settled ruling it re-opens:** none. The envelope's ceilings are untouched and never raised
  (*"the governor may NEVER raise it"*); P-R11 (reserve = dual price) and P-R18 (smoothed, rate-limited)
  are implemented, not changed; the constants are reused.
- **An existing module it duplicates:** none; it lives in `budget_governor.py` beside the rule it
  supersedes on the production path, and reads the ledger through `FabricLedger.read_all`.

## 4. Step 1 again — O3r broken alone, and the phase horizon read (2026-12-11)

Found while drafting the pre-registration, before any gate existed. Two breaks of section 3.

**4.1 A per-day line renews: a cross-day price can only waste quota.** The data_fetch_cost line is
100,000 calls PER DAY (envelope unit `eodhd_api_calls_per_day`; the vendor resets at midnight GMT,
`fetch_memory.py`: *"Wait for midnight GMT"*). Quota left unused today is lost; it does not pay for
tomorrow. DMD's justification for a positive price is that spending now takes budget from later
requests in the SAME horizon (step 2: a horizon total Tρ). Across a midnight there is no later request
in the same budget, so a price carried from yesterday that banks a look while today's room remains
gives up a call and buys nothing. With every acquisition's gain at 1.0 (a priori, `emission.py`), any
price ≥ 1 banks every fetch.
Replay (`replay_options.py`, now with served totals and two arms: **O3r** = section 3's rule, demand =
what cleared the price; **O7** = per-day price 0): on the record and its scale-ups O3r never reaches 1
(the pressure is a one-day spike), so it serves exactly what O7 serves (25,549 / 255,490 / 1,057,706 /
1,487,980 / 2,413,300 calls at k = 1 / 10 / 41.4 / 60 / 100) and refuses the same. **The record cannot
show the loss; the rule's arithmetic does:** under a sustained excess d = 1.5Q, O3r rises 0.125 a day,
passes 1.0 on the eighth day, banks that whole day (Q calls unused), falls, and repeats, so it gives up
about one day's quota in every six for no gain. O7 serves Q every day. **O3r is broken for a renewing
line.** O4 (per-tick knapsack) banks on ties at the marginal value (authorise_look refuses on
`<=`): 8,611 / 12,480 / 20,800 fewer calls served than O7 at k = 41.4 / 60 / 100.

**4.2 A phase line has no horizon to pace against.** ρ = budget per period needs the number of periods
(step 2, DMD: *"Our model assumes that the number of requests T in the horizon is known in advance"*).
The envelope's phase is `"fabric-phase-1"`, logged 2026-09-02, with no end date; the calendar_time
line's ceiling is `1.0` `phases`, which places no date either. The governor's callers already use
`phase_calendar` for phase-scoped work, whose basis reads *"phase = calendar quarter; chosen a priori,
UNRULED"*. So a pace for pilot_capital (the only other bound line) is computable only under an UNRULED
horizon. Its consumer: none — `authorise_pilot_commitment` reads no price, and pilot spend is £0.1512
of £1,000. A price on it would be read only by the pre-screener's yield, which spends no pilot capital.

**What is left.** For the one line any look spends (data_fetch_cost, per day), the correct cross-day
dual is 0 and the within-day allocation is the ceiling's cut; a price there is a RANKING device that
needs unequal gains, which do not exist (acquisition gain is UNMEASURED). For phase lines, a price
needs a ruled horizon.

## 5. Step 3 restated — the recommendation after section 4 (2026-12-11; supersedes section 3's O3r)

**RECOMMENDATION: O7r — price each bound line by its PERIOD, computed every tick from the ledger,
on corrected inputs.** Each clause, with its basis:

1. **A per-day (renewing) line's dual price is 0, by construction, and says so.** Unused quota is
   lost at the reset (4.1), so a cross-day price that banks a look while today's room remains gives
   up quota for nothing; within the day the ceiling's cut is the allocation (DMD's void action,
   step 2). The tick reports the line's price, its reason and today's room. A price on this line
   becomes a RANKING device only when acquisitions carry unequal measured gains; that is named as a
   seam, not built.
2. **A phase line is priced by the module's SHIPPED P-R18 rule** (`update_dual_price`: smoothed,
   rate-limited, `DUAL_STEP`, `DUAL_MAX_MOVE`), replayed once per completed tick day of the phase,
   fed by that day's cumulative phase spend. No new rule and no new number. Its hinge turns positive
   on the same day as DMD's integrator would (both change sign when cumulative spend crosses the
   pace), and on a phase line the ceiling refuses only at the whole budget, so the realised spend it
   reads is not truncated before the pace is crossed — the reason the hinge fails a per-day line
   (G2) does not hold here.
3. **The phase horizon is the calendar quarter, PROVISIONAL (R-CL1142-1).** The envelope phase has no
   end date (4.2); `phase_calendar` (*"calendar quarter; chosen a priori, UNRULED"*) is the horizon the
   governor's callers already use. ~~Self-resolved under ledger 0766b79b, built PROVISIONAL, surfaced
   to amos-assistant.~~ *(Dated correction, 2026-12-11, A8: `tools/verify_claims.py` read this WRONG against the ledger, rightly: when written nothing was built or surfaced. It is to be self-resolved under ledger 0766b79b, built PROVISIONAL after the gate reads GREEN, and surfaced to amos-assistant in the hand-off.)* If Hussain rules another horizon, only `phase_elapsed`'s source changes.
4. **Replayed, never stored** (G3): a governor for tick date `on` replays the ledger days strictly
   before `on`; every governor a tick builds reads the same prices. No clock.
5. **Spend by the line's period (CL-1424):** `spend_so_far` for a per-day line is today's ledgered
   spend; for every other line the lifetime sum, as shipped (the ceiling check is unchanged and the
   ceiling is never raised). One reader, used at the three `run_prospecting` sites.
6. **A failed fetch is charged one call (CL-1425)**, on the side of the ceiling (an over-count makes
   the ceiling refuse earlier, never later; a 'returned nothing' that never reached the vendor is
   counted, and that is stated).

**What it does that the check does not require (R3):** the row asks that prices move. This computes a
price for every bound line every tick, by the line's own period, makes a renewing line's zero a
DERIVED, reported value instead of an unexercised default, prices a phase line on the shipped rule
from a replay three governors agree on, and corrects both spend readings a price and a ceiling depend
on. **What it does not do:** it does not make the data_fetch_cost price positive (that is correct, 4.1),
and it does not rank fetches.

**Why not the alternatives:** O1 shows a false price today (section 1); O2 is blind and refuted by the
source (2.1); O3/O3r waste a renewing quota (4.1); O4 banks ties and leans on no fetched source; O5 adds
a number and holds the price up for weeks.

### 5.1 The seven-item break test of O7r

- **Reused holdout:** the record shaped the options; the gate's deciding worlds are simulated and
  seeded, the record arm is reported only.
- **Hindsight labels:** none; a replay reads only days strictly before `on`.
- **Small N per cell:** the record has 0 binding days and 1 pilot-spend day; nothing is decided on it.
- **Uncounted trials:** none spent; one restatement (this section) is recorded as such.
- **Cost differences:** CL-1425 raises the per-day line's ledgered spend by about 230 calls a day
  (2.4% of the line on the busiest day counting failures); the price does not move on it by design.
- **A settled ruling it re-opens:** none. Ceilings untouched; P-R11 and P-R18 implemented with their
  shipped constants; the phase horizon is an UNRULED a-priori choice already in the code, used
  PROVISIONAL and surfaced.
- **An existing module it duplicates:** none; `budget_governor.py` gains the replay and the period
  reader beside the rule it already has; `phase_calendar` supplies the horizon.

## 6. Step 4a — pre-registration (2026-12-11; committed before the gate script exists)

**What is simulated.** O7r (section 5) against the carried-price options it must beat on a renewing
line — O3r (section 3), O2 (the shipped `update_dual_price` fed today's realised spend, elapsed 1) and
O1 (the shipped rule fed lifetime realised spend, elapsed over the quarter, with the ceiling compared
to lifetime spend: today's wiring hazard, CL-1424) — and, on a phase line, the shipped rule replayed
per completed day (O7r clause 2). Nothing is built yet. The gate imports the SHIPPED
`BudgetGovernor.update_dual_price`, `DUAL_STEP`, `DUAL_MAX_MOVE` and `phase_calendar`; O7r's replay is a
thin function in the gate. After the build, a test must show the built replay and the gate's
reference give the same price on the same planted ledger.

**The gate.** `scripts/mc_cl1142_dual_price.py`, with an `R24` literal, committed ALONE after this
section and before any scored run. Results are committed separately and cite this section's commit.

**Seeds.** Fixed: 1142 and 20261211. Fresh: one drawn at run time from the operating system, never run
before, printed with the results; if it equals a fixed seed a second is drawn and that is stated.

**Worlds.** 2,000 a seed, 120 days each, day 0 = 2027-01-01 (a quarter boundary falls on day 90).
Half RENEWING (ceiling Q = 100,000 a day, the envelope's figure), half PHASE (ceiling B = 1,000 for the
lifetime, paced over the quarter: ρ = B / days in the quarter). Every look's gain/cost is 1.0 (the
estate's acquisition, a priori), so a price ≥ 1 banks a whole day. All draws are made before a world's
days are stepped and are shared by every arm (common random numbers).
- RENEWING, one third each: **SLACK** — base level b log-uniform in [0.001, 0.5]·Q, each day b times a
  log-normal factor (σ 0.5), clipped at 0.9·Q; **SUSTAINED** — SLACK plus an episode starting on a day
  uniform in [10, 80], lasting 5 to 30 days, at m·Q with m uniform in [1.1, 2.0]; **SPIKE** — SLACK plus
  one day at U[1.2, 3.0]·Q. (Ranges chosen a priori: the record's base is 0.0023·Q and its busiest day
  0.024·Q, so b spans it; m and the spike span "just over" to "double/triple".)
- PHASE, one half each: **SLACK** — each day r·ρ with r uniform in [0.05, 0.9] times a log-normal
  factor (σ 0.3), clipped at 0.9·ρ; **OVER-PACE** — SLACK plus an episode starting on a day uniform in
  [5, 40], lasting 5 to 30 days, at r uniform in [1.2, 2.5]·ρ.
- Served on a day = 0 when the arm's price ≥ 1, else min(asked, room); room = Q on a renewing line
  (O1: Q − lifetime served, its CL-1424 reading); B − lifetime served on a phase line.

**Invariants. Every bar is judged PER SEED, never pooled.**

| | Invariant | Bar | If it fails (materiality) |
|---|---|---|---|
| I1 | RENEWING, every regime: calls served under O7r ≥ calls served under O3r, O2 and O1 | every world, every seed | a carried price can beat a zero one on a renewing line: clause 1 of section 5 is withdrawn and the ask says so |
| I4 | PHASE SLACK: share of world-days on which the replayed price is positive | ≤ 0.01, every seed | the shipped rule shows a false price on a slack phase line: clause 2 is withdrawn |
| I5 | PHASE OVER-PACE: the replayed price is positive within 3 days after the first day cumulative phase spend exceeds the pace | ≥ 0.95 of worlds, every seed | the shipped rule is too slow: clause 2 is restated as DMD's integrator, re-registered |
| I6 | Every world: the price a fresh replay gives for day t equals the price of one object stepped day by day, at every t | exact, every world | the replay is not the stepped rule: the build may not ship the replay |
| I7 | Reported, NOT a bar: served and refused calls and price-positive days by arm and regime; the share of SUSTAINED worlds where O3r serves strictly less than O7r; the live record's demand through O7r | none | none: the measurement |

Deciding inputs: I1, I4, I5, I6

**Plants (each must make the gate FAIL).**
- `--plant-carried-price`: O7r's renewing price is replaced by O3r's carried price. I1 must fail.
- `--plant-lifetime-spend`: the phase replay is fed lifetime spend instead of the phase's spend, so the
  day-90 quarter restart reads 90 days of spend against one day of pace. I4 must fail.
- `--plant-skip-day`: the stepped object misses one day's update. I6 must fail.

**Predictions, stated now.** I1 holds (O7r serves min(asked, Q) every day, the most any arm can). I4
holds (r ≤ 0.9 keeps cumulative spend under the pace). I5 holds (the hinge turns positive on the first
completed day over pace; smoothing moves it by DUAL_STEP times the overshoot, which is > 0). I6 holds.
I7: O3r serves strictly less than O7r in most SUSTAINED worlds longer than about a week.

**What is not tested.** Unequal acquisition gains (none measured; O7r names the seam). Demand that
responds to a price beyond banking. A horizon other than the calendar quarter (PROVISIONAL R-CL1142-1).

**Break-test of this pre-registration (drill step 14).**
- *Reused holdout:* the record enters only as the reported I7 arm; no bar or range is fitted to it.
- *Hindsight labels:* every draw precedes the world's days; no arm reads a future day.
- *Small N per cell:* 2,000 worlds a seed; about 333 per renewing regime and 500 per phase regime.
- *Uncounted trials:* one design; a bar changed after a run is a new trial and is recorded as one.
- *Cost differences:* every arm sees the same costs (one call per fetch, failed included per CL-1425).
- *A settled ruling it re-opens:* none; the ceilings are fixed inputs and are never raised.
- *An existing module it duplicates:* none; the gate imports the shipped rule.

## 7. Step 4 — results, against the pre-registration eb7e1675, gate ec2da2c2 (2026-12-11)

Gate `scripts/mc_cl1142_dual_price.py` at blob 74a6526763ef, unedited since ec2da2c2. Runs:
fixed seeds 1142 and 20261211 with the live record (`--root` the live tree), record
`artifacts/mc_cl1142_dual_price.json`; fresh seed **1164510693** (drawn from the operating system,
`secrets.randbelow(2**31)`, never run before), record `research/R-CL1142-gate/mc_cl1142_fresh_seed1164510693.json`;
the three plants on seed 1142, outputs `research/R-CL1142-gate/mc_cl1142_plant_p{1,2,3}.out`.

| | 1142 | 20261211 | fresh 1164510693 | bar |
|---|---|---|---|---|
| I1 worlds where a carried arm served more than O7r | 0 | 0 | 0 | 0 — **PASS** |
| I4 phase SLACK price-positive share | 0.0 | 0.0 | 0.0 | ≤ 0.01 — **PASS** |
| I5 phase OVER-PACE priced within 3 days | 1.0 | 1.0 | 1.0 | ≥ 0.95 — **PASS** |
| I6 worlds where the fresh replay ≠ the stepped object | **281** | **270** | **285** | 0 — **FAIL** |

**The gate's verdict is FAIL on every seed, on I6 alone, as registered.**

Plants (seed 1142): `--plant-carried-price` makes I1 fail (264 worlds); `--plant-lifetime-spend` makes
I4 fail (0.24167 of slack phase days priced positive); `--plant-skip-day` fails I6 (277), but I6 already
fails unplanted, so **this plant shows nothing: BLIND as a test of I6.**

**Why I6 failed (diagnosed after the run, not before):** the differences are float rounding. The
stepped object's spend is `sum(spent[q0:t + 1])`, and Python's `sum()` over floats uses compensated
summation (3.12 and later); the replay accumulates by `+=`. Measured over both fixed seeds
(`research/R-CL1142-gate/i6_diagnosis.out`): largest absolute difference 1.3e-15, and **on no day did
the two disagree on the price's sign or on whether a day is banked (0 days)**. I6 as registered —
exact equality between two paths that sum differently — tested the gate's own arithmetic, not the
replay. A gate defect, recorded here; the remedy is a re-registration (section 8), never an edit to
these figures.

**I7, reported (not a bar).** SUSTAINED worlds where O3r served strictly less than O7r: 264/333 and
255/333; over all SUSTAINED worlds O3r served 748.7 M calls against O7r's 864.6 M (seed 1142) and 783.8 M
against 896.4 M (seed 20261211), about 13% less — section 4.1's loss, now measured. O2 served exactly
what O7r served (its price is 0 on every day of every world: G2). O1 served 33.3 M (it compares
the per-day ceiling to lifetime spend, CL-1424) and showed a positive price on 29,182 and 28,694 SLACK
world-days. The live record through O7r: 102 days, demand 25,549, served 25,549, price positive on 0 days.

**What the results say.** On the three deciding invariants that tested the recommendation (I1, I4,
I5), O7r holds on every seed; the plants for I1 and I4 are seen. I6 is unanswered, not refuted: it
must be re-registered with both paths summing alike, and its plant re-run.

## 8. Step 4a — pre-registration, amended for I6 (2026-12-11; committed before the gate is changed)

**Why.** Section 7: I6 failed on 1-ulp rounding because the gate's stepped object sums spend with
`sum()` and the replay with `+=`. Nothing else in section 6 changes: I1, I4 and I5 stand as scored in
section 7 and are not re-scored here.

**The gate change, and only it.** In `scripts/mc_cl1142_dual_price.py`, `run_phase`'s stepped object
accumulates the phase's (or, under the plant, the lifetime's) spend by `+=` in day order, exactly as
`replay_phase_price` does. No other line changes. Committed ALONE after this section.

**Seeds.** Fixed 1142 and 20261211; a NEW fresh seed drawn at run time (not 1164510693).

**Invariants. Per seed, never pooled.**

| | Invariant | Bar | If it fails (materiality) |
|---|---|---|---|
| I6r | Every phase world: the fresh replay's price for day t equals the stepped object's, at every t, both summing alike | exact, every world, every seed | the replay is not the stepped rule: the build may not ship the replay |
| I6s | Reported with I6r, a bar: under section 6's original summation, the days on which the two differ in the price's sign or in whether the day is banked | 0, every seed | rounding changes a decision: the build must fix one summation for every reader |
| I8 | Reported, NOT a bar: I1, I4, I5 as re-run by the changed gate, which must equal section 7's | none | a difference means the change touched more than I6: the gate is void |

Deciding inputs: I6r, I6s

**Plant.** `--plant-skip-day` (the stepped object misses one day's update) must make I6r fail.

**Predictions.** I6r holds (one summation, the same order); I6s holds (section 7's diagnosis measured
0 days); the skip-day plant fails I6r.

**Break-test of this amendment.** *Reused holdout:* the change is to the gate's arithmetic, fixed
before any run of it; seeds 1142 and 20261211 are re-used deliberately so I8 can compare, and a new
fresh seed is drawn. *Uncounted trials:* this is the second registration of I6, recorded as such. The
other five items are unchanged from section 6.

## 9. Step 4 — results, against the amended pre-registration b5590be4 (and eb7e1675), gate bb243647 (2026-12-11)

Gate `scripts/mc_cl1142_dual_price.py` at blob c304a423d656, unedited since bb243647. Runs: fixed seeds
1142 and 20261211 with the live record, record `artifacts/mc_cl1142_dual_price_i6r.json`; NEW fresh
seed **1952167015** (`secrets.randbelow(2**31)`, never run before), record
`research/R-CL1142-gate/mc_cl1142_i6r_fresh_seed1952167015.json`; the skip-day plant on seed 1142,
`research/R-CL1142-gate/mc_cl1142_i6r_plant_skip_day.out`.

| | 1142 | 20261211 | fresh 1952167015 | bar |
|---|---|---|---|---|
| I6r worlds where the fresh replay ≠ the stepped object (both `+=`) | 0 | 0 | 0 | 0 — **PASS** |
| I6s days where `sum()` rounding changes sign or banking | 0 | 0 | 0 | 0 — **PASS** |
| I8 (reported): I1, I4, I5 and every I7 figure equal section 7's | equal | equal | — | — |

`--plant-skip-day` now makes I6r FAIL (156 worlds): the plant is seen.

**Verdict: GREEN on every seed.** With section 7: I1 (no carried price serves more on a renewing line),
I4 (no false price on a slack phase line), I5 (an over-pace phase line is priced within 3 days) and now
I6r/I6s (the replay is the stepped rule; rounding changes no decision) all hold on two fixed seeds and a
fresh one each, and every plant fails its invariant.

### Scenarios the research covered, checked against the gate

- DMD's horizon pacing (step 2): covered by the PHASE worlds (I4, I5).
- A budget the ceiling truncates (G2): covered by O2 on renewing worlds (price 0 on every day, I7).
- Replenishment (BwRK): not a per-day reset; not simulated, and O7r does not lean on it.
- Unknown horizon: not simulated; the horizon is the PROVISIONAL quarter (R-CL1142-1).
- Unequal gains: not simulated (none measured); O7r names the seam.

### The ask as it now stands (for amos-assistant; built PROVISIONAL)

R-CL1142-1, self-resolved under ledger 0766b79b: **O7r** — a per-day line's price is 0 by
construction and reported; a phase line is priced by the shipped P-R18 rule replayed per completed tick
day over the calendar quarter (the horizon is phase_calendar's UNRULED a-priori basis: the one clause
Hussain may want to rule); spend is read by the line's period (CL-1424) and a failed fetch is charged one
call (CL-1425). Break-test: the gate above, and the build's identity test against the gate's reference.

## 10. Step 4a — pre-registration, amended for the feasibility block (2026-12-11; committed before the gate is changed)

**Why.** `tools/ask_readiness.py` read the note NOT READY on F2: the deciding inputs I6r and I6s are
declared, and no record carries the `prereg_feasibility.require_inputs` block read before scoring
(R-CL951-1 o4e, addendum 1542). Nothing else in sections 6 and 8 changes.

**The gate change, and only it.** `run_seed` calls `prereg_feasibility.require_inputs` before any world
is scored, with `times_entry` counts read from the design alone: **I6r** = the seed's phase worlds
(WORLDS / 2 = 1,000 decisions), **I6s** = their world-days (1,000 × 120 = 120,000 decisions); minimum
the module's FLOOR (1), no power floor declared. The block is written into each run's record. Committed
ALONE after this section.

**Seeds.** Fixed 1142 and 20261211; a NEW fresh seed. **Bars, plants and predictions:** section 8's,
unchanged; I8 again reported (every other figure must equal section 9's).

Deciding inputs: I6r, I6s

**Disclosure, carried with this amendment.** `tools/refetch_check.py` (record
`research/R-CL1142-1-dual-price-four-steps.refetch.json`) read both step-2 full-text sources as
SUMMARY-ONLY: no verbatim text was seen on re-fetch, and for arXiv 2011.10124 the words *"if its
consumption fits the remaining budget"* are reported to be worded differently in the source. The two
quotes in section 2 are therefore the research leg's rendering, not verified verbatim; the
recommendation leans on what they describe (the dual step uses the chosen action's consumption against
a per-period pace), which the step-2 table states, not on their exact words. `tools/verify_claims.py`
(record `research/R-CL1142-1-dual-price-four-steps.verify.json`): 6 VERIFIED, 13 LEAD, 1
UNVERIFIABLE, 0 contradicted.

## 11. Step 4 — results, against the pre-registration amended at 2b098ddb (with eb7e1675 and b5590be4), gate d38297f5 (2026-12-11)

Gate `scripts/mc_cl1142_dual_price.py` at blob 8a189637205f, unedited since d38297f5. Runs: fixed seeds
1142 and 20261211 with the live record, record `artifacts/mc_cl1142_dual_price_o4e.json`; NEW fresh seed
**980193473** (`secrets.randbelow(2**31)`, never run before), record
`research/R-CL1142-gate/mc_cl1142_o4e_fresh_seed980193473.json`; the skip-day plant on seed 1142,
`research/R-CL1142-gate/mc_cl1142_o4e_plant_skip_day.out`.

Feasibility block (o4e), read before any world was drawn, in every run record: I6r 1,000 decisions, I6s
120,000, floor 1, **infeasible: none**.

| | 1142 | 20261211 | fresh 980193473 | bar |
|---|---|---|---|---|
| I6r | 0 | 0 | 0 | 0 — **PASS** |
| I6s | 0 | 0 | 0 | 0 — **PASS** |
| I8 (reported): every invariant and I7 figure equal section 9's | equal | equal | — | — |

`--plant-skip-day` fails I6r (156 worlds), as in section 9. **Verdict: GREEN on every seed**, with the
feasibility block on record. Sections 7 and 9 stand as written; this section adds the block and a third
fresh seed, and changes no figure.

## 12. Step 4a — pre-registration, amended for the record's shape (2026-12-11; committed before the gate is changed)

**Why.** `tools/ask_readiness.py` on section 11: G1, section 10's amendment names no gate path; F2, the
o4e reader looks for the block at the record's top level (`prereg_feasibility.declared`), and section 11's
record carries it only inside each run. Nothing about the worlds, bars, plants or predictions changes.

**The gate:** `scripts/mc_cl1142_dual_price.py`. **The change, and only it:** the record written by `--out`
carries the `feasibility` block (the same `require_inputs` call, read before any world is drawn) at its
top level, as well as in each run. Committed ALONE after this section.

**Seeds.** Fixed 1142 and 20261211; a NEW fresh seed. **Bars:** section 8's I6r and I6s, unchanged; I8
reported (every figure must equal section 11's).

Deciding inputs: I6r, I6s

## 13. Step 4 — results, against the pre-registration amended at d4b26a45 (with eb7e1675, b5590be4, 2b098ddb), gate 20e1af16 (2026-12-11)

Gate `scripts/mc_cl1142_dual_price.py` at blob ba6b4cd498de, unedited since 20e1af16. Runs: fixed seeds
1142 and 20261211 with the live record, record `artifacts/mc_cl1142_dual_price_r12.json` (feasibility block
at its top level: read before scoring, infeasible none); NEW fresh seed **1214275001**
(`secrets.randbelow(2**31)`, never run before), record
`research/R-CL1142-gate/mc_cl1142_r12_fresh_seed1214275001.json`; the skip-day plant on seed 1142,
`research/R-CL1142-gate/mc_cl1142_r12_plant_skip_day.out`.

| | 1142 | 20261211 | fresh 1214275001 | bar |
|---|---|---|---|---|
| I6r | 0 | 0 | 0 | 0 — **PASS** |
| I6s | 0 | 0 | 0 | 0 — **PASS** |
| I8 (reported): every invariant and I7 figure equal section 11's | equal | equal | — | — |

The skip-day plant fails I6r (156 worlds). **Verdict: GREEN on every seed.** Every figure equals sections
9 and 11; this run changes only where the record carries the feasibility block.
