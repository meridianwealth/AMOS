# R-CL88 — did the weekly re-judge write into the counted-trials pool?

*2026-10-07, F20-HEALTH-ESTATE (fold L14). Fault log CL-88. Build:
`adaptive_apex/research/pool_witness.py`; gate `scripts/mc_cl88_pool_witness.py`.*

The quotes below were extracted from local copies of each source (PDFs through
pypdf). Page numbers are the PDF's unless the source prints a section.

## 1. Gap

`scripts/cost_sensitivity_weekly.py` proved the pool untouched by
`sha256(kc4_pool.jsonl)` before == after. The creation loop appends to that
file every cycle. **Measured** on the harness ledger, the nightly
`item10.cost_sensitivity` receipt read the summary's `untouched=True` on 13
nights and `False` on 2026-10-06 and 2026-10-07; the summary of 2026-10-02 read
False and its receipt was swallowed by the ValueError I07 fixed. Which way it
read was decided by whether the loop appended inside the run's window. A real
leak reads the same as a normal night. And `main()` returns exit 2 on that RED,
which ENDS the weekly daemon's continuous loop, so a false RED also stops the
measurement.

## 2. Route (R4)

1. Own data: the history above; the latest summary (06:16 on 2026-10-07) reads
   True for the same run day whose 02:3x receipt read False. The same check
   flips with timing.
2. Docstring: `adaptive_apex/research/cost_sensitivity.py` claims *"a run that
   changed it is a RED summary"*. `tests/test_cost_sensitivity.py` carries the
   comment *"a pool that changed during the run is RED in the summary"* and then
   changes the pool BEFORE a dry run and asserts True. **The RED path was never
   exercised.**
3. Provenance and scope: whole-file digest. Its scope is exclusive access, which
   the file never had.
4. Consumer: `adaptive_apex/health/full_assurance.py` grades
   `kc4_pool.untouched` RED/AMBER/GREEN. The reader's contract is kept, so the
   reader is not edited.
5. Store: the pool. **Measured**: 0 of 166,270 live rows carry the re-judge's
   `CF-` marker or its origin text. 64,590 of 65,290 rows in the re-judge's real
   scratch pools (1,311 files) carry it. **700 (1.07%) do not.** They are
   `ESTIMATOR-CONFIG-{class}-DAILY-{run_on}` registrations, content-identical to
   rows the live loop writes (`scripts/loop_background.py:875`; 32 such rows
   live).
6. Ledger: CL-88 was logged under addendum 517's I07 section (*"Two owners of
   one file, one assuming exclusive access"*). No disposition on record.

## 3. Sources

