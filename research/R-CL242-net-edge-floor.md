# R-CL242 — the economics gate's 25 bps minimum net edge (2026-10-14)

**Question (fault CL-242):** is `gates.economics.min_net_edge_bps` (25.0, in
`config/system.yaml` since the initial commit) kept, changed or removed, given
that R-ECON-1's ratified text (addendum 619) sets the 4x cost bar and says
nothing of it?

**Ruled 2026-10-14:** kept, written into R-ECON-1 as an added sentence, to be
revisited at the first real fills measuring a cheap instrument's cost. Hussain,
verbatim: *"your recommendation is ratified"*. Record: the dated note under
ledger addendum 665.

## 1. What the floor is

`adaptive_apex/runtime/economics.py` (`EconomicsEngine.evaluate`, realistic
branch) and `adaptive_apex/testing/capital_framework.py` (`economic`) both
require, with haircut h = 0.5:

    h x gross / c >= 2.0          (R-ECON-1: gross >= 4c)
    h x (gross - c) >= 25 bps     (the floor: gross >= c + 50 bps)

So the binding bar is gross >= max(4c, c + 50), and the floor binds exactly
when c < 50/3 = 16.67 bps round trip. `research/sesoi.py` `net_bar_bps` uses
the same max; its `floor=False` figure is the 4x-only sensitivity.

## 2. Measurement — every registered instrument (derived from data)

Registry `build_default_registry()` resolved through
`testing/cost_dial.resolve_cost_dial` on 2026-10-14; per-share instruments at
a priori share prices (AMD 150, CHRW 100, AIQUY 20, ATEYY 60 USD), chosen only
to make the per-share schedule a number. Columns: all-in round trip c, the
4x-only gross bar, the bar with the floor, and the ratio.

| Instrument | USD 1k: c / 4x / kept | USD 10k: c / 4x / kept | USD 100k: c / 4x / kept |
|---|---|---|---|
| BTC-USD, XRP-USD | 160 / 640 / 640 | 160 / 640 / 640 | 160 / 640 / 640 |
| ISUS | 40.0 / 160 / 160 | 30.6 / 122 / 122 | 30.6 / 122 / 122 |
| AIQUY.US | 25.4 / 102 / 102 | 21.9 / 88 / 88 | 21.9 / 88 / 88 |
| ATEYY.US | 64.3 / 257 / 257 | 58.5 / 234 / 234 | 58.5 / 234 / 234 |
| AMD.US | 7.8 / 31 / **58 (x1.85)** | 1.5 / 6 / **52 (x8.55)** | 1.3 / 5 / **51 (x10.07)** |
| CHRW.US | 8.5 / 34 / **59 (x1.72)** | 2.2 / 9 / **52 (x5.89)** | 2.2 / 9 / **52 (x5.89)** |
| CHFSGD.FOREX | 81.4 / 325 / 325 | 9.4 / 37 / **59 (x1.59)** | 2.2 / 9 / **52 (x6.06)** |
| CHFZAR.FOREX | 41.7 / 167 / 167 | 5.7 / 23 / **56 (x2.44)** | 2.1 / 8 / **52 (x6.18)** |
| MXNZAR.FOREX | 46.4 / 186 / 186 | 10.4 / 42 / **60 (x1.45)** | 6.8 / 27 / **57 (x2.09)** |

The live crypto order path (Kraken, 160 bps) is never touched by the floor.

## 3. Today's forward book (`data/tester/t2_status.json`, as_of 2026-10-14)

Of 7 priced strategies the floor binds on ONE (all-in 8.94 bps; SESOI 0.0624
with the floor against 0.0335 4x-only). The framework's sizing dropped one
strategy (all-in 61.6 bps vs gross 150.4 bps), and that was on the 4x bar, not
the floor. **The floor drops nothing today.**

## 4. Break test of the options

* **Keep** — nothing moves today; the decision-path number gains a ruling.
* **Remove** — the cheap-instrument bar falls to 5-9 bps gross at USD 10k+,
  below the ~20 bps noise floor of the bar-based spread estimators
  (`adaptive_apex/execution/spread_estimate.py`, measured) and on costs most
  of which are interim/unmeasured. Edges smaller than the cost-measurement
  error would pass.
* **Raise** — no evidence found for any higher figure.

Provenance of 25 bps: **chosen a priori** (initial commit; no measurement
behind it), now ruled as a margin against under-measured cheap costs. Outside
note, grade A, recorded and not acted on: Harvey & Liu 2015 argue against a
fixed haircut (`research/R-F02-gates-wiring.md`).

## 5. Known gap

A fixed floor blocks some genuinely profitable small-edge trades where the
cost really is tiny and measured (CHFSGD's quote-measured spread ~0.55 bps).
Covered by the revisit trigger: the first real fills that measure a cheap
(equity or FX) instrument's cost.

## 6. Not decided here

CL-242's engineering half — the rulings sitting dropped a ruling two
addenda's bodies said was waiting (CL-105's shape) — stays a fault for a build.
