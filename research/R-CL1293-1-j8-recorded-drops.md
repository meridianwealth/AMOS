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
| A | Barr, Harman, McMinn, Shahbaz, Yoo, "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5):507-525, 2015 (abstract only) | *"Test oracle automation is important to remove a current bottleneck that inhibits greater overall test automation."* | frames the question (what makes the expected output correct); nothing on oracle independence is cited from it |
| A | Breck, Zinkevich, Polyzotis, Whang, Roy, "Data Validation for Machine Learning", SysML 2019 (abstract; an industrial deployment report, not replicated) | *"the ability of ML pipelines to soldier on in the face of unexpected patterns, schema-free data, or training/serving skew"* | a mismatch between two data paths is an anomaly to DETECT, not suppress: against O1 |
| A | Vaughan, *The Challenger Launch Decision*, U. Chicago Press 1996 (read secondarily, Columbia Magazine) | *"mistakes themselves are socially organized and systematically produced."* | a check left red becomes the accepted norm: against O0; exemptions grow by the same process: against O1. An analogy, not a measurement of test suites |
| A | Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015 (abstract only) | lists data dependencies and boundary erosion as debt | context only |
| B | Eagle, "Change-Detector Tests Considered Harmful", Google Testing Blog, 2015-01-27 (Google sells testing and developer tooling) | *"it is a transformation of the same information in the code under test"*; *"Change detectors provide negative value"* | against O2 (an oracle rebuilt from the new rule repeats it) and against O0 (fails on every change, catches nothing). Scope: mock call-order tests, not data golden masters |
| B | Feathers, "Characterization Testing", blog 2016-08-08 (sells *Working Effectively with Legacy Code*) | *"We need to know when we are changing existing behavior regardless of whether we think it's right or not."* | every behaviour change must show: against O1; each known change named and accounted for: for O3 |
| B | Zinkevich, "Rules of Machine Learning", Google for Developers (Google sells cloud ML) | Rule 37: *"a discrepancy here probably indicates an engineering error."* Rule 32: *"Re-use code between your training pipeline and your serving pipeline whenever possible."* | Rule 37 for exact comparison (against O1); **Rule 32 argues the other way**: shared code, O2's structure (its aim is two pipelines not drifting, not oracle independence) |
| C | ApprovalTests project site | *"Re-approve so it continues to work"* | **argues the other way**: re-baseline the golden copy on an intended change rather than carry exceptions |
| E | (the gap) | — | whether O3 catches a planted bad drop O2 passes: pre-registered below (step 4) |

**What the grades support.** No A source tests O1-O3 directly; the A rows
frame the question and argue against O0 and O1. The case against O2 and for
O3 rests on B (Eagle, Feathers) plus our own step-1 measurement (O2 caught 0 of
12 rule-defect plants, O3 12 of 12), so O3 vs O2 is carried as E and gated.
The re-approve practice (C) and Rule 32 (B) are the sources arguing the other
way; section 8 breaks each.
