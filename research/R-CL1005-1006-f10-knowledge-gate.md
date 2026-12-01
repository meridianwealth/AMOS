# R-CL1005 / R-CL1006 — the F10 knowledge-and-bounds gate: a worktree crash, and a calibration that moved

Session A3, worktree wt-A3, 2026-11-30. Both rows joined F10-LOOP-COST-INPUT (A3's hand) after the CL-913 hand-off.
They were logged by A6 from the F74 / CL-958 census (`research/R-CL958-promotion-reds-owners.md`).

**Four-step: step 1 of 4**

## 1. Route (R4), both rows, in order

The defect claims, as logged in vault `05-build/open-items.md`:
- CL-1005: *"`inv_calibration`, where `got = (d.case, ...)` reads `d` BEFORE the `d is not None` guard on the next
  line"*. In the release export it says: *"the gate's verdict is a crash, not a verdict on cost knowledge"*.
- CL-1006: *"ATEYY.US derives THIN_ROLL 47.36 bps where the registry and the rule's docstring say 56.00"*.

1. **Our cached data.** The four 15-minute series I5 reads (`data/cache/{AMD,CHRW,AIQUY,ATEYY}_US_15m.csv`) are
   DECLARED live state for this gate in `scripts/gate_state_manifest.json` (CL-424, RULED, addendum 951). The
   release lane copies them in: the promotion log `data/governance/promotion_runs/2026-11-30.log` line 9 reads
   *"declared gate state carried: 14; absent from live: none"*, and line 318 reads *"gate
   scripts/mc_f10_cost_knowledge_and_bounds.py: RED rc 1 in 51.7 s"*. The twin the gates run in is built by the
   same `_hermetic_release(..., with_artifacts=True)` (`tools/release.py` `_twin_identity`), which calls
   `_copy_declared`.
2. **The failing thing's docstring:** `inv_calibration` (CL-224) reproduces the v1 and v2 registered figures.
3. **Provenance and scope.** The v1 figures (ATEYY 56.00, AIQUY FLOOR_OR_CONSTANT) were derived on 2026-09-22 from
   the cache as it stood then. Those bytes are not in git: no commit on any ref touches `data/cache/*_US_15m.csv`,
   the evidence snapshot branch `evidence/live-stores` holds no `_15m.csv`, and no fingerprint record names them.
   **The bytes under the v1 registered figure cannot be read today.**
4. **Who consumes the value.** Creation charges ATEYY's registered schedule (`execution/cost_registry.py`). The
   release lane reads this gate RED.
5. **The store that records what happened.** `data/governance/gate_verdicts.jsonl` has release_gate RED for this gate
   on 2026-11-28 (41.0 s), -29 (41.4 s) and -30 (51.7 s). A6 reports the last GREEN as 2026-11-13 (a close at
   2e8dc1cf). A6 also ran the code with `REPO` and the working directory set to the live tree: *"RED: 9 of 10
   invariants hold"*, with I5 the one failing.
6. **The ledger.** Neither row has a disposition, and no ruling exists to re-ask.

**What the routing finds.**
- **(a) A contradiction between two owners, which is a finding (R4 clause a).** CL-1005's evidence cell says the
  release lane's verdict is the crash. The promotion log says the declared files were carried and nothing was
  absent, and A6's own live-tree run is RED on I5 only. So the release RED is CL-1006's calibration miss, not
  CL-1005's crash. CL-1005's crash is real only where the files are missing: a worktree, or any copy that does not
  carry them. Its claim about the release lane does not hold. CL-1006 is what turns the release lane RED.
- **(b) CL-1005's code defect stands as written.** `inv_calibration` reads `d.case` before `d is not None`. A
  missing series turns an invariant into an AttributeError, and the guard on the next line never runs.
- **(c) CL-1006's question is not engineering's to close.** The registered v1 figure stands on bytes that cannot
  be read today. On today's bytes, for the same closed window [2025-09-22, 2026-09-22), the rule derives ATEYY
  47.36 and AIQUY 15.38 (A6, both before and after the only nearby code change). Every way to make I5 green moves
  a number or a check: re-deriving and restating the registered figure is a cost number in a decision path; moving
  the gate's expected value is a check change (R3, which forbids it in the act of a build). So step 6 of the drill
  classifies CL-1006 as **STOP, parked for the sitting**, with a four-step ask.

## 2. What is buildable now, and what is not

- **CL-1005 (eng):** compute `got` after the None guard. Where a series is missing, report the invariant as
  UNMEASURED with the file named, never as an AttributeError and never as GREEN. That is the same shape as
  CL-913. It does not touch I5's criterion, and it does not make the release lane GREEN: the release lane carries
  the files, and its RED is CL-1006.
- **CL-1006 (parked):** the four-step ask. A first sketch of the options, to be broken one at a time in steps 1-3:
  (A) restate ATEYY and AIQUY v1 as known now, by bitemporal correction, from today's bytes;
  (B) keep v1 as registered, and move I5 to assert reproduction only where the bytes a figure stood on are
  pinned and readable, reading UNMEASURED otherwise (a check change on its own route, 46.3 or 51);
  (C) pin today's bytes for the four names (a fingerprint or a snapshot) so the next vendor revision is caught
  against a recorded state, together with A or B.
  The money question (is 56.00 or 47.36 the better charge for ATEYY) is Hussain's.

RULINGS: none yet. CL-1006 will carry one ask, R-CL1006-1, after its four steps.

## 3. CL-1005, the build (2026-11-30)

**Differential.**
- (G1, chosen) The invariants dereference a None derivation before guarding. Evidence: line 330
  `got = (d.case, ...)` and line 424 `share_price_usd=d.share_price`, with the guard after or absent. Both plants
  raised exactly the logged AttributeError on HEAD 7cd9cf6a.
- (G2) The gate cannot reach its stores in the release lane. Ruled out by section 1: the declared series are
  carried, none absent.

**Gap.** What is missing: a verdict for a registered name whose series cannot be read. Today the invariant
raises, the gate exits through a traceback, and every other invariant's reading in that run is lost with it.

**Classification.** Eng. No number moves, and no criterion moves: a missing series could never hold before, and
it cannot now. Only the form of the failure changes, from a crash to a named UNMEASURED.

**Pre-mortem.** (a) UNMEASURED is read as a pass. It returns `ok False` and the gate reads RED. (b) A partial
series makes `derive_us_equity` return an object, not None. That is the derivation's own case and is not changed
here. (c) The release lane's RED persists, because it is CL-1006, which is named.

**Research.** The vacuity and shared-state sources are graded and quoted in
`research/R-CL913-gate-plant-own-world.md` (Ball and Kupferman A; Luo et al. FSE 2014 A; one C source arguing the
other way). Nothing new is claimed here beyond them.

| Grade | Source | What it carries here |
|---|---|---|
| A | Ball and Kupferman, "Vacuity in Testing" (via R-CL913) | a check with nothing to check must say so, not pass |
| A | Luo et al., FSE 2014 (via R-CL913) | a check whose result depends on external files fails by the file's state |

**Reconciliation.** The code crashed. The vault row read the crash into the release lane. The release log
contradicts that reading (section 1). The research says to name the missing input. The build names it, and the
row's release-lane claim is corrected here, not silently dropped.

**Measured on this tree.** Derived from data, the promotion log of 2026-11-30 (section 1). wt-A3 has no series.
The gate on HEAD crashed. After the build: "RED: 6 of 10 invariants hold", with I5 and I6 naming each missing
file as UNMEASURED.

**Simulation leg (planted run):** tests/test_cl1005_knowledge_gate_absent_series.py

Two plants RED on HEAD 7cd9cf6a ("'NoneType' object has no attribute 'case'" and "'share_price'"), and the twin
GREEN. After the build all 3 pass. Focused: 38 collected, 38 passed.

**Break-test.** Reused holdout: none. Hindsight labels: none. Small N: not a rate. Uncounted trials: one build.
Cost differences: none. A settled ruling it re-opens: none, and the CL-424 manifest is untouched. An existing module
it duplicates: none (`_unmeasured` is a message helper).

**Agreement:** the code (the plants' AttributeErrors on HEAD, a named UNMEASURED after), the record (the promotion
log carries the declared series, so the release RED is not this crash) and the research (a check must say when it
has nothing to check) agree that CL-1005 is the worktree's crash only. **They disagree with the row's own release
claim**, which this note corrects. CL-1006 stays the release lane's RED, parked for its ask.

## 4. CL-1006, the provisional build (2026-12-01, session A11, worktree wt-A11)

Built PROVISIONAL under Hussain's standing rule that a ruling never parks a build: R-CL1006-1 is READY
(`tools/ask_readiness.py`: prereg 02f57467, results 1fdb3f00) and unruled. Built: part (1) K (nothing restated) and
part (3) C+S. Part (2) F, one regular-session quote-sampling day per name, is Hussain's act and is only recorded
here. The four steps are `research/R-CL1006-1-calibration-bytes-ask.md`; this section is the build only.

**Route.** Section 1 of this note, unchanged: the claim, its FILE (`scripts/mc_f10_cost_knowledge_and_bounds.py`
I5) and its QUOTE (*"ATEYY.US@v1 ('THIN_ROLL', 47.36) MISS want THIN_ROLL56.0"*), answered at step 5 (the gate
verdict store: commit c1991be5 GREEN 2026-11-12, RED 2026-11-24).

**Differential.**
- (G1, chosen) No record of the bytes a derived figure stood on: a vendor revision inside a closed window and a
  rule move read the same FAIL. Evidence: the same-commit discordance; `cell_cost.py` and `spread_estimate.py` at
  2e8dc1cf read 47.36 on today's bytes (A6, the row's evidence).
