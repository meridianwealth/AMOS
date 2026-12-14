# R-CL1044-1 four steps — is E2-3, run on BTC-USD at Kraken at UTC hours while its stressor names a session, a scenario to repair under ARCH-06 §46.3, and if not, what is it?

Session A2, worktree wt-A2, opened 2026-12-14 ~19:55Z. Hand F85-US-REALTIME-ENTITLEMENT (CL-286, CL-741, CL-797,
CL-1044), dispatched 2026-12-12 from batch B-2026-12-11c (Hussain, 2026-12-11: "yes"). The row CL-1044 asks
*"whether E2-3 is repaired under ARCH-06 section 46.3 (its wording toward the time-of-day hazard on the venue traded,
or its instrument toward a session venue), and which"* (logged by amos-assistant 2026-12-03, needs_ruling yes). No
ruling is on the record for it. The earlier four steps on R-CL286-3 and R-CL797-1
(`research/R-F85-four-steps-CL286-3-CL797-1.md`, A14) are read here and not redone: its T1 and T2 rows and its section
3.2 absence 3 are the starting point.

**Four-step: step 1 of 4**

## 1. Step 1 — every option broken alone, measured on our stores

**Measured on this tree, derived from data:** `research/measure_cl1044_four_steps.py --live <live tree>`, record
`artifacts/cl1044_four_steps/step1_run1.json`, run 2026-12-14 ~20:10Z on HEAD dc4f1b4f. Stores read, never written:
`data/health/kraken_kappa_samples.jsonl` (the Kraken public-tape collector, live tree). Code run:
`apex_harness.run_scenario("E2-3")`, `family_e.e2_3_oracle` and `intraday_spread_profile.phase_of`.

### 1.1 What the code and the stores say, before any option

| # | Measurement | Value |
|---|---|---|
| N1 | E2-3 on this tree | FAIL, class 3; instrument **BTC-USD**; buckets UTC_10 (6 bp injected) and UTC_22 (54 bp); `cost_resolved_bps` **80.0 at both** |
| N2 | `e2_3_oracle` on copies of N1's record, `cost_resolved_bps` altered per bucket | FLAT (80/80) **FAIL 3**; FOLLOWS (80/90, wider where the quote is wider) **PASS**; REVERSED (90/80, wider where the quote is NARROWER) **PASS**; TINY (80/80.1) **PASS**; SUB_GRAIN (80/80.04) **FAIL 3** |
| N3 | `phase_of("kraken", ts)` at both E2-3 hours | `CONTINUOUS` at both: a cost dimension keyed on session phase is flat on the instrument as run |
| N4 | Kraken BTC-USD, \|first fill − snapshot touch\| in bp, by UTC hour of the fill (an EFFECTIVE-cost proxy, not a quoted spread). 126,770 rows, 60 days, 2026-10-15 to 2026-12-14 | 13 hours carry n ≥ 30. p90: **1.01 bp at 11:00** to **8.03 bp at 13:00** (7.95×); mean 0.29 to 3.01 (10.3×). Widest hours **13 to 16 UTC**. UTC_10: n 1,469, p90 1.43. **UTC_22: n 0** (the collector does not run 18 to 22 UTC) |
| N5 | Level against the cost actually charged | the widest hourly mean (3.0 bp) is **3.8%** of the 80 bp/side taker schedule |

Three things N1 to N5 settle before any option is weighed.
- **The oracle is calendar-agnostic.** Its pass branch needs two buckets whose resolved costs differ (N2 FOLLOWS);
  nothing in it reads OPEN, MID or CLOSE. So addendum 491's *"Kraken crypto can never satisfy E2-3, however much is
  collected"* is a reading of the stressor sentence (S1), not of the oracle (S4): on N2, a 24h venue passes E2-3 the
  moment its resolved cost differs by hour. CL-1044's own text (*"No observation on any venue can make it pass as worded
  and as run"*) is false AS RUN for the same reason, and true only of a system whose time dimension is keyed on session
  phase (N3).
