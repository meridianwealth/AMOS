# Is anyone good at forecasting regimes? A literature check on our own failure

**Date:** 2026-08-25
**Question:** our forecaster scored 81.9% against a persistence baseline of
85.3% — a −3.4% lift. Is that a bad build, or the state of the art?
**Answer:** it is the state of the art, and there is a 1999 paper that derives
why analytically.

---

## The finding that settles it

**Dacco & Satchell (1999), "Why do regime-switching models forecast so badly?",
*Journal of Forecasting* 18(1), 1–16.**

Two claims from that paper, and the second is the one that matters:

> Regime misclassification can lead to a nonlinear model having inferior
> forecast performance to a linear model **even when the nonlinear model is
> TRUE and all parameters but the threshold are known.**

> **It requires only a SMALL misclassification, when forecasting which regime
> the world will be in, to lose any advantage from knowing the correct model
> specification.**

That is not an empirical observation about badly-fitted models. It is an
analytical result: **a perfect model of the regime dynamics still loses to a
random walk if it misclassifies slightly at forecast time.** The error is
asymmetric — being wrong about the regime costs more than being right about it
pays, because you apply the wrong regime's parameters to the whole forecast.

Our forecaster called 42.8% of turns correctly and still lost 3.4% net. That
is the theorem, observed.

---

## What the literature reports, and what it conspicuously does not

**It mostly does not report the number we computed.** Reviewed papers evaluate
regime forecasting through downstream portfolio performance rather than
forecast accuracy:

| paper | what it reports | baseline |
|---|---|---|
| *Dynamic Asset Allocation with Asset-Specific Regime Forecasts* (arXiv 2406.09578) | Sharpe ratios, max drawdown — **no classification accuracy at all** | buy-and-hold, and a persistence-like "JM" approach |
| *Regime-Switching Factor Investing with HMMs* | higher absolute returns | individual factor models |
| *Market Regime Identification Using HMM* (SSRN 3406068) | "accurate detection of bull, bear and high-volatility periods" — qualitative | none stated |
| HMM stock-market prediction studies | out-of-sample R² against a historical-average model | historical average |

The 2406.09578 authors are candid about the comparison in a way most are not:

> *"the comparison to the JM approach might not be fair enough — given the lack
> of fine-tuning."*

**The implication for reading competitors' claims.** A firm or paper claiming
"regime-aware outperformance" has very likely never computed forecast accuracy
against persistence. A Sharpe improvement can come from the DETECTION half
(sizing down in a correctly-identified crisis) while the FORECAST half
contributes nothing or less than nothing. Those are separable, and almost
nobody separates them.

That is not an accusation of bad faith — it is that the field's reporting
convention makes our −3.4% invisible by construction.

---

## Where the evidence for forecasting IS positive, and its shape

Not uniformly negative, and the exceptions have a pattern:

- **Nikolsko-Rzhevskyy & Prodan (2012)** report Engel & Hamilton's model
  beating a random walk for USD exchange rates post-1973, short and long
  horizons.
- Markov-switching with **time-varying transition probabilities** performs
  better at **long** horizons.
- Improvements appear **as the forecast window converges to the end of the
  full sample** — which is a phrase worth reading twice.
- More regimes beat two, but *"the Markov switching model is still unable to
  outperform a random walk"* on major currency pairs.

Three observations about that list. It is dominated by **FX**, not equities.
The wins are at **long horizons**, not our 5 bars. And "improves as the window
converges to the end of the sample" is the shape a look-ahead artefact makes,
whether or not one is present.

---

## The field's own decomposition matches ours, which is reassuring

Every implementable regime strategy is described in the literature as two
steps: **identification** (unsupervised — which regime is this?) and
**forecasting** (which regime next?). Identification is treated as tractable;
forecasting is where the failures cluster.

We split detection, decay and prediction into three modules on 2026-08-25 for
engineering reasons. The literature had already drawn the same line for
statistical ones.

---

## What this changes for us

**1. Stop trying to beat persistence at state forecasting.** The published
analytical result says a small misclassification erases the advantage even
with a true model. We have no reason to believe we can hold classification
error low enough at a 5-bar horizon, and every further attempt would be tuning
against the same out-of-sample window — the failure mode this estate keeps
finding in itself.

**2. The decay monitor is the right object and does not fall under the
critique.** It does not forecast the state. It scores FRAGILITY of the current
regime, which is used as an input to sizing, not as a prediction to trade on.
AUC 0.846 / 0.753 out of sample. Dacco & Satchell's asymmetry does not bite
because nothing applies "the next regime's parameters" on its output.

**3. Keep the baseline in the code.** `PersistenceOnly` is an implemented
object precisely because the literature's convention is to omit it. Any future
regime forecaster in this estate is reported against it or not reported.

**4. Read competitor claims for which half they measured.** "Regime-aware"
performance attributable to detection is a claim we can already match;
performance attributed to forecasting should be asked what its persistence
baseline was.

---

## Stated gaps in this review

- **Dacco & Satchell's full text was not obtained** — Wiley and the
  Semantic Scholar page returned no body. The two quoted claims come from
  secondary sources restating them, consistently, across multiple citing
  papers. The claims are load-bearing here and are second-hand.
- **No systematic survey was run.** This is a targeted check on one question,
  not a review of the regime-forecasting literature.
- **No practitioner disclosure was found** giving regime-forecast accuracy.
  Absence of evidence here is weak evidence: firms do not publish hit rates.
- Reviewed sources skew to what is publicly reachable, which under-samples
  proprietary work by construction.

## Sources

- [Dacco & Satchell (1999), *Why do regime-switching models forecast so badly?*](https://onlinelibrary.wiley.com/doi/abs/10.1002/(SICI)1099-131X(199901)18:1%3C1::AID-FOR685%3E3.0.CO;2-B)
- [Dynamic Asset Allocation with Asset-Specific Regime Forecasts (arXiv 2406.09578)](https://arxiv.org/html/2406.09578v2)
- [Markov switching in exchange rate models: will more regimes help?](https://link.springer.com/article/10.1007/s00181-019-01623-6)
- [Market Regime Identification Using Hidden Markov Model (SSRN 3406068)](https://papers.ssrn.com/sol3/Delivery.cfm/SSRN_ID3406068_code3576909.pdf?abstractid=3406068&mirid=1)
- [Regime-Switching Factor Investing with Hidden Markov Models](https://www.mdpi.com/1911-8074/13/12/311)
- [What Causes the Forecasting Failure of Markov-Switching Models? A Monte Carlo Study](https://www.researchgate.net/publication/24015972_What_Causes_The_Forecasting_Failure_of_Markov-Switching_Models_A_Monte_Carlo_Study)
- [Market Regimes in Quantitative Wealth and Investment Management (Stevens FSC)](https://fsc.stevens.edu/market-regimes-in-quantitative-wealth-and-investment-management/)
