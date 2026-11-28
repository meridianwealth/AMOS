# G10 sequencing break-test — result (prod-7a, 2026-10-15)

## The setup

**Pre-registration:** `PREREG.md`, sha256 `67e64a5e…203a39`, sent to prod-35 before the run.

**Stores:** a snapshot of `data/tester` taken 2026-10-15 14:47: `t2_status.json`, `telemetry.jsonl` and `t1_state.jsonl`.

**Code:** the repo's own `contain_cost`, `evidence_sizing` and `bar_path`, at HEAD a710d38.

**Seeds:** 7151, 7152 and 7153.

**Outputs:** `measure_out.json`, `z01_timing.json`, `plants_out.txt`, `attack_out.txt` and `attack2_out.txt`.

## M1 — refusals by (c) because of the class rate

Five strategies would be refused once they reach 30 fills: S-BG-0238 and S-BG-0239 (AMD.US), S-BG-11265 (CHRW.US), S-BG-7669 (CHFSGD.FOREX) and S-BG-7685 (CHFZAR.FOREX).

These were measured at TODAY's class rates: 5.51 bps for equity and 6.2 bps for fx. The 29.45 figure on CHFSGD's single fill is the superseded fx rate.

| strategy | instrument | sample | limit | class arm contains | registry arm contains |
|---|---|---|---|---|---|
| S-BG-0238 | AMD.US | 15.48 | 15.40 | 0% | 100% |
| S-BG-0239 | AMD.US | 15.48 | 15.40 | 0% | 100% |
| S-BG-11265 | CHRW.US | 9.06 | 6.70 | 0% | 98.6% |
| S-BG-7669 | CHFSGD.FOREX | 14.63 | 13.66 | 0% | 100% |
| S-BG-7685 | CHFZAR.FOREX | 16.23 | 16.33 | 0.1% | 100% |

ATEYY and AIQUY are contained under both arms.

**The plants:**
- Plant A names the class rate on 98.5–100% of its refusals.
- Plant B names the venue on 99–100% of its refusals.
- Both pass, so M1 is valid.

## M2 — timing (Poisson with a Jeffreys posterior, three seeds)

**Z01's first sized row** needs 30 informative observations and a positive edge. It is led by BH-ISUS-001, S-BG-0238 and S-BG-0239, each at 24 of 30. It is due in a median of 10 days (p05 4, p95 21): around 2026-10-25, and no later than 2026-11-05 at p95.

**The first 30th fill among the five class-refused strategies:** p05 52–54 days (2026-12-06), median 132–134 days (around 2027-02-25), p95 314–327 days.

**First-ever T2 eligibility, counting the 30 fills and (c) only:**
- F, P, or K with G10 landed in time: p05 52–54 days, median 130–131 days.
- K with G10 NOT landed in time: only ATEYY is left to qualify. Median 526–547 days (around 2028-04), p05 155–161 days. That is roughly 400 days later.

## M3 — Z01

Z01's sizing reads the twin's bar returns, and those returns are net of the class-rate cost. **So Z01's input DOES depend on G10, and the dependency runs both ways.**

The magnitude is small:
- Recharging the fills at the registry's per-side all-in moves the would-read fraction by −1.45% (ATEYY), −0.38% (AMD 0238), 0.00% (AMD 0239), +0.90% (CHRW) and +5.47% (CHFZAR).
- The status never changes.
- The sign of the edge never changes.
- Sizing's own 90% bootstrap band runs from about 0.0 to about 0.9 on every one of these strategies.

**Z01's dependants:** the sizing rows themselves. Addendum 578's reason for the order still holds: once Z01 sizes, the notional varies, and a size-blind cost feeds back into the size.

## M5 — decisions already taken on paper evidence

None would change.
- No strategy has reached T2 eligibility. The most fills any strategy has is 2.
- The 5 REFUSED strategies are refused because their cost schedule is ABSENT from the registry, not because of paper fills.
- The forward lessons read nothing from paper P&L. They are 746 intake mismatches, 455 data revisions and 1 placeholder.

