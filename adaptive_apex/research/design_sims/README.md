# APEX design simulations — provenance for figures cited in the overlays and rulings
All zero-KC4 (synthetic worlds). Seeds fixed inside each file. Run with python3 + numpy.

| script | figure(s) it produces | cited in |
|---|---|---|
| testsim2.py | ladder: ~60% null pass-through; returns-CUSUM 35% false kills / 21% caught / 41wk delay; slow-family 59→7 wks | T-R5 rev, T-R11, T-R12 |
| rampsim.py | 46.4% → 76.5% median alpha captured (quarterly ×2 vs monthly evidence ramp) | T-R6 rev |
| placesim2.py | nested vs outer placement; FP share vs held-out reuse inflation κ | placement ruling |
| fabricsim2.py | index +57% finds vs uniform; sentinel +13%; MVT +4%; reserve price 5.2→8.0 finds/100 looks | P-R11, P-R12 |
| bucketsim.py | conditional labels +25% good spawns / −83% wrongly refused; grid growth doubles FP; shrinkage on selection hurts | P-R33/34 amendments, evidence-density floor |
| crowdsim.py | six planted worlds for the crowding meter (raw / static / rolling / vs-neutral) | crowding rebuild gate |
| multisim.py | simplicity gate: 1% / 98% / 100% / 12% admission by world | R-CL-28 |
| archsim.py | architecture benchmark: fault injection; data-gate SPOF; two-lane worth 200 days; goal ambiguity 0.20 under weighted sums, 0 under lexicographic | H19 |
| checkersim.py | health checker structure: monolith vs segmented; tier by lens vs by check cost (0.6 vs 3.3 days; cost 9 vs 66) | H11 rev, modular structure |
| workordersim.py | report→work order→agent fix: locator+envelope+full verification = 0 escaped breaks; root-cause dedup halves agent-days; stale locators nearly double reopens | H27, H28 |
| checker_v6_sim.py | health checker v6 end-to-end: 0.6-day detection, 100% governance stalls surfaced unasked; earned+scoped authority 17 vs 52 freeze days; locators 11 vs 50 reopens | H6 review |
| checker_v6_ext.py | extensive: rule ablation (scoped freeze 45→15 days; locators 54→13 reopens), adversarial (evasive, cascades, storms), scale to 200, 2-year horizon; fixes H29–H31 | H29, H30, H31 |
| concsim.py | S-R5 concurrency: dependency-aware 3x faster than linear with 0 races; checker accuracy depends on a measured dependency graph (30% missing edges -> false flags, missed races) | S-R5 |
| harmonysim2.py, harmony3.py | end-to-end: matured learning +6%; chasing ×4.6 false passes; coverage 91% vs 39%; P-R41 withdrawn | prospecting v5 overlay record |

Note: harmony3.py's P-R41 "discount" variant was run inline (see conversation record); the hard-skip
variant is in the file. Claude Code may add its own reproductions beside these with their calibrations
stated; the originals are the reference for the figures quoted.
