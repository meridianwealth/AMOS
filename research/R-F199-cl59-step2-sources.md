# CL-59 step 2: graded sources on what makes a reserved replay window "unseen"

Compiled 2026-11-17 by a research sub-agent of session A1, then read and committed by A1 as CL-59 step 2 (F199). Every quote below was copied from text
extracted with pdftotext from the PDF named at its URL, read in this session. No quote comes
from memory. Line breaks and hyphenation from the PDF layout are joined. Where the
extraction lost characters, the note says so.

Grades: A = peer-reviewed and replicated; B = practitioner-measured, self-published by a
seller (seller named); C = marketing or anecdote; E = worth pre-registering as an experiment.
"Replicated" is graded on whether the paper's finding has been re-examined in the
literature. That status is from general knowledge and was NOT re-verified by reading
replications this session. Treat the A grades as "peer-reviewed; replication not re-checked here".

## Sources

| # | Source | Read | Grade |
|---|---|---|---|
| S1 | Lo & MacKinlay, "Data-Snooping Biases in Tests of Financial Asset Pricing Models", NBER WP 3001 (June 1989); published RFS 3(3), 1990. https://www.nber.org/papers/w3001.pdf | full text, the **NBER working-paper** version, not the journal version | A |
| S2 | Sullivan, Timmermann & White, "Data-Snooping, Technical Trading Rule Performance, and the Bootstrap", J. Finance 54(5), 1999. https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Sullivan_Timmermann_White.pdf | full text, journal version (course-hosted copy) | A. Interest note: the paper thanks NeuralNet R&D Associates "for making available its proprietary ~patent pending! Reality Check software algorithms", i.e. a co-author's method was a commercial product |
| S3 | McLean & Pontiff, "Does Academic Research Destroy Stock Return Predictability?", J. Finance 71(1), 2016. https://www.gwern.net/doc/economics/2016-mclean.pdf | full text, journal version | A |
| S4 | Harvey, Liu & Zhu, "...and the Cross-Section of Expected Returns", NBER WP 20592 (Oct 2014); published RFS 2016. https://www.nber.org/system/files/working_papers/w20592/w20592.pdf | full text, the **NBER working-paper** version | A |
| S5 | Arnott, Harvey & Markowitz, "A Backtesting Protocol in the Era of Machine Learning", SSRN 3275654 (Oct 2018); published J. Financial Data Science 1(1), 2019. https://www.smallake.kr/wp-content/uploads/2023/04/SSRN-id3275654.pdf (SSRN itself returned 403) | full text, the **SSRN working-paper** version (Oct 29, 2018), third-party hosted | B. Peer-reviewed in a practitioner journal, but it is a protocol argued from experience, not a measurement, and not replicable as such. First author's firm, Research Affiliates, sells index and smart-beta strategy licensing |
| S6 | Gelman & Loken, "The garden of forking paths..." (unpublished, 14 Nov 2013). http://www.stat.columbia.edu/~gelman/research/unpublished/p_hacking.pdf | full text | C. An argument made through worked examples (anecdote in the grading sense). Not peer-reviewed in this form. The authors sell nothing |
| S7 | Croushore & Stark, "A real-time data set for macroeconomists", J. Econometrics 105, 2001. https://bfi.uchicago.edu/wp-content/uploads/1.pdf | the hosted copy reports 10 PDF pages; read the abstract and the introduction (pp. 111-112) | A |
| S8 | Inoue & Kilian, "In-Sample or Out-of-Sample Tests of Predictability: Which One Should We Use?", ECB WP 195 (Nov 2002); published Econometric Reviews 23(4), 2005. https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp195.pdf | full text, the **ECB working-paper** version. The PDF's font is character-shifted; I decoded it by a fixed offset. In the decoded non-technical summary, hyphens and full stops were lost: "insample" is in-sample and "outofsample" is out-of-sample. I restored those characters in the quotes below, and nothing else | A (asymptotic theory, peer-reviewed) |

## B1a: two clocks. Is a "look" dated by when it happened, or by which observations it used?

The real-time-data literature dates an information set by the **calendar date on which it
existed**. It then records **which observations** that set contained as a separate attribute
of the same vintage. It keeps both clocks and never substitutes one for the other.

- S7 (Croushore & Stark 2001, p. 111-112): "We call the information set available at a
  particular date a "vintage", and we call the collection of such vintages a "real-time data
  set"."
