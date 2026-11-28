# Literature: FX swing, range-reading, calendar and rank rules for a long-only, full-or-flat, bar-close system

Written 2026-11-06. Read-only on the repo. Costs compared against: FX crosses 12-20 bps round trip, US large equities 12-24 bps round trip, at USD 5,000 (from the brief).

## How to read this

**Access labels, stated honestly:**
- **OPENED**: I extracted the PDF text and read the method and the passages quoted. This was not always a cover-to-cover read, and I say so where I read only by keyword.
- **ABSTRACT**: I saw the abstract or a bibliographic record only.
- **SECONDARY**: I saw only another party's summary of the paper.
- **BLOG**: I read the page itself, and the page is the source.

**Grades:** A = peer-reviewed and replicated. A- = peer-reviewed, with replication I did not establish. WP = working paper. B = practitioner. C = marketing or anecdote.

**Unverified items:** UNVERIFIED means I could not see the figure. "My arithmetic" means the source did not compute it. Each is marked where it occurs.

**A warning on the search tool.** Several search results returned machine summaries of snippets. I treat those as SECONDARY even when they quote an abstract. Bibliographic details of papers I never opened come from RePEc-style records.

## Five findings that decide most of this

1. **No published FX rule in this set reports a long-only split.** Filter, moving-average, channel and momentum rules are all published as long-short (Neely and Weller: *"switch between long and short positions"*). Menkhoff et al. publish high-minus-low. "Half the return is on one side" is therefore an assumption, not a finding. The nearest thing to a split is Breedon and Ranaldo's morning and afternoon legs, and that pattern is far too small for these costs.
2. **FX evidence on developed currencies after 2000 is mostly negative.** Neely and Weller, Menkhoff et al. and Hsu et al. agree, independently, that what survives is in emerging currencies or in adaptive selection across many rule-currency pairs. A fixed rule on one pair is not what they found profitable.
3. **The range has no grade A support for predicting direction.** I found none. Three searches found no peer-reviewed test of IBS, NR7 or close location. This is a failure to find, not proof of absence.
4. **IBS is close to dead on a next-open fill.** The one paper that measured it directly (Pandey and Joshi, WP, long-short on country ETFs) reports close-to-close Sharpes of 2.73 to 3.73 and open-to-open Sharpes of -0.27 to 0.36 on the same baskets. That is the same reason extreme-one-day-fall rebound was refused.
5. **The published FX costs are much lower than ours.** Neely and Weller charge a one-way floor of 1 bp, and 3-5 bps for advanced countries before 1996. Hsu et al. charge about 4.5 bps one way for developed currencies (SECONDARY). Ours are 6-10 bps one way. Hsu's 21 bps one way for emerging currencies is above ours, but our figures are registered as interim.

---

## Q1. FX swing, closes only

### Neely and Weller 2013: grade A-, OPENED (WP version; methods read, results by keyword)
- **Citation:** "Lessons from the evolution of foreign exchange trading strategies", *Journal of Banking & Finance* 37(10), 3783-3798. WP 2011-021D: https://files.stlouisfed.org/files/htdocs/wp/2011/2011-021.pdf
- **Rules:** 7 filters (y = 0.5, 1, 2, 3, 4, 5, 10%), vma(1,5), vma(5,20), vma(1,200), momentum at 5, 20 and 60 days, channel at n = 5, 10, 20 with band x = 0.1%, plus bilateral carry. Daily, 21 dollar rates and 19 crosses, re-ranked every 20 business days on past Sharpe. Sample April 1975 to December 2012.
- **Costs:** one third of quoted one-month forward spreads, because traders told them *"actual spreads were roughly one third of the quoted spreads"*. Floor of 1 bp one way. 5/4/3 bps for advanced countries in the 1970s/80s/90s before Bloomberg data.
- **Result:** top-5 portfolio Sharpe averaged 0.78 for 1997-2012, positive in 12 of 16 years.
- **Long-only split:** none.
- **Contrary, from the same paper:** with developed currencies only, *"about half of the 10-strategy and 50-strategy portfolios earn negative excess returns in the final sample (2000-2012)"*, and none earn a significant Sharpe. The rebound *"coincides with a strong shift"* to emerging markets. The result is about choosing among hundreds of rule-currency pairs, not holding one rule on one pair.

### Neely, Weller and Ulrich 2009: grade A, OPENED (WP version)
- **Citation:** "The Adaptive Markets Hypothesis: Evidence from the Foreign Exchange Market", *JFQA*; WP 2006-046B: https://files.stlouisfed.org/files/htdocs/wp/2006/2006-046.pdf
- **Why it matters:** this is the true out-of-sample replication of the older rules, and it is the single most useful FX source here.
- **Result, net, long-short, end 2005:6:**

| Original rules | Original sample, net p.a. | Later sample, net p.a. |
|---|---|---|
| Sweeney 1986 filters, uniform portfolio | 5.11% (1973:4-1980) | 2.92% (1981-2005:6) |
| Sweeney, 1% filter alone | | 1.82% (1981-2005:6) |
| Levich and Thomas 1993 filter and MA, uniform | 1976-1990 | **-0.11%**, Sharpe -0.02 (1991-2005:6) |
| Taylor 1994 channel | 5.74% (1982-1990) | 1.91% (1991-2005:6), none significant; trades per year 20.51 to 6.00 |
| Neely, Weller and Dittmar 1997 GP rules | 1981-Oct 1995 | **0.15%**, Sharpe 0.02 (Oct 1995-2005:6) |