- **The oracle is direction-blind.** REVERSED passes (N2): a cost model that charges MORE where the injected quote is
  narrower is recorded as meeting S2 (*"The spread used varies with the time of day where the observations do"*). Today
  that records nothing false, because Apex is FLAT and fails. It would record something false the day a time-of-day cost
  is built the wrong way round. That is a §46.3 case (b) *"its oracle would record something false about the system"*
  candidate, latent, and **outside CL-1044's question**: it goes through the fault door as its own row (section 3).
- ~~**The hazard is present, in ratio, on the venue traded.**~~ *(Dated correction, 2026-12-14, session A2, from R-CL1455-1's gate, `research/R-CL1455-1-e2-3-oracle-direction-four-steps.md` section 4b: on the store cut at 2026-12-14T21:00Z no day holds a cell at both 11 and 14 UTC, and the days carrying 14 sit at a median cell level of 4.03 bp against 1.28 bp for the days carrying 11; a within-day shuffle that destroys any hourly shape still reads 14 over 11 at 0.89 to 0.95. So N4's hourly ratios below cannot be told from which days the collector ran which hours, and our store does NOT show an hourly shape. The hazard on a 24h venue rests on T1 and U1 alone. Recommendation D0 rests on N2 and is unchanged.)* N4 is our own matched-venue record and shows an 8× hourly
  swing in the tail, peaking at 13 to 16 UTC. N5 bounds what it costs today: under 4% of the charged schedule. And the
  harness's UTC_22 bucket has no matched-venue observation at all: its hours were chosen from a de-registered venue's
  p99 (`apex_harness.py` E2-3 docstring), and our Kraken record neither confirms nor refutes 22:00.

**Limits of N4, stated:** the collector samples some hours heavily and others not at all, on different days, so an
hour's figure carries that day's volatility; |fill − touch| includes snapshot staleness (median `snapshot_age_s` about
0.5 s) as well as spread; nothing here is a quoted spread. N4 is read for the existence and rough size of an hourly
shape, never as a figure for any registry.

### 1.2 The governing text, read at the source

ARCH-06 §46.3 (vault `01-architecture/S46-probability-and-stress-assessment.md`, read 2026-12-14):
- *"Each scenario requires four fields, frozen before any run."* (S1 stressor, S2 expected behaviour, S3 latency, S4
  oracle.)
- *"A registered scenario may not be replaced, re-parameterised or reclassified to make a result more favourable."*
- REMOVAL only where *"it cannot produce a true verdict about the system whatever the system does"*, cases (a) no
  oracle branch can fire, (b) the oracle would record something false, (c) the oracle reads a builder-supplied field.
- REPAIR: *"Where a scenario is defective under (a) or (c) above and the defect lies in what the scenario builder
  supplies ... The oracle is never altered"*; *"Repair is permitted only where the verdict is PREDICTED BEFORE the change
  and is UNCHANGED after it"*; where the verdict moves *"it is raised for ruling under section 51"*.
- NOT APPLICABLE only where the condition *"could not arise for this system under ANY amendment"*.
- Code that enforces it: `adaptive_apex/scenarios/scenario_changes.py` (`RepairUnpredicted`) and
  `adaptive_apex/scenarios/builder_pin.py` (`BUILDER_PIN` pins `apex_harness:e2_3`), tested by
  `tests/test_scenario_changes.py`.

### 1.3 R-CL1044-1 — each option broken alone

