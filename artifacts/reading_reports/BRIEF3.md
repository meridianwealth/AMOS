# Reading brief 3 — the PRIOR / SHRINKAGE papers behind addendum 486, and the two asset-class prior papers behind 481

Three readers, read-only, 2026-10-02. Each read its PDFs in full and reported per attribution ACCURATE / PARTLY / WRONG / NOT
ADDRESSED with a verbatim quote and page, transcribed the paper's exact formulas where the session had implemented a
statistic, stated the paper's own limits and data, where it breaks for AMOS (long-only, no leverage, daily bars, crypto +
fx + single equities, tens of instruments; Bernoulli pass/fail looks, 12 asset-class x shape cells, ~20 looks a phase,
decaying edges, clustered looks from buckets), and replications or critiques found by web search.

The rule under test (486): (1) a chi-square homogeneity test across the 12 cells must reject at 5% — evidence must be
INFORMATIVE; (2) then a Schmidli robust mixture prior (published component worth 30 effective looks + a 0.2 vague
component) updates per cell by conjugate Beta-Binomial, own-data counts discounted 0.9 per phase, Kish-effective counting
n/(1+(m-1)rho) for clustered looks. The owner's question: a TWO-WAY RATCHET — the published prior's weight should go DOWN
as the estate's evidence accumulates and disagrees, AND come BACK UP when the evidence turns uninformative, thin, stale or
agrees, in discrete steps that need evidence to move, never slipping by themselves.

Group A: Efron & Morris 1977 (Stein's Paradox, Sci. Am.; file is an image-only scan — UNREAD, checked via Morris 1983);
Morris 1983 JASA; Jones & Shanken 2005 JFE; OP-REVF180014 (identified as Harvey & Liu 2018 RFS). Attributions: "James-
Stein, pool toward the group in proportion to each cell's sample size"; "parametric empirical Bayes, the prior's strength
as a pseudo-count of observations"; "learn the prior across cells".
Group B: 12-BA722 (Hobbs, Sargent & Carlin 2012, Bayesian Analysis); Schmidli 2015 BayesPharma slides; "Design Effects and
Effective Sample Size" (the PracTools vignette, not Kish 1965); 0805.3415 (Garivier & Moulines 2008). Attributions: "the
commensurate prior"; "the robust mixture prior whose posterior weight moves to a vague component under conflict; prior
ESS is the unit"; "Kish 1965 — n/(1+(m-1)rho)"; "Garivier-Moulines 2011 — discounted and sliding-window estimators".
Group C: Common Risk Factors in Cryptocurrency (file is NBER WP 25882, 2019); Currency Momentum Strategies (Menkhoff et
al., long pre-publication version). Attributions (481): "crypto's priced factors are market, size, momentum"; "currency
momentum"; the hunt prior "crypto: market, size, momentum; fx: momentum, carry, dollar"; the prior per cell worth 30
effective looks. Asked per shape: supports / against / silent, with the quote; long-only, holding period, costs (80 bps a
side crypto, 11 bps round trip fx), cross-sectional vs time-series, decay.

Reports: REPORT3_A.md, REPORT3_B.md, REPORT3_C.md beside this brief.
