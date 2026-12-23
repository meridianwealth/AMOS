# R-CL1530 — how should the creation station charge a cell the cost registry cannot price? (F360 / CL-1530, carrier of CL-361's remaining work; session A13, 2026-12-23)

**Four-step: step 1 of 4**

The question. CL-361's build (addendum 1291, 2026-11-17) charges a registry-priced cell per order (`cell_cost.RegistryCharge`). For every other cell it uses `spec_ensemble.ProportionalCharge`, the cell's scalar round trip charged as a rate with no flat minimum. The build recorded this as **"Provisional (S10), for Hussain through amos-assistant ... Recommendation: keep it. A minimum on an unregistered instrument would be a new number in a decision path, and the interim is declared UNMEASURED (R4 clause (c))."** The pre-registered re-judge then landed in a dated note under 1291, whose LEFTOVERS line reads: *"the S10 reading for unregistered cells (charged as a rate) is provisional with Hussain, the re-judge recommends the interim re-derived per order"*. **Two recommendations stand on the record, one at the build and one after the re-judge, and neither has been ruled.** That contradiction is the first finding (R4 (a)).

## 1. Step 1 — each option broken ALONE on our stores

Measured on the live stores, 2026-12-23, read-only. Derived from data: `data/loop_state/bg_failures.jsonl`, the station's recorded `charge.kind` per judged row. The script is `research/data/R-CL1530/charge_kinds.py` and its output `research/data/R-CL1530/charge_kinds_2026-12-23.txt`.

- **How much rides on the reading.** Since the build, judged rows carry the charge they were judged under: 2026-11 proportional 196 and registry 14; 2026-12 proportional 135 and registry 11. **331 of 356 (93.0%) were charged as a rate.** That matches the build's 94.6% of judged rows (R-F12-station-open-rows §6 M-B). Rows before 2026-11-17 record no charge.
- **How much it moved verdicts when tested.** The pre-registered re-judge (dated note under addendum 1291; `scripts/mc_f12_station_rejudge.py`, records `artifacts/mc_f12_station_rejudge_2026-11-17*.json`) read "P against I: no verdict differs", where P is proportional and I is the interim re-derived per order. The interim's KRW minimum binds on only two names: 068270.KO (MinTRL 24,664 against 44,193) and 207940.KO (5,139 against 6,646). That was 32 target rows, all class_interim.

- **O1, keep the rate (`ProportionalCharge`, as built; the build's recommendation).**
  - BREAKS: on a flat-fee venue the rate undercharges small partial steps. That is exactly CL-361's defect, and it stays for 93% of judged rows. The judge therefore credits averaged stations with fills a real per-order minimum would tax, most where notional is small. The size of that on today's rows is not measured here (to be measured at step 4).
  - Not fixable within the option, but bounded: the re-judge found no verdict difference on its 32 rows.

- **O2, re-derive the declared interim per order (the re-judge's recommendation).**
  - The registry already declares an interim schedule for these venues (class_interim). The station would resolve it per order as it does a registered one, so the interim's own flat minimum is charged at the order's size. No new number is introduced: the interim's figures are already declared.
  - BREAKS:
    - **(a) the interim is declared UNMEASURED.** R4 clause (c): a declared gap explains the absence of a measurement, never the value of one. Charging its flat minimum per order puts an unmeasured figure into the judge's per-order arithmetic, where O1 uses it only as a scalar.
    - **(b) it changes verdicts on small cells in principle** (the two KO names above), so it moves a decision path.
  - (a) is the load-bearing break. (b) was measured as no flip on the re-judge's set.

- **O3, impose a flat minimum on unregistered cells from a chosen figure.**
  - BREAKS: a new number in a decision path, with no measurement behind it (FIX_DRILL step 6). **Dropped.**

- **O4, refuse to judge a cell the registry cannot price.**
  - BREAKS: it removes 93% of judged rows from the hunt, a universe-scale act decided by a cost-registry gap. **Dropped.**

Steps 2 to 4 (graded sources from full text, the refined recommendation, a pre-registration and a gate measuring how much the per-order interim moves on today's 331 rows) follow in their own commits.
