# CL-485 literature: Wilder's RSI versus Cutler's RSI (2026-11-02)

Grades: A = primary source or peer-reviewed paper; B = vendor documentation or a practitioner book quoted exactly; C = forum, blog or unattributed; E = a priori reasoning.

## 1. Wilder's formula, how it is seeded, and how much history it needs

- **F1 (B).** StockCharts ChartSchool, "Relative Strength Index (RSI)". https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/relative-strength-index-rsi
  - Seeding: "First Average Gain = Sum of Gains over the past 14 periods / 14."
  - Smoothing: "Average Gain = [(previous Average Gain) x 13 + current Gain] / 14."
  - History needed: "SharpCharts uses at least 250 data points before the starting date of any chart" and "A formula will need at least 250 data points to replicate our RSI numbers."
- **F2 (C, quoting the primary).** Wikipedia, "Relative strength index". https://en.wikipedia.org/wiki/Relative_strength_index
  - Gives Wilder's own update as "newval = (prevval * (n - 1) + newdata) / n" and calls it "the exponentially smoothed moving average with α = 1 / n" (the SMMA).
  - Says the average should be "initialized with a simple moving average using the first n values".
  - I did not read Wilder's 1978 book directly. No A-grade quote is available here.
- **F3 (B).** TC2000 help, "RSI & Wilder's RSI". https://help.tc2000.com/m/69445/l/755871-rsi-wilder-s-rsi
  - "In RSI, RS uses a simple average of the up and down closes. In Wilder's RSI, RS uses Wilder's smoothing which is a different form of exponential averaging."
  - **Material point:** a major vendor ships both forms, and its plain "RSI" is Cutler's form.
- **F4 (C).** TradingView: `ta.rsi` is built on `ta.rma`, Wilder's average with alpha = 1/length. This comes from third-party pages, e.g. https://pineify.app/pine-script/reference/ta/rma. The official reference page would not render, so this is not confirmed at B.
- **F5 (E, arithmetic).** After k further bars, the seed's weight is ((n-1)/n)^k. Bars until that weight falls below a threshold:

  | Period | Seed weight below 1% | Seed weight below 0.1% |
  |---|---|---|
  | n = 14 | about 62 bars | about 90 bars |
  | n = 2 | about 7 bars | about 10 bars |

  - So the start-point sensitivity is real at n = 14, which is why vendors warm up on 250 bars. At n = 2 it is negligible after a few dozen bars.
  - **The bigger difference at n = 2 is memory, not seeding.** Wilder's RSI(2) weights past changes 1/2, 1/4, 1/8 and so on. Cutler's RSI(2) sees exactly two changes, so the two forms give materially different readings, and a different set of threshold crossings at 5/10/90/95, at n = 2.

## 2. Cutler's RSI

- **F6 (C).** Wikipedia (same URL as F2).
  - Cutler found "the value of Wilder's RSI depended upon where in the data file his calculations started", and called this "Data Length Dependency".
  - Formula: RS = SMA(U,n) / SMA(D,n).
  - It "is not data length dependent" and "generally comes out slightly different" from Wilder's.
  - The only cited source is Aspen Graphics' "Cutler's RSI" page (aspenres.com/Documents/AspenGraphics4.0/CutlersRSI.htm). That page is unreachable (TLS failure), and the archive copy is blocked for this tool.
  - **Cutler's first name, publication and date were not found anywhere.** The best available source is C grade.

## 3. Published comparisons, and which form the RSI papers used

- **F7 (finding).** No published comparison of Wilder's and Cutler's RSI on signal quality or trading performance was found, academic or practitioner. The searches returned only TradingView scripts and forums, which say the values are "similar" (C).
- **F8 (A).** Chong, Ng & Liew (2014), "Revisiting the Performance of MACD and RSI Oscillators", MPRA No. 54149. https://mpra.ub.uni-muenchen.de/54149/
  - Eq. (2) defines RSI as 100 × (the sum of up-moves over the last N bars) / (the sum of absolute moves over the last N bars). **That is a simple-sum form, i.e. Cutler's, not Wilder's.**
  - Finds "the MACD(12,26,0) and RSI(21,50) rules consistently generate significant abnormal returns" on the Milan and TSX indices, and RSI(14,30/70) profitable on the Dow, "sustainable in the presence of a 1% round-trip transaction cost".
  - Builds on Chong & Ng (2008), *Applied Economics Letters* 15(14):1111-1114: on FT30, 1935-1994, RSI and MACD beat buy-and-hold "in most cases" (abstract only, A). Its formula was not seen; it is presumably the same as the 2014 paper's (E).
