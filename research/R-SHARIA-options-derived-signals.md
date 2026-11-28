# R-SHARIA — may an options-derived index be READ as a signal?

Rulings sitting, 2026-10-12, ledger addendum 665. Raised by CL-23's VRP admission, which reads the VIX.

## The question
The VIX (CBOE, from S&P 500 option prices) and BTC DVOL (Deribit, from bitcoin option prices) are computed from
options. Options trading is impermissible on the large majority of contemporary views (AAOIFI; International
Islamic Fiqh Academy resolution of 1992: the option is not a valid object of sale; gharar and maysir). The
estate never trades options. The question is whether it may READ such a number to decide when to buy or hold a
screened spot instrument.

## The record (R4 steps 1-6)
- **Silent on information.** DR02 (`03-decisions/DR02-interim-sharia-screening-framework.md`) and the
  screened/compliant amendment govern instruments and contracts: what is bought, held and how. Neither mentions
  reading data. Searched 2026-10-12 for derivative/option/futures/signal/information; no rule found.
- **Already read live.** `adaptive_apex/runtime/cross_asset_panel.py` takes `vix` from FRED VIXCLS and
  `term_ratio` from VIXCLS / VXVCLS into PANEL-I1 (addendum 638), which the cross-asset regime loop reads every
  poll. No Sharia question was raised when it was ruled.
- **Ruled precedent, addendum 137 (Hussain, 2026-08-30).** Futures-form commodity funds (USO, UNG, CPER, WEAT,
  CORN, CANE, GSG) are registered FAIL as trade instruments and kept as a `research_only` universe section the
  loop "may STUDY but never trade as-is"; an edge found there routes via a halal exposure (producer equities) or
  waits for a compliant vehicle. That is the same line: read the impermissible market, never enter its contract.

## Outside precedent (R4 step 7; grade C)
Contemporary scholars have permitted conventional interest benchmarks (LIBOR, now SOFR/SONIA) as a pricing
REFERENCE in Islamic contracts such as ijarah and murabaha, while forbidding the interest itself. AAOIFI is
developing Shariah-compliant benchmark standards because the reference has been tolerated, not because it was
forbidden. Sources, read 2026-10-12:
- https://cis.aaoifi.com/ar/knowledge-articles/shariah-compliance-benchmarking-sofr-sonia-islamic-finance/
- https://aaoifi.com/announcement/the-aaoifi-governance-and-ethics-board-holds-its-25th-meeting-and-approves-in-principle-the-exposure-draft-of-a-governance-standard-on-development-and-governance-of-shariah-compliant-benchm/?lang=en
- https://halalscreener.app/en/answers/is-options-trading-halal (the AAOIFI / IIFA prohibition of options trading)
- https://seekersguidance.org/answers/hanafi-fiqh/what-is-the-ruling-on-call-put-options-if-they-are-sharia-compliant/

**No source found that rules directly on options-derived data used as a trading signal.** The sources address
trading options themselves. The position is therefore the estate's own reading plus the benchmark analogy; it is
not a fatwa.

## Break-test: what each answer changes in the estate today
- **Yes:** VRP (CL-23) may proceed past its hold; PANEL-I1/I2's VIX inputs become ruled rather than assumed.
  Nothing else moves.
- **No:** VRP is dropped; the cross-asset panel loses `vix` and `term_ratio`, two of its inputs; addendum 137's
  research-only futures series become inconsistent with the ruling and would have to leave to stay consistent.

## The formulation put to Hussain
1. Data derived from a forbidden market may be READ as information: a signal, a regime input, a research series.
2. What is bought and held must always pass screening: spot only, swap-free, no leverage, no options or futures
   positions. Unchanged.
3. This states addendum 137's principle once, so it covers the VIX, BTC DVOL and any similar index.
4. AMOS stays Sharia-SCREENED, not compliant; the Advisory Board pack is where a scholar confirms or overturns it.

Known gap: no direct scholarly ruling; to be raised with the Advisory Board, covered meanwhile by the screened
claim. Separate and not decided: adding the question to the Advisory Board approval pack.
