# R-CL1293-1 — CL-1293: J8 demands the kept stems read byte-identically to the pre-CL-279 loader, and CL-1026's ruled drop of vendor non-trading bars now changes two of them. How should J8 read a recorded drop? (F47, session A15, 2026-12-11)

Row: CL-1293 (vault `05-build/open-items.md`, F47 HELD-BOOK-SERIES-KEY, dispatched
B-2026-12-11b, Hussain "yes"). Self-resolved reading, PROVISIONAL, routed to
amos-assistant with its recommendation and break test (addendum 718).

**Four-step: step 1 of 4**

## 1. Route (R4)

**The claim, with its file and quote.** `tests/test_cl279_money_path_source.py`
`test_the_live_cache_reads_one_series_per_instrument_and_the_kept_stems_are_byte_identical`
fails on the live tree: `assert real["J8"] == "PASS", real["fails"]` ->
`[('kept_on_ohlcv', 'LRLCY_US'), ('kept_on_ohlcv', 'SGLN_LSE')]`, raised by
`scripts/mc_cl279_money_path_source.py` `real_leg`:
`if not same: fails.append(("kept_on_ohlcv", k["stem"]))`.

1. **Own cached data.** Reproduced on a copy of both stems' files taken
   2026-12-11 ~13:40Z (scratchpad, read-only from the live cache): the old
   loader (`scripts/measure_cl279_before_after.py` `old_load_adjusted_series`,
   HEAD 49e7983 verbatim) returns 6,382 LRLCY_US bars and 3,959 SGLN_LSE bars;
   `held_book.load_adjusted_series` returns 6,381 and 3,937. **Every difference
   is a MISSING date** (1 and 22), and **no value differs** on any shared date.
2. **The failing thing's own docstring.** `held_book.load_adjusted_series`:
   *"(date, close) rows from the newest ADJUSTED cached source by its own record
   (`adjusted_source.resolve`, ruled for this reader under CL-279)"*. The
   reader delegates; the rows are `resolve`'s.
3. **Provenance and its scope.** `adjusted_source.resolve`
   (`adaptive_apex/series/adjusted_source.py`, the `_ohlcv` branch):
   *"F03 / CL-1026: a bar the vendor's own two records agree was no trading day
   (zero volume here, absent from its daily product) is dropped and recorded."*
   The 1 + 22 missing dates are EXACTLY the dates `resolve(...).non_trading
   ["dropped"]` records (`missing == dropped: True` on both stems,
   `research/cl1293/` step 1). LRLCY_US's is 2003-09-01 (US Labor Day,
   volume 0.0, absent from `LRLCY_US_daily.csv`).
4. **Who consumes the value.** g4's held book and T2's metrics (CL-279's two
   money-path readers) read `resolve`'s rows; J8 is their guard.
5. **The store that records what happened.** CL-1026's build 2cb13a03
   (2026-12-02) measured *"0 of 1,345 stems' resolve rows move today"*. Both
   stems' `_ohlcv` files were refetched since (mtimes 2026-12-10/11), which put
   them on a tie or newer, onto `_ohlcv`, where the rule runs. The failure's
   window (CL-1261's builds: passed 2026-11-18, failed by 2026-12-05) contains
   2cb13a03.
6. **The ledger.** Addendum 751 (CL-279, RULED, *"switch to option a"*):
   option (a) is *"tie → the `_ohlcv` file so a tie reads byte-identically"*,
   and the build must *"keep the nine stems the resolver leaves on the
   `_ohlcv` file"*. CL-1026's note (`research/R-CL1026-zero-volume-bars.md`
   section 7) says *"The CL-279 tie-break is NOT re-opened"*. It kept the
   tie-break; it did change the bytes a tie reads.

**The step that answered: 6, under clause (a).** Two owners contradict: 751's
ruled "a tie reads byte-identically" (carried into J8) and CL-1026's ruled-by-
dispatch drop. The contradiction IS the finding. Neither reader is wrong
against its own owner: `held_book` serves CL-1026's series; the old loader is
the frozen pre-CL-279 order.