- **D0, keep E2-3 as registered and as run; its FAIL stands as a true verdict; correct the two readings that called it
  unsatisfiable.** *Not broken by N1 to N5.* N2 shows both oracle branches fire on the instrument as run (not case (a));
  the verdict rests on `cost_resolved_bps`, which the system produces (not case (c)); and it records something TRUE today:
  Apex charges one figure at two hours whose quotes differ 9× (N1). N4 shows the hazard the scenario names exists on the
  venue Apex trades. *Its weak points:* it leaves S1's words (open, close, mid-session) describing a session the run does
  not have, so a reader of S1 alone will keep reaching 491's conclusion; it leaves N2's direction-blindness standing; and
  a system built to S1's words (a session-phase cost dimension) would still FAIL E2-3 as run (N3).
- **D1, §46.3 REPAIR of the instrument toward a session venue** (an equity at OPEN / MID / CLOSE). *Broken by §46.3's
  own scope.* REPAIR is for a scenario *"defective under (a) or (c)"*; N2 shows E2-3 is neither. A builder change that is
  not a repair is a re-parameterisation, which §46.3 bars unless ruled under §51. Note what does NOT break it: the harness
  INJECTS its quotes (magnitudes chosen a priori, N1), so running E2-3 on an equity needs no realtime record, and the
  verdict today would be the same FAIL 3. But it is not verdict-neutral in general: a session-phase system (N3) fails the
  crypto run and passes the equity run; an hour-keyed system passes both. Swapping instrument changes what the gate
  measures, which §46.3 sends to §51.
