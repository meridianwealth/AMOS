"""The N-timeframe series foundation (R-TB-1, R-TB-2, 2026-08-14).

Three modules, one job each:

* `provenance` — what a data file declares about itself, and the mandatory
  cross-check against what it measurably is.
* `series_set` — N series, each keyed by its own verified resolution.
* `alignment`  — which bars of one resolution a decision at another may see.
"""
