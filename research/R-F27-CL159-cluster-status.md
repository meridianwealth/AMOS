# R-F27-CL159 — the cluster tool reports OPEN work, and its known-failure list is verified

*Fault CL-159, cluster F27-FAULT-INTAKE, 2026-10-08. Written before the
build was adopted; the decisions in section 5 rest on the A rows only.*

## 1. The gap, named (R3)

**Missing:** any notion in `tools/fold_clusters.py` of a cluster's
REMAINING work, and any check on the "known failures" it prints.
**What the system did in its absence:** every display printed
`len(c.rows)`, the rows the map ever held; `waves()` packed a cluster's
folded rows' modules as contention and let DONE clusters steer the order;
the KNOWN TEST FAILURES block was a literal list; the WAITING ON THE OWNER
block grepped cluster notes for the words "BLOCKED ON A RULING"; and
`TIER_GATE`, declared with "This is the gate", was read by nothing.

## 2. Station 1 — measured on our own stores, 2026-10-08

* **Overstatement, measured.** Of the live clusters, `F21-GOVERNANCE-TOOLING`
  read "7 fault rows" with **6 folded and 1 open**; `F27-FAULT-INTAKE` read
  "2 rows" with 1 folded. Across live clusters, 7 of the 78 rows shown were
  already folded. The row's own instance (F01, 7 rows, 2 open) had since
  folded completely — the instance moved, the defect held.
* **The literal list, measured.** Running the five listed tests takes
  **0.64 s**: four FAIL, `test_the_fault_log_parses_as_an_issuance_site`
  **passes**. It was listed at 11:59 on 2026-10-07 (`8ef2016`) and repaired at
  16:56 the same day (`323739e`, addendum 630): **stale within five hours**,
  wrong for a day. One of the four survivors moved meanwhile: the opportunity
  replay reads detection **17** against the handover's 16.
* **The owner block, measured.** It printed nothing. Derived from the sitting's
  live queue it names **9 live clusters** with open rows waiting on a ruling.
