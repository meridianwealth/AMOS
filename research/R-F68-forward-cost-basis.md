# R-F68 — the forward stage's cost comparisons, in one unit each (CL-208, CL-209, CL-210)

*Cluster `F68-FORWARD-COST-BASIS`, taken 2026-10-13 by session -eb. Faults logged
2026-10-12 under addendum 686 §8 as the three leads addendum 665's CL-65
decision-3 note owed the fault door.*

## 0. PRE-REGISTRATION — written before any simulation was run (2026-10-13)

This section is fixed before `scripts/mc_f68_forward_cost_basis.py` leg M has
produced a single number. Anything below it that disagrees with it is marked as
a departure, with the reason.

**The question.** Condition (c) of the T2 gate (`promotion_judge.t2_promotion_gate`
via `testing/containment.contain`) must compare a PER-FILL sample with a PER-FILL
dial. Read in one unit, the comparison needs an explicit margin delta, because a
correctly modelled cost sits exactly on a zero-margin boundary:

    CONTAINED  iff  n >= 30  and  |mean_fill| + hw_uniform  <=  (1 + delta) x d_fill
    d_fill = the all-in round-trip dial at the deployed size / 2

**Candidates (chosen a priori):** delta in {0.25, 0.50, 0.75, 1.00}. 1.00 is
exactly today's behaviour (per fill against the round trip).

