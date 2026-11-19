# R-CL814-1 — the first tradable price for passes judged before R-CL476-1

F03-DATA-GATE-GATES-NOTHING, row CL-814, part (h) of the row (the T2 gate's
letter (h) went to the measured spread, f9ea175a). Session A2, worktree wt-A2,
2026-11-19. Four steps, one commit each (amos-assistant, 2026-11-19).

**Four-step: step 1 of 4**

## The question

Addendum 665 (2026-10-09), RULED *"yes"*: *"a strategy that passes at the
decision price but fails at the first price we could really have traded is
never passed on bars and never refused for it. It WAITS on finer data"*.

R-CL476-1 (addendum 1019, 2026-11-02), as `research/fill_convention.py` carries
it: *"The creation judge prices each decision at the fill its VENUE can give ...
New judgements only."*

Every admitted strategy was judged before R-CL476-1. 48 of 48 pool pass rows
carry no `fill_convention` plan (`scripts/measure_cl814_t2_data_gate.py`,
f9ea175a). The question for Hussain: do the legacy passes owe the first
tradable price before T2?

## STEP 1 — each option broken ALONE on the stores

Stores read (live tree, 2026-11-19):
* the forward pool, `data/tester/registry.jsonl`: 49 strategies;
* T2 status: 47 HOLDING_AT_T1 and 2 VOID; none has passed T2;
* CL-476's own live leg, `artifacts/mc_cl476_fill_convention/run.json`
  (`live_leg`, state RAN, 2026-11-02): every non-hold single-rule strategy
  frozen at T0, replayed under each convention its series can price, with
  `fill_convention.sensitivity`'s word.

**The pool, measured by kind:**

| Kind | n | CL-476 live leg word |
|---|---|---|
| buy_and_hold | 35 | not measured (the live leg skips buy-and-hold by design) |
| single rule | 13 | ROBUST (the worst executable convention moves the holdout Sharpe by less than 1 standard error) |
| single rule | 1 | SENSITIVE: **S-BG-7900**, *"moves the holdout Sharpe -6.25 standard errors"*, which is **VOID by ruling** (addendum 665 section 1) and out of the forward book |

**Options, each broken alone:**

* **O1, status quo:** R-CL476-1's "new judgements only", so legacy passes reach
  T2 without the first-tradable check.
  * On today's stores it lets through **no** strategy that the measurement flags:
    the one SENSITIVE pass is already void.
  * **Breaks on:** (i) it rests on a measurement 17 days old that nothing
    re-reads, so a re-cached series or a new legacy admission is unchecked;
    (ii) addendum 665's wording is "never passed on bars", and under O1 that
    wording binds only new judgements by default, never by a ruling. Today that
    is an R4(a) contradiction in scope between two rulings.
* **O2, hold every legacy pass at T2 until it is re-judged at its executable
  fill.**
  * **Breaks on:** no route re-judges a legacy pass.
    `fill_convention.bound_rejudges_due` covers only rows priced under the
    declared bound, so all 48 would be held with no way out.
  * That includes the 13 the store already measured ROBUST, and the 35
    buy-and-hold strategies, for which a decision-to-fill delay is a single
    entry, not a per-trade convention.
  * A hold that cannot lift is a refusal, which addendum 665 says (h) is not
    (*"never refused for it"*).
* **O3, hold only what the store says moves:** at T2, a legacy single-rule pass
  whose `sensitivity` word is SENSITIVE or UNMEASURED waits, reading WAITS ON
  FINER DATA. A ROBUST pass and a buy-and-hold proceed.
  * Today it holds **none** (13 ROBUST; the SENSITIVE one is void).
  * **Breaks on:** (i) SENSITIVE (a 1-standard-error move in Sharpe) is not
    the ruled criterion (a pass that FAILS at the first tradable price). The
    two can disagree, one way or the other, so a ROBUST pass could still flip
    from pass to fail near the bar. (ii) Its reading is 17 days old and has
    no re-read route.

**What step 1 settles:** on the stores as they stand, **the choice moves no
strategy**: O1 and O3 hold none and O2 holds 48. What the options differ on is
the FUTURE pass and the stale measurement. Step 3 refines on that, and step 2
reads the sources on what "the first tradable price" is owed.

Own measurement: derived from data, the three stores named above. This step runs
no simulation; it owes one at step 4.

**Four-step: step 2 of 4**

## STEP 2 — graded sources, full text, at each break