* **The tier gate, measured.** Wave 1 held three tier-3 clusters (F48, F49,
  F51) beside open tier-1/2 work, while `tools/gen_build_orders.py`'s
  `order()` honoured the ruling — two owners of one ruling disagreeing, which
  under R4 clause (a) is the finding. The ruling ("yes so we do tier 1 and 2
  first then tier 3s", Hussain 2026-10-06) is quoted verbatim in both files'
  comments and **is not in the ledger**; see section 5.
* **Folded-row contention, measured.** `F46-REGISTER-SHAPE-UNWATCHED` sat out
  of wave 1 only because F27's FOLDED row CL-117 names `id_registry.py`.
* The kickoff block `gen_build_orders.py` emits — the block the owner pastes —
  carried "609, 610, 611 are the newest" (the newest is 651) and pointed at a
  frozen handover for the failure list.
* **The known-failure attributions, re-verified.** A first draft cited
  addendum 609 for all four; 609 names none of them. The attribution is the
  L10 handover's section 1; the addenda that introduced the tests are 453,
  574, 446 and 566. Each failure is owned by a fault logged the same day,
  CL-155 to CL-158.

## 3. Literature and practice (graded)

| Grade | Finding | Source |
|---|---|---|
| A | Storing a derivable value costs update time and needs a stated consistency constraint the system cannot deduce. (Foundational theory, not an empirical result.) | Codd, "A Relational Model of Data for Large Shared Data Banks", CACM 13(6), 1970, §2.2–2.3 |
| A | A copy written beside the thing it describes is mostly not updated when that thing changes: "most of the code change categories rarely trigger changes in the related method and class comments". | Wen, Nagy, Bavota, Lanza, ICPC 2019 (1,500 systems; agrees with Fluri et al.) |
| A | "in the limit, ignoring the failure every time is equivalent to removing the test". | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 |
| A | 82% of flaky-test fixes repaired the test; 2% quarantined it "for a later fix". | Parry et al., "A Survey of Flaky Tests", TOSEM 2022 (read through Parry's Sheffield thesis, which reproduces it) |
| A | Developers who meet flaky failures more often "may be more likely to ignore potentially genuine test failures" (n=170, one study: A−). | Parry, Kapfhammer, Hilton, McMinn, ICSE-SEIP 2022 |
| B | Tests move both ways and Google records FAILED-to-PASSED as well as breakages (Google's own CI, self-reported). | Memon et al., "Taming Google-scale Continuous Testing", ICSE-SEIP 2017 |
| B | An unexpected pass can be made to FAIL the suite: "This will make XPASS ("unexpectedly passing") results from this test to fail the test suite." | pytest docs, "How to use skip and xfail" |
| B | XPASS is its own result, "generally because the feature they test was broken and has been fixed"; expected failures can be declared OUTSIDE the test file. | LLVM lit Command Guide |
| B | Every expectation line must carry a bug id ("the linter will complain about lines missing them"); fixing beats listing; long-sitting entries are moved to a stale file; expectations are TYPED (Failure / Crash / Timeout). | Chromium `docs/testing/web_test_expectations.md` |
| B | Expectations live in metadata beside the tests, never inside them. | web-platform-tests wptrunner docs (fetch-tool paraphrase) |
| C | **Against:** "tests keep getting thrown into quarantine and forgotten, which means your bug detection system is eroding"; cap quarantine at 8 tests or a week. | Fowler, "Eradicating Non-Determinism in Tests", 2011 (consultancy anecdote) |

**CITED AND NOT QUOTED, shaping nothing:** Codd 1971/72 normalisation;
Aghajani et al. ICSE 2019; Lam et al. ICSE 2020 (PDF unreachable); Chromium's
unexpected-pass finder (404); Rahman & Rigby FSE 2018 (read only through Parry).

**Gap in the literature:** no source read measures how often a declared known
failure silently starts passing. **E — worth pre-registering:** count, per
month, the entries `tools/known_failures.py` reads PASSES, CHANGED or
NOT_COLLECTED. CL-159 is one observation: 1 of 5 in a day.

## 4. Reconciling the three sources

* **Code vs vault.** The code printed totals; the vault's own rows (CL-117's
  fold note, F56's note) already treated a partly-folded cluster as a normal
  state. The code was behind the record, not the other way round.
* **Code vs code.** `waves()` and `gen_build_orders.order()` disagreed on the
  tier ruling. The ruling's verbatim text sits in both; the waves were simply
  never wired to it (a643029 added the constant and the parameter and no
  reader). Unbuilt intent, not a changed mind.
* **Research vs the obvious fix.** The obvious fix — delete the list and say
  "take your own baseline" — loses the ATTRIBUTION, which no run can derive.
  The literature's answer (lit, Chromium, wpt) is a declared expectation file
  plus loud unexpected-pass detection, which keeps the judgement and computes
  the state. **The counter-argument (C) argues against UNBOUNDED, UNOWNED,
  UNCHECKED lists — exactly the CL-159 defect — and not against a computed
  state.** No source argued that a stored count beats a derived one.

## 5. Decisions, and the break tests that shaped them

1. **Displays derive OPEN rows** (`open_in`, `folded_in`, `rows_label`); the
   map keeps every row as the record of which cluster folded what. Decided on
   Codd and Wen (A).
2. **The known-failure list is an attribution with a computed state** —
   `tools/known_failures.py`, outside the test files (lit, wpt: B shaping; R3
   forbids marking a failing test xfail). States: FAILS, CHANGED, PASSES,
   FLAKY, NOT_COLLECTED, UNVERIFIED. **The unexpected pass is loud** (pytest
   strict, lit XPASS: B; Luo: A): `tests/test_known_failures.py` goes red in
   the same run a declared failure turns green.
3. **IMPROVISED BEYOND THE SOURCES, then broken:** masking by test id alone is
   Luo's "equivalent to removing the test" for any NEW failure in a known
   test. Each entry carries a `signature` from its own assertion message; a red
   whose message lacks it reads **CHANGED**, never FAILS. Chromium's typed
   expectations are the nearest precedent (B). Signatures are chosen to
   survive a moving store (the count may change, the shape may not).
4. **Every entry names its owning fault** (Chromium's bug-link rule, B),
   checked against the live register.
5. **Age shown, flagged AGED past 14 days — chosen a priori, PROVISIONAL.**
   **No size cap**: its only basis is Fowler (C), which shapes and never decides.
6. **FLAKY, not PASSES, unless green on 3 of 3 runs** — chosen a priori; a
   test failing with probability 0.5 reads PASSES falsely 12.5% of the time,
   and the next run corrects it.
7. **The tier gate is enforced in `waves()`**, alone clusters included;
   `gate_tiers=False` keeps the old packing for comparison. **Self-resolved,
   PROVISIONAL pending Hussain's confirm:** the ruling exists only as a
   verbatim quote in two code comments, not as a ledger entry. Enforcing it
   resolves a contradiction between two owners toward the text both quote; it
   changes only which clusters a listing suggests, never what runs.
8. **The owner block reads the sitting's live queue**, as `--blockers` does.

**Break tests run.** `scripts/mc_cluster_status.py` — seeded random cluster
worlds through the REAL functions, 1,500 worlds over 3 seeds: the twin holds
I1–I5 on every world; each pre-CL-159 behaviour planted alone goes RED
(totals fail I1 on 1,500 worlds, the ungated waves fail I5 on 1,013, DONE
clusters in waves fail I2 on 858, the literal list fails K1). **The gate's
first draft was itself broken twice**: its fixed seed equalled the run day's
fresh seed, so a run on 2026-10-08 had two distinct seeds and not three; and
I4 (no wave shares an open surface) could have held vacuously — the twin now
counts worlds with a multi-cluster wave (1,246 of 1,500) and refuses GREEN at
zero. Two runs are byte-identical.

**The adoption checklist.** Reused holdout, hindsight labels, small N per cell,
uncounted trials: not applicable — no statistic is fitted or selected. Cost
differences: none. A settled ruling it re-opens: none; HC-39d ("the register is
never edited by a tool") is untouched — nothing here writes the register. An
existing module it duplicates: `tools/capability_inventory.py --check` for
"known fail", "known_failure", "xfail" found nothing; `--blockers` already read
the sitting, and the owner block now reuses that read rather than a second one.

**What it does that the check does not require (R3):** the CHANGED state, the
owner rule, the age flag and the tier gate. None is needed to make CL-159's
two symptoms disappear.

**Agreement:** the three legs agree. The A rows (Codd, Wen) decide that state
is derived rather than stored; the A rows on test failures (Luo, Parry) and
the B mechanisms (pytest strict, lit, Chromium, wpt) agree that a declared
expectation must fail loudly when it stops holding, and the one C source
against known-failure lists is answered rather than contradicted — its
objection is to unowned, unchecked, invisible lists. The simulation agrees:
every invariant holds on the twin and every pre-CL-159 behaviour is caught.
Where they disagree is the cap, which the C source wants and no A source
supports; it is not adopted.