- S7: "For each vintage date, the observations are identical to those one would have seen in
  published sources at that time. For example, if you want to know what the data looked like
  on August 15, 1968, just pull down the data set from our web site and look at the vintage
  for August 1968, and you will find the relevant data--a time series for each variable from
  the first quarter of 1947 to the second quarter of 1968."
  The vintage is dated August 1968, a wall date. The last observation it holds is 1968Q2, a
  data date. Both are kept.
- S7: "since the critical element for economic research is the timing of the data (was it
  released during the second week of February or the third?), we were very careful to
  include in each vintage only the observations we knew were available at the time."
- S7, on why this matters: "since the analysis of the new forecasts is often based on the
  final, revised data, rather than the data that were available to economic agents who were
  making forecasts in real time, the results of such exercises may be misleading."

The data-snooping literature dates the **decision** (fixing the hypothesis) by wall clock. It
counts as clean only the observations that **came into existence after** that decision:

- S1 (Lo & MacKinlay, NBER WP, Section 4 empirical example): "A procedure that is free from such biases is to decide
  today that size is an interesting characteristic, collect ten years of new data, and then
  perform tests on size-sorted portfolios from this fresh sample."
- S4 (Harvey, Liu & Zhu, fn 10): "A real out-of-sample test needs data in the future."

**Reading for B1a.** No source dates a look by the last bar it read. The objects the sources
compare are (i) the wall date the hypothesis or family was fixed and (ii) the date each
observation became available, which for an unrevised price bar is its own market time. That
comparison is coherent. Comparing a wall-clock *reservation* date with a data-dated *look* is
not a comparison any source makes. In S7's terms, a look has a vintage date and an
observation span, and contamination is about whether the span was **available** before the
fix. That is a fact about the bar's market time against the fix's wall time. It does not
depend on when the replay ran. (This is my inference from S1, S4 and S7, not a quote.)

## B1b: selection at the level of the family, across many instruments and many people

- S1 (Lo & MacKinlay): "it is considerably more difficult to correct for the effects of
  specification searches in practice since such searches often consist of sequences of
  empirical studies undertaken by many individuals." It quotes Merton (1987): "Is it
  reasonable to use the standard t-statistic as a valid measure of significance when the test
  is conducted on the same data used by many earlier studies whose results influenced the
  choice of theory to be tested?"
- S1, on magnitude: "Even when the sorting characteristic is only marginally correlated with
  individual security statistics, 5 percent tests based on sorted portfolio returns may reject
  with probability one under the null hypothesis." Also: "Our results show that using prior
  information only marginally correlated with statistics of interest can distort inferences
  dramatically."
- S1, on intent: "our usage neither implies nor infers any sort of intentional
  misrepresentation or dishonesty. That prior empirical research may influence the way current
  investigations are conducted is often unavoidable and this very fact results in what we have
  called data-snooping."
- S2 (Sullivan, Timmermann & White, p. 1648): "Data-snooping occurs when a given set of data is
  used more than once for purposes of inference or model selection." And: "Data-snooping need
  not be the consequence of a particular researcher's efforts. It can result from a subtle
  survivorship bias operating on the entire universe of technical trading rules that have been
  considered historically."
- S2 (p. 1649): "The effects of such data-snooping, operating over time and across many
  investors and researchers, can only be quantified provided that one considers the
  performance of the best trading rule in the context of the full universe of trading rules
  from which this rule conceivably is chosen." Their universe held 7,846 parameterizations
  (Section III).
- S4 (Harvey, Liu & Zhu, abstract): "Given this extensive data mining, it does not make any
  economic or statistical sense to use the usual significance criteria for a newly discovered
  factor, e.g., a t-ratio greater than 2.0." The fix they propose is "a newly discovered factor
  needs to clear a much higher hurdle, with a t-ratio greater than 3.0."
- S6 (Gelman & Loken): "Researcher degrees of freedom can lead to a multiple comparisons
  problem, even in settings where researchers perform only a single analysis on their data."
  Also, the case they focus on: "computing a single test based on the data, but in an
  environment where a different test would have been performed given different data".
- S5 (Arnott, Harvey & Markowitz), on correlation across settings: "a data-mined (and
  potentially fake) anomaly that works in the US market over a certain sample, may also work
  in Canada or the United Kingdom over the same time span, given the correlation between these
  markets."

