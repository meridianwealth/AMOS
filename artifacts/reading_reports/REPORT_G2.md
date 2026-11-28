# REPORT G2 — attribution check against the papers' own text

Papers assigned: Budish–Cramton–Shim (HFT arms race), Hanson–Sunderam (short interest), Greenwood–Sammon (index effect), Falck–Rej–Thesmar (strategy decay). Page numbers are the printed page numbers in the extracted text. Quotes are verbatim from the text files (ligatures and PDF spacing normalised).

Reading scope: FRT, GS and HS read in full. BCS read as the brief directed — introduction (§1), data (§4), the empirical section (§5 incl. §5.3), conclusion (§9) — plus a grep of the whole file for "20%", "volume", "tax", "microsecond", "latency arbitrage". The model and FBA sections (§6–§8) were skipped.

---

## 1. Budish, Cramton & Shim — The High-Frequency Trading Arms Race

**Citation (from the text).** Eric Budish, Peter Cramton, John Shim, "The High-Frequency Trading Arms Race: Frequent Batch Auctions as a Market Design Response", draft dated February 3, 2015 (first version July 2013). The file is the working-paper version; the published version is *Quarterly Journal of Economics* 130(4), 2015.

### Attributions

**(a) "latency arbitrage is a race measured in microseconds" — PARTLY ACCURATE.**
The paper's *data* are millisecond (centisecond before Nov 2008, fn 10, p.12) and its measured races are in milliseconds: "the duration of ES-SPY arbitrage opportunities declines dramatically, from a median of 97ms in 2005 to a median of 7ms in 2011" (p.3). The microsecond claim appears only as anecdote in the opening: "Analogous speed races are occurring throughout the financial system, sometimes measured at the level of microseconds ... and even nanoseconds" (p.2). The paper explicitly cannot see sub-millisecond races: "latency between equities exchanges ... is measured in microseconds, which is finer than the current resolution of researcher-available exchange data" (§5.3, p.22). The phrase "latency arbitrage" is not the paper's term — it calls them "mechanical arbitrage" / "sniping"; "latency arbitrage" appears only in a cited title (Wah & Wellman 2013).

**(b) "~20% of volume" — WRONG for this paper. Not in it at all.**
Grep for "20%", "percent of volume", "% of ... volume" returns nothing relevant. The paper gives: "An average day in our dataset has about 800 arbitrage opportunities" (p.16), per-arb profit "0.09 in index points" and "$98.02 in dollars" (p.17), and "average profits of $306k per day, or roughly $75M per year" for ES-SPY (p.17). It refuses a total: "While we hesitate ... to put a precise estimate on the total prize at stake in the arms race, back-of-the-envelope extrapolation ... suggests that the annual sums are substantial" (p.22). The "~20% of volume" figure is from the **later** paper by Aquilina, Budish & O'Neill, "Quantifying the High-Frequency Trading 'Arms Race'", *QJE* 2022 (FTSE 100 message data): latency-arbitrage races "account for a remarkably large portion of overall trading volume (about 20%)", modal race 5–10 microseconds, and "a roughly 0.5 basis point tax on trading". The microsecond figure in (a) also really belongs to that 2022 paper. Sources: https://ericbudish.org/wp-content/uploads/2022/02/Quantifying-the-High-Frequency-Trading-Arms-Race.pdf ; https://bfi.uchicago.edu/working-paper/quantifying-the-high-frequency-trading-arms-race-a-simple-new-methodology-and-estimates/

**(c) "a tax on liquidity" — PARTLY ACCURATE (concept yes, word and number no).**
BCS 2015's claim is that sniping rents "increase the cost of liquidity provision ... there is a positive bid-ask spread even without asymmetric information" and make books thin (p.6). It does NOT quantify this as a tax in bps; the "0.5 bp tax" is ABO 2022. Crucially BCS add a caveat I did not carry: "our claim is not that markets are less liquid today than before the rise of electronic trading and HFT; the empirical record is clear that trading costs are lower today than in the pre-HFT era" (fn 5, p.6). The claim is relative to a counterfactual batch-auction design, not to the past.