Read 2026-11-19 by a research leg (session A2's `research-leg` agent). Every
source below was read in FULL TEXT at the URL named. Dwork et al. was read to
the first 100k of 152k characters, and only text from that part is quoted.
The scale is addendum 411's: A = peer-reviewed and replicated, B = a
practitioner selling something (named), C = anecdote, E = worth
pre-registering. Two earlier notes cited source 1 from its abstract only
(`research/R-CL476-fill-convention.md` and
`research/R-CL479-equity-order-session.md`). It is read here in full and is
NOT carried over from them.

| # | Source (URL read) | Grade | Finding, verbatim, and where | Scope: what it does NOT cover |
|---|---|---|---|---|
| 1 | Lou, Polk & Skouras (2019), "A tug of war: overnight versus intraday expected returns", JFE 134:192-213. personal.lse.ac.uk/polk/research/TugOfWar.pdf | A (peer-reviewed; replicated in the paper on 9 non-US markets and on pre-1962 US data) | *"profits are either earned entirely overnight (for reversal and a variety of momentum strategies) or entirely intraday"* (abstract, p.192). Tables 2-3: momentum CAPM alpha 0.98%/month overnight vs -0.02% intraday; short-term reversal +0.93% overnight vs -1.05% intraday; time-series momentum on 22 index futures 1.40% overnight vs -0.10% intraday. The market itself (CRSP) splits 0.55% overnight vs 0.38% intraday (p.199). | US stocks 1993-2013, monthly value-weight long-short portfolios. Its "open" is the first-half-hour VWAP, not the opening print. It covers no single-asset daily rule, no buy-and-hold book, and no crypto (which trades 24/7 with no overnight gap; any crypto reading is inference). |
| 2 | Bajgrowicz & Scaillet (2012), "Technical trading revisited", JFE 106:473-491. bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Bajgrowicz_Scaillet.pdf | A | *"even in-sample, the performance is completely offset by the introduction of low transaction costs"* (abstract). 7,846 daily rules on the DJIA, 1897-2011: the in-sample edge is gone at one-way costs of 16/35/70 bps (Table 2), and the out-of-sample edge at under 5-35 bps (Table 5). | It prices close to close (s_{k,t-1}·y_t, §3.2), which is OUR legacy convention, and does NOT test an execution lag. It shows that daily rules are fragile to small frictions, not to fill timing. One index; no ETFs or crypto. |
| 3 | Board of Governors / OCC / FDIC, SR 26-2 (17 Apr 2026), which *"supersedes and replaces SR letter 11-7"* (cover letter, p.1). federalreserve.gov/supervisionreg/srletters/SR2602.pdf | Regulator guidance, outside A-C: authoritative, but not evidence. By its own text it *"does not set forth enforceable standards"* (p.2). | *"The timing, nature, and frequency of validation activities vary based on model purpose, model methodology, frequency and scope of model changes"* (§V, p.7). *"A model that no longer performs as expected may warrant overlays, adjustment, or redevelopment"* (p.9). Use before validation may need *"placing limits on model use or more closely monitoring its performance"* (p.8). | Banks over $30bn. Its definition of "model" EXCLUDES *"deterministic rule-based processes ... where there are no statistical, economic, or financial theories underpinning"* them (p.3). It says nothing explicit on grandfathering after a standard changes, so it is an ANALOGY here. SR 11-7 itself was not reachable (404) and is not quoted. |
| 4 | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth, "Generalization in adaptive data analysis and holdout reuse" (the arXiv companion to Science 2015). ar5iv.labs.arxiv.org/html/1506.02629 | A | *"Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself."* (abstract) | Machine learning, not trading. It binds a re-judgement only where the result SELECTS or ADAPTS (a re-run that can change who survives). A pure re-pricing of a fixed rule is a non-adaptive query. |

**THE SOURCE THAT ARGUES THE OTHER WAY: source 4.** A blanket re-judgement of
the 48 on the same holdout is a second look. If it decides who survives, it
inflates false discovery, which argues against O2. Source 2 also uses the
close fill as the literature's standard convention. That makes the close a
convention, not evidence that it is acceptable.

**NOT USED (no full text this run; nothing is quoted from them):**
* Perold (1988), paywalled.
* Brock, Lakonishok & LeBaron (1992).
* Sullivan, Timmermann & White (1999).
* Harvey & Liu.
* PRA SS1/23: its PDF was fetched but not parsed.
* SR 11-7: 404, superseded by source 3.
* Novy-Marx & Velikov (2016): not fetched this run.

**What the sources say at each break of step 1:**

* **O1's break (i), a stale measurement with no re-read:** source 3's
  validation is *"frequency and scope of model changes"* driven. A re-cached
  series is a change in the data a rule is judged on. The guidance supports a
  re-read triggered by a change; it does not support a blanket one.
* **O1's break (ii), the R4(a) scope contradiction between addendum 665 and
  R-CL476-1:** no source settles a ruling's scope; this stays Hussain's.
  Source 1 shows the contradiction is not academic. For reversal-type rules
  the whole return sits in the gap a next-open fill gives up, so "never passed
  on bars" can bind in practice.
* **O2's break (a hold with no route out, all 48 alike):** source 1 says the
  fill-timing effect is FAMILY-specific. Buy-and-hold carries only the
  market's overnight/intraday split, with no gap traded per rule. Source 4
  says a blanket re-judge is a reused-holdout look. Both bear AGAINST
  treating the 35 buy-and-hold strategies like the 13 rules.
* **O3's break (i), SENSITIVE (1 SE) is not the ruled criterion
  (pass flips to fail):** sources 1 and 2 together say that a daily rule's
  edge can be small enough to sit inside one friction. A ROBUST reading (a
  move under 1 SE) can still flip a pass that sits within 1 SE of the bar.
  This break is REAL and the sources sharpen it. The criterion should be the
  ruled one: does the pass survive at the executable fill? The SE word is not
  that test.
* **O3's break (ii), a 17-day-old reading:** source 3's change-driven
  revalidation applies, as for O1 (i).

**THE GAP THE SOURCES LEAVE (grade E):** none of the four measures a one-day
lag on daily single-asset rules, ETFs or crypto. Our own CL-476 live leg is
the only measurement in scope. Step 4 pre-registers the experiment. On the
13 legacy single-rule passes, it applies the RULED criterion (each pass
re-judged at its executable fill, pass or fail at the same bar), not the SE
word. The 35 buy-and-hold passes are priced once at their entry, the one
place the convention touches them.