**Reading for B1b.** Every source places the selection at the level of the **search**: the
universe of rules, the specification, the literature. None places it at a single test cell.
S2's correction is defined over the whole universe the rule was drawn from. S5 warns that
moving to a correlated market over the same span is not independent evidence. A per-cell
admissibility label cannot see a family chosen by looking across all instruments. S1's
induced-ordering result says even a weak link between the selection signal and the test
statistic is enough to destroy nominal size.

## B2b: a reserved boundary in the records does not hide the data from the researchers

- S5 (Arnott, Harvey & Markowitz, Category #4 "Cross-Validation", item (a) "Acknowledge out of
  sample is not really out of sample."): "Researchers have lived through the hold-out sample
  and thus understand the history, are knowledgeable about when markets rose and fell, and
  associate leading variables with past experience. As such, no true out-of-sample data
  exists; the only true out of sample is the live trading experience."
- S5, same item, on freshly uncovered data: "But beware. Although these data were not
  previously available, well-informed researchers are aware of how history unfolded and how
  macroeconomic events were correlated with market movements. For those well versed on the
  history of markets, these data are in sample in their own experience and in shaping their own
  prior hypotheses."
- S5, item (b) "Understand iterated out of sample is not out of sample.": "The researcher
  modifies the initial model so it then works both in sample and out of sample. This is no
  longer an out-of-sample test. It is overfitting." This bears directly on families widened
  after passes were seen.
- S5, checklist item 4(b): "Are steps in place to eliminate the risk of out-of-sample
  "iterations" (i.e., an in-sample model that is later modified to fit out-of-sample data)?"
- S4 (Harvey, Liu & Zhu, fn 10): "To make real time assessment in the out-of-sample approach,
  it is common to hold out some data. However, this is not genuine out-of-sample testing as all
  the data are observable to researchers."
- S2 (p. 1650): "the chosen model is likely to be data-dependent and a genuinely meaningful
  out-of-sample experiment is difficult to carry out."
- S6 (Gelman & Loken): "it would be close to meaningless to consider preregistration for data
  with which we are already so familiar."

**Reading for B2b.** Four independent sources (S2, S4, S5, S6) say that a hold-out reserved
within data the researchers can observe is not out-of-sample. S5 adds that iterating the
model after seeing the hold-out converts it to in-sample. The reserved last 25% of each
history, viewed by the family designers, is in-sample by this standard. Its position in the
record order does not change that.

## B3a: the honest unseen span is the data that arrived after the family was fixed

- S1 (Lo & MacKinlay): "decide today ... collect ten years of new data, and then perform tests
  ... from this fresh sample." S2 (Section V): "Lo and MacKinlay ~1990! recommend just
  such a 10-year out-of-sample experiment as a way of purging the effects of data-snooping
  biases from the analysis."
- S2 (Section V): "The data used in the study by BLL finish in 1986. This leaves us with a
  10-year postsample period in which a genuine out-of-sample performance experiment can be
  conducted." Finding (p. 1649): "The probability that the best-performing trading rule did not
  outperform the benchmark during this period is nearly 12 percent, suggesting that, at
  conventional levels of significance, there is scant evidence that technical trading rules
  were of any economic value during the period 1987-1996." In-sample, by contrast: "certain
  trading rules did indeed outperform the benchmark, even after adjustment is made for
  data-snooping." This is the closest analogue to our case: technical rules, one long price
  history, and a post-design span.
- S3 (McLean & Pontiff, abstract): "Portfolio returns are 26% lower out-of-sample and 58% lower
  post-publication. The out-of-sample decline is an upper bound estimate of data mining
  effects." On the date that splits the samples (Section II): "The end of the original sample
  provides a clear demarcation for estimating statistical bias. The publication date, in
  contrast, provides only a proxy for when market participants learn about a predictor."
  97 predictors from 79 studies.
- S4 (Harvey, Liu & Zhu): out-of-sample "has one important drawback: it cannot be used in real
  time. In contrast to many tests in the physical sciences, we often need years of data to do
  an out-of-sample test."

**Reading for B3a.** The sources that evaluate a genuinely post-design span (S2, S3) both find
material decay: from significant to "scant evidence" (S2), and an average decline of 26% that
S3 treats as an upper bound on the statistical bias. S1, S2 and S4 all treat the post-design
span as **years**, ten in S1 and S2. A span measured from family-fix dates of 2026-08-25 to
11-06 is months. S4's own conclusion is that a span this short cannot carry the inference.

## Where the sources disagree

1. **Is out-of-sample evidence more reliable at all?** S8 (Inoue & Kilian) argues no. From the
   abstract: "Our analysis shows that neither data mining nor parameter instability is a
   plausible explanation of the observed tendency of in-sample tests to reject the no
   predictability null more often than out-of-sample tests. We provide an alternative
   explanation based on the higher power of in-sample tests of predictability. We conclude that
   results of in-sample tests of predictability will typically be more credible than results of
   out-of-sample tests." The extraction dropped some glyphs here: "u" and "fi" were missing in
   "plausible", "conclude", "results" and "out", and I restored them. From the summary: "Any
   out-of-sample analysis based on sample-splitting involves a loss of information and hence
   lower power in small samples." And: "We show that there is no presumption that data mining
   renders in-sample tests of predictability less reliable than out-of-sample tests ... both
   tests will be accurate asymptotically under the null hypothesis of no predictability
   provided appropriate data-mining robust critical values are used." This directly opposes
   relying on a short post-fix span (B3a). It also supports S2's and S4's alternative of
   correcting the whole search (Reality Check, multiple-testing hurdles) rather than demanding
   untouched data.
2. **Out-of-sample versus multiple-testing correction.** S4 prefers the multiple-testing
   framework "because it yields immediate guidance on whether a discovered factor is real". It
   calls out-of-sample "the cleanest way to rule out spurious factors" only "When feasible". S1
   and S2 instead treat the ten-year fresh sample as the bias-free procedure. All three agree a
   holdout within observed data is not clean. They differ on what to do when fresh data are
   short.
3. **Is snooping necessarily a bias?** S1 hedges: "it is not at all apparent that this
   phenomenon necessarily imparts a "bias" in the sense that it affects inferences in an
   undesirable way. After all, one purpose of the public dissemination of scientific discovery
   is to add to a store of common knowledge on which future research may build." S6 likewise:
   "we do not want demands of statistical purity to strait-jacket our science. The most valuable
   statistical analyses often arise only after an iterative process involving the data".
4. **How clean is a post-design span?** S5 says even data never seen before is "in sample in
   their own experience". On that view, a post-fix span on a market the designers follow live
   is not wholly clean either, and "the only true out of sample is the live trading
   experience." S1 and S2 treat post-decision data as clean ("a perfectly valid test", S1, under
   its maintained assumption (A)). S3 shows the size of the gap. Decay is real but not to zero:
   "We can reject the hypothesis that return predictability disappears entirely" (S3, p. 7). So
   a contaminated window overstates a strategy rather than inventing it outright, on S3's
   average.