**(d) Use: "a daily estate cannot compete on speed and must not hunt speed edges" — SUPPORTED, by the paper's central empirical finding:** "competition has not affected the size or frequency of the arbitrage opportunities, it has only raised the bar for how fast one has to be to capture them" (abstract, p.1); "the arms race ... should be thought of as a constant of the market design" (p.4–5). The prize goes to whoever is fastest; a daily-bar system has zero probability of winning. Note also §5.3: the frequency of arbs is driven by volatility (R² 0.87 on "distance traveled", p.19–20) — these edges are a volatility-scaled microstructure rent, not a signal.

### The paper's own data, assumptions, limitations
- Data: CME Globex DataMine Market Depth (ES) and TAQ NYSE ArcaBook (SPY), Jan 1 2005 – Dec 31 2011, millisecond direct-feed; a three-month NYSE gap 5/30/2007–8/28/2007; expiry-week and half days dropped; "1560 trading days in total" (p.12). SPY from NYSE only (mean share 25.9%, fn 15, p.17), scaled up to all venues by 1/share.
- Arb definition: pay half-spread both legs, threshold 0.05 index points, drop arbs < 4ms (speed of light NY–Chicago), p.16.
- Stated limitations: "our trading strategy is extremely simplistic", pays spread in both legs, misses private trade notifications that lead the public feed by "several milliseconds" (p.22, §5.3); "our model in this paper is extremely stylized" (p.52); "This paper does not characterize a specific optimal batch interval" (fn 6, p.7).

### Where it breaks / does not transfer to AMOS
- Everything measured is intraday microstructure on the two most liquid instruments in the world. Nothing in the paper speaks to daily bars; at daily horizons the correlation breakdown (Epps effect) is gone: "correlation between ES and SPY is nearly 1 at long-enough intervals" (p.14).
- Its one daily-frequency datum is incidental but relevant to us: fn 16 (p.22) screens Yahoo daily data and finds "391 pairs of equity securities with daily returns correlation of at least 0.90 and average daily trading volume of at least $100M" — correlated pairs at daily frequency are where the *speed* races live, so a daily "lead-lag between correlated instruments" hunt (e.g. BTC spot vs. a correlated name, or two crypto venues) is hunting the residue of a race already won at millisecond scale. That is the transferable warning.
- Costs: our ~11 bps round trip is two orders of magnitude above the per-arb edge here (0.08 index pts on ~1120 ≈ 0.7 bp).

### Critiques / qualifications found (web)
- Menkveld & Zoican, "Need for Speed? Exchange Latency and Liquidity", *RFS* 30(4) 2017: faster exchanges can raise or lower spreads depending on the "news-to-liquidity-trader ratio" — the welfare sign is not one-directional. http://ssrn.com/abstract=2442690
- Brogaard, Hendershott & Riordan, "High Frequency Trading and Price Discovery", *RFS* 27(8) 2014: HFT on net improves price efficiency. https://faculty.haas.berkeley.edu/hender/HFT-PD.pdf
- "Discrete or Continuous Trading? HFT Competition and Liquidity on Batch Auction Markets": batch auctions can *hurt* liquidity except at particular frequencies. https://pages.stern.nyu.edu/~jhasbrou/SternMicroMtg/Old/SternMicroMtg2016/Papers/36.pdf
- ECB Research Bulletin 2020 on HFT competition and liquidity: https://www.ecb.europa.eu/press/research-publications/resbull/2020/html/ecb.rb201215~210477c6b0.en.html
None of these contradict the empirical fact we used (fastest wins, prize constant); they contest the policy conclusion (FBAs), which we did not use.

### What we should have used and did not
The "prize is a constant of the design, scaled by volatility" result: any cross-venue or cross-instrument price discrepancy visible in our daily data is a residue of a rent already extracted at ms scale, so a discrepancy that *persists* in daily bars is evidence of a cost or constraint (carry, borrow, transfer friction), not of an edge. Also: cite ABO 2022 for the 20%/0.5bp figures, not BCS 2015.

---

## 2. Hanson & Sunderam — The Growth and Limits of Arbitrage: Evidence from Short Interest

**Citation (from the text).** Samuel G. Hanson and Adi Sunderam, "The Growth and Limits of Arbitrage: Evidence from Short Interest", *Review of Financial Studies* (the file is the August 2013 accepted manuscript, "First draft: April 2011"; the DASH cover sheet cites RFS "forthcoming"). Published RFS 27(4), 2014, 1238–1286.