**Worlds (chosen a priori, grade E — no real live dispersion exists; paper
charges a constant):** the per-fill all-in dials of the T2 rows that carry one on
2026-10-13 (`data/tester/t2_status.json`); per-fill noise families normal, t(3)
and right-skewed (lognormal, mean-matched), each at a relative standard
deviation of 0.25, 0.50 and 1.00 of d_fill; true cost multipliers k = 1.00 (the
model is right), 1.25, 1.50, 2.00 (the fault's named harm). Fills arrive one at
a time and the gate is re-asked after every fill (the tester's hourly re-ask),
to a horizon of H = 480 fills (about one year at the ruled 8 fills a week,
rounded up). Condition (d) runs on the same fills with the SHIPPED
`shortfall_ci_gate`, as ruled.

**Decision rule (fixed now):**
1. HARM: at k = 2.00, P(contained at any look <= H) <= 0.05 in EVERY world.
   A delta that fails this is refused whatever else it does.
2. USE: at k = 1.00, P(contained at some look <= H) >= 0.95 in every world.
3. Among the deltas passing 1 and 2, adopt the SMALLEST (the most sensitive
   test that does not hold a correctly modelled cost back over the horizon).
4. If NO delta passes both, that is the finding: the ruled precision cannot
   separate a correct model from a 2x one inside a year, and the reading is
   raised rather than chosen.

Reported beside the rule, deciding nothing: the median fill count at first
containment for each k, the fraction of k = 1 worlds where (c) is first met
AFTER (d), and the k = 1.25 / 1.50 pass rates.

**Not changed, by pre-commitment:** condition (d)'s "25% of the dial". The
testing-loop spec v3 states it in so many words — *"95% CI half-width <= 25% of
the dial with n >= 30 fills"* (`amos_testing_loop_v3.yaml`, T1_exit_up) — so
its pairing of a per-fill mean with a round-trip dial is the ruled text, not a
unit slip, and changing it is §51's route. Its consistent-units reading (50% of
the per-fill dial) is reported, never applied.

---

## 1. Station 1 — what the rows said, and what is true (measured 2026-10-13)

- **CL-208 (c): confirmed.** `testing/t1_paper.py` writes ONE telemetry trade row per SIDE (`explicit: cost_side * 1e4` on the buy and again on the sell); `scripts/t2_live_run.py:282` says of the dial "dial is round-trip"; `promotion_judge.py:309` called `contain(fills, cost_dial_bps=dial)` on the two.
- **CL-208 T-R7: confirmed, and the row under-states it.** Both writers of `observed_cost_bps` are per fill (`testing/forward_intake.py`, pinned "5.51 # not 11.02" by `tests/test_learning_wires_tester.py`; `connectors/venue_telemetry.py` a fill's fee); F28's dial is "gross capture per round trip" (`creation_feedback.f28_block`). **Decision 3's own break-test fed the router ROUND-TRIP figures** (`scripts/mc_cl65_sesoi_v2.py:707-708`, `observed_cost_bps=cr` / `ca`), so the evidence the ratification read assumed the unit the live code did not use.
- **Not in the row:** decision 3's "contains a correct model 99-100% of the time" was measured WITH the 2x slack (`mc_cl65_sesoi_v2.py:616`, "modelled as built"), and its own artifact shows the slack's price: a correct CHRW model at sd 5 bps contained only 0.614, and a 3x spread error MISSED on AMD (1.000) and CHFZAR (0.788) where the flat fee dominates. A naive unit fix with no margin contains a correct model about 0% of the time — so the fix needs an explicit margin, and that is a self-resolved reading, R-F68-1.
- **Condition (d) is NOT a unit slip** and is left: `amos_testing_loop_v3.yaml` T1_exit_up rules "95% CI half-width <= 25% of the dial with n >= 30 fills" — the per-fill n and the round-trip dial are the ruled words. Its consistent-units reading is 50% of the per-fill dial. Reported, not changed (§51's route).
- **CL-209: confirmed "wrong in both directions"** on the live status of 2026-10-13: AMD floor GBP 33,626 (NOT VIABLE) from GBP 1 over a 0.297 bps rate; the registry's per-share schedule floors it at GBP 9,824. The fx crosses the other way: CHFSGD GBP 14,791 against the registry's GBP 59,163 (a SYNTHETIC: two orders a side at USD 2 — my own hand arithmetic said about 22,900 and was wrong; the registry is right).
- **CL-210: confirmed, naming only.** `forward_edge_check.sesoi_per_bar` = round trip x round trips per bar — unit-correct; the word collided with `research/sesoi.py`'s ruled label on the same day's records.
- **T-R7 measured on the live intake:** 0 of the 4 profiled strategies changes state under the round-trip reading (captures 103-2,253 bps against 5.51 per fill).

## 2. Graded sources

| grade | source | what it says (quoted by the research legs from source) | how it shaped the build |
|---|---|---|---|
| A | ICH E9 (1998) §3.3.2 | "An equivalence margin should be specified in the protocol; this margin is the largest difference that can be judged as being clinically acceptable" | the margin is explicit and pre-specified |
| A | EMA/CPMP 2005, EMEA/CPMP/EWP/2158/99 §V.5.1 | "allowing no non-inferiority margin (∆=0 ...) prevents equally efficacious products from producing positive trial data, except by chance" | a zero margin is refused in code (`contain_cost`) |
| A | EMA/CPMP 2005 §II.2 — **AGAINST my selection rule** | "The choice of margin should be independent of considerations of power ... A small study is not a justification for a wider non-inferiority margin." | see §4: the USE leg moved delta 0.25 -> 0.5 for feasibility; recorded as the contradiction |
| A | FDA 2016 NI guidance pp.9-10 | M1 = the whole effect; "M2 can never be greater than M1" | the consequence ceiling: delta stays below the overrun that erases the edge (R-ECON-1's 4x puts M1 at 3x or more, so it does not bind) |
| A | ICH E10 (2000) §2.4.7.2 | "Because the choice of the margin will therefore be conservative, sample sizes may be very large." | the price of a tight margin is fills, recorded per world |
| A | Lakens 2017 SPPS; Lakens, Scheel & Isager 2018 AMPPS | the bound is the SESOI, "determined before looking at the data"; a bound set from resources "does not answer any theoretical question" | pre-registration §0 |
| A | Snapinn 2000 CCTCM — AGAINST judgement margins | a judgement margin can exceed the effect, "harmful treatments fitting within the definition of noninferiority" | HARM (a 2x cost never contained) is a hard refusal, not a trade-off |
| A | Everson-Stewart & Emerson 2010 Stat Med | bio-creep when each margin is anchored to the previous comparator | the dial is the dated registry, never the prior model plus delta |
| A | Hasbrouck 2009 JF p.1446; Chen & Velikov 2023 JFQA p.11 | c is "one-half the posted bid-ask spread"; "each time a position is entered or exited, we assume the effective half spread is paid" | a per-fill shortfall is ONE-WAY |
| A | Corwin & Schultz 2012 JF; SEC 17 CFR 242.600(b) — the OTHER way | the full spread, "double the amount of difference", is the round-trip unit | round trip is a legitimate unit; the defect is the PAIRING, so each side declares its own |
| A | Grundy & Martin 2001 (via Korajczyk & Sadka 2004 p.1041); Frazzini, Israel & Moskowitz WP p.22 | "at round-trip transactions costs of 1.77% ... profits ... are driven to zero"; "break-even cost" | T-R14's threshold renamed break-even, stated per round trip |
| A | Altarovici, Muhle-Karbe & Soner 2015 F&S | "a fixed cost corresponds to a larger proportional cost if rebalancing trades are small" | the floor reads the venue's fee function at each size, never one constant |
| B | Almgren, Thum, Hauptmann & Li 2005 Risk (Citigroup staff; sells execution) | per-fill costs are "extremely fat-tailed" | t(3) and lognormal worlds in leg M |
| B | IBKR published pricing, fetched 2026-10-13 (sells the service) | US tiered USD 0.0035/share, min USD 0.35, max 1%; FX min USD 2; UK min GBP 1 | agrees with the registry's schedules |
| E | the factor-of-two confusion rate itself | no peer-reviewed source warns of it; the conflicting definitions are the evidence | worth pre-registering |

CITED AND NOT QUOTED, shaping nothing: Perold 1988, Wellek 2010, Fleming 2008 (abstract only), Garattini & Bertele 2007, Liu 2004, Lynch & Balduzzi 2000, Kissell 2013.

## 3. Simulation — `scripts/mc_f68_forward_cost_basis.py` (GREEN, 6 of 6 plants RED, two seeds, two runs one digest)

Leg M (2,000 paths a world, 480 fills, re-asked after every fill, the shipped width and the shipped (d)):

| delta | HARM: max P(2x contained) | USE: min P(correct contained) | passes |
|---|---|---|---|
| 0 | 0.000 | 0.010 | no |
| 0.25 | 0.000 | 0.502 | no (fails at relative sd 2.0) |
| **0.50** | **0.0005** | **0.981** | **yes — adopted** |
| 0.75 | 0.007 | 0.9995 | yes |
| 1.00 (the slip's) | **0.1035** | 1.000 | **no — fails HARM** |

Leg R reproduces decision 3's own sixteen scenarios at today's pairing within 0.04 of the ratified artifact, then re-reads them: delta 0.25 contains a correct CHRW at sd 5 bps by 480 fills only 0.39; delta 0.5 contains every correct model at 0.972 or better and never a 1.82x or 2.94x one; delta 1.0 contains the 1.82x CHRW 0.958 of the time. Legs C, T, B, N: the shipped gate, router, floor and edge record, each with its plant.

## 4. The reading taken — R-F68-1 (self-resolved, PROVISIONAL)

**COST_MARGIN = 0.5**: a realised all-in per-fill cost is contained when its anytime-valid upper bound is within 1.5x the registry's all-in per-fill model at the deployed size. Revertible in one constant; the gate goes RED if the constant and the rule's adoption disagree.

**DEPARTURE from §0, stated:** leg R found a dispersion (relative sd 2.25) that the pre-registered worlds never reached; relative sd 2.0 was added to leg M and the rule re-applied over both world sets. Under the original worlds the rule had adopted 0.25. The departure was made AFTER seeing the 0.25 result, on a world the ratified evidence already contained — the method asks that the scenarios the research covered be checked, and this is that check.

**THE CONTRADICTION, NOT RESOLVED BY ME (R4 clause (a)):** EMA 2005 says a margin is never widened for feasibility; the USE leg did precisely that between 0.25 and 0.5. The consequence-anchored alternative (FDA's M1/M2) gives no tighter bound here — the overrun that erases an R-ECON-1-funded edge is 3x the cost or more — so the literature's own route supplies no number below 1.5x. The honest reading: **0.5 is the tightest margin at which the RULED precision and a year of fills can contain a correctly modelled cost; a tighter one needs more fills than T-R3 plans, which is Hussain's trade and not a margin for engineering to set.** HARM is never traded.

Measured cost of the change: none today — 0 of 15 T2 states moved (no strategy has 30 fills). On live dispersion, a correctly modelled cost at relative sd 1.0 is first contained at a median of 42 fills, against 30 before.

## 5. Known gaps, stated

- **Two-sided |mean| kept.** The literature's non-inferiority form is one-sided on the signed mean; containment's |mean| (addendum 294's design) also refuses a large price IMPROVEMENT. Not changed: a check change outside these rows.
- **Lower-side fidelity is not tested**: a registry that OVERSTATES cost is never caught by containment.
- **The multiplicative margin on all-in adds margin x the per-side flat term of slack** — a large flat fee loosens the spread test (AMD's 3x spread error is 1.14x all-in and stays contained at any usable margin). Testing the uncertain component alone was refused by decision 3's own evidence (rate-only contains a correct AMD 0%).
- **Per-leg asymmetry**: d_fill = round trip / 2 treats both legs alike; the registry's sell-side regulatory fees are under 0.1 bps on the US rows.
- **The live tester ran this build mid-way**: its 01:46:16 cycle executed the working tree three minutes after `t2_live_run.py` changed, writing floors from the first, not-yet-tight bisection (MXNZAR 6,251 against the final 6,250). No state moved, and no order is possible from that station without the operator's `--live`.

## 6. Defects of this build found by running it

- The floor's float bisection then ceiling left the floor up to GBP 1 high (CHRW, ATEYY): leg B's twin went RED; now integer bisection, so `floor` passes and `floor - 1` fails by construction.
- The gate first wrote its artifact in place, which `tests/test_artifact_records.py` refuses; now `gate_report.write_record`.
- My own first test put a "2x" cost exactly ON the old boundary, so the defect's reproduction did not reproduce; now 1.8x, as in leg C.

**Agreement:** the three legs agree that the sample is one-way and the dial round trip, so each side must declare its unit (A: Hasbrouck, Chen & Velikov, Grundy & Martin; measured: both live writers per fill, F28 round trip; simulated: the slip passes a 2x cost in 10% of worlds), and that a containment test needs an explicit non-zero margin (EMA §V.5.1; leg M's zero-margin plant). They DISAGREE on how the margin's number may be chosen: the literature says from consequence alone, the simulation could only find one from feasibility, and the consequence ceiling (3x or more) does not bind — so 0.5 stands as provisional, with the disagreement raised to Hussain rather than settled here.

## 7. What re-opens it

A live fill record with dispersion (the first real T2 fills) re-runs leg M on the measured relative sd; a ruling on T-R3's fill budget; or a cost-model error between 1.5x and 2x found in the field.