- **F9 (A, abstract only).** Wong, Manzur & Chew (2003), *Applied Financial Economics* 13(7):543-551. https://ideas.repec.org/a/taf/apfiec/v13y2003i7p543-551.html
  - Singapore: RSI and moving-average rules "generate significantly positive returns".
  - The full text was not accessible, so **which RSI form it used is unknown**.
- Brock, Lakonishok & LeBaron (1992) tested moving-average and trading-range-breakout rules, not RSI.

## 4. Connors and Alvarez

- **F10 (A, primary for Connors Research).** Connors, Alvarez & Radtke, *An Introduction to ConnorsRSI*, Connors Research (2012). PDF: https://c.mql5.com/forextsd/forum/119/connorsrsi-pullbacks-guidebook.pdf
  - "Two of the three components utilize the Relative Strength Index (RSI) calculations developed by Welles Wilder."
  - After the RSI(14) formula (shown as an image): "If we wanted to compute RSI for a different number of periods (N), then we would replace 14 in the formula above with N, and replace 13 with N-1."
  - **The "13 → N-1" term is Wilder's recursive smoothing**, so ConnorsRSI states Wilder's form for RSI(3) and for the streak RSI(2). The guide states no seeding or history requirement.
- **F11 (C).** *Short Term Trading Strategies That Work* (2008) was not read directly. Secondary pages say RSI(2) is "Wilder's RSI with a two-period lookback" (https://www.luxalgo.com/library/concept/rsi-2.md) and that a simple-average platform "won't match" (https://therighttrader.com/learn/indicators/connors-rsi).
  - **Not confirmed at A or B for the 2008 book or *How Markets Really Work*.** The 2012 Connors Research text (F10) is the closest primary source.

## 5. Sources against the choice mattering, or against RSI(2)'s edge persisting

- **F12 (A).** McLean & Pontiff (2016), *Journal of Finance* 71(1). https://www.gwern.net/doc/economics/2016-mclean.pdf
  - "Portfolio returns are 26% lower out-of-sample and 58% lower post-publication ... We estimate a 32% (58%–26%) lower return from publication-informed trading."
  - The sample is cross-sectional predictors, not technical rules, so applying it to RSI(2) is an inference (E).
- **F13 (C).** Michael Harris, "Are Trading Strategies Based on the RSI2 Random?", Price Action Lab, 29 Aug 2018. https://www.priceactionlab.com/Blog/?p=37532
  - On GLD: "the strategy has negative performance for all combinations of values for OS from 5 to 40 and for OB from 50 to 95 after 2014".
  - No RSI formula is stated.
- **F14 (C).** CXO Advisory, an out-of-sample test of 2-day RSI rules on SPY over 2007-09: few trades, "mixed" results, likely data-snooped in sample. https://www.cxoadvisory.com/technical-trading/out-of-sample-tests-of-bullish-regime-2-day-rsi-signals
- **F15 (C).** Forum claims say the two forms "matched in nearly all cases", i.e. the choice is immaterial. These are anecdotal and do not say which period n was used (https://www.mql5.com/en/forum/178733/4385117). This contradicts F5's reasoning at n = 2.

## Bottom line

- Wilder's smoothing is the documented standard (B), and Connors Research specifies it for ConnorsRSI's RSI components (A).
- Cutler's form exists only at C grade.
- At least one peer-reviewed profitability line (Chong et al.) used Cutler's simple-sum form (A).
- No head-to-head comparison exists.
- At n = 2 the two forms differ in memory, not just in seeding (E). Any choice made for CL-485 rests on our own measurement.