- (G2) The rule moved. Ruled out by the same evidence: one commit, two verdicts.
- (G3) The registered figure was wrong when registered. Ruled out: the 2026-10-17 record
  (`artifacts/f10_cost_knowledge_and_bounds_2026-10-17_cl311/result.json`) reproduced 56.0 then.

**Gap.** What is missing: the VINTAGE of a derived cost figure, the identity of the rows its derivation consumed.
What the system does today in its absence: I5 compares today's bytes with a figure of another vintage and reads
FAIL, the verdict it also gives a rule move, so the gate is RED nightly with no owner and the next vendor move
lands undated.

**Classification.** A check change and a ruling item, so PROVISIONAL (not eng-only). No registered figure moves
(`cost_registry.py` untouched), no venue order, no new number in a decision path: the one tolerance read is the
gate's own 0.01 bps (CL-224), and the observed pins charge nothing.

**Pre-mortem.** (a) STATE read as a hold: it reads `ok False` and the gate exits RED; the release still reads
FAIL until the ruling's accepted-reds entry (CL-474 route; entries only under a ruling naming the clause).
(b) A vendor that re-cuts the closed window every fetch makes the observed legs read STATE daily: that is surfaced
with both digests, not hidden, and would argue for (F) (the note's own "what would change this"). (c) A rule move
hidden under a STATE: the observed pins keep the rule under test on known bytes, and a rule move there reads
FAIL; a rule move that also lands on moved bytes reads STATE, the residual the prereg's I2 named (an output check
cannot see every rule move). (d) A window read with no digest dated as STATE: refused, an unread window fails
closed. (e) A registered row with no pin read by nothing: the gate fails I5 on any REGISTERED_US row without a
pin, and a test pins the sets equal.

