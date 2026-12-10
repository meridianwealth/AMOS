# R-CL1183 — the book-level ES budget the T2 budget record claims, and the floor above the bound (F101 / CL-1183)

*Session A4, worktree wt-A4, 2026-12-10. Cluster F101-SIZER-OMITS-DEPLOYED-FLAT; the row was logged by A3 as
R04 (audit breadth, W05.06), judged UPHELD, "RISKS CAPITAL WHEN LIVE" (`audit/handbacks/judge/R10 judge scope 4
of 6.txt` line 39), and handed by amos-assistant: "judged BUILD, plus ruling 8 on floor-over-bound". The second
question is the depth report's item 20 (`audit/handbacks/depth/_REPORT_COMPILED.md` line 247): "In CL-1183's
fix, when the cost floor sits above the framework bound, should the record show 'not fundable at framework
size' or the floor?" Both are self-resolved here PROVISIONALLY (R-CL1183-1), under the standing instruction
that a ruling never parks a build; only a live act waits. Base: 0b5f87d4.*

**Four-step: step 1 of 4**

## 1. Step 1 — each option, broken alone on our stores

### Measured (derived from data, 2026-12-10; `research/measure_cl1183_options.py` over the live tree, output committed as `research/R-CL1183-measure-2026-12-10.txt`)

- **The claim.** `adaptive_apex/testing/budget_estimator.py` `estimate_budget`, the SIZED basis: *"the
  book-level ES budget still clamps at allocation (dynamic_envelope layer 1)"*. Nothing in production computes
  that budget: `dynamic_envelope.es_budget_fraction` and `compute_envelope` have no caller outside tests and
  `mc_`/`sim_` scripts (grep over `adaptive_apex/` and `scripts/` at 0b5f87d4, as the row measured).
  `capital_framework.book_tier(..., es_used_fraction=0.0)` is called once in production
  (`scripts/t2_live_run.py`, the framework's venue loop) without `es_used_fraction`, so the ES arm of
  `risk_switches.evaluate_risk_tier` (*"ES budget used ...: budget halved until inside"*) always reads 0.0.
- **The live records.** `data/tester/t2_status.json` as of 2026-12-10: 46 budget records (43 viable, 3 not
  viable). **2 carry a recommended range, and both make the claim.**
- **The floor above the bound, live.** Both sized rows recommend the COST FLOOR, a degenerate range:
  - S-BG-0238: evidence point GBP 4, framework bound GBP 76, floor GBP 714, recommended [714, 714] = 178.5x the
    point and 9.4x the bound.
  - S-BG-14325: point GBP 193 (the bound binds), floor GBP 363, recommended [363, 363] = 1.9x the point.
  The code that does it: `lo = max(floor, 0.5 * point)`, `hi = min(ceiling, max(1.5 * point, floor))`. When
  the floor exceeds 1.5x the point, the range collapses onto the floor. **2 of 2 live ranges are this case.**
- **The venue books (input to E-B).** `venue_book.read_book` observes equity at each FILL only. ibkr:
  UNMEASURED, 0 fills. kraken: MEASURED, 3 fills since the grant of 2026-10-09, so at most 4 equity points.
  `es_budget_fraction` returns 0.0 below `MIN_FORWARD_OBS` = 30.
- **The paper book (input to E-C).** The equal-weight mean of the 46 budgeted strategies' paper bar returns,
  each the sizer's own path (`paper_rate.restated_bar_path` at the judge day, the restart window applied):
  90 book days (2026-09-02 to 2026-12-10), 87 non-zero, mean +0.000505 a day. `es_budget_fraction` = 0.0:
  `monte_carlo.path_risk` refuses *"90 periods is too few for a drawdown distribution"* (its floor is 100,
  `research/monte_carlo.py` line 186), and the function's own docstring makes that refusal a zero.
- **Aside, not this row's:** the windowed T1 path of S-BG-7900 steps 0.96 -> 961.6 on 2026-10-10 with no
  `series_rebase` row (`research/cl1183_find_step.py`); its budget record is empty, so no sizer reads it today.
  Reported to amos-assistant for routing.

### The options for the ES claim (CL-1183's first half)

| Option | What it does | Broken on the stores |
|---|---|---|
| **E-A** make the record true: the basis says no book-level ES clamp runs, and why | no number moves; the 2 ranges stay as they are | it keeps a size input with NO book-level tail bound, the judge's "risks capital when live"; the record becomes honest but the gap the row names (no tail bound past the pilot) stays open. It is the narrow fix that turns the check green (R3) |
| **E-B** wire `es_budget_fraction` on the VENUE book's equity: cap each point at budget x capital, and feed `book_tier` `es_used_fraction` | the clamp the record claims, on the book that actually trades | today both venues read 0.0 (ibkr unmeasured; kraken 4 points against 30), so both ranges go to UNMEASURED, "pilot only". The venue book observes equity at fills, not daily, so 30 points means 29 fills: on kraken's 3 fills in 62 days that is about 600 days away. It would hold every range at pilot for that long |
| **E-C** wire `es_budget_fraction` on the PAPER book (the 46 sizer paths, equal weight): cap and feed as E-B | a tail bound measured on the evidence the sizer already reads | today 0.0 (90 days against the resampler's 100), so both ranges go to UNMEASURED; it starts measuring about 10 book days from now. An equal-weight paper book is not the book that would trade (weights, venues, the pilot's real fills): a proxy, and the bound it sets is the proxy's tail |

### The options for the floor above the bound (the depth report's item 20)

| Option | What it does | Broken on the stores |
|---|---|---|
| **F-A** today: recommend the floor | [714, 714] and [363, 363] | the record recommends 178.5x the evidence's point and 9.4x the framework's own deployed size for S-BG-0238. A reader taking the range as the size input (the judge's scenario once CL-1165 opens the ramp) deploys above the framework bound |
| **F-B** NOT FUNDABLE AT FRAMEWORK SIZE: no range when the floor exceeds the bounded point's upper end | both live ranges become None with a named state | the record no longer says what money WOULD clear the floor; it must carry the floor beside the verdict, or the operator loses the one number that says how far apart cost and evidence are |
| **F-C** keep the floor as the range but flag it ABOVE BOUND | the range stays; a flag is added | a range that a reader can act on still sits above the bound; the flag is prose beside a number, the shape CL-1183 itself is about (a record that says one thing and sizes another) |

### Breaks that hold for every option

- **Record-only today.** No order asks above the GBP 25 pilot (CL-1165, cited by the row). None of these
  options changes an order today; each changes what the record would hand the ramp.
- **The combination matters.** Under E-B or E-C both live ranges become UNMEASURED before the floor is
  reached, so F-A/F-B/F-C differ live only once the ES layer funds something. Under E-A, the floor options
  decide the live record now.
- **A settled ruling it touches.** Addendum 153 (layer 1, twice repaired) rules the ES budget's form and its
  hard zeros; none of these options changes that function. Addendum 665 (capital framework) rules that the
  framework's deployed size bounds the point (R-F02-5, "combined by MIN, the conservative direction"); F-A
  breaks that direction at the range; F-B and F-C are the two ways to keep it.