## M4 — build cost and claim overlap

**Claims held now:** only `gate_report.py::NON_RECORD_SITES` (prod-e0) and `fold_clusters.py` (prod-35). Neither overlaps any of these orders.

**K:** nothing now. G10's own build follows later, at F's or P's cost.

**F:**
- **Files:** `step_paper` is referenced by 14 files, 5 of them tests; `SIDE_COST_BY_CLASS` by 18. Also `t1_paper_run.py` and `proxy_fidelity.py`.
- **Coupling:** a mandatory coupling to T2's `restate` (see Attack 1).
- **A ruling it needs:** what happens to 5 strategies with no schedule (ABSENT) and 3 more unpriced at the deployed size (ISUS, MXNZAR ×2). The registry applies no default, so F as written would stop charging 8 of 15.

**P:**
- **Files:** `t1_paper_run.py` plus the `restate` coupling.
- **A seam:** T1 runs BEFORE T2 in the tester cycle (`loop_tester.py`), so the twin would read the previous cycle's deployed dial, one cycle stale.

**P2, found here:** T2's `restate` alone. It would substitute the registry's per-side rate for the twin's explicit class charge on each fill.
- **Files:** `framework_deployment.restate` and its 3 referencing files.
- **What it fixes:** all of M1. It leaves the twin's P&L, and so Z01, untouched.
- **Its limit:** it changes what (c) reads, so under R3 it is its own act, never taken in the same act as a build.

## The verdict by the pre-registered rule

**(a) is NOT met.** Z01 plus the build is due at a median of about 11–17 days (a priori, 1–7 days for one fold session). The first class-rate refusal is due at a median of 132 days, and at p05 of 52 days.

**(b) is MET on the literal wording.** The would-read fractions differ by −1.45% to +5.47%. The rule carried no materiality threshold; that is a defect in the pre-registration, stated here rather than repaired.

**(c) is NOT met.**

**So the rule REFUTES K, on (b) alone.** P does not remove the ISUS case that F would (ISUS is unpriced at the deployed size), so the rule's winner is **F**.

## Attack on the winner (F)

**Attack 1 — G10 alone does not cure M1.** If the twin charges all-in/2 and T2's `restate` still adds the flat and impact, the same five are refused: 0 of 600 contained.
- AMD: 20.24 against 15.40.
- CHRW: 8.01 against 6.70.
- CHFSGD: 17.54 against 13.66.
- CHFZAR: 20.91 against 16.33.

`restate` is written for a twin that charges the RATE, adding the flat and impact at T2. So G10 must charge the registry RATE (or `restate` must stop adding), or it buys nothing for (c).

**Attack 2 — F's only margin over K is (b), and (b) is immaterial.** The shifts are 0–5.5% against a bootstrap band of about 0–0.9.

**Attack 3 — F has a cost K does not.** F has a forced ruling (8 strategies with no cost F can charge), the restate coupling, and an 18-file reach.

**The attack flips the outcome.** The recommendation is **K**, with three conditions.

## Recommendation: KEEP G10 after Z01, with three conditions

1. **A dated deadline.** G10 lands before the first priced strategy's 30th fill. Build it on Z01's first sized row, or by 2026-11-30, whichever comes first. The p05 of the first refusal is 2026-12-06.
2. **The restate coupling, written into G10's spec.** The twin charges the registry RATE at the fill's notional, and T2 keeps adding the flat and impact. Otherwise G10 must change `restate` in the same design.
3. **A decision on the 8 strategies G10 cannot price.** The 5 ABSENT strategies and the 3 unpriced at the deployed size need a ruling or registrations BEFORE the build. The no-default rule forbids a silent class-rate fallback.

## Known and not mine

S-BG-7900's equity steps from 0.958 to 959.1 on 2026-10-10: the MXNZAR ×1000 seam. It is VOID under addendum 665, with the void act owed (ledger lines around 82061 and 82604).
