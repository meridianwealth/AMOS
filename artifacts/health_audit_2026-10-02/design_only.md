# Proposed additions to the health checker — design only

Seventeen components. Group A protects the checker's own accuracy; Group B adds
checks it lacks. Each line states what the component does and what it is
claimed to close. "CL-nn" ids refer to the creation-loop fault log.

## Group A

A1. Verdict states and receipt reconciliation. GREEN is split into
GREEN-substantive (carries the rows that satisfied the check's antecedent) and
GREEN-vacuous (store absent, zero rows, empty window). NOT-RUN and ERRORED are
states and never render as a pass. Expected receipts per run, derived from the
spec, are reconciled against emitted receipts nightly; a shortfall is a RED.
Claims to close: a RED-grade result swallowed into a "could not run" line; GREENs that examined no content.

A2. Read attestation. Every receipt states rows read against rows available and
the newest record's age; a tail marker the monitor must report seeing.
Claims to close: monitors that read only the first N lines of a growing ledger.

A3. Write boundary. Store roots are injected; tests and drills get a temporary
root; a guard fails any test process that opens a live store for writing; every
baseline row carries a writer tag (nightly / drill / test) and the reader
refuses non-nightly rows.
Claims to close: a unit test and the self-test writing into live baselines.

A4. Frozen baselines. A control limit is computed from a named, dated baseline
window that excludes the point being judged; recomputed only by a recorded act.
Claims to close: a stalled store whose liveness deadline rises with its own stall.

A5. Plant registry and kill matrix. Every monitor and every estate gate carries
at least one registered planted violator and one planted conformer, run through
the production code path on a copy of the store it actually reads. Emits
killed/survived per check and a never-killed list. A check with no registered
plant grades "undiscriminated", never green.
Claims to close: a self-test that drills a toy; gates that cannot reject (CL-02, CL-20).

A6. Outcome ledger and quarantine. Every AMBER/RED gets a disposition (true /
false alarm / benign) by a named actor; every fault found by other means gets a
"which check should have caught this" row. Yields per-check precision,
plant-class recall, detection time. Quarantine demotes, never silences.
Claims to close: false alarms cannot be recorded, so earned authority never moves.

A7. Watchdog. A known-answer test each cycle through the production path, which
on failure inhibits the GREEN summary; one permanently planted positive whose
RED must appear every night; a dead-man's switch on receipt count and newest
stamp held outside the checker; hash-chained receipts.
Claims to close: the checker silently not running or not reading.

A8. Spec-denominated coverage ladder. Denominator is the spec's question count.
Rungs per question: specified, wired, examines content, has killed a plant, has
an outcome history. Headline is the minimum across sections.
Claims to close: coverage reported against the wired set instead of the spec.

## Group B

B1. Reach recorder. `sys.monitoring` PY_START with DISABLE installed in each
daemon and checker process; records (file, function, process role, commit) once
per function. Verdicts: REACHED (seen in a production-role process),
WIRED-UNEXERCISED (static import/call chain, not seen), TEST-ONLY, NOT-REACHED
(no static reference AND no unresolved dynamic site AND N days of runtime
absence AND the recorder's canary seen every day). Replaces "pinned by a test"
as the meaning of WIRED.
Claims to close: CL-04, CL-28, CL-42, CL-51, CL-52.

B2. Store read/write recorder. `sys.addaudithook` on file opens in each daemon
and checker process; emits (process role, function, path, read/write, day).
Verdicts: MATCH, MISMATCH (monitor reads X, consumer reads Y),
READ-BY-REPORTS-ONLY, UNWRITTEN-READ, NO-WRITER.
Claims to close: CL-10, CL-20's wrong-file half, CL-21.

B3. Design model and edge comparison. A machine-readable list of components,
edges and stores taken from the three loop specs, each mapped explicitly to a
code object (no name or term matching). Compared against B1/B2 witnesses:
convergence, absence, divergence, unmapped share. An edge is CONSTANT when its
argument is a literal at the call site or its observed values have cardinality 1.
Claims to close: CL-11, CL-21, CL-25, CL-27, CL-45, CL-50, CL-53, CL-55, CL-56.

B4. Invariant miner. Over every persisted column and every gate's (value,
threshold, verdict): CONSTANT, EQUAL(value, threshold), VERDICT-CONSTANT,
dominant-value. A mined invariant is a candidate; the verdict comes from a
declared expectation ("this field should vary", "this gate should sometimes
reject"). Fires only on declared-varying fields above a row floor.
Claims to close: CL-02, CL-03, CL-24, CL-36, CL-39, CL-56.

B5. Two-owner agreement. A declared list of pairs with a relation class:
IDENTITY (tolerance zero), SAME QUANTITY (tolerance = a quantile of each
owner's disagreement with itself on replayed input), MAPPED DEFINITION (check a
declared mapping, e.g. flips = 2 x round trips). Unjoinable rows are a finding.
Claims to close: CL-06, CL-08, CL-09, CL-17, CL-30, CL-37, CL-38, CL-46, CL-47, CL-57.

B6. Record contract. Per store: required fields; event time (for a bar, its
close) distinct from observed time; a join key; producer and code version; a
declared maximum age; "computed implies persisted".
Claims to close: CL-16, CL-43, CL-49, CL-59, CL-60, CL-62, CL-69, CL-72.

B7. Planted-truth harness on the real loop, scheduled. Null worlds and injected
edges (constant, decaying, regime-gated) through the unmodified screen, pilot
and judge; per-door null pass rate with interval, power curve, precision among
admits; three to six metamorphic relations per gate; a look ledger so a
re-read fixed-n gate is visible.
Claims to close: CL-01, CL-07, CL-13, CL-15, CL-22, CL-23, CL-29, CL-39, CL-40, CL-58, CL-65, CL-68, CL-74, CL-75, CL-76.

B8. Influence test. Structural: if every reader of a record is a reporting
module, it is WRITE-ONLY. Behavioural: replay the deciding function with the
record at baseline, removed and perturbed; INERT if no decision differs.
Claims to close: CL-24, CL-48, CL-50, CL-53.

B9. Live-path simulator. Four seams under the real adapter and lifecycle code
(clock, randomness, transport, filesystem); a simulated venue per broker; a
seeded fault scheduler; oracles: no orphan order, no stuck non-terminal state,
at most one venue order per decision, no torn read, no unfinished bar scored,
retry bound.
Claims to close: CL-61, CL-63, CL-64, CL-67, CL-70, CL-71, CL-73.

## Faults claimed to need no component
CL-12 and CL-54 (caught today). CL-18, 31, 35, 26, 41 (measurable, need a bar
from the owner). CL-19 (function length). CL-05, 32, 33, 34, 44, 74, 75 (design
gaps, not checker gaps).
