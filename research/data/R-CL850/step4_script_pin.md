# R-CL850-1 step 4: the script PIN (committed before the re-run)

amos-assistant, 2026-11-19: the first run's script landed in the same commit as its
results (b07ccf66), so nothing proved the script was fixed before it ran. This pin is
committed ALONE, before the re-run.

- Script: `scripts/mc_cl850_isus_options.py`, unchanged since b07ccf66.
- Its git blob id: **289216d99033f379c7bc8c1915ded31b8082a669**.
- The re-run, in its own later commit, writes `research/data/R-CL850/step4_rerun.json`.
  It must come from this exact blob; the results commit restates the blob id.
- The script is deterministic: no clock, no randomness, so there is no seed to vary,
  and the fresh evidence is a re-run. The pre-registration (7029105a) and its
  criteria P1-P4 and R0 are unchanged. If the re-run differs from b07ccf66's result,
  that is reported as it is.