| Grade | Source | What it says, verbatim | Bears on |
|---|---|---|---|
| A | Saltzer & Schroeder 1975, Proc. IEEE 63(9), §I.A.3 | Complete mediation: *"Every access to every object must be checked for authority."* Fail-safe defaults: *"a mechanism that explicitly excludes access tends to fail by allowing access, a failure which may go unnoticed in normal use."* | Prevention must cover every route and must not be a one-path denylist |
| A | Anderson 1972, ESD-TR-73-51 Vol II §3.4 (report, foundational to TCSEC) | *"must be tamper proof ... must always be invoked ... small enough to be subject to analysis and tests"* | The bar the prevention layer is held to |
| A | Crosby & Wallach 2009, USENIX Security §2.1.2 | *"A verified incremental proof demonstrates that X_a = X'_a for all a ∈ [0, j]."* | The prefix check is the correct proof that history is intact |
| A | RFC 6962 §2.1.2 (IETF standard) | *"Merkle consistency proofs prove the append-only property ... verify that the first m inputs D[0:m] are equal in both trees."* | Same; the prefix digest is the degenerate one-node form |
| A | Schneier & Kelsey 1999, ACM TISSEC 2(2) §1 | *"This is not a system to prevent all possible manipulations ... this is a system to detect such manipulations after the fact."* | Detection complements prevention and does not replace it |
| A | Luo, Hariri, Eloussi, Marinov 2014, FSE §3.1.2 | *"if the test incorrectly accepts only a subset of these as passing behaviors, then the test has non-deterministic outcome and is definitely flaky."* Concurrency 32/161 (20%) of studied flaky-test fixes | CL-88 is a flaky check: it rejects the other writer's correct behaviour |
| A | Garfinkel 2003, NDSS §4.2 (COUNTER) | *"these same tools will often ignore or overlook indirect routes to access the file system."* §4.1: user-level canonicalisation *"got it wrong"* | **Refuted the first prevention design** (a wrapper on the registry's one write call) |
| A | Watson 2007, WOOT §9 (COUNTER) | wrappers have a *"deceptively appealing similarity to an idealized reference monitor"* | Same |
| B | PEP 578 (CPython core developers, accepted, not peer-reviewed; selling nothing) | *"Sandboxing CPython has been attempted many times in the past, and each past attempt has failed."* *"This is not sandboxing"* | Bounds what the audit hook may claim |

Content-based attribution's false-negative rate in general: no source located.
**CITED AND NOT QUOTED**, and it shapes nothing. The 1.07% blind spot is our
own measurement.

## 4. Differential

| Candidate | Catches a leak | Normal night reads | Verdict |
|---|---|---|---|
| Whole-file digest (as was) | yes | RED whenever the loop appended (74/74 and 76/76 null worlds in the gate) | refuted |
| Prefix digest alone | no: an appended leak is still a prefix-preserving append | GREEN | refuted |
| Prefix + marker attribution | yes for marked rows; blind on 1.07% | GREEN | holds for what it claims; blind spot named |
| Wrapper on `trial_registry._append` | registry route only | n/a | **refuted by Garfinkel/Watson before it shipped**: misses open, os.open, pathlib and subprocess |
| Audit hook (PEP 578), file identity, write-capable opens refused, subprocesses counted | every Python-level open route | n/a | adopted; children not mediated, so a launch voids the proof |
| Run the re-judge under a read-only OS account | every route including children | n/a | the honest strongest form (Anderson); an operator/OS act, not engineering's. Named, not taken |

## 5. Pre-mortem

- *The hook breaks the judge.* A real 6-cell re-judge was run with the hook on
  (see the addendum's verification note for its tally).
- *Windows path aliasing slips past.* Comparison is by device and inode, and an
  upper-cased `..` spelling is one of the gate's routes. It was refused.
- *The marker drifts.* A new row kind the re-judge writes without a marker is
  invisible to detection. Prevention covers it only while the proof holds. The
  constants carry the date they were measured.
- *A worker launches a subprocess.* It is counted and voids the proof, so an
  unmarked-kind row then fails closed.
- *An empty proof set reads as proven.* `combine_proofs([])` is not proven, and
  a test pins it.
- *A dry run fails closed on the loop's estimator rows.* No sandbox ran, so the
  isolation states that basis explicitly. Pinned.

## 6. Simulation

`scripts/mc_cl88_pool_witness.py`, seeds 20261007 and 7, 700 worlds each
(**simulation** on real rows: the live pool's tail as history and as the loop's
appends, the re-judge's real scratch rows as leaks). 501 of 501 plants RED, 201
of 201 twins GREEN, on both seeds. On null worlds where the loop appended, the
old digest false-alarmed 74/74 and 76/76; the witness 0. Seven write routes went
into a child process with the hook installed. Registry, builtin open, pathlib,
os.open and an alias spelling were refused; a read was allowed. A subprocess
landed and was counted. The same routes into scratch all landed. Three mutants
of the check each turn the gate RED: the old digest, a witness blind to history,
and a witness blind to the marker. A rerun was byte-identical.

## 7. Reconciliation

- **Code**: the whole-file digest runs, and its RED stops the daemon.
- **Vault/ledger**: CL-88 says *"whether the run wrote is not derivable from the
  digest"*. True, and the row prescribed no remedy.
- **Research**: consistency proofs (A) say the prefix check proves history and
  only history. Garfinkel and Watson (A) refuted the first prevention form.
- **Why they disagreed**: the code's author assumed exclusive access, the
  assumption Luo et al. name as the flaky-test shape.

The reconciled design keeps the reader's contract, so `untouched` still means
"this run wrote nothing and history is intact". It proves history by prefix,
attributes by content, closes content's measured blind spot by mediation, and
names the one route mediation does not reach.

## 8. Classification

K05: two owners of one store, one assuming exclusive access. A CHECK repair: the
criterion "the run must not touch the pool" is unchanged, and only the
measurement is made able to answer it (R3: nothing about the check's criterion
moved). Owner engineering. No ruling needed.

**Agreement:** the sources agree that a prefix/consistency check proves the
history unaltered and nothing more, that detection complements prevention and
cannot replace it, and that a check rejecting a concurrent writer's normal
appends is a flaky test. They disagree on prevention. Saltzer & Schroeder and
Anderson set a bar that Garfinkel, Watson and PEP 578 show one in-process
wrapper cannot meet. That disagreement is why the first form was dropped for the
audit hook, and why the hook's proof is voided by a child process rather than
claimed over one.
