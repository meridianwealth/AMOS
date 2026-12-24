# R-CL1677-1 — what the F139 H1 probe scores against a pytest session's loaded modules (F139 / CL-1677, session A14, 2026-12-24)

**Four-step: step 1 of 4**

Row CL-1677: the selector-reach gate's H1 probe (`scripts/mc_f139_selector_reach.py` `probe`, pre-registered at
d26e88ed) scores the HARNESS arm alone against what a pytest session loads. Since CL-1251 (f03bd404) the selector
carries the root package's import-time modules through `boot` (`adaptive_apex/governance/test_select.py` `boot`,
and `Index` reach `closures | harness | boot`). At test-select-5, then, every harness arm reads inadmissible on
`adaptive_apex/token_owner.py`. Changing what H1 scores repairs a registered check (§46.3), so it is an ask.
Companion: `research/R-CL1659-1660-selector-gate-records.md`.

## 1. Step 1 — each option broken ALONE on our stores

Measured 2026-12-24 at e41bd456, read-only: `research/data/R-CL1677/break_options.py`, output `break_options.out`.
Inputs: `artifacts/mc_f139_selector_reach/probe_test-select-5_r1.json` (four configurations: hermetic, live, unset,
xdist2) and this tree's `test_select.Index(...).boot` = `adaptive_apex/__init__.py`, `adaptive_apex/token_owner.py`,
`scripts/__init__.py`, `tests/__init__.py`.

| Option | What H1 scores | one-hop misses | static misses | import-time misses | H1 verdict |
|---|---|---|---|---|---|
| A, as registered | harness alone | 1 (`token_owner.py`) in each of 4 configs | 1 in each | 7 in each | RED for ever: no harness rule can carry what CL-1251 moved to `boot` |
| B | harness with `boot` (the part of the shipped reach every test gets) | 0 in each of 4 | 0 in each | 6 in each | one-hop admissible; import-time still inadmissible, so H1 still separates the rules |
| C | drop H1; rely on H4 (the dynamic sample) | — | — | — | H4 reads per-test opens, not a whole session's loads; CL-1678 shows H4 has the same drift |

**What breaks each, alone:**
- **A** cannot pass while the selector ships CL-1251's design: the module it misses is one the shipped selector reaches
  by construction. Its RED says nothing about the harness rule.
- **B** breaks if `boot` were wrong, because H1 would then stop checking what `boot` claims. Measured: `boot`'s four
  files are package markers plus the one module `adaptive_apex/__init__.py` line 4 imports at import time; the
  probe's sessions load all four. B also keeps H1's discrimination: the import-time rule still misses 6.
- **C** loses the only check of a whole session (xdist, live and unset environments). H4 samples single tests.