- **One result that points the other way:** on the Sweeney rules, the large filters (4, 5, 10%) over 1981-2005 *"are about equal to their 1973-1980 values"*. Nothing else in this table holds up as well, and it is why a large filter is my FX shortlist entry.
- **Abstract's verdict:** profits *"had disappeared by the early 1990s for filter and moving average rules"*. *"High volatility prevents precise estimation of mean returns."*

### Sweeney 1986: grade A- as a historical source, SECONDARY only
- **Citation:** "Beating the Foreign Exchange Market", *Journal of Finance* 41(1), 163-182. Volume and pages from a RePEc path and from memory.
- **Result:** reported excess profits of 4% p.a. over buy-and-hold for a 0.5% filter on DEM, 1975-1980 (Neely et al. literature review, SECONDARY). Sample ends 1980. Superseded by the table above.
- **Alexander's filter:** originally a stock rule (Alexander 1961, from memory, not opened). NWU cites Fama and Blume 1966 for the description.

### Neely, Weller and Dittmar 1997: grade A-, ABSTRACT
- **Citation:** *JFQA* 32(4), 405-426. https://econpapers.repec.org/RePEc:cup:jfinqa:v:32:y:1997:i:04:p:405-426_00
- **Rule:** genetic programming, six rates, 1981-1995. *"strong evidence of economically significant out-of-sample excess returns"*.
- **Contrary:** the same authors' later replication above reads 0.15% net afterwards. Evolved rules are not a fixed, publishable rule, and I would not propose them.