### Attributions

**(a) "crowding, measured by short interest, lowers strategy returns" — PARTLY ACCURATE; the measure is misstated.**
The measure is not short interest. It is the *cross-sectional regression coefficient* of short interest on the extreme-decile dummy: "our proxy is the strength of the cross-sectional relationship between short interest and the momentum signal, not simply the total quantity of short interest in stocks in the lowest momentum decile" (p.17). The paper itself frames this as detecting "strategy-level 'crowding'" (p.16). On returns: the level→return result is weak in the main sample — "The coefficients in Table 2 are generally negative, but our small sample limits our statistical power" (p.26); significant only in the 1973–2011 NYSE/AMEX sample: "a ten-basis-point increase in value-strategy arbitrage capital is associated with a 1.23% decline in the expected annual returns to a value strategy" (p.26; Table 2 col 5, t = −4.73). Pooled five-strategy panel: "a ten-basis-point increase in strategy capital is associated with a 0.40% decline in the expected annual strategy returns" (p.27; Table 3A, t ≈ −4). Flows: "a 10 bp increase in our capital measure forecasts that future annual HML returns will decline by 1.2%" (p.33; Table 8).

**(b) "arbitrage capital grew into value and momentum" — ACCURATE.**
"Regressing [the B/M coefficient] on a time trend reveals a trend of +7.2 bps per annum (t = 10.5). Although the trend for [momentum] is smaller at +3.0 bps per annum (t = 5.3), both ... have grown more than fivefold over the past 24 years" (p.23). Mean levels 107 bps (value) and 45 bps (momentum) over 1988–2011 (p.22; Table 1B gives 107.82 and 42.73).

**(c) Use: "a found edge halves for the next looker" — WRONG / NOT ADDRESSED. The paper contains no halving and its headline conclusion points the other way.**
No "half", "halve" or any per-entrant decrement appears (grep). The paper's thesis is that returns are NOT competed away: "arbitrage capital is most limited during times when strategies perform best. This suggests that the growth of arbitrage capital may not completely eliminate returns to these strategies" (abstract, p.35). "the arbitrage mechanism in real-world financial markets is at once fairly powerful over the long run, even though its effectiveness may sometimes be limited over shorter horizons" (p.35). The elasticities that exist are linear in capital (bps of short interest), not geometric in "lookers". A halving rule has no source here.

### The paper's own data, assumptions, limitations
- Data: monthly short interest June 1988–Dec 2011 (Compustat for NYSE/AMEX, exchange data for NASDAQ pre-July 2003; NYSE/AMEX back to 1973); 1,299,210 firm-months (Table 1A); CRSP/Compustat characteristics; HML/UMD from French; HFR Equity Hedge index; TED spread. Quarterly time series: 94 quarters 1988Q3–2011Q4 (Table 1B).
- Model assumption: coefficient is a valid capital proxy only if sophisticated short-sellers are "not too large relative to the overall market" (θ < 1/2, p.8).
- Stated limitations: cannot cleanly separate shorting demand from lending supply ("an important, though perhaps not exclusive, role", p.22); cannot observe arbitrageur beliefs — "we cannot rule out the possibility that our results are generated by shifting arbitrageur expectations of returns" (p.13; also fn 38, p.34); simple decile sorts "will not perfectly capture" real quant portfolios (p.17); equal-weighted regressions (fn 21); momentum flow–return result "disappears during the financial crisis period" (p.33); cannot distinguish capital growth from secular decline in underreaction (p.28).

### Where it breaks / does not transfer to AMOS
- The measure requires a short side and a large cross-section (thousands of names) to regress on. We are long-only, no shorting, tens of instruments: the construction is literally unavailable. For crypto the analogue would be perp funding rates / open interest; for fx, CFTC COT positioning; the paper says nothing about either.
- All results are US equities, long-short, decile sorts, value-weighted factor returns. Nothing on crypto/fx/single names.
- Effects are economically modest and stated in annual factor return terms (1.2% per 10 bp of short interest), on strategies with Sharpe ~0.3–0.5; a 3,300-bar daily window cannot estimate these quarterly elasticities (T = 92–154 quarters in the paper).

