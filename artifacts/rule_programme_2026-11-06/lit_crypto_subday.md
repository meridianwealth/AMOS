# Long-only crypto rules at daily and sub-day bars: literature read, 2026-11-06

Constraint carried throughout: long-only, spot, no leverage, full or flat, decided on a finished bar, filled later. Registered crypto cost is about 160-180 bps round trip.

## 0. How to read this file

**Grades.** Your scale has no slot for peer-reviewed work that nobody has replicated, and most of this literature is that. I use:

- **A**: peer-reviewed and replicated. I confirmed independent replication for no source here, so none carries it.
- **A-**: peer-reviewed, no independent replication found by me.
- **B**: practitioner, with what they sell stated.
- **C**: marketing or anecdote.
- **WP**: working paper or preprint.

**What "opened" means.**

- **FULL**: I extracted the PDF text and read the relevant sections and tables.
- **PART**: I extracted the PDF and read only the named sections.
- **ABSTRACT**: abstract or repository record only.
- **SUMMARY**: a third party's description only.

A figure from an abstract or summary is marked as such. Some tables came out of the extractor with shifted columns. I realigned those by checking differences or the paper's own prose, and say so where it matters.

**DERIVED** marks my own arithmetic, not a published figure.

## 1. The three findings that matter most

1. **The literature almost never tests your cost level.**
   - Assumptions I actually saw: 10 bps (Zarattini et al, main results; also Mroziewicz and Slepaczuk), 4 bps per trade (Nguyen), 10 bps (Bysik and Slepaczuk), about 50 bps (Hudson and Urquhart's reference level), and 10-50 bps stress levels (Zarattini et al; Le and Ruthbah per a summary).
   - None tests 80-90 bps per side. A published "net" figure is therefore not a net figure for this system.
2. **Almost no rule is published for 4h or 8h bars.**
   - The only 4h/8h table I found is in one unreviewed vendor preprint on perpetual swaps (Nguyen 2026).
   - I searched for this specifically and found no peer-reviewed study, so question (b) is close to empty. An absence after two searches is not proof.
3. **Per-trade economics point to holds of weeks.**
   - On Bitcoin 2015-2025, Zarattini et al's gross per-unit trade return runs 2.8% (5-day channel), 4.7% (10), 10% (20), 17% (30), 27% (60).
   - At 1.6-1.8% round trip, cost takes 57-64%, 34-38%, 16-18%, 9-11% and 6-7% of those averages (DERIVED).
   - Every sub-day and hour-window rule I found has a gross per-trade edge below the cost.

## 2. Sources in favour

### (a) Crypto at daily bars

**S1. Zarattini, Pagani, Barbon (2025), "Catching Crypto Trends".**

- **Grade:** WP/B. Swiss Finance Institute RP 25-80. Concretum is a research and trading-software firm (site lists research, software, trading); I saw no fund offer on the page. Lead author is at Concretum.
- **URLs:** https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf ; SSRN 5209907.
- **Opened:** FULL for the rule, Tables 1-4 and the cost section, in the version dated April 9, 2025. The SSRN record shows an October 2025 revision, which I could not open.
- **Rule:**
  - Upper = max of the last n closes; Lower = min of the last n closes; Mid = their average.
  - Enter when the close reaches Upper.
  - Exit on a close below a trailing stop, where stop(t+1) = max(stop(t), Mid(t)). The stop never moves down. A new position starts its stop at the channel midpoint.
  - n in {5, 10, 20, 30, 60, 90, 150, 250, 360} days. "Combo" is the equal-weight average of all nine.
  - Size: 25% target volatility / 90-day volatility, capped at 200%.
  - **The rule uses closes only and needs no range.**
- **Long-only:** yes, explicitly ("we restrict attention to a long-only implementation").
- **Sample:** January 1, 2015 to March 19, 2025. CoinMarketCap data aggregated across exchanges, so not a single-venue fill.
- **Results on BTC, gross, Table 1 (Sharpe):** 5d 1.66, 10d 1.55, 20d 1.60, 30d 1.61, 60d 1.30, 90d 1.20, 150d 0.99, 250d 1.13, 360d 1.28, Combo 1.58 (CAGR 30%, max drawdown 19%).
- **Trades, Table 2 (columns verified on raw text):** 292, 156, 78, 49, 28, 20, 15, 9, 5. Mean return per unit: 2.8%, 4.7%, 10%, 17%, 27%, 35%, 47%, 126%, 477%.
- **Net:** BTC Combo Sharpe 1.56 at 10 bps with a 20% rebalance band (Table 3). Top-20 rotation: Sharpe 1.57, CAGR 18%, max drawdown 11%, alpha 10.8%, at 10 bps.
- **Cost stress:** 10, 25 and 50 bps. At 50 bps the 5-day model's CAGR falls from 34% to 18% (text; its Table 1 prints 36%, an internal inconsistency). The per-side or round-trip basis of the 10 bps was not stated in what I read.
- **Contrary points inside the paper:**
  - Table 3 is selected on known survivors, by its own admission ("affected by selection bias").
  - Altcoin results vary widely: BSV 0.21, BCH 0.48, EOS 0.53, against SOL 1.68.
  - Vol scaling cuts exposure just when a strong trend is running; late 2020 is its own example.
- **Your system cannot copy this directly:** the published performance depends on fractional vol sizing and the fractional average of nine models. Neither exists in a full-or-flat system.

**S2. Liu and Tsyvinski (2021), "Risks and Returns of Cryptocurrency", RFS 34(6), 2689-2727.**

- **Grade:** A- on time-series momentum. The result has not been replicated in a post-2018 sample that I could open.
- **URLs:** https://www.nber.org/system/files/working_papers/w24877/w24877.pdf ; https://doi.org/10.1093/rfs/hhaa113
- **Opened:** PART, the NBER August 2018 version, section 4.1 and Tables 14-18. **The published RFS text was not opened.** Its figures may differ.
- **Rule as published (a sort, not a trading rule):** sort this week's BTC return into quintiles and measure the return 1, 2, 3 and 4 weeks ahead. Week runs Sunday to Sunday.
- **Regression:** coefficients 0.19, 0.22, 0.21, 0.09, with ordinary t 3.73, 4.52, 4.26, 1.72. **Bootstrapped t is 2.17, 2.73, 2.47, 1.40.** Week 4 is not significant by the bootstrap.
- **Top quintile, percent per week ahead (realigned by checking the "Difference" row against top minus bottom):**
  - Table 15 (full sample): 11.22, 10.05, 10.07, 6.92.
  - Table 16 (2013 on): 7.18, 7.80, 6.90, 5.00.
  - Table 17 (cutoffs from first two years, no lookahead): 7.88, 8.32, 7.53, 5.02.
  - Mean formation return of that quintile: about +24 to +27% in the week.
- **Sample end:** May 31, 2018.
- **Cost:** none assumed. **Long-only split:** the top quintile leg is itself long-only. No net figure.
- **Contrary in the same tables:**
  - The bottom quintile's week-1 return is also positive (+2.60), so much of this is 2011-2018 BTC drift.
  - The middle quintile earns about 1.15 (t 0.87), which says the signal sits in the large-move tail.
  - **This is why it differs from the held `ts_momentum` (return > 0).** "Above zero" is not the published signal; the top quintile with a multi-week fixed hold is.
  - ETH: its 5-day coefficient is **negative** (-0.08). The result does not transfer cleanly. XRP looks more like BTC at the short horizons.

**S3. Liu, Tsyvinski, Wu (2022), "Common Risk Factors in Cryptocurrency", JF 77(2), 1133-1177.**

- **Grade:** A-.
- **URL:** https://www.nber.org/papers/w25882.pdf
- **Opened:** PART (momentum passages of the NBER version).
- **Rule:** cross-sectional sort on past 1, 2, 3 or 4 week return, quintile long-short. High minus low: 2.7, 3.3, 4.1, 2.5 percent per week. The 3-week measure was chosen for the factor "because it generates the largest" spread, which is a selection effect stated by the authors.
- **Long-only split:** the quintile table exists; I did not extract the long-leg numbers (UNVERIFIED). Net of cost: not seen.
- **Sample end:** not extracted from this version. Grobys et al (C2) treat it as ending July 2020; I did not confirm that from this paper.
- **Contrary:** see C2, which attributes the result substantially to small illiquid coins.

**S4. Begusic and Kostanjcar (2019), "Momentum and liquidity in cryptocurrencies".**

- **Grade:** WP (arXiv 1904.00890).
- **URL:** https://arxiv.org/pdf/1904.00890
- **Opened:** FULL.
- **Rule:**
  - 14-day return; winners are the top 30%.
  - Amihud illiquidity over 14 days; liquid is the lowest 30%.
  - Long the intersection ("liquid winners"), equal weight, rebalanced every 14 days.
  - Universe: coins existing at least 26 weeks and market cap never below USD 1m. 711 coins ever qualified.
- **Long-only:** yes, this is the reported portfolio.
- **Sample:** January 2015 to January 2019.
- **Result:** mean daily return, percent, at cost 0 / 10 / 50 / 100 bps: 0.71 / 0.70 / 0.65 / 0.60. Information ratio 1.59 / 1.56 / 1.43 / 1.27. The cost's per-side or round-trip basis is not stated in the text I read.
- **For this system:**
  - The liquidity sort uses volume, which you excluded. Replacing it with a fixed list of large coins is an adaptation, not the published rule.
  - Sample is short and ends in early 2019. The USD 1m floor is far outside what Kraken could fill at size.

**S5. Detzel, Liu, Strauss, Zhou, Zhu (2021), "Learning and predictability via technical analysis", Financial Management 50(1), 107-137.**

- **Grade:** A-.
- **URLs:** https://doi.org/10.1111/fima.12310 ; https://ideas.repec.org/a/bla/finmgt/v50y2021i1p107-137.html
- **Opened:** ABSTRACT for the publication, SUMMARY for the figures (CXO Advisory, on the January 2018 working paper): https://www.cxoadvisory.com/currency-trading/timing-bitcoin-with-smas/
- **Rule:** long BTC when price is above its n-day SMA, else T-bills. n in {5, 10, 20, 50, 100}.
- **Sample:** July 18, 2010 to December 12, 2017.
- **Results (from the summary, gross):** Sharpe 2.6 (5d) falling to 2.2 (100d), against buy-and-hold 2.0. **Breakeven switching frictions 1.1% (5d) rising to 4.5% (100d).**
- **Status for you:** supports the held `ma_cross` family. Not a new structure. The useful part is the breakeven gradient, which says only longer windows clear your cost. That figure predates 2018 and comes from a summary, so verify it before relying on it. Whether the published version keeps it: UNVERIFIED.

**S6. Hudson and Urquhart (2021), "Technical trading and cryptocurrencies", Annals of OR 297, 191-220.**

- **Grade:** A-.
- **URL:** https://link.springer.com/content/pdf/10.1007/s10479-019-03357-1.pdf
- **Opened:** FULL for rule definitions, costs and out-of-sample; the multiple-testing tables were only skimmed.
- **Rules:** 14,919 rules in five classes at daily bars, with positions +1, -1, 0. **So they include short legs. I saw no long-only split.**
- **Sample:** CoinDesk BTC and others to December 31, 2017. Out-of-sample: first half of 2018.
- **Result:** reports significance after FWER and FDR control.
- **Breakeven (class means, bps; Panel A, BTC CoinDesk):** MA 54.86, filter 66.41, support-resistance 11.42, oscillator 44.60, channel breakout 61.00. ETH filter reaches 147.56. Text confirms 66.41, 57.51, 7.88, 147.56; other cells are realigned from a shifted table. Per-side basis not stated.
- **For you:** on BTC, no class mean reaches 80 bps even if these figures are per side. If they are round-trip, every one falls far short of 160 bps.
- **Its best in-sample rule for BTC was CB2:** a c% channel, a break, hold k=3-5 days, then flat. The code reads "CB2: 25/0.05/0.025/5", whose field order I could not map to the listed grids (UNVERIFIED).
- **Contrary:** see C1.

**S7. Alexander filter rule, in S6.**

- **Rule:** long when close is x% above its most recent low, where "most recent low" uses a j-bar definition, confirmed for d periods. Short on the mirror.
- **Grid:** x in {0, 0.01, 0.05, 0.1, 0.5, 1, 5}, d in {1..5}, j in {2..200}, k in {3, 5}.
- **Evidence:** highest BTC class mean breakeven (66.41 bps), but also the most trades (294 on CoinDesk over the sample).
- **Key limit:** the published x grid tops out at 5 (apparently percent). A wide 20-30% filter is **not published** and would be a new parameter. I found no crypto-specific Alexander paper beyond this, and no long-flat split. UNVERIFIED that one exists.

**S8. Grobys, Ahmed, Sapkota (2020), "Technical trading rules in the cryptocurrency market", FRL 32, 101396.**

- **Grade:** A-.
- **URL:** https://osuva.uwasa.fi/handle/11111/619
- **Opened:** ABSTRACT only (PDF access denied by the repository's bot guard).
- **Rule:** daily SMA strategies on the 11 most-traded coins, 2016-2018. Variable-length MA works at 20 days. Excluding Bitcoin: 8.76% per year excess over market (abstract). A long-only split and costs: UNVERIFIED.
- **Status:** supports the held `ma_cross` with n=20.

**S9. Gerritsen, Bouri, Ramezanifar, Roubaud (2020), "The profitability of technical trading rules in the Bitcoin market", FRL 34, 101263.**

- **Grade:** A-.
- **URL:** https://research-portal.uu.nl/en/publications/the-profitability-of-technical-trading-rules-in-the-bitcoin-marke/
- **Opened:** ABSTRACT and third-party commentary.
- **Rule:** seven indicators, BTC daily, July 17, 2010 to December 31, 2018. Trading range breakout had significant forecasting power (abstract).
- **Reported only in commentary, so weak:** counter-trend indicators (RSI, Bollinger) underperformed, TRB had no edge in 2015-2016, and no cost was charged.
- **Status:** supports the held `breakout`, and argues weakly against the held RSI reversion on BTC. Worth checking against the full text before you act on it.

**S10. Deprez and Frömmel (2024), "Are simple technical trading rules profitable in bitcoin markets?", IREF 93(B), 858-874.**

- **Grade:** A-.
- **URLs:** https://ideas.repec.org/a/eee/reveco/v93y2024ipbp858-874.html ; SSRN 4401552.
- **Opened:** ABSTRACT only (full text returned 403 or was not a PDF).
- **Design:** 75,360 rules, six classes, daily and intraday. Picks top rules net of cost by a multiple-hypothesis step, combines them, tests out of sample.
- **Result (abstract):** can beat buy-and-hold out of sample, especially risk-adjusted. A secondary snippet says daily is more robust to costs than intraday. Cost level, sample end, long-only split and per-rule parameters: **all UNVERIFIED**.
- **This is the single most useful paper I could not open.** It is the only source seen that covers daily and intraday with a multiple-testing guard and a cost-aware selection. Worth fetching by hand.

**S11. Le and Ruthbah (2024), "Trend-following Strategies for Crypto Investors".**

- **Grade:** WP.
- **URLs:** https://www.monash.edu/business/mcfs/our-research/all-projects/investment-strategy/trend-following-strategies-for-crypto-investors ; https://www.cxoadvisory.com/technical-trading/applying-simple-trend-following-rules-to-cryptocurrencies
- **Opened:** SUMMARY.
- **Rule:** long when above prior-day SMA of 20, 65, 150 or 200 days, else cash. Friction 0.1, 0.25, 0.5%. Data through January 2023.
- **Result:** shorter lookbacks gave higher Sharpe; costs erode them (project page). Figures UNVERIFIED.
- **Status:** supports `ma_cross`. Long-only by construction.

### (b) Crypto at 4h and 8h bars

**S12. Nguyen (2026), "Systematic Trend-Following with Adaptive Portfolio Construction" (AdaptiveTrend).**

- **Grade:** WP/C. Author is Talyxion Research, a vendor address. Preprint, not reviewed.
- **URL:** https://arxiv.org/pdf/2602.11708
- **Opened:** FULL.
- **Rule:**
  - 6-hour bars. Enter when L-bar rate of change > threshold.
  - Stop = max(prior stop, close - alpha x ATR(k)). Exit when close is below stop.
  - **This is a Chandelier-type exit and needs the range.**
  - alpha around 2.5, with a stated plateau over [2.0, 3.5].
  - Threshold, alpha and L re-optimised monthly by grid. Fixed defaults for L and k were not visible in the extract (UNVERIFIED).
  - Universe: 150+ perpetual swaps, long-short 70/30.
- **Sample:** January 2021 to December 2024, out-of-sample from January 2022.
- **Reported, net of 4 bps per trade plus slippage and funding:** Sharpe 2.41, max drawdown -12.7%.
- **Timeframes, Table 5 (net of 4 bps):** H1 1.54, H4 2.08, H6 2.41, H8 2.18, H12 1.91, D1 1.63. Trades per month 847, 213, 142, 108, 76, 41.
- **Long-only split:** none. Bear regime Sharpe was -0.31.
- **Why I distrust it:**
  - Sharpe 2.41 in 2022-2024 after monthly reoptimisation and a Sharpe-ratio asset filter (threshold 1.3 for longs) is a classic overfit signature.
  - Its own ablation says selection is the second most important component.
  - It trades perpetuals at 4 bps, about 20x below your cost per side.
  - It says H8, H12 and D1 "miss short-lived momentum signals", so whatever edge exists depends on low cost.
  - Use it for the structure only, not its numbers.

**S13. Rozario, Holt, West, Ng (2020), "A Decade of Evidence of Trend Following Investing in Cryptocurrencies".**

- **Grade:** WP (two authors list Globe Research; what it sells was not checked).
- **URL:** https://arxiv.org/pdf/2009.12155v1.pdf
- **Opened:** FULL.
- **Rule:** moving-average crossovers on hourly BTCUSD with windows in hours. Best full-period, in-sample: SMA 141/781 hours (about 6 / 33 days), Sharpe 1.09; EMA 721/951, Sharpe 1.35; DEMA 791/981, Sharpe 1.32. September 13, 2011 to December 12, 2019.
- **Costs:** "We assumed negligible transaction fees, bid-offer spread, slippage".
- **Headline:** 255% walk-forward annual return is gross, in a sample dominated by BTC appreciation.
- **Long-only split:** not reported.
- **Status:** the fitted windows are days to weeks expressed in hours, so this is a slow rule, not a sub-day one. It supports the held `ma_cross` at about 6/33 days. "Best possible" values are in-sample by their own label.

### (c) Any liquid market at 1h bars

**S14. Schulmeister (2009), "Profitability of technical stock trading: Has it moved from daily to intraday data?", Review of Financial Economics 18(4), 190-201.**

- **Grade:** A-.
- **URL:** https://www.wifo.ac.at/publication/111781/
- **Opened:** ABSTRACT.
- **Rule:** 2,580 momentum and reversal models on S&P 500, 30-minute bars, 1983-2007.
- **Result:** 7.2% per year mean **gross**. Daily-data profitability "has steadily declined since 1960", unprofitable since the early 1990s. No clear downward trend at 30 minutes, but 2001-2007 was worse than the 1980s and 1990s. Author offers more efficient markets or trends shifting to higher frequencies as explanations.
- **Status:** I found no 1-hour-specific version, and the "any liquid market" 1-hour literature is mostly this kind of study. A 7.2% per year gross on an equity index says nothing that survives crypto cost. It supports the idea that signal moves to higher frequency, which is the wrong direction for this system.

**S15. Holmberg, Lonnbark, Lundstrom (2013), opening-range breakout on crude futures, FRL 10(1), 27-33; Zarattini, Aziz, Barbon, SPY intraday momentum.**

- **Grade:** A- and WP/B respectively.
- **URLs:** https://econpapers.repec.org/RePEc:eee:finlet:v:10:y:2013:i:1:p:27-33 ; https://concretumgroup.com/tag/day-trading/
- **Opened:** record only. No figures verified. Named because both rely on intraday stops or session structure and on low cost, so they are poor fits. UNVERIFIED beyond that.

### (d) Hour-of-day and day-of-week in crypto

**S16. Quantpedia, "The Seasonality of Bitcoin".**

- **Grade:** B/C. Quantpedia sells strategy subscriptions and consulting.
- **URL:** https://quantpedia.com/the-seasonality-of-bitcoin/
- **Opened:** the web page (via a fetcher that reported text, not images).
- **Rule:** buy BTC at 21:00 UTC, sell at 23:00 UTC, daily, on Gemini hourly data, October 9, 2015 to June 30, 2023.
- **Reported:** 40.64% annualised, max drawdown -22.7%, Calmar 1.79. Friday is the best day, then Thursday, Saturday, Sunday.
- **Costs:** not mentioned. Treat as gross.
- **Own caveat:** "had a rough period in 2022 and 2023".
- **For you (DERIVED):** one round trip a day at 1.6-1.8% is 584-657% per year of cost. **Dead on arrival as a trading rule.** A Friday-only version is 83-94% per year.

**S17. Concretum (2025), "Seasonality in Bitcoin Intraday Trend Trading".**

- **Grade:** B.
- **URL:** https://concretumgroup.com/seasonality-in-bitcoin-intraday-trend-trading/
- **Opened:** web page.
- **Content:** an ensemble long-short high-frequency trend benchmark, 20% vol target, gross Sharpe about 1.6, 2018-2025. Returns are concentrated from around Sunday 19:00 New York for 24 hours ("Monday Asia Open Effect"), stronger after mid-2020. Bar size, rule and cost not stated.
- **Key limit:** this is timing of a **trend strategy's** return, not evidence that being long in that window earns anything. Not a long rule as published.

**S18. Caporale and Plastun (2019), "The day of the week effect in the cryptocurrency market", FRL 31.**

- **Grade:** A-.
- **URL:** https://quantpedia.com/the-day-of-the-week-effect-in-the-crypto-currency-market/
- **Opened:** ABSTRACT via a third party.
- **Result:** four coins tested. Anomaly only in Bitcoin, Monday higher. Trading simulation: most results "not significantly different from the random ones" (per abstract summary). So this is as much contrary evidence as support.

**S19. Aharon and Qadan (2019), "Bitcoin and the day-of-the-week effect", FRL 31, 415-424.**

- **Grade:** A-.
- **URL:** https://cris.haifa.ac.il/en/publications/bitcoin-and-the-day-of-the-week-effect/
- **Opened:** ABSTRACT. Sample 2010-2017, finds a day-of-week effect in returns and volatility. Rule and net figures: UNVERIFIED.

**S20. Kaiser (2019), "Seasonality in cryptocurrencies", FRL 31, 232-238.** Citation confirmed; findings UNVERIFIED. I did not open it.

**"Baur and Dimpfl".** I could not confirm a Baur-and-Dimpfl seasonality paper. What I found is Baur, Cahill, Godfrey and Liu (see C5). UNVERIFIED that the Dimpfl paper you listed exists in that form.

### Other structures

**S21. Caporale and Plastun (2020), "Momentum effects in the cryptocurrency market after one-day abnormal returns", FMPM 34, 251-266.**

- **Grade:** A-.
- **URL:** https://link.springer.com/content/pdf/10.1007/s11408-020-00357-1.pdf
- **Opened:** FULL.
- **Rule:**
  - Abnormal day: |return - mean| > k x sd over a look-back n. k=2 for BTC, k=1.5 for ETH and LTC, "chosen on the basis of the sample size". Look-back length not re-extracted here.
  - Strategy 1 enters during the abnormal day. **Not expressible.** Its entry requires detecting the day in progress, using timing fitted in the same sample.
  - Strategy 2 enters at next day's open, in the abnormal direction, closed by fitted timing the same day. In two cases, the direction is reversed.
- **Sample:** January 1, 2015 to September 1, 2019.
- **Costs:** "our analysis does not incorporate transaction costs".
- **Long-only-expressible Strategy 2 cells:**
  - After **positive** abnormal: LTC 1.63% per trade (t 0.76, not significant), ETH 2.24% (t 1.87).
  - After **negative** abnormal, contrarian long: ETH 3.96% per trade, 57 trades, 66.7% win, t 3.46.
  - BTC after positive was contrarian (short), not expressible. BTC after negative is momentum (short), not expressible.
- **Net at 1.6-1.8% (DERIVED):** ETH-after-drop about 2.2%, the only cell clearly above cost.
- **Overlaps your held `dead_cat` and `stretch_reversion`.** Check before building. Direction per coin was chosen after seeing the sample, which is the main hazard.

**S22. Zaremba, Bilgin, Long, Mercik, Szczygielski (2021), "Up or down?", IRFA 78, 101908.**

- **Grade:** A-.
- **URL:** https://ideas.repec.org/a/eee/finana/v78y2021ics1057521921002349.html
- **Opened:** ABSTRACT.
- **Result:** last-day return predicts. Reversal on illiquid coins; **momentum on the largest**. Parameters, net, sample end: UNVERIFIED. Helps explain why RSI-style reversal is unlikely to work on large coins, and is therefore a mild argument against your held reversion rules on BTC and ETH.

**S23. Wen, Bouri, Xu, Zhao (2022), "Intraday return predictability in the cryptocurrency markets", NAJEF 62, 101733.**

- **Grade:** A-.
- **URL:** https://ideas.repec.org:443/a/eee/ecofin/v62y2022ics1062940822000833.html
- **Opened:** ABSTRACT, via a fetcher.
- **Result:** BTC March 3, 2013 to May 31, 2020, high-frequency. Both intraday momentum and reversal. Timing strategy "higher economic value" than always-long or buy-and-hold. Cost, rule and sampling interval: UNVERIFIED, and the abstract does not give them.

**S24. Volatility-managed forms.**

- Moreira and Muir (2017), JF. Grade A-. URL: https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf. Opened: PART (cost section). Scales equity factor exposure by inverse past variance and reports surviving its cost tests, which start at 1 bp and 10 bps with a 4 bp high-volatility add. Not crypto.
- Grobys et al (2025): see C2. Risk-managed crypto momentum raises average payoffs substantially, but this is long-short and cross-sectional.
- Zarattini et al (S1): vol sizing in its long-only form, with a stated drawback.
- **All published forms are continuous sizing. A full-or-flat system can only express a volatility GATE (flat when volatility is high). I found no paper testing that gate on crypto.** It would be new.

**S25. Keltner, ATR channel, Chandelier.**

- **Result of two searches: no peer-reviewed crypto evidence.** What turned up was vendor scripts and blogs. Grade C at best. Chandelier's usual 22-bar and 3 x ATR default is from memory and I opened no source for it (UNVERIFIED).
- **Nearest evidence:** the 6-hour ATR ratchet in S12, and Han, Zhou, Zhu "Taming Momentum Crashes" on stop-loss in equity momentum (ABSTRACT only). That one uses intramonth stops, which you cannot place.

**S26. Padysak and Vojtko (2022); Beluska and Vojtko (2024), "Revisiting Trend-following and Mean-reversion Strategies in Bitcoin".**

- **Grade:** WP/B (Quantpedia).
- **URL:** https://quantpedia.com/revisiting-trend-following-and-mean-reversion-strategies-in-bitcoin/
- **Opened:** SUMMARY (the tables are images, so no figures were read).
- **Rule:** buy BTC when it closes at the n-day MAX (or MIN), n in {10..50}. The hold is reported as one day in a secondary source; the Quantpedia text does not confirm it.
- **Out-of-sample:** February 4, 2022 to August 20, 2024. The MAX leg kept working; "buying at the minimum has not performed well". No costs mentioned.
- **Useful as a post-2022 data point for breakout entry and against buying local lows.** A 10-day extreme with a short hold is too frequent at your cost.

## 3. Sources against

These are at least a third of what is reported, and in my reading they carry more weight than their count suggests.

**C1. Hudson and Urquhart (S6), out-of-sample table.**

- Best in-sample rules for BTC, run on the first half of 2018: annualised return -0.0010 (CoinDesk), -0.0091 (Bitstamp), Sharpe -0.05 and -0.06.
- "no predictability for Bitcoin in the out-of-sample period".
- Limit: six months in one bear market, and that weakness cuts both ways.

**C2. Grobys, Kolari, Sandretto, Shahzad, Aijo (2025), "Cryptocurrency momentum has (not) its moments", FMPM 39, 443-476.**

- **Grade:** A-. URL: https://link.springer.com/content/pdf/10.1007/s11408-025-00474-9.pdf
- **Opened:** PART (intro, data, summary stats).
- **Setup:** top-30 by cap, 1-month formation, 1-week hold, long-short, equal-weight, January 2016 to December 2023.
- **Results:**
  - Raw momentum 1.74% per week to July 2020, "only nominally significant at the 10% level".
  - **After July 2020 the average is negative and insignificant.**
  - Overall 0.90% per week, insignificant.
  - "results in Liu et al. (2022) are possibly attributable to small-cap cryptocurrencies lacking liquidity", per the authors.
  - A single coin can drive the sample. Trimming raises the mean to 1.51% (t 2.63), which also shows the mean rests on one tail event.
- **This is the sharpest published evidence of decay after publication in crypto momentum.** It is a cross-sectional long-short result, so its bearing on time-series long-only is indirect.

**C3. Grobys and Sapkota (2019), "Cryptocurrencies and momentum", Economics Letters 180, 6-10.**

- **Grade:** A-. URL: https://econpapers.repec.org/RePEc:eee:ecolet:v:180:y:2019:i:c:p:6-10
- **Opened:** ABSTRACT via search. 143 coins, 2014-2018, no significant momentum payoffs. A direct conflict with S2 and S3 on the cross-section, even before decay.

**C4. Shen, Urquhart, Wang (2022), "Bitcoin intraday time-series momentum", Financial Review 57(2), 319-344.**

- **Grade:** A-. URL: https://centaur.reading.ac.uk/100181
- **Opened:** PART (accepted manuscript, results sections).
- **Rule:** first half hour (by peak-volume session) predicts last half hour. This supports your held `intraday_momentum` form, but look at the cost:
- **"the entire-sample breakeven costs ... are 3, 7 and 10 bps".** The authors say these are "not profitable given that the trading fee of Bitstamp is 25bps". Their profit-after-cost claim relies on 10:1 margin, which you do not have.
- **Against 160-180 bps: at best about a sixteenth of your round trip (DERIVED, 10 bps against 160).** Sample to December 31, 2020.
- **This is close to decisive evidence against the held `intraday_momentum` rule on crypto at the registered cost.**

**C5. Baur, Cahill, Godfrey, Liu (2019), "Bitcoin time-of-day, day-of-week and month-of-year effects", FRL 31, 78-92.**

- **Grade:** A-. URL: https://econpapers.repec.org/RePEc:eee:finlet:v:31:y:2019:i:c:p:78-92
- **Opened:** ABSTRACT.
- **Result:** over 15 million observations from seven exchanges. Time-specific anomalies in returns, **no persistent effects across time**. Summaries report weak-form efficiency language, which I did not see in the journal's own text.

**C6. Marshall, Cahan, Cahan (2008), "Does intraday technical analysis in the U.S. equity market have value?", JEF 15(2), 199-210.**

- **Grade:** A-. URL: https://ideas.repec.org/a/eee/empfin/v15y2008i2p199-210.html
- **Opened:** ABSTRACT, with SUMMARY details.
- **Result:** none of 7,846 rules profitable after data-snooping correction by two bootstraps. Per CXO: 5-minute SPDR, January 2002 to December 2003, before costs.
- Note that it is 5-minute, not 1-hour, and two years only.

**C7. Bajgrowicz and Scaillet (2012), "Technical trading revisited", JFE 106(3), 473-491.**

- **Grade:** A-. URL: https://smallake.kr/wp-content/uploads/2017/12/SSRN-id1095202.pdf (SSRN version)
- **Opened:** PART.
- **Result:** DJIA 1897-2011. Even with FDR control an investor could not have picked next period's best rules, and low costs wipe performance out in-sample. One-way costs of 16, 35 and 70 bps removed the outperformers in the early subperiods.
- **Direct message:** a rule surviving a multiple-testing correction in-sample does not mean you could have selected it ex ante. Applies to S6's FDR claim.

**C8. Bysik and Slepaczuk (2026), "Machine Learning-Based Bitcoin Trading Under Transaction Costs".**

- **Grade:** WP. URL: https://arxiv.org/html/2606.00060v1
- **Opened:** PART (abstract, intro).
- **Sample:** about 70,000 hourly BTC/USDT **futures** bars, 2018-2026, 27-fold walk-forward.
- **Result:** sign-based strategies "fail once transaction costs of ten basis points are imposed". A cost filter recovers some long-only XGBoost configurations, but comparisons with buy-and-hold "do not reject after bootstrap adjustment".
- **The latest sample end I found, and the most direct evidence on 1-hour BTC. It says 10 bps is already the problem.**

**C9. Mroziewicz and Slepaczuk (2026), "A novel approach to trading strategy parameter optimization".**

- **Grade:** WP. URL: https://arxiv.org/pdf/2602.10785v1
- **Opened:** PART (abstract, cost passage).
- **Result:** EMA on 1-60 minute BTC, walk-forward. Performed about in line with buy-and-hold out of sample, with lower drawdown. **Strategy break-even "around 0.4% per transaction"**, which is below your 0.8-0.9% per side.

**C10. Anderson and Faff (2005), channel breakout and dual MA on five futures, daily, 1990-1998.**

- **Opened:** SUMMARY only (search snippet). No gross or net profit at any significance level. URL: https://research.bond.edu.au/en/publications/profitability-of-trading-rules-in-futures-markets/
- Treat as weak; I did not read it.

**C11. Coinbase Institutional (2022), "Trend following in uncertain times".**

- **Grade:** B. Opened: search snippet only (the page returned 403). URL: https://www.coinbase.com/institutional/research-insights/research/monthly-outlook/trend-following-in-uncertain-times-september-2022
- **Result:** its time-series momentum trailed buy-and-hold in all but two of seven quarters from 2021 to mid-2022.

**C12. Decay, general.** Hudson and Urquhart themselves cite Menkhoff (2007) and McLean and Pontiff (2016) on diminishing rule performance. Han, Kang, Ryu's working paper was seen only in a snippet: buying on a falling market earns negative profit in most cases, so time-series momentum is concentrated in bull markets. Another unattributed snippet says crypto time-series momentum "seems to have disappeared after the introduction of bitcoin futures". I could not open either source (403), so both are **UNVERIFIED** and I could not attribute the second.

**C13. Sample-period warning from the numbers themselves.** Most sources' samples are dominated by 2013 and 2017. Sample ends: Liu-Tsyvinski 2018, Hudson-Urquhart 2018, Detzel 2017, Gerritsen 2018, Caporale-Plastun 2019, Begusic 2019. Only Zarattini (2025), Grobys (2023), Le-Ruthbah (2023), Beluska-Vojtko (2024) and Bysik-Slepaczuk (2026) reach beyond 2021. **Post-2020 evidence leans negative:** Grobys and Bysik-Slepaczuk are negative, Beluska-Vojtko is mixed (MAX held, MIN failed, no cost), Mroziewicz-Slepaczuk roughly matched buy-and-hold, and only Nguyen is strongly positive, on weak footing. Zarattini's 2015-2025 sample does include 2022 but is not split into periods in what I read, so I cannot say whether its later years hold up.

## 4. Answers to the four questions

- **(a) Daily, 2-30 day holds.** There is real structure here. Best candidates: the Donchian ratchet (S1) and the weekly-impulse fixed hold (S2). Moving-average evidence (S5, S8, S11, S13) supports what you hold already.
- **(b) 4h and 8h.** One unreviewed vendor preprint (S12). Everything else would be a daily rule scaled down, which is a new hypothesis, not a published rule.
- **(c) 1h.** Nothing that plausibly survives. C4, C8 and C9 point the same way even at 10-40 bps. S13's "hourly" rules are multi-week rules in hourly units.
- **(d) Hour and weekday windows.** Nothing survives as a stand-alone rule (S16 DERIVED drag, C5, S18). Any use would be an entry timing filter on a slow rule, which I did not find published.

**Forms relevant to the held list:**

- `ts_momentum`: the published BTC signal is a large weekly move with a multi-week hold, not sign above zero (S2).
- `breakout`: the published crypto form exits at a ratcheted channel midpoint, not an M-bar low (S1).
- `intraday_momentum`: breakeven 3-10 bps on BTC (C4). I would retire this on crypto at registered cost, subject to your own measurement.
- `ma_cross`: 50-100 day and about 6/33 day windows are the ones consistent with S5 and S13.
- `rsi_reversion`, `stoch_rsi` on large coins: S22 and commentary on S9 argue against; weak evidence.

## 5. Ranked shortlist (seven; I left the eighth slot empty because nothing else cleared the bar)

Ranking basis, chosen a priori: per-trade edge relative to 160-180 bps first, then whether the exact rule was published, then whether the evidence reaches past 2021. **No rule below is proven at your cost, and none has a net figure at that level.**

### 1. Donchian midpoint ratchet

- **Rule:** enter when close = max of last n closes. Exit when close < stop, where stop = max(prior stop, (max + min of last n closes) / 2).
- **Parameters:** n = 30 days, testing 20 and 60. **Source:** S1's grid and Table 2. n = 5 and 10 ruled out by its per-trade table against your cost (DERIVED). The choice of 30 is mine, chosen a priori from that arithmetic.
- **Bars:** 1d as published. 8h and 4h are unpublished rescalings; if tried, n in bars should keep the day span.
- **Hold:** not published. On average one entry every 76 days at n=30 and every 48 days at n=20, flat time included (DERIVED from trades over 10.2 years). I estimate 15-40 days, about 15-40 daily bars, a priori.
- **Range:** no, closes only.
- **Trade count and cost drag at full size (DERIVED):** n=20 about 7.6 trades a year, 12-14% per year. n=30 about 4.8 a year, 8-9%. n=60 about 2.7 a year, 4-5%.
- **Main failure reason at 160-180:** the published 41-49% win rate relies on fat right tails in a bull-heavy 2015-2025 sample, without vol sizing on your side. Full-size drawdowns will be far larger than the published 19-26%, and whipsaws cost 1.6-1.8% each.

### 2. Donchian ratchet majority vote

- **Rule:** run rule 1 at several lookbacks. Be long when at least half are long, flat otherwise.
- **Parameters:** n in {20, 30, 60, 90, 150} with a majority of 3. **Source:** subset of S1's nine, dropping 5 and 10 by the same cost arithmetic and dropping 250 and 360 because 5-9 trades in a decade cannot be evaluated. The vote replaces S1's fractional Combo. **That replacement is unpublished, chosen a priori, and must be treated as a new rule.**
- **Bars:** 1d.
- **Hold:** several weeks (a priori); vote flips are not published.
- **Range:** no.
- **Main failure reason:** the published Combo Sharpe comes from averaging fractional positions. A vote concentrates that into all-or-nothing, so the diversification may not carry over, and each vote flip pays the full round trip.

### 3. Weekly impulse with fixed hold

- **Rule:** at a daily close, if the trailing 7-day return is in the top quintile of its own history, go long and exit after 28 days. New signals during a hold do not extend it (a priori).
- **Parameters:** 7-day lookback and 1-4 week hold from S2. Top quintile from S2's Tables 15-17. Cutoff from the prior 2 years, adapted from Table 17's "first two years" (S2 fixes the cutoff; a rolling one is my adaptation).
- **Bars:** 1d. 8h is an unpublished option.
- **Hold:** 28 daily bars by construction. Chosen because weeks 1-4 each show a positive top-quintile return, though week 4 is insignificant by bootstrap on the regression (weeks 2-3 may be a better stop; test 14 and 21).
- **Range:** no.
- **Main failure reason:** the sample ends in May 2018. Edge is measured on a bull market with +2.6% weekly returns even in the bottom quintile, and I found no independent post-2018 test. It may be drift, and the ETH reversal sign warns against pooling coins. Expected per-trade gross is large enough to clear cost only if the 2013-2018 scale persists, which I would not assume.

### 4. Winner rotation over a fixed large-coin list

- **Rule:** every 14 or 21 days, rank a fixed list of large coins by trailing return and hold the top 30% (or one coin), flat if its own return is negative (the flat clause is my addition).
- **Parameters:** 14-day lookback and rebalance, top 30% from S4. 21 days from S3's largest spread, which is itself selected. A fixed list replaces the volume-based Amihud sort, since you do not read volume. The list must be set before measuring.
- **Bars:** 1d.
- **Hold:** 14-21 bars per rebalance; each rebalance may not change holdings.
- **Range:** no.
- **Main failure reason:** C2 finds top-30 cross-sectional momentum negative after July 2020, and C3 finds none at all in 2014-2018. S4 is an arXiv version with a short sample. Also, with a small list, only a few coins can be registered: each must have a Kraken schedule, and rotation multiplies round trips.

### 5. Ratchet with a high-volatility gate

- **Rule:** rule 1, but do not enter, and exit, when 90-day realised volatility is above its trailing Xth percentile.
- **Parameters:** 90-day window from S1. X = 80 chosen a priori; no source tests a gate, so this has no published parameter.
- **Bars:** 1d.
- **Hold:** shorter than rule 1.
- **Range:** no.
- **Main failure reason:** it is not a published rule. Published evidence is continuous sizing (S24), and S1 itself says scaling cut exposure in the strongest trend. In crypto, the largest gains can occur at high volatility, so a gate may remove the right tail that pays for everything. Extra exits also add cost.

### 6. Momentum entry with ATR ratchet (Chandelier-type)

- **Rule:** enter when L-bar return > threshold. Stop = max(prior stop, close - alpha x ATR(k)). Exit on close below stop.
- **Parameters:** alpha = 2.5 from S12's stated plateau [2.0, 3.5]. L, k and threshold have no fixed published defaults that I could read: S12 re-optimises monthly. Take k = 22 bars (common Chandelier default, UNVERIFIED) and L spanning about 30 days, chosen a priori. Threshold 0 (a priori), so entries are not tuned.
- **Bars:** 4h and 8h. This is the only published 4h/8h structure seen. At 8h a wider alpha, perhaps 3.5, reduces flips.
- **Hold:** S12 does not give one per position. H8's 108 trades a month imply about 4 days per position if about 15 assets are active, or about 6 weeks if all 150 are (DERIVED, rough; I did not establish the active count). That is 12-126 bars at 8h, so the hold is unresolved.
- **Range:** **yes.** ATR needs high and low.
- **Main failure reason:** source is an unreviewed vendor paper on perps at 4 bps, with its reported edge tied to monthly re-fit and asset filtering that this rule drops. Sub-day stops at 2.5 ATR will fire often relative to a 160-180 bps cost; S12 itself shows H1 and H4 suffering from turnover at 4 bps. **I would expect this to fail at 4h.**

### 7. Next-day long after an abnormal ETH drop

- **Rule:** if today's return < mean - 1.5 x sd, go long at the next bar. Exit after a fixed hold.
- **Parameters:** k = 1.5 from S21 for ETH. The look-back n should be taken from that paper before building (I did not re-extract it). **S21 closes by fitted timing within the same day. A fixed 1-3 day hold is my adaptation, chosen a priori.**
- **Bars:** 1d.
- **Hold:** 1-3 daily bars, chosen because the published edge sits in the next day.
- **Range:** no.
- **Main failure reason:** a single-coin result with 57 trades over 2015-2019, no costs, and direction chosen after seeing the sample. Net about 2.2% per trade (DERIVED) is the best cell in the paper and likely overstates. It overlaps your held `dead_cat` and `stretch_reversion`, so it may add nothing. S22 suggests momentum, not reversal, on the largest coins.

### Considered and left out

- **Hour-of-day and weekday windows:** cost drag alone is 83-657% per year (DERIVED, S16).
- **HU CB2 channel break with 3-5 day hold:** breakeven below cost on BTC, negative out-of-sample (C1).
- **10-day MAX with one-day hold:** too frequent; no cost tested (S26).
- **Wide Alexander filter:** not published at a width that could clear cost (S7). Worth a look as a variant of rule 1, not as a separate published rule.
- **Price over SMA:** already held (S5, S8, S11).

## 6. Could not verify

- Full text of Deprez and Frömmel 2024 (S10), the most relevant paper on daily against intraday with cost-aware selection.
- Published RFS version of Liu and Tsyvinski. I read the 2018 NBER version.
- Zarattini et al October 2025 revision. I read April 9, 2025. Also the stated cost basis (per side or round trip) of its 10 bps.
- Full text of Detzel et al. Its 1.1%-4.5% breakeven comes from a third-party summary of a 2018 draft.
- Full text of Grobys, Ahmed, Sapkota 2020; Gerritsen et al 2020; Wen et al 2022; Zaremba et al 2021; Kaiser 2019; Aharon and Qadan 2019; Marshall et al 2008; Schulmeister 2009. Abstracts or summaries only. Rules and net figures for these are not confirmed.
- Han, Kang, Ryu and the Coinbase note: snippets only (403).
- Whether Hudson and Urquhart's breakeven costs are per side or round trip.
- A "Baur and Dimpfl" seasonality paper matching your description.
- Any peer-reviewed Keltner, ATR channel or Chandelier test on crypto. Two searches found none, which is not proof of absence. The 22-bar, 3 x ATR Chandelier default is from memory.
- Any peer-reviewed rule on 4h or 8h crypto bars. Same caveat.
- Any test of any of these rules at 160-180 bps. I found none.