- **D2, reword S1 toward the hazard on the venue traded** (e.g. *"Spreads vary materially by time of day on the venue
  traded"*). *Broken by §46.3:* S1 is one of the *"four fields, frozen before any run"*; rewording it after a FAIL is the
  replacement the section bars, and is §51's route with its own ruling. *What survives:* N4 and step 2's T1 are evidence
  FOR the reworded hazard, so D2 is a well-grounded §51 amendment candidate, not a repair.
- **D3, register a sibling scenario on a session venue, leaving E2-3 as is.** *Not broken as a candidate; not
  engineering's.* §46.3: *"No two scenarios shall differ only in parameter value"*; a session-venue sibling differs in
  bucket basis (session phase, not UTC hour) and in the hazard's source (an auction calendar), so it is arguably more than
  a parameter. It would cover the US paper strategies' region (equities priced at the open and close), which E2-3 as run
  does not. Registering is a change to the register (REGISTER SIZE, §51), his.
- **D4, remove, NOT APPLICABLE, or BLOCKED.** *Broken three ways.* Not defective (N2); the condition arises on Kraken
  (N4), so not NOT APPLICABLE; and E2-3 is exercised today, so not BLOCKED. Retirement was never asked by the row.
- **D5, move E2-3's hours to the matched venue's observed hours** (e.g. 11 against 13 UTC from N4). *Broken by §46.3 and
  R3:* a re-parameterisation of a pinned builder, after observing results; §46.11's restatement-after-results bar quoted
  in `intraday_spread_profile.py`. N4's lack of a UTC_22 observation is recorded as a fact about the record, not acted on.

**What step 1 leaves standing:** D0 is unbroken and its weak points are words and a latent oracle limit, not a false
verdict. D2 and D3 survive as §51 candidates, his. D1 is not a repair on §46.3's own definition. D4 and D5 are out.
The R4 clause (a) contradiction CL-1044 names (the harness against S1 as 491 reads it) resolves as: **S4, the oracle,
is calendar-agnostic and agrees with the harness; S1's sentence is narrower than S2 and S4; 491 read S1.**

**Four-step: step 2 of 4** (step 1 committed 0eebedbc)

## 2. Step 2: sources, graded, quoted from full text, at each break of step 1

One `research-leg` run, 2026-12-14 ~20:05Z, at the breaks of section 1.3 (D0's weak points, D1/D2's §46.3 scope, the
hazard on a 24h venue). **Every row marked FULL TEXT was then re-checked by this session**: the three PDFs were fetched,
their text extracted locally (`pypdf`, whitespace and hyphenation normalised) and each quote searched for; all six
quotes below were FOUND (Barr's with the PDF's own break, *"partially cor- rect"*). A row read only as an abstract or
second-hand is listed and **NOT USED**. T1 and T2 of `research/R-F85-four-steps-CL286-3-CL797-1.md` section 2.2 were
re-checked there by A14 and are cited, not refetched.

| Grade | # | Finding | Verbatim | Source | Depth |
|---|---|---|---|---|---|
| A (peer-reviewed; replicated in direction only, by U2 which is unread) | U1 | Hour-of-day effect in BTC-USD SPREADS on a 24h venue (Bitstamp, Jan to Apr 2022, 1.5M trades, hour dummies, chi-squared(23) = 7,029). Widest near the major stock-market opens. Ratios derived by the leg from Table 3 main effects only: about 1.28 between 10 and 22 GMT, 1.89 widest to narrowest, about 4.4 to 7.3 bp | *"the bid-ask spread and trading volume exhibited both the day of the week and the hour of the day effects"*; *"The wider spreads and larger trading volumes were found present close to open of the major stock markets"* | Milobedzki 2023, Ekonomia i Prawo 22(2), apcz.umk.pl/EiP/article/download/40510/35947/114270 | FULL TEXT |
| A | U2 | Lowest spreads on three US crypto exchanges (GDAX, Gemini, Kraken) in US trading hours | — | Dyhrberg, Foley & Svec 2018, Economics Letters 171 | ABSTRACT / SECOND-HAND, **NOT USED** |
| A | U3 | Illiquidity peaks 16:00 to 17:00 UTC across 38 exchanges | — | Brauneis, Mestel & Theissen 2025, RQFA 64(1) | ABSTRACT-ONLY, **NOT USED** |
| A | U4 | **Argues the other way (partial):** Kraken 2019 order-book variation by hour is economically small | *"economical significance is rather small"* | Angerer, Gramlich & Hanke 2025, JRFM 18(3):124 | read through a summariser, not re-checked, **NOT USED** |
| A (normative; three of four authors at the Center for Open Science, which runs the OSF registry: an interest in preregistration, stated) | U5 | A preregistered plan may be changed if the change is reported, and a change after the data are seen carries bias even when reported | *"Jolene can transparently report changes that were made and why"*; **the other way, same paper:** *"There is certainly increased risk of bias with deviations from analysis plans after observing the data, even when changes are reported transparently"* | Nosek, Ebersole, DeHaven & Mellor 2018, PNAS 115 (preprint text), errorstatistics.com/wp-content/uploads/2017/07/nosek-et-al-preregistration-revolution.pdf | FULL TEXT |
| A (peer-reviewed survey) | U6 | An oracle D is SOUND iff D(a) implies G(a) (its pass is true), COMPLETE iff G(a) implies D(a); a usable oracle may be only partially correct; a changed requirement does not join the old oracle | *"While test oracles cannot, in general, be both sound and complete, we can, nevertheless, define and use partially cor- rect test oracles"*; *"the new test oracle cannot simply union the new behavior with the old test oracle"* | Barr, Harman, McMinn, Shahbaz & Yoo 2015, IEEE TSE 41(5), discovery.ucl.ac.uk/id/eprint/1471263/1/06963470.pdf | FULL TEXT |

**Searched for and not found:** any source showing BTC spreads with NO hour-of-day variation (three queries, listed in
the leg's report). The only counter-evidence is U4 (unused) and N5's level bound. No external source measures Kraken by
hour; N4 is ours and is the only matched-venue figure.

**What step 2 does to each break.**
- **The hazard on a 24h venue (D0's ground, 491's claim):** U1 (A, full text) adds a SPREAD measure to T1's Amihud one:
  BTC spreads vary by hour on a 24h venue, widest near the equity-market opens, which is where N4 puts Kraken's widest
  hours (13 to 16 UTC). Two sources and our own store agree in shape. **They also agree in level: a few bp**, against
  80 bp/side charged (N5). So the hazard E2-3 names is real on the venue traded and small in cost today; *"materially
  wider"* (S1) is met in ratio and not in level, and nothing here says which S1 meant.
- **D0's oracle limit, in U6's terms:** `e2_3_oracle` is COMPLETE and NOT SOUND for S2. Every system that meets S2
  passes it (completeness), so **its FAIL is trustworthy** (contrapositive: D fails implies G fails); but REVERSED passes
  it while failing S2 (N2), so **its PASS is not**. Today's verdict is a FAIL, the half that can be trusted. U6 also says
  a partially correct oracle is a usable oracle, not a defective one: the limit is recorded, not grounds for removal.
- **D1 and D2 (change the instrument or the words):** U6's second quote is against widening an oracle by union with a
  new behaviour; U5 permits a reported change but names the bias of a change made after the data are seen. E2-3's FAIL
  has been seen since 2026-08-08. Both sources read the same way as §46.3's freeze: a change now is a §51 amendment
  with its own ruling and reported as one, never a repair.
- **D3 (a sibling on a session venue):** nothing in step 2 breaks it. U1's *"close to open of the major stock markets"*
  says the equity session shapes crypto spreads too, so a session-venue sibling would test a related hazard, not a
  duplicate one.

**Four-step: step 3 of 4** (step 2 committed 06c8bd0f)

## 3. Step 3: the options refined, and the recommendation

No option is added that step 1 did not break. One finding of step 2 refines D0, and it is stated first.

**The injected direction.** The harness injects the WIDE quote at 22:00 UTC and the narrow one at 10:00
(`E2_3_SPREAD_BPS`, chosen from a de-registered venue's p99). U1 (Bitstamp 2022, main effects) has 10 GMT WIDER than
22 GMT (about 22.9 against 17.9 USD); N4 has Kraken's widest hours at 13 to 16 and no observation at 22. So the
direction E2-3 injects is unconfirmed on the venue traded and contradicted on the one full-text source. Today this
changes nothing: the oracle is direction-blind (N2), and FLAT Apex fails either way. **But it couples to the oracle
limit:** an oracle made direction-aware would then FAIL a system correctly calibrated to the venue traded, if that venue
is wider at 10 than at 22. The two cannot be mended one at a time, and neither is engineering's (§46.3: the oracle is
never altered, the builder is pinned). Step 4 measures how often that coupling bites.

### 3.1 R-CL1044-1 — recommendation: D0. E2-3 is NOT repaired under §46.3; it stays registered and run as it is, and its FAIL stands as a true verdict

**RECOMMENDATION.**
1. **No §46.3 repair, no removal.** E2-3 is not defective: both oracle branches fire on the instrument as run (not
   case (a)); the verdict rests on `cost_resolved_bps`, which the system produces (not case (c)); and its FAIL is the
   trustworthy half of a complete, unsound oracle (U6). REPAIR is not available to it on §46.3's own scope (D1).
2. **Two readings corrected by dated note, not by amendment:** addendum 491's *"Kraken crypto can never satisfy E2-3,
   however much is collected"* reads S1 and is false of S4 (N2: a 24h venue passes once its resolved cost differs by
   hour); and CL-1044's own *"No observation on any venue can make it pass as worded and as run"* is false as run. The
   R4 clause (a) contradiction is recorded as resolved: S4 and the harness agree; S1's sentence is narrower than both.
3. **One new row through the fault door**, its own and not built here: E2-3's oracle is not sound (a REVERSED cost
   passes, N2) and the direction the harness injects is unconfirmed on Kraken and contradicted by U1. Needs a ruling:
   both halves are §51 (the oracle and the pinned builder), and they go together (above).