### Critiques / qualifications found (web)
- Chen, Da & Huang, "Arbitrage Trading: The Long and the Short of It", *RFS* 2019: using hedge-fund long holdings minus short interest ("net arbitrage trading"), "across 10 well-known stock anomalies, abnormal returns are realized only among stocks experiencing large NAT" — the short side alone is an incomplete read of arbitrage activity. https://www.ssrn.com/abstract=2566802
- Lou & Polk, "Comomentum: Inferring Arbitrage Capital from Return Correlations": an alternative crowding measure from return comovement (HS cite it as ex-post, p.35). https://users.nber.org/~confer/2012/APf12/Lou_Polk.pdf
- Chan & Tan (IHS Markit), "Short Interest, Crowding and Liquidity Crises": practitioner follow-up on crowding via securities-lending data. https://cdn.ihsmarkit.com/www/pdf/0321/Short-Interest_Crowding-and-Liquidity-Crisis.pdf
No replication contradicting the main trend claim was found; the qualifications concern the measure (short side only; perceptions vs capital).

### What we should have used and did not
Prediction 7 and Table 8: *flows* into a strategy negatively forecast its next-year return, and capital exits after volatility spikes and bad returns (Tables 5–7) — crowding is time-varying and mean-reverting, not a one-way ratchet. The paper's actual lesson for a judge is "expected return conditional on recent inflow is lower", which is a dial, not a halving. Lou–Polk's return-correlation measure is the version computable in a long-only small universe.

---

## 3. Greenwood & Sammon — The Disappearing Index Effect

**Citation (from the text).** Robin Greenwood and Marco C. Sammon, "The Disappearing Index Effect", NBER Working Paper 30748, December 2022 (JEL G1, G10, G14, G4). Published *Journal of Finance* 80(1), 2025 (https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.13410); the published abstract's figures differ slightly (7.4% in the 1990s; deletions 0.1% in 2010–2020), so quote the version you cite.

### Attributions

**(a) "the index-inclusion effect has decayed to ~zero" — ACCURATE for S&P 500 additions and deletions, 2010–2020, on average.**
"The abnormal return associated with a stock being added to the S&P 500 has fallen from an average of 3.4% in the 1980s and 7.6% in the 1990s to 0.8% over the past decade" (abstract); "fell to 0.8% in the last decade, statistically indistinguishable from zero" (p.3). Table 2A: total 2010–2020 = 0.00799 (s.e. 0.006), N = 150; deletions −0.00603 (0.011), N = 87. Announcement return for additions is still 1.05% and significant in 2010–2020 (Table 2A, 0.0105***). Qualifications in the paper itself:
- "Excluding Tesla, the average inclusion effect in 2020 was -3 basis points" (p.10).
- Direct additions did NOT go to zero: "1.6% in the early 2010s and 4.1% in the late 2010s and 2020"; migrations from MidCap went *negative*: "-2.6% for both the early and late 2010s" (p.17). The zero is an average of a positive and a negative.
- The effect moved earlier, it did not vanish from the price path: cumulative pre-announcement return "was 6.4% in the 1990s, 9.1% in the 2000s and 11.6% in the 2010s", while "by 11 trading days after the announcement, in every decade the cumulative returns are between 13 and 14%" (p.18). "the total distance traveled is similar, in more recent years, most of this occurred before the announcement" (p.18).
- Post-event reversal also vanished: "there is very little reversion in the 2010s" (p.20).

**(b) Use: "the estate's event family's own edge may be gone" — PARTLY SUPPORTED, and only by analogy.**
The paper studies one event (S&P 500 membership changes) in one market (US large caps). It generalises cautiously: "Our findings raise the question of whether the inclusion and deletion anomalies in indexes outside of the S&P 500 will similarly disappear" (p.22) and reports Chinco & Sammon finding Russell effects "have declined" (p.23). Nothing on crypto listings, fx or single-name non-index events. The mechanism it proposes — "when demand shocks become regular and repeated, competitive markets adapt over time to minimize price impact" (p.22) — is the transferable part.