## E: worth pre-registering

- **E1 (from S3's design).** Per family, compare the replay's mean return in the reserved
  window, which was seen at design, with the window after the family was fixed. Pre-register
  the decay statistic and the bar, as S3 does with the post-sample dummy. The test is whether
  our families show S3-scale decay (~26%). Caution from S8: the post-fix span is short, so
  low power must be stated before running, not read after.
- **E2 (from S2).** Apply a universe-level Reality Check or SPA over the whole family grid
  across all instruments, as the family-level answer to B1b. The repository already has
  `research/hansen_spa.py`. The test is whether the per-cell ADMISSIBLE label and the
  universe-level correction disagree, and on how many cells.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Lo & MacKinlay, "Data-Snooping Biases in Tests of Financial Asset Pricing Models", NBER WP 3001 (June 1989); published RFS 3(3), 1990. https://www.nber.org/papers/w3001.pdf (line 18) |
| A | McLean & Pontiff, "Does Academic Research Destroy Stock Return Predictability?", J. Finance 71(1), 2016. https://www.gwern.net/doc/economics/2016-mclean.pdf (line 20) |
| A | Harvey, Liu & Zhu, "...and the Cross-Section of Expected Returns", NBER WP 20592 (Oct 2014); published RFS 2016. https://www.nber.org/system/files/working_papers/w20592/w20592.pdf (line 21) |
| A | Croushore & Stark, "A real-time data set for macroeconomists", J. Econometrics 105, 2001. https://bfi.uchicago.edu/wp-content/uploads/1.pdf (line 24) |
| A | Inoue & Kilian, "In-Sample or Out-of-Sample Tests of Predictability: Which One Should We Use?", ECB WP 195 (Nov 2002); published Econometric Reviews 23(4), 2005. https://www.ecb.europa.eu/pub/pdf/scpw (line 25) |