**Research.** Graded and quoted in `research/R-CL1006-1-calibration-bytes-ask.md` section 2 (Croushore and Stark A:
a figure is a fact of its vintage; Croushore 2008 A, arguing the other way, for restating on the latest; Jensen et
al. A, transaction time is never rewritten; Roll 1984 A, biased and frequency-dependent). Nothing new is claimed.

**Reconciliation.** Code: I5 read FAIL across vintages. Vault: CL-1006 OPEN, the ask's recommendation K + F + C+S.
Research: record the vintage, keep the vintage's figure. Disagreement and why: the code predates any vintage
record (unbuilt intent); the build supplies it.

**Measured on this tree.** Derived from data: the live tree's `data/cache/<SYM>_US_15m.csv` (written 2026-11-30),
read 2026-12-01 by `calibration_pins.observe` over [2025-09-22, 2026-09-22): AMD 009dd03433ca9f90 (6,484 bars,
FLOOR_OR_CONSTANT), CHRW f9c5d25556229ddf (6,478, FLOOR_OR_CONSTANT), ATEYY 71d1dc93e97c6d36 (4,851, THIN_ROLL
47.36), AIQUY ed1e1bbd888e8fe2 (4,319, THIN_ROLL 15.38). I5 on the live cache after the build: STATE on ATEYY
and AIQUY v1 (the recorded move named), PASS on AMD and CHRW v1, PASS on all four observed pins and both v2 legs;
the plants case-collapsed, quote-ignored and future-quote still read I5 False.

**Simulation leg (planted run):** tests/test_cl1006_calibration_vintage.py, the prereg's three events on a
planted Roll world (gate `scripts/mc_cl1006_calibration_bytes.py` holds the Monte Carlo: CS reads STATE on 100% of
revisions and PASS on 100% of appends). The plant (a q = 0.10 revision inside the window) reads STATE with both
digests; the twin (an append after the window) reads PASS; a 30-day rule move on the pinned bytes reads FAIL. On
HEAD the module does not exist and I5 read the revision as a MISS. 7 collected, 7 passed.

**Break-test.** Reused holdout: none. Hindsight labels: the v1 STATE rests on a recorded observation made before
this build (A3, 2026-11-30), not on today's reading. Small N: four names, stated, not a rate. Uncounted trials: one
build. Cost differences: none, nothing charged changes. A settled ruling it re-opens: none; CL-424's STATE word is
reused as ruled (never PASS), and accepted_reds is untouched. An existing module it duplicates: none;
`series/fingerprint.fingerprint_rows` is reused for the digest, and `cell_cost.window_rows` is now the one window
reader (`_read_window` reads through it).

**What it does that the check does not require (R3).** `calibration_pins` is a record of derived figures' vintages
any charging reader can use, and `observe` dates the next vintage; the check needed only a STATE word.

**Agreement:** the code (I5 now names the moved vintage and still FAILs a rule move on pinned bytes), the record
(the same-commit discordance and the 10-17 record) and the research (a figure is a fact of its vintage) agree.
**They disagree on the release:** the gate still exits RED and the release reads FAIL until Hussain rules
R-CL1006-1 (3) and its accepted-reds entry names the I5 STATE clause; and the AIQUY 14.91 against
FLOOR_OR_CONSTANT contradiction stays his question.
