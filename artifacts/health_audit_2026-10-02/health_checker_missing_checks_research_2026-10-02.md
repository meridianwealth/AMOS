# Health checker — components for the missing checks, and for its own accuracy

Research, 2026-10-02. Follows the v10 audit (2026-10-01) and the grading of the
76 creation-loop faults in vault `05-build/open-items.md`.

Two inputs: (1) an inventory of what the estate already holds, by
`tools/capability_inventory.py --check` over twenty terms and by reading the
modules it named; (2) four literature passes, each required to mark every
source FETCHED (opened and quoted this session), FETCHED-S (read through the
fetch tool's summariser), or RECALLED. Extracted source texts are under the
session scratchpad in `hcres/`, `hc_research/`, `probe/`.

Evidence grades used below: A = peer-reviewed, standard, regulation or primary
vendor/protocol document; B = credible practitioner source; D = measured on
this machine this session (by a researcher's probe; not re-run by me).

---

## 0. What cannot be had

"Accuracy never compromised" is not achievable and no source claims it.
- No oracle is both sound and complete (Barr, Harman, McMinn, Shahbaz, Yoo, TSE 2015 — A, fetched).
- Recall is measurable only on a planted class: 73% of real faults are coupled to mutants, 17% to none (Just et al., FSE 2014 — A, fetched); mutation score correlates weakly with real-fault detection once suite size is controlled (Papadakis et al., ICSE 2018 — A, abstract).
- Precision is bounded by the base rate, not by monitor quality alone (Axelsson, TISSEC 2000 — A, fetched).
- Tamper-proof logging is not available; tamper-evident is, conditional on frequent audit (Crosby & Wallach, USENIX Security 2009 — A, fetched).

Best achievable statement: **compromise is detectable within a bounded time by
something that does not share the checker's fate.** Concretely: (a) every check
has fired on a known positive within the last drill period, or is named as
unproven; (b) a checker that did not run, did not read to the tail, or did not
emit a receipt is detected within one cycle; (c) a baseline or past receipt
changed without a recorded act is detected at the next audit; (d) precision and
plant-class recall are published with their denominators.

One correction to the audit: "145 of 201 monitors have never rejected" is a
prompt, not a defect. At Google 91.3% of test targets never failed (Memon et
al., ICSE-SEIP 2017 — A, fetched). Zero rejections in n only bounds the product
(share of bad items arriving) x (chance of rejecting one) at 3/n (Hanley &
Lippman-Hand, JAMA 1983 — A, fetched). Only a planted violator separates
"nothing bad arrived" from "cannot reject".

---

## 1. What the estate already holds

| Need | Held | State |
|---|---|---|
| Planted truth through the real judge | `scripts/plant_strategies.py` (sealed truth, real `judge_survivor`, leak trap), `scripts/plant_buckets.py`, `mc_edge_screen.py`, `mc_edge_screen_shapes.py`, `mc_edge_screen_shapes3.py`, `mc_discrimination.py`, `mc_bucket_concentration.py` | hand-run; no scheduled caller |
| Reachability | `adaptive_apex/governance/import_closure.py` (AST import closure incl. subprocessed runners) | import-level, not call-level |
| Spec edges | `scripts/mc_learning_wire_audit.py` — grades ABSENT / PRESENT / WIRED / STUBBED / MEASURED; STUBBED = "a loop calls it and feeds it a literal empty/None" | hand-written edge list, learning edges only, not scheduled |
| Live-path faults | `adaptive_apex/runtime/order_race_harness.py` (every ordering of venue events through the real bot), `mc_order_races.py`, `mc_exception_handling.py`, `mc_position_sync.py`, `mc_connectivity.py` | hand-run |
| Sequential validity | `scripts/mc_anytime_valid_gate.py` | measured twice, nothing built on it |
| Freshness / record | `data_vendors/freshness.py`, `data_vendors/quality_checks.py`, `contracts/observation.py` | vendor cache only |
| Atomic write pattern | `runtime/live_state_store.py` (tmp + `os.replace`) | not used by the series cache |
| Hash-chained receipts | `data/receipts/chain.jsonl` (executor and health crew) | not over the harness ledger |
| Discrimination, constant fields, two-owner agreement, read/write graph | nothing | new |

Already fixed since the audit by the other session: the reader now records
truncation and the PRODUCTIVE charts count the store rather than the read cap
(commit e7d6571, addendum 482); the T0 parity monitor no longer grades the whole
append-only history (addendum 478).

---

## 2. Group A — components that protect the checker's own accuracy

Build these first. A new check added to an unmeasured checker inherits the fault.

**A1. Verdict algebra and receipt reconciliation.**
States: GREEN-substantive (carries a witness: the rows that satisfied the
antecedent), GREEN-vacuous (store absent, zero rows, empty window), AMBER, RED,
NOT-RUN, ERRORED. NOT-RUN and ERRORED never render as a pass. Expected receipts
per run (from the spec) are reconciled against emitted, nightly; a shortfall is
a RED of its own.
Basis: 20% of specifications pass vacuously on first runs and "vacuous passes
always point to a real problem" (Beer et al., quoted in Kupferman, CONCUR 2006 —
A, fetched); FIPS 140-2 s4.9 fail-closed self-test (A, fetched); sample-ratio
mismatch as a symptom detector (Fabijan et al., KDD 2019 — A, fetched); GitLab
2017 and Knight 2013 (SEC Release 34-70694) — the signal existed and sat in a
channel nothing consumed.
Closes: the swallowed RED; the 65 no-content GREENs.
Limit: a vacuous pass is sometimes correct; it must be labelled, not failed.

**A2. Read attestation.**
Every receipt states rows read against rows available and the newest record's
age; a tail marker the monitor must report seeing.
Basis: ML Test Score monitor 4, staleness (Breck et al., 2017 — A, fetched).
Closes: grading the first 20,000 lines (partly fixed by e7d6571).

**A3. Write boundary.**
Store roots injected; drills and tests get a temporary root; a guard fails any
test process that opens a live store for writing; every baseline row carries a
writer tag (nightly / drill / test) and the reader refuses non-nightly rows.
Basis: hermetic tests "should not rely on a shared database"; a prober that
writes "will modify the state of production" (Software Engineering at Google
ch. 11, 14 — B, fetched).
Closes: `tests/test_health_third_sweep.py` and the self-test writing live baselines.

**A4. Frozen baselines.**
Each control limit comes from a named, dated baseline window that excludes the
point being judged; recomputed only by a recorded act; basis stored with the value.
Basis: "only change your control limits if you have a valid, compelling reason"
(NIST/SEMATECH e-Handbook 6.3.2 — A, fetched); baseline practice in Wheeler,
SPC Press manuscripts 250/251 (B, fetched). The exact sentence "exclude the
judged point" was not found in a source; it is implied, and Montgomery's Phase
I/II is recalled, not fetched.
Closes: the stall that raises its own deadline (Q30.A1).

**A5. Plant registry and kill matrix.**
Every monitor AND every estate gate carries at least one registered planted
violator and one planted conformer, run through the production code path on a
copy of the store it actually reads. Emits killed / survived per check and a
never-killed list. A check with no registered plant grades "undiscriminated",
never green.
Basis: pseudo-tested methods — executed, but nothing fails when the body is
removed — are 9-19% of unit-tested and 6-72% of system-tested methods
(Niedermayr, Juergens, Wagner 2016; Vera-Perez et al., EMSE 2019 — A, fetched);
SQLite mutates each branch and requires the suite to catch it (A, summariser);
rule of three.
Closes: the toy-gate drill; CL-20; CL-02.
Limits: a surviving plant may be equivalent — undecidable, needs a human (Jia &
Harman, TSE 2011 — A, fetched); 85% of unfiltered mutants were unproductive at
Google until feedback suppression (Petrovic et al., TSE 2021 — A, fetched), so
plants need a retire path; a plant proves rejection of that violator only, so
plant near the threshold too.

**A6. Outcome ledger and quarantine.**
Every AMBER/RED gets a disposition (true / false alarm / benign) by a named
actor; every fault found by other means gets a "which check should have caught
this" row. Yields per-check precision, plant-class recall, detection time, reset
time. Quarantine demotes and never silences: the check keeps running and writing.
Basis: SRE Workbook ch. 5 (B, fetched); Axelsson; "could easily mask a real
race condition" (Micco, Google Testing Blog 2016 — B, fetched); Firefox builds
with flaky failures had 234 crash reports against 2 for all-passing (Parry et
al., TOSEM 2021 — A, fetched).
Closes: false alarms unrecordable, so the authority ladder never moves. Your
fault log is the first set of "missed-by" rows.

**A7. Watchdog.**
(i) A known-answer test each cycle through the production path; failure puts
the checker in a declared error state and inhibits the GREEN summary. (ii) One
permanently planted positive whose RED must appear every night; its absence is
the alarm. (iii) A dead-man's switch on receipt count and newest stamp held by
something sharing no dependency with the checker. (iv) Hash-chained receipts.
Basis: FIPS 140-2 s4.9; Prometheus Watchdog runbook (B, fetched); AWS S3 2017
and Roblox 2021 post-mortems — the status tool depended on the thing that was
down (fetched); Crosby & Wallach.
Limit: a known-answer test proves the mechanism on one vector at one moment.

**A8. Spec-denominated coverage ladder.**
Denominator is the 331 spec questions. Rungs per question: specified -> wired ->
examines content -> has killed a plant -> has an outcome history. Headline is
the minimum across sections, never 201/201 against the wired set.
Basis: "taking the minimum of the scores aggregated for each of the 4 sections"
(Breck et al.); coverage "should not be used as a quality target" (Inozemtseva
& Holmes, ICSE 2014 — A, fetched).

---

## 3. Group B — components for the missing checks

**B1. Reach recorder (replaces "has a test" as WIRED).**
`sys.monitoring` `PY_START` with `DISABLE`, installed in each daemon and checker
process; records (file, function, process role, commit) once per function.
Verdicts: REACHED (seen in a production-role process); WIRED-UNEXERCISED (static
chain, not seen); TEST-ONLY; NOT-REACHED (no static reference AND no unresolved
dynamic site AND N days of runtime absence AND the recorder's canary seen every
day). Test-role processes never count as liveness.
Basis: PyCG precision 99.2%, recall 69.9% on small projects (Salis et al., ICSE
2021 — A, fetched) falling to precision 0.19 on entry-point chains (Jarvis,
arXiv 2305.05949 — A, fetched); "we cannot use test runs as a liveness signal"
(Google Sensenmann, 2023 — fetched); Meta SCARF requires both static and runtime
absence plus a waiting period (Shackleton et al., FSE 2023 — A, fetched).
Measured (D): ~0% overhead; saw functions reached via getattr, dict dispatch and
lazy import. Capturing the caller on every call costs +533% — do not.
Reuse: `import_closure.py` as the static prior.
Closes: CL-04, 28, 42, 51, 52; the unwired v8-v10 modules.
Limit: never-observed is not dead (error paths).

**B2. Store read/write recorder.**
`sys.addaudithook` on `open` and friends; emits (process role, function, path,
R/W, day). Verdicts: MATCH; MISMATCH (monitor reads X, consumer reads Y);
READ-BY-REPORTS-ONLY; UNWRITTEN-READ; NO-WRITER.
Basis: PEP 578 (A, summariser). Measured (D): ~1% on open+close.
Closes: CL-10 (no refresher), CL-20's wrong file, CL-21, first half of CL-48.
Limit: `os.path.exists` emits nothing; C-extension readers bypass it.

**B3. Design model and edge comparison.**
A machine-readable list of components, edges and stores from the loop specs,
each mapped explicitly to a code object. Compared against B1/B2 witnesses:
convergence / absence / divergence / unmapped %. Edge verdict CONSTANT when the
argument is a literal at the call site or its observed values have cardinality 1.
Basis: reflexion models (Murphy & Notkin, IEEE Computer 1997 — A, fetched);
term matching for traceability runs at 12.8-24.2% precision (Hayes et al., ISSE
2007 — A, fetched), so name matching is removed as a wiring signal.
Reuse: `mc_learning_wire_audit.py`'s grades and edge list, generalised.
Closes: CL-11, 21, 25, 27, 45, 50, 53, 55, 56.
Limit: the map is a human assertion; every Python conformance tool found stops
at import granularity.

**B4. Invariant miner (discrimination and constant fields, from records).**
Over every persisted column and every gate's (value, threshold, verdict):
CONSTANT, EQUAL(value, threshold), VERDICT-CONSTANT, dominant-value. A mined
invariant is a candidate; the verdict comes from a declared expectation ("this
field should vary").
Basis: Daikon (Ernst et al., TSE 2001; SCP 2007 — A, fetched).
Closes: CL-02, 03, 24, 36, 39, 56.
Limit: about a third of Daikon's inferred clauses were incorrect or irrelevant
(Polikarpova et al., ISSTA 2009 — A, abstract): fire only on declared-varying
fields above a row floor, with a correction for the number of fields.

**B5. Two-owner agreement.**
A declared list of pairs with a relation class: IDENTITY (tolerance zero), SAME
QUANTITY (tolerance = a quantile of each owner's disagreement with itself on
replayed input), MAPPED DEFINITION (check the mapping, e.g. flips = 2 x round
trips). Unjoinable rows are a finding, never agreement.
Basis: McKeeman, differential testing (1998 — B, fetched); same example in must
give the same result out (Google Rules of ML #37 — B); use effect sizes, not
p-values — a chi-square alert fired "7 out of 10 times" on a 0.01% change
(Breck et al., MLSys 2019 — A, fetched).
Closes: CL-06, 08, 09, 17, 30, 37, 38, 46, 47, 57.
Limit: two owners sharing a bug agree perfectly (Knight & Leveson, TSE 1986 —
A, fetched); disagreement does not say which is wrong.

**B6. Record contract.**
Per store: required fields; event time (for a bar, its close) distinct from
observed time; a join key; producer and code version; a declared maximum age;
"computed implies persisted".
Basis: OpenTelemetry Logs Data Model, `Timestamp` vs `ObservedTimestamp` (A,
summariser); valid time vs transaction time (Jensen et al., SIGMOD Record 1992 —
A, fetched); point-in-time joins (Feast docs — B).
Closes: CL-16, 43, 49, 59, 60, 62, 69, 72.
Limit: checks presence and ordering, not truth.

**B7. Planted-truth harness on the real loop, scheduled.**
Null worlds and injected edges (constant, decaying, regime-gated) through the
unmodified screen, pilot and judge; per-door null pass rate with its interval,
power curve, precision among admits over a range of assumed prevalence; three to
six metamorphic relations per gate; a look ledger so a peeked fixed-n gate is
visible.
Basis: three to six diverse relations reveal at least 90% of oracle-detectable
faults (Chen et al., ACM CSUR 2018 — A, fetched; six programs); A/A tests "the
null should be rejected about 5% of the time" (Kohavi et al., DMKD 2009 — A,
fetched); Harvey & Liu, J. Finance 2020 (A, fetched); peeking — Johari et al.
(A, fetched); researcher's simulation: 10 looks 19.3%, 20 looks 24.8% null pass.
Reuse: `plant_strategies.py`, `plant_buckets.py`, the three edge-screen
harnesses, `mc_anytime_valid_gate.py`.
Closes: CL-01, 07, 13, 15, 22, 23, 29, 39, 40, 58, 65, 68, 74, 75, 76.
Limit: a planted constant edge is the easy case, so measured power is an upper
bound; PBO, DSR and SPA all assume the trial count and the backtest are honest.

**B8. Influence test.**
Structural: if every reader of a record is a reporting module, it is WRITE-ONLY.
Behavioural: replay the deciding function with the record at baseline, removed
and perturbed; INERT if no decision differs.
Basis: leave-one-out for underutilised dependencies (Sculley et al., NIPS 2015;
Breck et al. — A, fetched).
Closes: CL-24, 48, 50, 53.
Limit: shows the decision moves, not that it moves the right way.

**B9. Live-path simulator.**
Four seams under the real adapter and lifecycle code (clock, randomness,
transport, filesystem); a simulated venue per broker; a seeded fault scheduler;
oracles: no orphan order, no stuck non-terminal state, at most one venue order
per decision, no torn read, no unfinished bar scored, retry bound.
Basis: FoundationDB simulation (Zhou et al., SIGMOD 2021 — A, fetched); 92% of
catastrophic failures come from mishandled non-fatal errors and 58% were
detectable by simple testing of error handlers (Yuan et al., OSDI 2014 — A,
fetched); Hughes, QuickCheck (A, fetched).
Reuse: `order_race_harness.py` and the three live-path Monte Carlo scripts.
Closes: CL-61, 63, 64, 67, 70, 71, 73.
Limits: the simulated venue is the weak part — keep it honest with recorded real
traces and a list of assumed-but-unobserved behaviours (Kraken's response to a
duplicate client id is undocumented). On Windows `os.replace` fails while
another process holds the destination open (CPython issue 46003), so CL-61's
prescribed fix needs reader-side handling and the harness must inject it.

---

## 4. Numbers that are rulings, not engineering

No source supplies these; each must be ruled with its basis stated:
- the runtime-absence window before NOT-REACHED (researcher's a-priori proposal: twice the longest loop cadence);
- the row floor and dominant-share threshold for the invariant miner;
- per-pair tolerances in B5 beyond the measured self-disagreement quantile;
- the maximum age per series in B6;
- the power floor at the target Sharpe, and the acceptable miss-to-false-discovery ratio (already raised on CL-65);
- the quarantine cap and the plant-drill period.

## 5. Order

A1-A5, then A7 and A8, then A6. Then B4 (cheap, needs no new data), B1 and B2
(cheap, runtime), B7 (mostly scheduling what exists), B5 and B6, B3, B8, B9.

## 6. Not verified

- Read through the summariser only, not raw: PEP 669 and PEP 578 pages,
  coverage.py docs, OpenTelemetry data model, Great Expectations and Feast docs,
  Kraken and FIX dictionary pages, SQLite testing page, the SRE burn-rate table.
- Recalled, not opened: Mills 1972; Kohavi, Tang, Xu 2020 book chapters; Beer et
  al. primary; Weiser 1981 primary; Benjamini-Hochberg 1995 text; Lopez de Prado
  AFML chapters; Montgomery on Phase I/II; Nygard.
- The overhead figures in B1 and B2 were measured by a researcher's probe on
  this machine and were not re-run by me.
- RTS 6 and SEC 15c3-5 are used as benchmarks; whether they bind this estate
  was not assessed.
- arXiv 2609.39037 (deployed validators that never fired) is a days-old
  single-author preprint, cited as corroboration only.
