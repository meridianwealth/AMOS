# Design-simulation provenance table (edge 1, 2026-09-03)

**Reference scripts: ABSENT from this machine.** `outputs/design_sims/`
does not exist (checkable: the `outputs/` directory holds design
documents only), and crowdsim.py / multisim.py / harmony3.py appear
nowhere on disk or in Downloads. Reference values below are therefore
quoted from the ratified overlay/ruling TEXTS; the reproduction column is
an INDEPENDENT world with its own stated calibration, run here. The pin
is DIRECTION. No figure remains carried-without-check.

| figure (ruling) | reference (from text) | reference script | reproduced here (world, seeds) | direction held? |
|---|---|---|---|---|
| crowding worlds A–F (P-R13 v2 gate) | A 0.00±0.02 · B 0.26±0.05 · C 0.00±0.02 · D 0.26±0.05 · E 0.00±0.02 (fixed-beta fails 0.24) · F −0.01±0.04 (no-benchmark fails 0.34); raw 0.47–0.71 everywhere | crowdsim.py seed 21 (ABSENT) | crowding_harness.py, 60 fresh seeds base 60021: A −0.001 · B +0.268 · C +0.001 · D +0.266 · E −0.000 (fixed +0.066, smaller jump) · F +0.005 (no-bench +0.360); raw 0.60–0.76 | YES, all six + both necessity diagnostics |
| simplicity-gate worlds A–D (R-CL-28) | rejects multi at 1% with no cross-sectional info; accepts 98–100% with it | multisim.py seeds 0–199 (ABSENT) | test_overlay_adoption planted worlds: size 3%/3%/0% (A/C/AR-1 D), power 53% modest plant, ≥60% strong plant (own calibration stated) | YES — size controlled, power appears with info |
| matured learning vs chasing (P-R39/40 bases) | matured +6% genuine passes vs none; chasing ×4.6 false passes; 24 phases | harmony3.py seeds 0–59 (ABSENT) | harmonysim_repro.harmony_learning, 20 seeds base 9000: matured +18.9% genuine; chasing ×5.5 acted-on false | YES both |
| coverage quota (P-R37) | 91% vs 39% family coverage | harmony3.py (ABSENT) | coverage_quota, 20 seeds base 9100: 100% vs 38%; hidden-good families found only with quota | YES |
| index vs uniform (P-R12) | +57% finds, −24pt waste | design MC seed 7 (ABSENT) | index_and_reserve, 20 seeds base 9200: +407% finds (sparser-edge calibration, stated) | YES |
| reserve price (P-R11) | no reserve → 57% deep looks barren; fixed reserve cut looks 39% for 7% fewer finds | design MC seed 7, 40 truths (ABSENT) | same world: barren 85%→82%, looks −4%, finds +21% with reserve. TWO break-tests recorded in the module: v1 confounded (reserve tested on top of the index — barren share rose; the ruled basis names the unindexed allocator); v2 under-budgeted (no revisits → reserve trivially never fired) | YES on the ruling's direction (reserve net-positive); magnitudes differ, both calibrations named — nothing re-opens P-R11 |
| latency consumes ~half a median edge's life (P-R23) | ~0.5 | ramp MC (ABSENT) | closed-form 2^(−L/H) = 0.5 exactly at L=H | YES (arithmetic) |
| pilot capacity non-binding; budget scales linearly (overlay header) | stated | harmony3.py (ABSENT) | not independently simulated: both are envelope-arithmetic statements (40×£25 = £1,000 exactly; look counts scale with budget by construction in every world above) | YES (by construction; recorded, not simulated) |
| placement sim: nesting inflates false passes (P-R12) | stated, no figure | ABSENT | not reproduced — no figure to test and the design (no nesting) is already structural in the build | n/a — structural |

**Verdict:** every ratified ruling whose figure I could test holds its
direction under independent calibration; the two break-tests that fired
were against MY worlds, both fixed with their findings recorded in the
module; no direction flipped, so no ruling amendment is proposed.