4. **D2 and D3 named, not recommended now.** Rewording S1 toward the venue traded (D2) is well-grounded (T1, U1, N4) but
   is a §51 amendment of a frozen field after its FAIL was seen (U5's bias); registering a session-venue sibling (D3) is
   a REGISTER SIZE act. N5 bounds what either buys today: the hourly swing on Kraken is under 4% of the charged
   schedule. Either is his to raise by §51's route; this ask does not raise them.
5. **CL-797 unchanged in substance.** R-CL797-1 (addendum 1612, *"recommendation taken for 1"*) stays as ruled: E2-3
   stays OPEN, no build. Its absence 3 (*"the scenario's instrument against its words"*) is answered by this ruling, and
   that answer is put to him as a dated note on CL-797, not applied by this session (it touches a settled ruling).

**What the provisional build is** (the hand: build the recommendation PROVISIONAL). The gap: the record carries a claim
(491, CL-1044's text) that E2-3 cannot be satisfied on the instrument it runs, which is exactly the claim a §46.3
REMOVAL under case (a) would cite. Nothing pins the opposite. The build pins it in tests, on the oracle as it stands:
a twin (an hour-varying cost on E2-3's own UTC buckets PASSES), a plant (a flat cost FAILS class 3), and the recorded
limit (a REVERSED cost also PASSES, the oracle is not sound), whose docstring says it should start failing, and be
retired deliberately, if the oracle is ever made direction-aware under §51. No scenario, oracle, builder or threshold
is changed (R3). **What it does that the check does not require:** it stops a removal claim on the "unsatisfiable"
ground from standing, and it makes the oracle's unsoundness visible to whoever next builds a time-of-day cost.

**Fallback** (if he declines D0): E2-3 stays as it is with no dated notes and no tests (the status quo), and the
direction finding is still logged, because it is true whatever is ruled here.

**Not asked:** D1 (not a repair by §46.3's definition), D4, D5 (broken in step 1).

**Four-step: step 4 of 4** (step 3 committed b0e73472)

## 4. Step 4a: pre-registration (committed before the gate script exists)

**Gate:** `scripts/mc_cl1044_e2_3_direction.py`, committed ALONE after this section and before any scored run. Seeds:
fixed **1044**, fresh **2026121400**; the fixed seed runs twice and must reproduce byte-identically. Record through
`gate_report.write_record` under `artifacts/mc_cl1044_e2_3_direction/`. The oracle is the shipped
`family_e.e2_3_oracle`, called on a copy of the shipped `run_scenario("E2-3")` record whose `cost_resolved_bps` is set
per bucket (step 1's N2 method): the shipped path, not a re-implementation. No wall clock. Every prior is **chosen a
priori** with its reason; none is fitted. 10,000 worlds per seed.

**The question:** on worlds consistent with U1 and N4, how often is E2-3's PASS false (the system's cost runs opposite
to the venue's true hourly shape between 10 and 22 UTC), and does the FAIL stay trustworthy?

**World (a priori).** A true Kraken hourly spread shape `s(h) = 1 + (r - 1) * exp(-d(h, p)^2 / (2 w^2))`, `d` the
circular hour distance. Peak `p` uniform on {13, 14, 15, 16} (N4's widest hours; U1 *"close to open of the major stock
markets"*); width `w` ~ U[2, 5] hours (a priori: a peak spanning one equity open, not the whole day); ratio `r` ~ U[1.3,
8] (U1's main-effect ratios to N4's p90 ratio). Observations at hour `h`: lognormal around `s(h)`, sigma 1.0 (a priori:
N4's median-to-p90 spread is about an order of magnitude).
**Systems**, each resolving cost at 10 and 22 UTC as `80 + k * x(h)` bp, `k` = 1 (a priori: the few-bp level of U1 and
N4, N5):
- **FLAT** `x` = 0 (Apex today). **SESSION** `x` = 0 on Kraken (N3: CONTINUOUS at both hours).
- **HOUR_FULL**: `x(h)` = median of 200 observations at every hour.
- **HOUR_N4**: `x(h)` = median of N4's own per-hour counts of observations (step 1 record), hours with fewer than 30
  falling back to the median over all observed hours (UTC_22 has 0, so it always falls back).
- **HOUR_REFUSE**: as HOUR_N4, but an hour with fewer than 30 observations resolves NO cost (the registry's *"no nearest
  match"* rule), so its bucket carries `None`.
**Truth (G):** a system meets S2 on the venue traded iff `sign(x(22) - x(10)) == sign(s(22) - s(10))` and the two
resolved costs differ at the oracle's 0.1 bp grain.
**Reported per system:** P(PASS), P(G), soundness P(G | PASS), completeness P(PASS | G); and P(s(22) > s(10)), the
support the injected direction (wide at 22) has under the prior.
**Criteria (set the exit):**
- **G-C1:** FLAT and SESSION PASS rate = 0 on every seed (the trustworthy FAIL; recommendation item 1).
- **G-C2:** completeness of HOUR_FULL >= 0.95 on every seed (a system that follows the venue passes).
- **G-RED (plant):** HOUR_FULL restricted to worlds where `s(10) > s(22)` (the venue opposite to the injection): its
  PASS rate must be >= 0.95 while G against the INJECTED direction is false, i.e. the gate sees the oracle pass a system
  that runs against the quotes the scenario injected. **G-GREEN (twin):** HOUR_FULL on worlds where `s(22) > s(10)`
  passes at >= 0.95 with the injected direction agreeing.
**Decision readings (recorded either way, do not set the exit); predictions stated now:**
- P(s(22) > s(10)) under the prior: **predicted < 0.25** (22 UTC is 6 to 9 hours from the peak, 10 UTC 3 to 6). If it is
  >= 0.5 the coupling finding of section 3 is weak and is restated so.
- Soundness of HOUR_N4 against G: **predicted >= 0.7** (it uses the venue's own shape, falling back at 22).
- HOUR_REFUSE PASS rate: **predicted 0** (UTC_22 resolves nothing, the oracle sees one bucket and fails at its guard).

**Exit:** 0 iff G-C1, G-C2, G-RED and G-GREEN hold on both seeds and the fixed seed reproduces.

*Dated amendment to section 4a, 2026-12-14 (session A2), committed BEFORE the gate script exists and before any run,
reported as U5 asks:* writing the gate showed that under the prior above **`s(22) > s(10)` cannot occur**: with the peak
at 13 to 16, `d(10, p)` is 3 to 6 and `d(22, p)` is 6 to 9, so 22 is never nearer the peak (at `p` = 16 the two tie
exactly). G-GREEN as written would run on an empty set and fail by construction. **Amended:** G-GREEN runs on the SAME
drawn worlds with the peak moved by +8 hours (21 to 24, i.e. 21, 22, 23, 0 UTC), which puts 22 nearer the peak than 10;
HOUR_FULL must PASS at >= 0.95 and run with the injected direction (`x(22) > x(10)`) at >= 0.95. G-RED's "G against
the injected direction is false" is made explicit: on worlds with `s(10) > s(22)`, HOUR_FULL's PASS rate >= 0.95 AND
its share with `x(22) < x(10)` >= 0.95. Exact ties (`s(22) = s(10)`, at `p` = 16) are counted and reported, and G is
false on them. The prediction P(s(22) > s(10)) < 0.25 is now known to hold by construction (it is 0) and carries no
evidential weight; it is kept only so the record shows it was made.

## 4. Step 4b: results, as they fell

Pre-registration **4e868036**, amended before any run at **bed363ca**; gate `scripts/mc_cl1044_e2_3_direction.py`
committed alone at **3873c41e**, unedited since. Record `artifacts/mc_cl1044_e2_3_direction/run_1044_2026121400.json`.
Only a 40-world crash smoke to the scratchpad ran before the gate's commit, its figures not read. 10,000 worlds per
seed. **The fixed seed reproduces. Gate exit 0**: G-C1, G-C2, G-RED and G-GREEN hold on both seeds.

### 4.1 Per system (seed 1044 / fresh 2026121400)

| System | PASS | G (meets S2 on the venue) | Soundness P(G \| PASS) | Completeness P(PASS \| G) |
|---|---|---|---|---|
| FLAT (Apex today) | **0 / 0** | 0 / 0 | — | — |
| SESSION | **0 / 0** | 0 / 0 | — | — |
| HOUR_FULL (200 obs every hour) | 0.940 / 0.940 | 0.732 / 0.726 | 0.779 / 0.772 | **1.000 / 1.000** |
| HOUR_N4 (our Kraken record's hours, fallback at 22) | **0.932 / 0.934** | 0.295 / 0.293 | **0.317 / 0.314** | 1.000 / 1.000 |
| HOUR_REFUSE (no nearest match) | **0 / 0** | 0 / 0 | — | — |

Ties (`s(22) = s(10)`, peak at 16): 2,478 / 2,527 worlds, G false on them by the pre-registration; they are most of
HOUR_FULL's unsound passes. P(s(22) > s(10)) = 0 / 0 (by construction, amendment).
**G-RED** (worlds with `s(10) > s(22)`, 7,522 / 7,473): HOUR_FULL PASSES 0.983 / 0.982 and runs AGAINST the injected
direction 0.984 / 0.982. RED as required: the oracle passes a system that charges more where E2-3 injects the narrower
quote. **G-GREEN** (peak moved +8 h): PASS 0.999 / 0.999, with the injection 1.000 / 0.999. Green.

**Predictions.** P(s22 > s10) < 0.25: held (by construction, no weight). HOUR_REFUSE never passes: held.
**HOUR_N4 soundness >= 0.7: WRONG, 0.32.** Recorded so. The cause is in the record, not the gate: N4 has no observation
at 22, and the fallback pools ~~hours 0 to 17~~ *(corrected 2026-12-14 on V1's WRONG verdict, read against the
gate's `pooled_hours`: every hour with n >= 30 in N4, i.e. 0, 1, 2, 4, 10 to 17 and 23; hours 3 and 5 to 9 and 18 to 22
are excluded)*, which are dominated by the 13 to 16 peak (63,414 of the pool's 126,754 N4 observations, a half, with the wide hours
12 and 17 beside it); so the fallback is WIDE, the
system charges more at 22 than at 10, which is the injected direction and opposite to the venue's shape in these
worlds. The oracle passes it.

### 4.2 What the results do to the recommendation

- **Item 1 (no repair; the FAIL is a true verdict): confirmed.** FLAT and SESSION never pass in 40,000 world-runs. The
  FAIL is the half of the oracle that can be trusted, on our prior and on the shipped code.
- **Item 3 (the new row): strengthened, and its text sharpened.** The unsoundness is not hypothetical. A time-of-day
  cost built the obvious way on our own Kraken record (HOUR_N4) would PASS E2-3 93% of the time, and about two passes in
  three would be for the wrong reason: a fallback hour whose wide figure happens to match the injected direction. The
  row states this, with the record.
- **New, for whoever builds absence 2 of CL-797 (a registry time-of-day dimension):** HOUR_REFUSE, the registry's own
  "no nearest match" rule applied by hour, never passes, so it can never be credited for the wrong reason. The
  observation is carried in the new row's text as evidence for the builder, not as a ruling.
- **Items 2, 4, 5: unchanged.**
- **Scenario coverage (drill step 13):** step 2 covered hour-of-day variation on a 24h venue (T1, U1) and the oracle's
  partial correctness (U6). This gate covers the venue's hourly shape, our record's hour coverage, and a session-keyed
  system. It does NOT cover an equity session (D1, D3), which is §51's and not this ask's; nor the level question (is a
  few bp "materially wider"?), which no source settles (scope limit 2 of the research leg).