### The paper's own data, assumptions, limitations
- Data: S&P 500 additions/deletions 1980–2020 from Siblis Research (pre-1990 announcement dates from Barberis–Shleifer–Wurgler 2005); matched to CRSP (752/755 adds, 749/750 deletes); Thompson S12 fund holdings; 13F; TAQ effective spreads 1993–; Virtu/ITG implementation shortfall 2009–2021. Final sample after filters: 684 additions, 263 deletions (Table 2); filters keep on average 66% of adds and 34% of drops (Table A1).
- Returns are market-adjusted (R − R_S&P500), not risk-adjusted (eq. 3, p.9). Windows: t−1 to t+1 around announcement/effective date; total = day before announcement to day after implementation (avg gap 4.8 days adds, 5.8 deletes, p.10).
- Stated limitations: tracker identification is "a lower bound" (p.9) and S12 data are quarterly and "often stale" (p.8); "We do not have a good measure of trading costs before 1993" (p.15); predictability evidence "is not dispositive" because of ex-post selection (p.19); "We cannot rule out that a third factor, increased predictability of index changes, played some role" (p.22).

### Where it breaks / does not transfer to AMOS
- It is a US large-cap equity event with a known, pre-announced, mechanical buyer. Our event family (crypto exchange listings, index/ETF events on single equities we hold, fx fixings) has different buyers, different announcement conventions and no 40-year record. The decay here is attributed to migrations (an S&P-specific mechanism) and to organised liquidity provision by desks — neither is evidence about a crypto listing.
- Long-only is fine for the addition leg but the deletion leg (the larger historical effect, −16.6% in the 1990s) is unreachable without shorting.
- The paper's residual edge is *anticipation* (buy the largest eligible non-member; "the average rank of firms added in the last 10 years is around 50", p.19) — a hold route with low hit-rate, not an event-day trade. At our ~11 bps round trip, a 0.8% average with s.e. 0.6% is not an edge after costs and selection.

### Critiques / qualifications found (web)
- Arnott & Wu, "The Active Side of Indexing" (CFA Institute Research Foundation brief): additions still show "a buy-high/sell-low pattern with strong excess returns ahead of announcement followed by economically significant underperformance after index inclusion" — the *post-inclusion* drag persists even as the announcement pop vanished. https://rpc.cfainstitute.org/sites/default/files/docs/research-reports/rf_arnott-wu_active-indexing_online.pdf
- Bennett, Stulz & Wang (2020/2022), cited in the paper as having "first noted the decline" for 1997–2017 additions (p.5–6).
- Arnott, Kalesnik & Wu (2021) on Tesla: the single largest addition produced a large effect — size relative to index cap still matters (Table 3: 17.19*** on % of S&P cap).
- Chinco & Sammon on Russell reconstitution decline (cited p.23). Alpha Architect summary: https://alphaarchitect.com/disappearing-index-effect/
No published replication contradicting the S&P 500 average decline was found.

### What we should have used and did not
Table 3's finding that size-of-shock relative to the buyer's universe (17–25× coefficient) and volatility still predict the effect cross-sectionally, and the pre-announcement migration of the return — together they say the question for any event family is "how large and how anticipated is the forced flow", measured per event, not "is the family dead". The paper also gives a template for how to *test* decay in an event family: decade dummies with controls (eq. 4), not a pooled mean.

---

## 4. Falck, Rej & Thesmar — Why and how systematic strategies decay