## 2. Differential

| Candidate gap | Evidence for | Evidence against | Separates |
|---|---|---|---|
| G1 `held_book` silently changes a kept series (a reader defect) | J8 red | every difference is a date CL-1026 records, with its original value; 0 value changes | the record |
| G2 a mid-read file move (CL-631's cause, recurring) | same test | J8 now reads one snapshot per stem; `moved_during_read` empty | the snapshot |
| G3 J8 cannot tell a RECORDED, ruled drop from a silent change, so it goes red on ruled behaviour and guards nothing while red | the 23 differences are exactly the record; CL-1026 landed inside the window | — | this note |
| G4 CL-1026 re-opened 751 without saying so | 751 quote vs 1026 section 7 | the tie-break itself is kept | a ruling question, carried as R-CL1293-1 |

G3 stands; G4 is its governance half (section 4).

## 3. Gap (R3)

**What is missing:** J8 has no reading of a drop the money-path reader records.
It compares two series for equality, so a bar removed by a ruled rule, with
its date, original value and reason on the record, reads the same as a bar
lost silently.

**What the system does today in its absence:** J8 is red on the live tree for
two stems (and will grow as refetches put more stems with vendor holidays on
`_ohlcv`). A permanently red guard on the money path guards nothing: a real
silent change to a third kept stem would arrive inside an already-failing
assertion. Meanwhile CL-631 reads FIXED and no row named the recurrence until
the audit.

## 4. Classification (drill step 6)

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment;
no append-only rewrite; no external send; no new number in a decision path
(the check gains no threshold; the drop rule is CL-1026's, unchanged). It does
narrow a criterion a ruling grounded (751's "byte-identically", J8 of
`research/R-CL279-money-path-source.md` §0). That is a reading I self-resolve
as **R-CL1293-1, PROVISIONAL**, routed to amos-assistant with this note.

## 5. Pre-mortem

Assume the fix failed in a month. Why?

- **The exception became the hole.** J8 accepts anything the record names, and
  a defect in `vendor_non_trading.drop` (dropping a traded day) passes because
  J8 trusts the record. *Guard:* J8 re-derives each recorded drop from the
  snapshot's bytes without calling the rule (volume exactly 0 in `_ohlcv`,
  date absent from the sibling file and inside its span, recorded original
  equal to the old loader's value).
- **The rule changed version** and J8 re-derives version 1. *Guard:* J8 names
  `rule_version` and fails on one it does not know.
- **An allowlist crept in** (exempt LRLCY_US, SGLN_LSE). Rejected in step 1.
- **The ruling goes the other way** (751 strict: a tie reads byte-identically,
  so CL-1026 must not run on ties). Then this J8 is wrong and CL-1026's reach
  is the defect; the note carries that option (O4) and its cost.

## 6. Step 1: each option broken alone on our stores

Store: `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/cache`, read-only,
each stem copied once (`_StemSnapshots`, CL-631). Measured 2026-12-11 by
`research/cl1293/measure_options.py` -> `research/cl1293/options_run1.json`
(436 stems kept on `_ohlcv` today; 6 min 53 s) and
`research/cl1293/measure_rule_bug.py` -> `research/cl1293/rule_bug_run1.json`.

| Option | Live fails today | Plant: reader drops a traded day (n=433) | Plant: silent gap (n=436) | Plant: value moved (n=436) | Plant: the RULE drops a traded day (n=12) | Broken by |
|---|---|---|---|---|---|---|
| O0 status quo: byte-identical | **2** (LRLCY_US, SGLN_LSE) | 433 | 436 | 436 | n/a (red anyway) | red on ruled behaviour; guards nothing while red |
| O1 exempt the two named stems | 0 | 431 | 434 | 434 | — | misses every plant on the exempt stems; the next refetched holiday stem goes red again |
| O2 compare with old loader passed through the same `vendor_non_trading.drop` | 0 | 433 | 436 | 436 | **0 of 12** | circular: the oracle shares the rule's code, so a rule defect passes |
| O3 old == new except exactly the recorded drops, each re-derived from the bytes | 0 | 433 | 436 | 436 | **12 of 12** | — (healthy: 0 of 12 false fails) |
| O4 honour 751 strictly: CL-1026 does not run on a tie | 0 by construction | — | — | — | — | puts NOVO-B.CO's 55 holiday bars (48 at 2x) back on the money path whenever a tie takes `_ohlcv`; re-opens CL-1026 (code change to a ruled build) |

O1 is an allowlist; O2 is a test oracle built from the code under test; O4 is
a code change to a ruled build, out of this row's scope and against CL-1026's
own measured reason. **O3 is the only option that is green on the live cache
AND catches a fault in the drop rule itself.**

**Simulation leg (planted run):** `research/cl1293/measure_options.py` and
`research/cl1293/measure_rule_bug.py`, the plants named in the table.

## 7. Step 2: sources, fetched and quoted

**Four-step: step 2 of 4**

Fetched 2026-12-11 by a research-leg reader (external sources only; our own
stores are step 1's). Full texts of Barr 2015 and Sculley 2015 were NOT read
(403 or unreadable PDFs): abstracts only, said so per row.

| Grade | Source | Quote (fetched) | Bears on |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz, Yoo, "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5):507-525, 2015, doi:10.1109/TSE.2014.2372785, https://discovery-pp.ucl.ac.uk/id/eprint/1471263 (abstract only, **NOT USED**) | *"Test oracle automation is important to remove a current bottleneck that inhibits greater overall test automation."* | frames the question (what makes the expected output correct); nothing on oracle independence is cited from it |
| A | Breck, Zinkevich, Polyzotis, Whang, Roy, "Data Validation for Machine Learning", SysML 2019, https://research.google/pubs/data-validation-for-machine-learning/ (abstract only, **NOT USED**; an industrial deployment report, not replicated) | *"the ability of ML pipelines to soldier on in the face of unexpected patterns, schema-free data, or training/serving skew"* | a mismatch between two data paths is an anomaly to DETECT, not suppress: against O1 |
| A | Vaughan, *The Challenger Launch Decision*, U. Chicago Press 1996, read secondarily at https://magazine.columbia.edu/article/challenger-disaster-normalization-deviance (secondary only, **NOT USED**) | *"mistakes themselves are socially organized and systematically produced."* | a check left red becomes the accepted norm: against O0; exemptions grow by the same process: against O1. An analogy, not a measurement of test suites |
| A | Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015, https://papers.nips.cc/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html (abstract only, **NOT USED**) | lists data dependencies and boundary erosion as debt | context only |
| B | Eagle, "Change-Detector Tests Considered Harmful", Google Testing Blog, 2015-01-27, https://testing.googleblog.com/2015/01/testing-on-toilet-change-detector-tests.html (Google sells testing and developer tooling) | *"it is a transformation of the same information in the code under test"*; *"Change detectors provide negative value"* | against O2 (an oracle rebuilt from the new rule repeats it) and against O0 (fails on every change, catches nothing). Scope: mock call-order tests, not data golden masters |
| B | Feathers, "Characterization Testing", blog 2016-08-08, https://michaelfeathers.silvrback.com/characterization-testing (sells *Working Effectively with Legacy Code*) | *"We need to know when we are changing existing behavior regardless of whether we think it's right or not."* | every behaviour change must show: against O1; each known change named and accounted for: for O3 |
| B | Zinkevich, "Rules of Machine Learning", Google for Developers, https://developers.google.com/machine-learning/guides/rules-of-ml (Google sells cloud ML) | Rule 37: *"a discrepancy here probably indicates an engineering error."* Rule 32: *"Re-use code between your training pipeline and your serving pipeline whenever possible."* | Rule 37 for exact comparison (against O1); **Rule 32 argues the other way**: shared code, O2's structure (its aim is two pipelines not drifting, not oracle independence) |
| C | ApprovalTests project site, https://approvaltests.com/ | *"Re-approve so it continues to work"* | **argues the other way**: re-baseline the golden copy on an intended change rather than carry exceptions |
| E | (the gap; NOT USED as a source, pre-registered below) | — | whether O3 catches a planted bad drop O2 passes: pre-registered below (step 4) |

*Dated note, 2026-12-11 (A15):* the four A rows were read at abstract or secondary depth only and are marked NOT USED (ask_readiness Q1); locators added (R1). The case below rests on the B rows and our own measurement, as it already said.

**What the grades support.** No A source tests O1-O3 directly; the A rows
frame the question and argue against O0 and O1. The case against O2 and for
O3 rests on B (Eagle, Feathers) plus our own step-1 measurement (O2 caught 0 of
12 rule-defect plants, O3 12 of 12), so O3 vs O2 is carried as E and gated.
The re-approve practice (C) and Rule 32 (B) are the sources arguing the other
way; section 8 breaks each.

## 8. Step 3: options refined, and the recommendation

**Four-step: step 3 of 4**

The two sources arguing the other way, each broken on this case:

- **Re-approve the golden copy (ApprovalTests, C).** J8's golden copy is not a
  stored file: it is the frozen loader run on today's bytes (the cache is
  refetched daily, so no stored series could stay a golden copy). Re-approving
  it means rewriting `old_load_adjusted_series` to apply the new rule, which IS
  O2, and O2 caught 0 of 12 rule-defect plants (step 1). Broken.
- **Share code between the two paths (Zinkevich Rule 32, B).** Its aim is two
  pipelines that cannot drift; J8's aim is an oracle that does not share the
  reader's faults. Sharing `vendor_non_trading.drop` is exactly what made O2
  blind. Rule 37 of the same source (*"a discrepancy here probably indicates an
  engineering error"*) is kept: outside the recorded drops, J8 stays exact.

Refinements of O3 (each found by the pre-mortem, section 5):

- **R-a** J8 knows the rule's version it re-derives (`vendor_non_trading`
  `RULE` / `RULE_VERSION` == 1); a record naming another rule or version is a
  J8 failure (`drop_rule_unknown`), so a rule change must bring J8 with it.
- **R-b** The re-derivation reads the snapshot's own bytes with `csv` only:
  `_ohlcv` volume parsed as exactly 0.0; the date absent from the recorded
  `sibling` file, inside that file's span; the recorded original equal to the
  old loader's value; the date not served. No call into `vendor_non_trading`
  or `adjusted_source` decides a drop's validity.
- **R-c** Every other date: old == new exactly, and no date added.
- **R-d** The leg's per-stem row reports `byte_identical` (unchanged
  meaning) and `recorded_drops` (count) beside the verdict, so a reader sees
  that a stem passes on a recorded drop and not on identity.

**RECOMMENDATION: O3 with R-a to R-d.** J8 reads "the kept stems read the old
loader's series, except exactly the bars CL-1026's rule drops and records, each
one re-derived from the bytes". It is the only option green on the live cache
that also catches a fault in the rule itself (12 of 12 vs O2's 0 of 12). The
alternative for Hussain: **O4** (751 read strictly: a tie must read the old
bytes, so CL-1026 must not run on a tie), which is a code change to CL-1026's
built rule and puts NOVO-B.CO's 2x holiday bars back on the money path at a
tie; not recommended. If he says no to O3, O0's red stands and the row goes to
O4 as a new row against CL-1026, never an allowlist.

**Break-test of the recommendation (addendum 411's seven items):**
- *Reused holdout.* No fitted parameter; the step-1 plants chose nothing that
  the gate then re-scores on the same draw: the gate uses fresh synthetic
  worlds and seeds.
- *Hindsight labels.* The truth of a planted drop (traded day, value, gap) is
  set by the plant before J8 reads it; no outcome leaks.
- *Small N per cell.* Live leg is a census (436 kept stems, 2 with drops,
  23 dropped bars); the rule-defect plant ran on 12 stems: reported as
  counts, and the gate widens it to 300 synthetic worlds per seed.
- *Uncounted trials.* Five options (O0-O4), two other-way sources, four
  refinements, all reported.
- *Cost differences.* No cost read; J8's run time unchanged in order (one CSV
  re-read per DROPPED stem: 2 today).
- *A settled ruling it re-opens.* 751's "a tie reads byte-identically" is
  NARROWED by the bars CL-1026 records: that narrowing is what CL-1026 did on
  2026-12-02 without saying so (its section 7 kept only the tie-break); this
  row names it and routes it as R-CL1293-1. CL-279's tie-break and CL-1026's
  rule are unchanged.
- *An existing module it duplicates.* `vendor_non_trading.drop` decides drops;
  J8's re-derivation checks them and must NOT call it (R-b). `tests/
  test_cl1026_zero_volume_bars.py` tests the rule on fixtures, not the money
  path's live series against the frozen loader. No duplicate.

### Break test F47-HELD-BOOK-SERIES-KEY#1
- attack the check's own claim :: `research/cl1293/measure_rule_bug.py`
- include files I did not write :: `adaptive_apex/series/vendor_non_trading.py`
- vary the world size :: `research/cl1293/options_run1.json`
- try the obvious fix and show it is wrong :: `research/cl1293/measure_options.py`
- walk the seven routing steps in order :: `research/R-CL1293-1-j8-recorded-drops.md`
- a declared gap bounds an ABSENCE, never a VALUE :: NOT PERFORMED (no declared gap is read here: CL-1026's record is a measurement of each bar, re-derived, not an "unmeasured" declaration)

## 9. Step 4: pre-registration (committed alone, before the gate)

**Four-step: step 4 of 4**

**The gate:** `scripts/mc_r_cl1293_1_j8_drops.py`, committed alone after this
section. It holds the recommended reading itself, `j8_drop_failures(old, res,
snap, stem)` (O3 with R-a to R-d), and J8 of `scripts/
mc_cl279_money_path_source.py` will call THAT function, so the gate scores the
code that ships, not a copy.

**Worlds.** Per seed, 300 synthetic stems in a throwaway folder, each an
`{stem}_ohlcv.csv` (date, open, high, low, close, adjusted_close, volume) of
200 to 800 weekday bars, ending on or after its sibling so `resolve` takes
`_ohlcv` (a tie in about half), and, in 90% of worlds, an `{stem}_daily.csv`
(date, value) sibling. Drawn per world: 0 to 10 vendor holidays (volume 0.0
in `_ohlcv`, absent from the sibling, inside its span); 0 to 10 zero-volume
days the sibling DOES carry (the rule must keep them); 0 to 3 zero-volume bars
outside the sibling's span (kept). Values a random walk.

**Arms** (one `resolve` per world and arm; the old loader is
`scripts/measure_cl279_before_after.old_load_adjusted_series`, unchanged):
- **GREEN, healthy:** the shipped `adjusted_source.resolve`.
- **P-RULE:** `vendor_non_trading.drop` patched to also drop (and record) the
  first bar with volume > 0 after the first recorded holiday (or the first
  such bar).
- **P-GAP:** one bar removed from `resolve`'s rows, unrecorded.
- **P-VALUE:** one served value multiplied by 1.001.
- **P-VERSION:** the record's `rule_version` set to 2.
- **O2 arm (reported, not judged):** O2 (old loader through the same
  `drop`) on P-RULE.

**Seeds.** Fixed 1293 and 7; fresh = the run day as YYYYMMDD.

**Criteria, fixed now:**
- **K1** GREEN: `j8_drop_failures` returns no reason in every world of every
  seed.
- **K2** each of P-RULE, P-GAP, P-VALUE, P-VERSION returns at least one reason
  in every world it applies to (P-RULE and P-VERSION apply where a sibling
  exists; P-GAP and P-VALUE everywhere), on every seed.
- **K3** the real leg on the live cache (`real_leg(shipped())` after the
  build): J8 PASS, with every kept stem whose series is not byte-identical
  carrying recorded drops (LRLCY_US and SGLN_LSE today, or whichever the cache
  then holds, named).
- **K4** reported, not judged: O2's catches on P-RULE (step 1 measured 0 of 12).

A K1-K3 failure is recorded as found and the recommendation revisited in a new
step 3, not tuned here. **Prediction:** K1-K3 hold; K4 near 0.

## 10. Step 4: results (against the pre-registration 23bfdf3c)

Run 2026-12-11: `py -3.14 -I scripts/mc_r_cl1293_1_j8_drops.py --live
C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod --fresh 20261211 --out
artifacts/r_cl1293_1/gate_run1.json`. **Verdict GREEN.** One harness change
after the gate commit d0c19393, before this run, committed with these results:
`--live PATH` names the repository whose `data/cache` and registry the real leg
READS (each stem copied to a temp snapshot first), because a session worktree
carries no live stores (§28.F). No criterion, arm or seed changed.

| Seed | Worlds (with sibling) | Worlds with drops (bars) | K1 healthy fails | P-RULE caught | P-VERSION caught | P-GAP caught | P-VALUE caught | K4 O2 on P-RULE |
|---|---|---|---|---|---|---|---|---|
| 1293 | 300 (276) | 247 (1,415) | 0 | 276/276 | 276/276 | 300/300 | 300/300 | 0 |
| 7 | 300 (275) | 257 (1,377) | 0 | 275/275 | 275/275 | 300/300 | 300/300 | 0 |
| 20261211 | 300 (272) | 242 (1,281) | 0 | 272/272 | 272/272 | 300/300 | 300/300 | 0 |

- **K1 holds**: 0 of 900 healthy worlds fail, 4,073 recorded drops all
  re-derived from the bytes; every world resolved onto `_ohlcv` as drawn.
- **K2 holds**: every plant caught in every world it applies to, every seed.
- **K3 holds** (real leg, with the uncommitted build in this tree): J8 PASS on
  the live cache, 436 kept stems, `fails` empty; the two stems not
  byte-identical are LRLCY_US (1 recorded drop) and SGLN_LSE (22), both with
  no J8 reason.
- **K4 (reported)**: O2 catches 0 of 823 rule-defect worlds, as step 1's 0
  of 12 predicted. The case for O3 over O2 is now our own measurement, not
  only B sources.

**Agreement:** the three legs agree that O0 (red on ruled behaviour) and O1
(allowlist) fail; code and measurement agree that the drops are exactly
CL-1026's record. They DISAGREE on one point: the vault's 751 text ("a tie
reads byte-identically") against CL-1026's built drop. The measurement cannot
settle that; it is the ruling R-CL1293-1 asks, with O3 recommended and O4 the
alternative.

**Simulation leg:** scripts/mc_r_cl1293_1_j8_drops.py

The plants `tests/test_cl1293_j8_recorded_drops.py` (5 tests, RED on HEAD 976394e1 for the pre-registered reason, 5 passed with the build) land with the build, after the ruling.

## 11. Step 4: pre-registration, replication (committed alone, before the wrapper gate)

Section 10's run was GREEN, but the gate it ran had a harness change (`--live`)
that landed in the results commit 3ef24940, not alone before the run
(ask_readiness G1). That run cannot stand as the simulation leg and is not
cited as results. Section 9's gate is NOT edited again. It is the gate under
test, pinned by its git blob **580ec960bc05dafade7e12dac16794fdf018dafd**
(as of 3ef24940).

Gate `scripts/mc_r_cl1293_1_rep.py`, committed ALONE after this section:
- checks the blob, loads the pinned gate unchanged, and runs its `main` on
  seeds 1293 and 7 and a fresh seed (the run day as YYYYMMDD), 300 worlds per
  seed, with the real leg reading the live tree's cache read-only;
- RED plants, GREEN twin and shared path: section 9's, read from the pinned
  gate's own output.

**Prediction, fixed now:** section 10 reproduces exactly on seeds 1293 and 7
(same per-seed counts: 1293 -> 276 with sibling, 1,415 bars dropped; 7 -> 275,
1,377); K1-K3 hold on every seed; K4 O2 catches 0. The real leg: J8 PASS, the
not-byte-identical stems each with recorded drops (LRLCY_US and SGLN_LSE if
the cache still holds them so). Exit 0 only if the pin holds and K1-K3 hold.

## 12. Step 4: results (against the pre-registration 03428eaa)

Gate `scripts/mc_r_cl1293_1_rep.py` (aa5c19e0, committed alone, unedited
since) ran the section-9 gate at its pinned blob 580ec960 (pin held), 2026-12-11:
`py -3.14 -I scripts/mc_r_cl1293_1_rep.py --live
C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod --fresh 20261211 --out
artifacts/r_cl1293_1/rep_run1.json`. **Verdict GREEN; the prediction held.**

| Seed | Worlds (with sibling) | Worlds with drops (bars) | K1 healthy fails | P-RULE caught | P-VERSION caught | P-GAP caught | P-VALUE caught | K4 O2 on P-RULE |
|---|---|---|---|---|---|---|---|---|
| 1293 | 300 (276) | 247 (1,415) | 0 | 276/276 | 276/276 | 300/300 | 300/300 | 0 |
| 7 | 300 (275) | 257 (1,377) | 0 | 275/275 | 275/275 | 300/300 | 300/300 | 0 |
| 20261211 | 300 (272) | 242 (1,281) | 0 | 272/272 | 272/272 | 300/300 | 300/300 | 0 |

- **Reproduced:** seeds 1293 and 7 match section 10 exactly (the PREDICT
  literal: 276 / 1,415 and 275 / 1,377).
- **K1 holds:** 0 of 900 healthy worlds fail over 4,073 recorded drops.
- **K2 holds:** every plant caught in every world it applies to, on every seed.
- **K3 holds:** real leg on the live cache (read-only, with the uncommitted
  build in this tree): J8 PASS, 436 kept stems, no fails; not byte-identical
  only LRLCY_US (1 recorded drop) and SGLN_LSE (22), each with no J8 reason.
- **K4 (reported):** O2 caught 0 of 823 rule-defect worlds.

**Agreement:** code and our measurement agree that J8's red is exactly
CL-1026's recorded drops, and that O3 alone is green on the live cache while
catching a defect in the rule itself (O2 0 of 823). The B sources agree
against O0, O1 and O2; the C source and Zinkevich Rule 32 argued the other way
and were broken in section 8. **They DISAGREE** on one point the measurement
cannot settle: the vault's 751 text ("a tie reads byte-identically") against
CL-1026's built drop. That is the ruling R-CL1293-1 asks: O3 recommended, O4
the alternative.

**Simulation leg:** scripts/mc_r_cl1293_1_rep.py

## Dated note, 2026-12-22 — sources read in full (Hussain's rule, addendum 1833)

- **Breck et al. 2019, "Data Validation for Machine Learning", Proceedings of SysML 2019: now READ IN
  FULL** (body, sections 1-7; appendices A and B not read;
  https://mlsys.org/Conferences/2019/doc/2019/167.pdf, sha256 prefix 4c26718460681e3c). The quote holds
  (abstract). The body supports the row's use. Section 4 detects feature skew between two data paths
  "by a key-join between corresponding batches of training and serving data followed by a feature
  wise comparison", and treats the mismatch as an anomaly to alert on, not to suppress (against O1).
  Section 1: on-call engineers "tend to ignore alerts that are either spammy or not actionable",
  which bears on O0. Its NOT USED mark is lifted. Grade stays A as cited, with this note's own
  caveat: an industrial deployment report, not replicated.
- **Sculley et al. 2015, "Hidden Technical Debt in Machine Learning Systems", NeurIPS 28: now READ IN
  FULL** (all 9 pages,
  https://papers.nips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf, sha256
  prefix 1a67da09a8bd5ba9). Section 3 names data dependencies, and section 2 boundary erosion, as debt:
  the row's "context only" use holds. Its NOT USED mark is lifted, and it stays context only.
- Barr et al. 2015 and Vaughan 1996 stay **NOT USED** (abstract only; secondary only). Vaughan is
  asked of amos-assistant.
