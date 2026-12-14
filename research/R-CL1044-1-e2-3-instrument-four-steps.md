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
- **The hazard is present, in ratio, on the venue traded.** N4 is our own matched-venue record and shows an 8× hourly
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