### Schulmeister: grade A- / WP, ABSTRACT and repository pages only (the PDFs returned 404)
- **2008, AFE:** "Components of the profitability of technical currency trading", *Applied Financial Economics* 18(11), 917-930. 1,024 models on DEM(EUR)/USD. Profit *"exclusively"* from trend exploitation, and declining since the late 1980s. **The abstract says nothing about hourly data.** The brief's description of this paper as hourly versus daily is not something I could confirm from it.
- **WIFO WP 325, yen-dollar 1976-2007:** https://www.wifo.ac.at/publication/111817/ Daily-data profitability *"has declined since the mid 1990s"* and *"has disappeared since 2000"*. Profitable positions last two to six times longer than unprofitable ones.
- **WIFO 2009, dollar-euro 1999-2006:** https://www.wifo.ac.at/?p=113125 This is the real daily versus intraday comparison. 2,265 daily models averaged 4.2% p.a. **gross**. 2,466 models on 30-minute data did worse overall. The 25 best 30-minute models from the latest sub-period made 8.2% gross in the following period. Net figures were not shown on the page I could read.
- **The stock-market analogue says the opposite:** profitability moved from daily to 30-minute data on the S&P 500, 7.2% gross for 1983-2007 (ABSTRACT, https://www.wifo.ac.at/publication/110555/). Do not carry that across to FX.
- **Consequence for 1h and 4h FX:** nothing I found supports a fixed intraday FX rule at 12-20 bps. All intraday figures here are gross and the turnover is far higher.

### Menkhoff, Sarno, Schmeling and Schrimpf 2012: grade A, OPENED (key passages)
- **Citation:** "Currency momentum strategies", *JFE* 106(3), 660-684. Open copy: https://www.bis.org/publications/working-paper-366-currency-momentum-strategies.pdf
- **Rule:** cross-sectional, six portfolios monthly, f and h from 1 to 12 months, 48 countries (never more than 40 at once), forward-based excess returns, January 1976 to January 2010.
- **Net:** MOM(1,1) falls from about 10% to 3.92% p.a. (t 2.20) at full quoted spread. Many longer-holding cells are about zero: f=1, h=12 is 0.39%; f=6, h=12 is -1.28%. Those spreads are overstated by the authors' own account, and 50-75% of quoted spread is reported as more realistic. Net above 7% for MOM(1,1) in 1992-2010.
- **Contrary:** for 15 developed countries, returns are *"much smaller and basically nonexistent after transaction costs"*. Turnover exceeds 70% a month at (1,1). Winners and losers cost more to trade than the average currency. Abstract: *"very effective limits to arbitrage"*.
- **Long-only split:** the results I read are high-minus-low, and I did not see leg returns. **Share by side UNVERIFIED.**
- **Expressibility:** requires a currency universe of tens of names and forwards. A one-pair long-or-flat rule cannot express it. Spot-only drops the interest component.
- **Time-series note:** the paper finds single-currency time-series momentum is less profitable than cross-sectional, *"almost twice as high"* the other way round.
- **My arithmetic:** 70% × 12 × 12-20 bps is about 1.0-1.7% p.a. of cost on a long book.

### Hsu, Taylor and Wang 2016: grade A-, SECONDARY for figures (HKU PDF returned 403), ABSTRACT for the claim
- **Citation:** "Technical trading: Is it still beating the foreign exchange market?", *JIE* 102, 188-208. https://econpapers.repec.org/RePEc:eee:inecon:v:102:y:2016:i:c:p:188-208
- **Rule set:** 21,195 rules, 30 USD rates (9 developed, 21 emerging), January 1971 to mid-September 2015 (CXO summary: https://www.cxoadvisory.com/technical-trading/updated-comprehensive-long-term-test-of-technical-currency-trading/ ). Costs about 0.045% one way developed, 0.21% emerging.
- **Result:** three of nine developed and ten of 21 emerging predictable at 90%, after a stepwise data-snooping test. Out-of-sample January 2012 to September 2015: Sharpes 0.03, 0.29 and 0.54 on the developed currencies tested. Emerging -0.49 to 1.91, average 0.55.
- **Contrary:** per the same summary, reliable developed-market rules were few in the 1980s and absent after 1992-1996, and effectiveness "diminishes over time". Rule identity was chosen in-sample. The summary reports no long-only split.
- **The opposing paper:** Kuang, Schroder and Wang 2014, "Illusory profitability of technical analysis in emerging foreign exchange markets", *IJF* 30(2), 192-205 (ABSTRACT, https://econpapers.repec.org/RePEc:eee:intfor:v:30:y:2014:i:2:p:192-205 ). 25,988 strategies: best rules can exceed 30% a year, and almost all of it vanishes after the data-snooping correction. **These two peer-reviewed papers disagree directly on emerging FX.** I report the disagreement and do not resolve it.

### Cialenco and Protopapadakis 2011: grade A-, ABSTRACT
- **Citation:** *JIFMIM* 21(2), 176-206. https://ideas.repec.org/a/eee/intfin/v21y2011i2p176-206.html The working-paper PDF failed on an expired certificate.
- **Rule:** Alexander filter and double MA, 14 developed currencies, daily, January 1986 to August 2009, with actual bid-ask spreads on FX and deposits.
- **Result:** significant in-sample early; out-of-sample lower and only occasionally significant. No support for falling costs or the adaptive-markets story as explanations. Warns the out-of-sample selection algorithms *"show serious instability"* (SECONDARY wording).

### Olson 2004: grade A-, ABSTRACT
- **Citation:** *JBF* 28(1), 85-105. https://econpapers.repec.org/RePEc:eee:jbfina:v:28:y:2004:i:1:p:85-105
- **Result:** 18 currencies, 1971-2000, MA rules re-optimised over 5-year windows. Risk-adjusted profit fell from over 3% in the late 1970s and early 1980s to about zero in the 1990s.

### Own-hours and fix patterns: real, and far below these costs
- **Ranaldo 2009**, *JBF* 33(12), 2199-2206 (grade A-, ABSTRACT, https://econpapers.repec.org/RePEc:eee:jbfina:v:33:y:2009:i:12:p:2199-2206 ): domestic currency tends to gain in foreign working hours and lose in domestic ones.
- **Breedon and Ranaldo 2013**, *JMCB* 45(5), 953-965 (grade A-, OPENED via SNB WP 2011-04, https://www.snb.ch/en/publications/research/working-papers/2011/working_paper_2011_04 ): EBS, January 1997 to June 2007. With firm EBS bid and offer, *"most of these simple time-of-day trading strategies are not profitable when trading costs are included"*. EUR/USD is the exception, Sharpe 1.3 morning short and 0.9 afternoon long. **Interdealer spreads, not ours.**
- **Krohn, Mueller and Whelan 2024**, *JF* 79(1), 541-578 (grade A-, OPENED via Bank of Canada SWP 2021-48, https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf ): G9, January 1999 to December 2019. *"roughly 2.5 basis point"* either side of the fix each day. At full quoted spread *"average returns for most windows turn negative"*. Positive only at half-spread for a large trader. Reversal returns *"dropped to below 5% during the last two years in our sample"*. Authors: *"usually more than offset by transaction costs"*.
- **My arithmetic:** a 2.5 bp edge per leg against a 12-20 bps round trip is short by five to eight times. **Refuse the whole family at registered costs.**

### Q1 answer
Expressible long-or-flat at a close on one pair: filter, MA, momentum and channel. Three of the four are effectively already held (ma_cross, ts_momentum, breakout). **The only structurally new item is the filter rule.** The cross-sectional currency momentum, carry, fix and own-hours rules are not expressible or not affordable. None reports a long-only split, and on one pair the rule gives up the short side's returns as well as carrying costs a multiple of those assumed.

**A further caveat for the shortlist:** every excess return above includes the interest differential. A spot position that does not earn it reads differently. How the estate's account treats interest on a held FX balance is UNVERIFIED here and needs checking.

---

## Q2. Range-reading rules

### Is there ANY grade A support that the range predicts direction?
**I found none.** Searches for IBS, close location, NR7 and Williams %R returned practitioner material and one preprint. The closest neighbours do not establish it:
- **Zhang (SSRN 4718961, WP, ABSTRACT):** closing just above a round dollar outperforms by 24.6 bps next day. That is price level, not range location.
- **"Who Trades at the Close?" (AEA 2021 conference paper, snippet only):** closing prices often deviate from the closing midquote and *"fully reversed by the next morning"*. **If this is the mechanism behind IBS, the edge is gone by a next-open fill.** That link is my inference; the paper does not test IBS.

### Internal Bar Strength
- **Definition:** (C-L)/(H-L).
- **Pagonidis 2013, "The IBS Effect: Mean Reversion in Equity ETFs":** not peer-reviewed. **Not opened:** the host returned 522. Link seen in a Quantpedia update: http://qusma.com/wp-content/uploads/2013/09/The-IBS-Effect-Mean-Reversion-in-Equity-ETFs.pdf Summaries: IBS below 0.2 is followed by about +0.35% next day, above 0.8 by about -0.13% (via Kinlay). Data to 2013-05-12 (via Pandey and Joshi). Stronger in high volatility and bear markets (Quantpedia summary).
- **Kinlay 2016:** grade B, BLOG, opened: https://jonathankinlay.com/?p=2199 Buy at close IBS below 0.2, sell at close above 0.8, SPY and EWS, 1999-2016. CAGR about 13% SPY, up to 40% EWS, **ignoring costs**. Commissions *"will greatly decrease the returns"*. What he sells: not established on this page.
  - **Decay, his words:** *"have diminished in recent years, turning negative in 2015 and 2016 YTD"*; *"the evidence is not quite definitive"*; the curve falls *"inside the boundaries of the 99% confidence interval"*, while also noting a lower-bound breach at another level.
  - **Also a defect in the source:** its published QQQ code contradicts its text, so do not port from it.
- **Pandey and Joshi 2023:** grade WP (NYU student report, arXiv, not peer-reviewed), OPENED: https://arxiv.org/abs/2306.12434 15 country ETFs, 2009-2019.
  - **Rule:** long the lowest IBS and short the highest, close to next close, one day.
  - **Long-only:** the top baskets' long-only Sharpe is 1.26-2.00. These are the best of random baskets, so selection is in the number.
  - **P(up) after IBS below 0.2:** 0.54-0.61; IVV 0.566.
  - **Costs:** *"We have not factored in costs of commissions"*.
  - **Against us, Table 5:** open-to-open Sharpes -0.27 to 0.36 against 2.73-3.73 close to close. Holding longer than a day: drop in performance, *"does not seem to have an effect beyond horizons of one day"*. Multi-day IBS: also worse.
- **Quantified Strategies:** grade B, sells paid Substack subscriptions, BLOG, rules and figures paywalled. https://quantifiedstrategies.substack.com/p/ibs-internal-bar-strength-trading-64c returned 404 when fetched directly; the search snippet says 2018 was a first negative year this century and a *"spectacular comeback in 2019 and 2020"*. Its IBS plus RSI post starts January 2000. **Figures UNVERIFIED.**
- **Peer-reviewed tests by Connors or Gayed:** I found none. Connors is a practitioner who sells; no Gayed IBS paper surfaced.
- **Evidence on IBS decay since 2013:**
  - One practitioner reads deterioration by 2015-16, short of his own 99% test.
  - One student preprint finds it still present close-to-close to 2019.
  - One vendor claims a return in 2019-20.
  - I verified **no independent test after 2020**. The honest word is unresolved.
- **Verdict at these costs:**
  - **Equities:** refuse as published, because the fill is the next open.
  - **Crypto:** CLAUDE.md records BTC-USD at 80 bps a side (160 round trip) on Kraken, which is several times the claimed next-day edge. Other crypto venues and registered figures are not covered here.
  - **Cheap measurement before closing it:** split the next-day return after IBS below 0.2 into close-to-open and open-to-close on our own daily equity cache. If the gain is overnight, it is closed. This is a proposal, not a result.

### NR7, NR4 and inside bar with a close entry
- **Crabel 1990, *Day Trading with Short Term Price Patterns and Opening Range Breakout*:** book, not opened. Secondary sources say very narrow days tend to be followed by wide ones, which is **a claim about range, not direction**.
- **Tests:** no peer-reviewed test found.
  - **Oxford Strategies blog, grade B:** a Crabel 2-bar pattern on 42 futures, seen as a snippet.
  - **Quantified Strategies NR7 on SPY:** long at close if today has the lowest range of the last 6, exit at a close above yesterday's high (rule from a search snippet, figures paywalled, UNVERIFIED).
  - **Bulkowski's Pattern Site:** 43% success on ETFs in bull markets for breakouts, a different entry.
  - **An Indian-market study:** seen as a snippet, different market.
- **Verdict:** no direction evidence. It also overlaps bollinger_squeeze and vcp, which are held.

### Keltner or ATR-channel break; Chandelier exit
- **CXO Advisory, grade B, paywalled service:** Bollinger within Keltner breakouts on SPY, 1993-2010. Breakout direction explains just 1% of subsequent trend variation, and the evidence does not support reliability. A squeeze variant, and no cost analysis.
- **Practitioner backtests:** one blog reports a 28% win rate; MoneyShow on SPY 2004-2013 finds both trend and fade "correct" depending on holding period. Both C.
- **Chester Keltner and LeBeau:** no test located. The Chandelier is an exit rule, and on a close-only execution would be a close-evaluated trailing exit rather than a stop.
- **Verdict:** a volatility-adjusted Donchian. Adds little to breakout, and has no independent evidence.

### Williams %R, true range expansion
- **Tests:** none found, peer-reviewed or otherwise useful. UNVERIFIED that none exists.
- **Structure:** %R over n bars is IBS generalised to n days (my observation). Pandey and Joshi found multi-day IBS weaker. It would share the hypothesis of rsi_reversion and stretch_reversion, so the Double 7s ground for refusal applies.

### 52-week high: close-based or range?
Treated under Q4. The denominator is the highest price over the year. The brief says it is close-based, and I could not open the paper to confirm whether George and Hwang use a daily high or a close: UNVERIFIED. A close-based version needs no range either way.

### Range-based volatility as a filter
- **Moreira and Muir 2017**, *JF* (ABSTRACT, SECONDARY): scale monthly returns by inverse prior-month realised variance. Large alphas. Scaling needs leverage, which this system cannot take.
- **Cederburg, O'Doherty, Wang and Yan 2020**, *JFE* 138(1), 95-117, grade A-, OPENED by keyword: https://www.lehigh.edu/~xuy219/research/COWY.pdf 103 strategies. *"do not systematically outperform"* in direct comparison, 53 positive against 50 negative differences. The out-of-sample market combination earns Sharpe 0.42 against 0.46 unmanaged.
- **Harvey, Hoyle, Korgaonkar, Rattray, Sargaison and Van Hemert 2018**, *JPM* 45(1), 14-33, grade A-, Man AHL authors (sells systematic funds), OPENED by keyword: https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf 60+ assets from 1926. Sharpe higher for *"risk assets (equities and credit)"*, so **not a claim about FX**. Mechanism: leverage effect, which *"effectively introduces some momentum"*. It charges 1 bp on equities. US equity Sharpe 0.40 to 0.48-0.51, not sensitive to estimator (SECONDARY). They test 5-minute realised volatility, and I saw no Parkinson or Garman-Klass.
- **Verdict:** evidence concerns scaling, not full or flat, and the better estimator adds little on the secondary reading. Range is not shown to beat close-to-close volatility here.

---

## Q3. Calendar

| Effect | Exact window as published | Long-only return per window | Sample end | Decay or contrary |
|---|---|---|---|---|
| Option expiration | Week of the third Friday. Quantpedia version: hold Monday to Friday, cash otherwise | 0.528% a week on large stocks (Quantpedia's figure, not checked against the paper). High-option-activity spreads 67.9 and 70.7 bps | 2008 for the main test; 2010 per Quantpedia | See below |
| Pre-FOMC | 2pm day before to 2pm announcement day | 49 bps. **Close-to-close 33 bps**, Sharpe 0.84. Close two days prior to 2pm: 54 bps, Sharpe about 1 | March 2011 | Kurov: *"essentially disappeared after 2015"*, to December 2019 |
| Half-month | Ariel's window, the last trading day of the prior month through about mid-month; exact count UNVERIFIED | Entire market advance in the first half, 1963-1981 (SECONDARY) | 1981 | McConnell and Xu locate it in 4 days around the turn of month, which is held |
| Halloween | Enter end of October, exit start of May, T-bill otherwise | Winter minus summer: 4.52% (t 9.69) global all time; 6.25% last 50 years | April 2011 (WP). **Published version's end UNVERIFIED** | Summers are not always poor; see below |
| Day of week | Various | None supportable | 2023 | Gone |
| Pre-holiday | The day before a closure | Ariel's figures UNVERIFIED | 1982-ish, UNVERIFIED | Gone for large firms 1987-1996 |

### Option expiration
- **Stivers and Sun 2013**, *JBF* 37(11), 4226-4240 (grade A-, ABSTRACT, https://econpapers.repec.org/RePEc:eee:jbfina:v:37:y:2013:i:11:p:4226-4240 ): S&P 100 stocks earn more in the third-Friday week than less option-active stocks and than their own other weeks. Fourth-Friday weeks modestly underperform. Proposed drivers: delta-hedge rebalancing and declining implied volatility. Details via https://quantpedia.com/strategies/option-expiration-week-effect (SECONDARY; 28 high O/S stocks, 1996-2008, both halves similar, Sharpe 0.61 by Quantpedia's own calculation, transaction costs not reported).
- **Ni, Pearson and Poteshman 2005**: **not found or opened.** Treat as UNVERIFIED. From memory it concerns stock pinning at expiration, which is not a weekly drift. Confirm before citing.
- **Contrary after 2008:**
  - CXO Advisory, S&P 500 January 1990 to February 2022: *"variability swamps the averages"*. Modest positive before expiration, negative during and after (BLOG, grade B, figures paywalled).
  - A market-timing article on Yahoo: since 2017, expiration weeks have underperformed, averaging 0.11% with fewer than half positive; triple-witching weeks since 2021 averaging -0.29%. Grade C, no test.
  - Quantified Strategies claims above-average returns, sample not stated. Grade B.
  - **I found no peer-reviewed test of the effect after 2010.** This is the main gap.
  - Index results may not carry the single-stock finding, and the reverse.
- **My arithmetic:** 12 windows × 12-24 bps = 1.4-2.9% a year, against 12 × 0.528% = 6.3% gross. It survives only at near the published size. Next-open exit adds the weekend and the following Monday's open, so the held window does not match.

### Pre-FOMC
- **Lucca and Moench 2015**, *JF* 70(1), 329-371, grade A, OPENED (NY Fed SR 512, https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr512.pdf ): *"increased 49 basis points in the 24 hours before scheduled FOMC announcements"*, September 1994 to March 2011. Calendar is public in advance.
- **Kurov, Wolfe and Gilbert 2021**, *FRL* 40 (grade A-, ABSTRACT, https://ideas.repec.org/a/eee/finlet/v40y2021ics1544612320315956.html ): extends to December 2019; *"essentially disappeared after 2015"*, with or without press conferences.
- **r-bloggers update**, SPY close-to-close, April 2011 to January 2015: +0.21% difference, 95% CI -0.25% to +0.69%, N = 31, which includes zero. Grade C.
- **Quantpedia:** the drift concentrates in high-uncertainty periods, so the disappearance may be time variation. Grade B, SECONDARY.
- **Fit to this system:** a 2pm exit is impossible. A next-open fill on T-1 and a next-open exit on T+1 includes the announcement itself. 8 trades a year × 12-24 bps = 1.0-1.9%. Eight a year is low power.

### Halloween
- **Bouman and Jacobsen 2002**, *AER*: 36 of 37 countries, 1970-1998. Via Zhang and Jacobsen and press, not opened.
- **Andrade, Chhaochharia and Fuerst 2013**, *FAJ* 69(4), 94-105 (grade A-, ABSTRACT): true out-of-sample on the same 37 markets, about 10 percentage points higher for November-April, 14 further years. **The title is "'Sell in May and Go Away' Just Won't Go Away"**, not the title the brief recalled.
- **Zhang and Jacobsen 2021**, *JIMF* 110, 102268 (grade A-, OPENED: WP "Everywhere and all the time", https://www.bnains.org/backtest/periode/The_Halloween_Indicator_everywhere_and_all_the_time_-_Ben_Jacobsen_%26_Cherry_Y._Zhang.pdf ): 108 markets, 55,425 monthly observations. **Decay evidence runs the other way:** the effect only became significant from the 1960s and has strengthened. Out-of-sample November 1998 to April 2011: higher return than buy-and-hold in 31 of 37. Published version: 62,962 observations.
- **Contrary:**
  - Maberly and Pierce 2004: two outlier months drive the US result (October 1987, August 1998), reported in the WP above.
  - The WP's own UK test says one country's sample is short of what it takes to detect monthly anomalies, and Lakonishok and Smidt ask for ninety years.
  - No explanation of the cause.
  - Manulife 2023: buy-and-hold beat sell-in-May over 50 years. Press only, grade C, not opened.
  - S&P 500 1970-2023: 6.5% against 1.6%, so the summer is positive (journalism, grade C). A flat summer gives up positive return, and the win is on risk more than on return.
  - **Dichtl and Drobetz 2015: not retrieved, findings UNVERIFIED.**
- **Fit:** costs are trivial, one round trip a year. **The problem is the opposite of cost: about one trade a year per instrument.** The estate's ruled floor of 30 trades (CLAUDE.md, evidence_sizing pointer) cannot be met quickly, and names are heavily correlated.

### Half-month
- **Ariel 1987**, *JFE* 18: not opened; a 1984 MIT WP version in press coverage. A later summary agrees on the first half and near-zero second half.
- **McConnell and Xu 2008**, *FAJ* 64(2) (grade A-, ABSTRACT, https://rpc.cfainstitute.org/research/financial-analysts-journal/2008/equity-returns-at-the-turn-of-the-month ): 1926-2005, 31 of 35 countries, last trading day through three days later.
- **Maberly and Waggoner 2000 (cited, not opened):** turn-of-month disappears after 1990 on S&P futures and spot. This contradicts McConnell and Xu and bears on the held rule, so flag it.
- **Verdict:** refuse. Same hypothesis as the held turn-of-month, adds no breadth.

### Day-of-week
- **Sullivan, Timmermann and White 2001**, *J. Econometrics* (grade A, ABSTRACT): 100 years of data, significant individually, not after accounting for the universe of rules.
- **Sproule and Gosselin 2023** (WP, MPRA 117001, abstract): S&P 500 2013-2023 no effect; Monday effect gone after 1987.
- **Verdict:** refuse.

### Pre-holiday
- **Ariel 1990**, *JF* 45 (ABSTRACT). **Vergin and McGinnis 1999**, *AFE* 9(5), 477-482 (grade A-, ABSTRACT): 1987-1996, *"have disappeared for large firms"*.
- **Lakonishok and Smidt 1988:** not retrieved, UNVERIFIED.
- **Verdict:** refuse. One-day edge, large names are what we trade, and the next-open fill loses part of the day.

---

## Q4. Cross-sectional rank as single-instrument membership

**Has a universe of about 100 with monthly rebalancing been studied?** For short-term reversal, yes, weekly: de Groot et al. For 12-1 momentum and the 52-week high, **I found no such study**. Large-universe results are the evidence, so a 100-name universe is an extrapolation.

**Point-in-time constituents.** Every rule below needs a point-in-time universe. A current list of 100 large names is survivorship-biased, and most strongly so for winners. The estate's cache may not have this; not checked.

### 12-1 momentum
- **Jegadeesh and Titman 1993**, *JF*: grade A, not opened. Figures UNVERIFIED here.
- **Israel and Moskowitz 2013**, *JFE* 108(2), 275-301 (grade A-, AQR-affiliated, ABSTRACT, https://www.aqr.com/library/journal-articles/the-role-of-shorting-firm-size-and-time-on-market-anomalies ): long positions supply *"half of momentum profits"*; momentum profits *"exhibit no reliable relation with size"*. Over 86 years of US data. **This is the best long-only figure I have, and it is a share of a long-short premium, not an absolute return.** How the paper benchmarks the long side is UNVERIFIED, since I saw only the abstract. A held top-third in a bull market is likely to be mostly beta (my inference).
- **Frazzini, Israel and Moskowitz** (AQR, sells these strategies, grade WP as read, OPENED by keyword, 2012 draft: https://conference.nber.org/conf_papers/f68262/f68262.pdf ): live trades, 1998-2011. UMD long-short costs 3.51% a year on 127% monthly turnover at 23 bps average impact. Reversal costs 6.75% on 305% turnover. Momentum survives at substantial size. Their cost is close to our round trip, and they trade at a scale with algorithms providing liquidity.
- **Contrary:**
  - Lesmond, Schill and Zhou 2004, *JFE* (ABSTRACT): the stocks with large momentum returns are those with high trading costs, with costs rarely below 1.5% per trade. Large caps escape most of it per later work (Korajczyk and Sadka 2004, snippet).
  - Novy-Marx and Velikov and post-publication decay: **not retrieved, UNVERIFIED**.
  - Momentum crash risk: not retrieved here, from memory only.

### George and Hwang 2004
- **Citation:** *JF* 59(5), 2145-2176. Grade A, not opened: scispace returned nothing readable. Summary (SECONDARY): long the top 30% closest to the 52-week high, short the bottom 30%, equal-weighted, all CRSP, about 0.45% a month. *"do not reverse in the long run"*.
- **Contrary:** Du 2008 finds reversal in 18 country indexes (snippet). Other replication in Australia and 18 of 20 markets (snippets). Long-only and net-of-cost figures UNVERIFIED. All-CRSP and equal-weighted is a smaller-cap result than our universe.

### de Groot, Huij and Zhou 2012
- **Citation:** *JBF* 36(2), 371-382 (grade A-, ABSTRACT). Abstract: *"30 to 50 basis points per week"* net. Large caps reduce cost.
- **Universe detail via Quantpedia (SECONDARY):** 1990-2009, 100 largest US: long the ten lowest prior-week, short ten highest, **29.0 bp a week** net long-short at Nomura cost estimates. 500 stocks: 10.6 bp. 1,500: -31.4 bp. Maximum drawdown listed -52.94%, with the page also saying "not stated". The authors' cost model assumes large trades.
- **Contrary:** no long-only split seen. A reversal long leg holds the week's losers. AQR's figures show reversal is the most costly of the anomalies, and a reviewer's summary says it is the one that does not scale. CXO's reading of the same study is more pessimistic than the abstract. **My arithmetic:** a weekly full turn costs 52 × 12-24 bps = 6.2-12.5% a year.
- **Overlap:** a held stretch_reversion and rsi_reversion on an own-series basis; the rank version is structurally different but same hypothesis family.

### Blitz, Huij, Lansdorp and Verbeek 2013
- **Citation:** *JFM* 16(3), 477-504 (grade A-, ABSTRACT; the EFMA PDF returned 503 twice). Robeco-affiliated (asset manager).
- **Result:** significant after costs, even large caps post-1990. WP figure via search snippets: more than 8% a year net, breakeven round trip about 0.56%. Published figure UNVERIFIED. Risk-adjusted *"twice as large"* as conventional reversal (Robeco summary).
- **Structure:** residuals on Fama-French factors. Exact formation window and leg split UNVERIFIED. Requires factor returns, which bars alone do not give.

### Heston and Sadka 2008
- **Citation:** *JFE* 87(2), 418-445 (grade A-, ABSTRACT). Stocks repeat in the same calendar month, out to about 20 annual lags, regardless of size or industry.
- **Keloharju, Linnainmaa and Nyberg:** NBER WP 20815, OPENED by keyword, https://www.nber.org/papers/w20815.pdf Published as *JF* 2016 "Return Seasonalities" (from memory, not checked). Long-short same-calendar-month earns about 13% a year, January 1963 to December 2011.
- **Contrary:** the strategy's variance is five times what idiosyncratic risk gives, so *"seasonalities"* are common-factor exposure and are not independent of the book. The paper records the view that seasonality may be *"difficult to trade and that may be fading away"* and argues otherwise. Long leg and net figures UNVERIFIED. Almost complete monthly turnover by design.

---

## What I refuse from this list, and why

| Candidate | Ground |
|---|---|
| Fix reversal and own-hours (1h) | About 2.5 bps a leg against a 12-20 bps round trip; authors say costs usually exceed it |
| Currency momentum, cross-sectional | Not one-pair; basically nil in developed currencies after costs; needs forwards |
| Evolved GP rules | Not a fixed rule; 0.15% net afterwards in the authors' own replication |
| IBS at a next-open fill | Open-to-open Sharpe about zero in the only direct measurement; see the measurement proposal |
| NR7, NR4, inside bar | Range forecast, no direction evidence; overlaps vcp and bollinger_squeeze |
| Keltner and ATR channel | Near-duplicate of breakout; no independent test |
| Williams %R | Same hypothesis as held reversion rules |
| Half-month | Near-duplicate of held turn of month |
| Day of week, pre-holiday | Gone by the studies above; large names first |

---

## Ranked shortlist

Ranking is my judgement of survival at the stated costs, not a measured result. Hold estimates are mine unless marked. **All ten could fail. None has a long-only, net-of-our-cost, post-2015 result that I could verify.**

**Family warning (R1 basis stated):** items 1 and 2 are correlated by George and Hwang's own abstract, and should count as one bet until measured. Items 5 and 8 are one reversal family.

1. **52-week-high rank membership.**
   - **Rule:** at each month's last close, compute C / max(close, 252 bars) for the universe. Hold while the name is in the top 30%. Fill next open.
   - **Defaults:** 252 and top 30% from George and Hwang (SECONDARY). Monthly decision chosen a priori for turnover, where the paper holds 6 months overlapping.
   - **Market:** US large equities, daily.
   - **Hold:** about 60-130 bars. Near-high names stay near.
   - **Range:** no.
   - **Fails because:** published long-short on all CRSP; on 100 large names in a long-only book it may be beta, and the universe list may carry survivorship.

2. **12-1 momentum rank membership.**
   - **Rule:** at month end, rank by return from t-12 to t-2 months. Hold while in the top 30%. Fill next open.
   - **Defaults:** window as in Frazzini et al.; 30% a priori to match item 1.
   - **Market:** US large equities, daily.
   - **Hold:** about 40-80 bars, inferred loosely from UMD turnover.
   - **Range:** no.
   - **Fails because:** long side is half of a long-short premium, and turnover costs bite more than item 1. Crash risk.

3. **Option-expiration week.**
   - **Rule:** at the close of the second Friday (the Friday before the week of the third Friday), go long; at the third Friday's close, exit. Both fill next open.
   - **Defaults:** Stivers and Sun's week; timing shifted by our fill.
   - **Market:** S&P 100 type names and possibly index ETFs, daily.
   - **Hold:** 5 bars, by construction.
   - **Range:** no.
   - **Fails because:** 1.4-2.9% a year of cost against about 6.3% gross, no peer-reviewed post-2010 test, and blog evidence since 2017 reads against it.

4. **Halloween window.**
   - **Rule:** long from the last close of October to the last close of April, flat otherwise.
   - **Defaults:** Bouman and Jacobsen; Zhang and Jacobsen.
   - **Market:** broad equity ETFs, daily.
   - **Hold:** about 125 bars, by construction.
   - **Range:** no.
   - **Fails because:** not cost. About one trade a year means it cannot reach an evidence floor soon, and it gives up positive summer returns, so the benefit is mainly in risk.

5. **Monthly residual reversal membership.**
   - **Rule:** at month end, rank last month's return net of 36-month factor betas. Hold while in the bottom decile.
   - **Defaults:** Blitz et al. structure. 36 months is from memory, UNVERIFIED; decile a priori.
   - **Market:** US large equities.
   - **Hold:** about 21-30 bars.
   - **Range:** no.
   - **Fails because:** needs factor series the rule layer may not have. A market-only residual would not be the published rule. Leg split is unknown.

6. **Same-calendar-month rank.**
   - **Rule:** at month end, rank each name's average return in next month's calendar month over up to 20 prior years. Hold while in the top decile.
   - **Defaults:** 20 lags from Heston and Sadka; decile a priori.
   - **Market:** US large equities.
   - **Hold:** about 21 bars. Mostly a full turn each month.
   - **Range:** no.
   - **Fails because:** 1.4-2.9% a year of cost before any long-leg figure I could verify; factor exposure; needs 20 years of history per name.

7. **Alexander large-filter rule, long-or-flat.**
   - **Rule:** on closes, go long when C has risen y% above its most recent low. Go flat when C has fallen y% from its most recent high.
   - **Defaults:** y = 5%, from the upper part of the Neely and Weller grid; 4, 5 and 10% are the sizes that held in NWU's Sweeney replication.
   - **Market:** FX, daily only. Not 1h or 4h: the published intraday results are gross, and turnover would be far higher.
   - **Hold:** tens of bars; few trades a year. Taylor's channel rule ran at 6 flips a year (NWU), and I have no filter figure.
   - **Range:** no.
   - **Fails because:** developed-currency evidence after 2000 is negative or absent, one side only, carry may not be earned, and y should scale with each pair's volatility, which the literature does not do. Similar in spirit to breakout, so test for breadth before adding.

8. **Weekly reversal in the 100 largest.**
   - **Rule:** at the weekly close, hold the ten lowest prior-week returns of the 100 largest. Fill next open.
   - **Defaults:** de Groot et al. via Quantpedia.
   - **Market:** US large equities.
   - **Hold:** about 5 bars.
   - **Range:** no.
   - **Fails because:** 6.2-12.5% a year if fully turned weekly, and the published net is long-short at institutional cost.

9. **Pre-FOMC hold.**
   - **Rule:** at the close two sessions before a scheduled announcement, go long. Exit at the announcement day's close. Both fill next open.
   - **Defaults:** Lucca and Moench's close-two-days-prior window, adapted to our fill.
   - **Market:** S&P 500 ETF, daily. Needs a dated public calendar.
   - **Hold:** 2 bars.
   - **Range:** no.
   - **Fails because:** *"essentially disappeared after 2015"*, 8 trades a year, 1.0-1.9% a year of cost, and the fill puts the announcement in the window.

10. **High-range flat filter** (the only item needing the range).
    - **Rule:** long the underlying unless 20-bar Parkinson volatility is above its own trailing 252-bar 80th percentile; then flat.
    - **Defaults:** all chosen a priori. No source supplies them.
    - **Market:** equity ETFs, daily; a candidate overlay on held rules rather than a rule.
    - **Hold:** tens of bars.
    - **Range:** yes.
    - **Fails because:** the evidence is for scaling, not flat; Cederburg finds no systematic gain, 0.42 against 0.46 on the market; nothing shows range beats close volatility.

---

## Could not verify

- Any long-only split for FX rules; Menkhoff leg returns.
- Pagonidis's paper itself (host error); George and Hwang's tables and whether their high is a close; Jegadeesh and Titman's figures.
- Ni, Pearson and Poteshman 2005; Lakonishok and Smidt 1988; Dichtl and Drobetz 2015; Novy-Marx and Velikov; momentum post-publication decay.
- Blitz published net figure, formation and leg split. de Groot long-only.
- Hsu et al. first-hand (403; all figures via CXO). Schulmeister's PDFs (404).
- Any IBS test after 2020; any peer-reviewed option-expiration test after 2010.
- The end year of Zhang and Jacobsen's published sample; Ariel's exact window.
- Whether a 100-name monthly universe has been studied for momentum or the 52-week high.
- Interest treatment on a held spot FX balance in this estate.