**Citation (from the text).** Antoine Falck, Adam Rej, David Thesmar (Capital Fund Management; Thesmar also MIT, NBER, CEPR), "Why and how systematic strategies decay", arXiv:2105.01380v1 [q-fin.ST], 4 May 2021 (dated May 5, 2021). A later version appears as "When do systematic strategies decay?", *Quantitative Finance* 2022 (https://www.tandfonline.com/doi/full/10.1080/14697688.2022.2098810).

### Attributions

**(a) "the year of publication alone explains 30% of the variance of Sharpe decay" — ACCURATE as a number; the attribution is incomplete without what the paper says the number means.**
"The year of publication alone—compatible with both hypotheses—explains 30% of the variance of Sharpe decay across factors: Every year, the Sharpe decay of newly-published factors increases by 5ppt" (abstract/p.2). Table 8 col (1): Year of publication − 1990 coefficient −.05 (t −4.9), N = 60, R² 0.30 (p.29). The paper is explicit that this variable does NOT discriminate between the two hypotheses: "Our 11th variable, which is a proxy for both arbitrage and overfitting" (p.24). The discriminating result is the next sentence of the abstract, which I did not carry: overfitting variables "together add another 15% of explanatory power. Some arbitrage-related variables are statistically significant, but their predictive power is marginal" (p.2); Table 8 col (4)–(5): R² .47 with all three, .45 without arbitrage (p.29).

Related numbers the paper states: post-publication Sharpe drops by 43% (slope 0.57, R² 67%; median discount ratio 0.55, Fig. 1, p.12) vs. McLean–Pontiff's 58%; liquid-pool decay 33% (top 1,000) and 20% (top 500) (p.14); international size-adjusted discount ratio ≈ 0.4 (p.15). "every decade the applicable haircut decreases by approximately 50%" (p.4) — note the wording; it means the discount ratio falls 0.5 per decade.

**(b) "two hypotheses: arbitrage capital inflow vs in-sample overfitting from multiple testing" — ACCURATE.**
"McLean and Pontiff (2016) suggest two possibilities: arbitrage or overfitting" (p.2). The paper's verdict: "We find statistically significant coefficients for several variables from both sets. This suggests that both forces are at work" (p.30), with overfitting dominant in explanatory power. One timing result bears on us: decay starts "about one year and a half before publication, which is consistent with pre-print circulation ... possibly too fast to be explained by arbitrage capital inflows" (p.24).

**(c) Use: "a found edge decays and re-looking is the costliest look" — first half SUPPORTED, second half NOT ADDRESSED.**
Decay of *published* factors is the paper's subject. "Re-looking" (repeated testing of the same candidate) is not a variable in it; the closest is the flexibility family (quantile span, "deviation from best q", number of operations, p.20–21), of which only number of operations is significant (Table 7 col 5: −0.49, t −2.72, R² 0.11). And the paper's warning cuts against our t-hurdle emphasis: "Contrary to our expectations, we find that the in-sample t-stat is only a weak predictor of performance decay" (p.5); the t < 3 dummy has R² 0.01, t −0.8 (Table 7 col 1, p.27).

### The paper's own data, assumptions, limitations
- Data: CRSP–Compustat merged, January 1963 – April 2014 (p.6); 72 published anomalies (Table A.1), long-short top-vs-bottom decile, dollar-neutral, causally beta-hedged with 36-month rolling regression (p.7–8); Sharpe and t-stats from monthly returns (Table 2); 4-month Compustat embargo; factors published after 2010 excluded; regressions restricted to in-sample Sharpe > 0.3 (N = 55–60). International: CFM proprietary data, 8 non-US pools + Russell 1000/3000, 2002–2018 (Table 1, p.7).
- Size adjustment assumes Sharpe ∝ √N ("predictability is a pure arbitrage, so that the Sharpe ratio would be infinite for N → ∞", p.14) and constant pool size — "a very rough approximation of reality for CRSP" (p.14).
- Stated limitations: "we might have missed important (statistically-significant) proxies in both sets and thus the exact relative importance of one set w.r.t. the other may get reshuffled" (p.17); complexity-over-time evidence is "only suggestive" (p.4); "Since our price data on international pools starts only around 2000 we are unable to make a conclusive distinction between in-sample and out-of-sample performance outside US" (p.30); some factors fail to replicate (3 negative, 9 below 0.3, p.8).

### Where it breaks / does not transfer to AMOS
- The unit is a *published, cross-sectional, long-short* equity factor on thousands of CRSP names. Our candidates are proprietary, mostly time-series rules on single instruments, long-only. The paper says the arbitrage channel is "a concern for investors trading on known ideas (published research), but much less so for investors using proprietary ideas" (p.2) — so the 5ppt/year publication-date slope has no mapping to an unpublished rule. What transfers is the overfitting channel.
- The two best overfitting predictors (random-10%-of-pool Sharpe dispersion; drop top 0.1% of P&L contributions) are defined on a cross-section of stocks. For a single-instrument daily rule the analogues are leave-k-bars-out / drop-top-0.1%-of-daily-P&L — computable on 3,300 bars but not validated by this paper.
- The Sharpe ∝ √N adjustment implies that on a universe of tens of names the achievable Sharpe of a cross-sectional strategy is mechanically a small fraction of a CRSP backtest's; e.g. 10 names vs ~4,700 → factor ≈ 0.046. Any literature Sharpe we import must be shrunk that way before cost comparison.
- All Sharpes are gross; nothing on costs. Our 11 bps round trip is not in the paper.

### Critiques / qualifications found (web)
- Jensen, Kelly & Pedersen, "Is There a Replication Crisis in Finance?" (*JF* 2023; NBER w28432): with Bayesian shrinkage and their open-source factor data the post-publication decline is about a third (in-sample alpha 0.45%/mo vs 0.31% post), smaller than McLean–Pontiff's 58% and FRT's 43–45%. https://www.nber.org/system/files/working_papers/w28432/w28432.pdf
- Chen & Zimmermann, "Publication Bias and the Cross-Section of Stock Returns": bias-adjusted returns are "only 12.3% smaller than sample returns", so publication bias (the overfitting-at-publication channel) is "much smaller than post-publication decay (p < 0.0001)", pointing to mispricing/arbitrage rather than overfitting — the opposite weighting to FRT's. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2802357
- Bowles et al., "Anomaly Time", *JF* 2024 — timing of decay relative to data availability. https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.13372
- Chen & Velikov, "Zeroing In on the Expected Returns of Anomalies", *JFQA* 2022 — net of costs the residual is ~10 bps. https://www.cambridge.org/core/services/aop-cambridge-core/content/view/945133D5A3ECEEAF466AEE91551FD225/S0022109022000874a.pdf/zeroing-in-on-the-expected-returns-of-anomalies.pdf
No direct replication of FRT's regressions was found; the disagreement in the literature is about the overfitting-vs-arbitrage weighting, which FRT themselves flag as fragile (p.17).

### What we should have used and did not
The two outlier-sensitivity diagnostics as *ex-ante* decay predictors — "log std subset" (drop a random 10% of the pool, 100 draws, std of Sharpe) and "diff SR with dropped data" (recompute Sharpe without the top 0.1% of P&L contributions; Broderick et al. 2020) — which have the best univariate R² after publication date (.14 and .07, Table 7) and are the paper's answer to "is this Sharpe carried by a few observations". We used a t-hurdle, which the paper finds nearly useless as a decay predictor. The number-of-operations complexity count is a third cheap screen.

---

## Summary table

| Paper | Attribution | Verdict |
|---|---|---|
| BCS 2015 | race measured in microseconds | PARTLY — paper's data and medians are ms (97→7 ms); µs is anecdote / ABO 2022 |
| BCS 2015 | ~20% of volume | WRONG for this paper — figure is Aquilina–Budish–O'Neill QJE 2022 |
| BCS 2015 | a tax on liquidity | PARTLY — concept yes; "0.5 bp tax" is ABO 2022; BCS fn 5 denies markets are less liquid than pre-HFT |
| BCS 2015 | daily estate cannot compete on speed | SUPPORTED |
| HS 2014 | crowding measured by short interest lowers returns | PARTLY — measure is a cross-sectional coefficient, not short interest; return effect significant only in long/panel samples |
| HS 2014 | capital grew into value and momentum | ACCURATE (+7.2 / +3.0 bps p.a., >5×) |
| HS 2014 | edge halves for next looker | WRONG — no halving; paper says returns are not fully competed away |
| GS 2022/25 | inclusion effect decayed to ~zero | ACCURATE on average for S&P 500 2010–2020; masks +1.6–4.1% direct adds vs −2.6% migrations and a shift of the return to pre-announcement |
| GS 2022/25 | our event family's edge may be gone | PARTLY — single US index event; transfer is by mechanism only |
| FRT 2021 | publication year explains 30% | ACCURATE number; paper says it does not discriminate the hypotheses; overfitting adds 15%, arbitrage negligible |
| FRT 2021 | two hypotheses | ACCURATE |
| FRT 2021 | re-looking is the costliest look | NOT ADDRESSED; paper finds in-sample t-stat a weak decay predictor |
