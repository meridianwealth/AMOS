# R-CL556 — GROUNDED over a store that cannot be read in full (F20, CL-556)

Session A4, 2026-11-11, worktree wt-A4, base 8dc7cfa0. Cluster F20-HEALTH-ESTATE#6.

## Route (R4, the defect claim with its file and quote)

**Claim.** `adaptive_apex/health/record_resolvers.py` `kc4_pool_resolver`:
`row = json.loads(line)` with no handling. `adaptive_apex/health/grounded_live.py`
`live_emitters` calls it; `scripts/run_health_checker.py` `main` called
`grounded_receipts(run_on, board)` outside any guard. One line that is not JSON
raises out of the nightly.

1. Our own cached data: the live KC4 pool on 2026-11-11 (121,759,882 bytes,
   192,104 rows) has **0 unparsable lines and 0 NUL bytes**, so the fault is
   not present tonight.
2. The resolver's own docstring: "read-only by construction". It says nothing
   about bad lines.
3. Provenance and scope: the store is append-only, written by
   `trial_registry._append` in text mode, one `write` a row.
4. Consumers: `grounded_live` only. `full_assurance` and `question_bank`
   name the module.
5. **The store that records what happened answered.** Ledger addendum 1069:
   the machine stopped at about 16:45 on 2026-11-04, and
   `data/trials/kc4_pool.jsonl` carried a 6,720-byte NUL tail until it was
   cut at 17:22. CL-556's suite ran at repo 45bd7515, committed 17:03:49 on
   that day, so inside that window. "Those five passed when re-run minutes
   later" is the run after the cut. An error at char 0 is exactly what a
   line beginning with NUL gives. **Reproduced on HEAD:** a pool of one row
   plus 6,720 NULs raises `JSONDecodeError: Expecting value: line 1 column 1
   (char 0)`, the row's own text.
6. Ledger: CL-544 (F98, OPEN, prod-49's hand) owns the same missing guard in
   the LOOPS' readers (`trial_registry.read`, `loop_background.progress_done`,
   `judgement_record`). This row is the health checker's reader only.

The claim survives routing: a real defect, cause located at step 5.

## Differential

- **G1, a read race:** a reader sees a half-appended line while the creation
  loop writes. Separated by measurement: a writer appending ~600-byte rows in
  text mode (the pool's own `_append`) against a reader re-reading the whole
  file, 25 s on this machine: **2,037 reads, 0 torn or NUL lines.** A torn
  tail is possible in principle, so the re-read-once rule stays, but it does
  not explain char 0.
- **G2, hard-stop residue (located):** the NUL tail of addendum 1069, which
  matches the timing, the error text and the transience.
- **G3, a nightly with no step isolation:** independent of the cause, any
  exception in this step ended the run. Neighbouring steps (ARCH.evidence_
  snapshot, ARCH.live_store_drift, the promotion attempt) already carry the
  estate's "said, never silent" guard, and this one did not.

The gap is G2's consequence through G3. Fixing only the resolver leaves a
torn screen document (`json.load` of one document) still able to end the run.
Fixing only G3 turns a NUL tail into an ERROR night, when every readable row
could have been graded.

## Gap (R3)

**Missing:** a reading of a row store that keeps every readable row and
NAMES each line that is not a row, a grading rule for a citation that fails
against such a store, and a guard on the step.
**Today, in its absence:** one bad line ends the whole nightly, so every later
check of that night never runs. A silent-skip reader would also be wrong:
`grounded_live._rows` already dropped bad lines from the passes and registry
stores without a word.
**What the mechanism does that the check does not require:** it names every
unreadable line by number and kind (NUL / TORN_TAIL / UNPARSABLE). It refuses
to accuse an emitter of hallucination while the store it resolves against
cannot be read, which is the false RED the obvious fix produces (I2 below:
50 accusations in 600 worlds). It marks claims sitting on the emitter's own
unreadable lines as ungrounded rather than counting them as grounded. And it
guards the whole step, including the screen document.

## Classification

Not a HALT class. It moves no money, places no venue order, and changes
neither the universe nor compliance. It is no §51 or §46.3 amendment and
rewrites nothing append-only. **No new number in a decision path:** the
GROUNDED step decides only a health receipt and the halt board. The halt
board has no reader yet (`grounded_live` docstring: "nothing reads the halt
board yet (I27's row)"). The one judgement, that a failure against a damaged
store is AMBER rather than RED, is a reading of the existing rule. RED means
the output cites a record that does not exist (`checkers/grounded.py`), and
that cannot be established for a record that may sit on an unreadable line.
Health-checker upgrades need no ruling (Hussain, 2026-10-05, the cluster's
standing note).

## Pre-mortem — "this fix failed in a month: why?"

1. **A real hallucination hides behind damage.** While a store holds an
   unreadable line, a true fabricated citation reads AMBER, not RED.
   Bounded: AMBER files a work order on persistence (`receipt_findings`), and
   the same damage is I34's PARSE AMBER (`row_integrity.py`). The window lasts
   only as long as the damage, and repairing the damage takes a person
   (addendum 1069's ruled cut). I3 holds that such a world never reads GREEN.
2. **A garbled line in the MIDDLE of a growing store becomes permanent
   AMBER.** That is intended. A permanent bad row is a defect, and RFC 9413's
   point is that tolerating it in silence is the harm.
3. **A writer's torn tail flickers AMBER.** The tail is re-read once, and the
   measured race rate here is 0 in 2,037 reads.
4. **Performance:** the binary read over the 122 MB pool took about 4 s for
   the whole step on the live stores, against the same order before.
5. **Another reader still raises.** CL-544's readers in the loops, which this
   fold does not touch. They are named, and they are F98's.

## Research, graded

| Grade | Source | Finding | Weight here |
|---|---|---|---|
| A | Pillai et al., "All File Systems Are Not Created Equal", OSDI 2014 (peer-reviewed; replicated across six file systems and eleven applications, 60 vulnerabilities) | An append is not atomic across a crash: newly appended regions can hold garbage after a crash, and recovery code cannot assume the log's tail is valid | Decides that a reader of an append-only store must expect a damaged tail, which is exactly the 2026-11-04 residue |
| B | Gray, "Why Do Computers Stop and What Can Be Done About It?", Tandem TR 85.7, 1985 (a technical report, not peer-reviewed, and measured on Tandem's own customer base by a company selling fault-tolerant computers) | Fail-fast modules plus containment: a fault stops the module, not the system, and is reported | Shapes the step guard: the step fails, says so, and the nightly continues. That is also the estate's own existing pattern on the neighbouring steps |
| B | RFC 7464 (IETF standards track; consensus, not peer-reviewed; the IETF sells nothing) §2.1, §2.3 | A sequence parser "SHOULD nonetheless continue parsing the remainder of the sequence" past a malformed text, and "should have an option to warn about truncated JSON texts" | Shapes the reader: continue, keep every row, report each bad text |
| B | RFC 9413 (IETF, informational, 2023) §4.2, §5.1 — **the source that argues the other way** | "Tolerating unexpected input instead conceals problems, making it harder, if not impossible, to fix them later"; problems must be "made known to those in a position to address them" | Shapes the limit: tolerate only by NAMING. Silent skipping (the old `_rows`) is the harm it describes |
| C | Erlang "let it crash" folklore | Crash and let a supervisor restart | Not leaned on. It agrees with Gray where it is right, and a nightly has no supervisor that re-runs a step |
| E | Whether the NUL-tail rate across hard stops is high enough that GROUNDED reads AMBER often | Worth pre-registering: count AMBER-for-damage nights over the next quarter | Recorded, not decided on |

**Reconciliation of the opposing source.** RFC 9413 argues against the
robustness principle, and RFC 7464 asks a parser to continue past bad input.
They agree once tolerance means continue AND report. Gray says the same at the
module level. Our reader continues, names every line, and grades the claims it
could not read as ungrounded.

## Reconciliation (code, vault, research)

- **Code (what runs):** the resolver raised, and `_rows` beside it skipped in
  silence. Two readers in one module had two policies, and neither was the
  research's. The nightly guarded its neighbouring steps and not this one.
- **Vault (what was ruled):** CL-556's row says "no receipt saying why" is
  the harm, and CL-544's row names the same class in the loops. H34 says
  findings are never freezes, so AMBER is the ruled channel for "a person
  should look".
- **Research:** continue and report (RFC 7464, Gray), never in silence
  (RFC 9413), and expect a damaged tail (Pillai).
- **Why they disagreed:** an assumption, not a stale document. The resolver
  was written (2026-09-04) assuming an append-only store is always whole,
  which Pillai's measurement had already overturned, and which this estate
  then measured on 2026-11-04.

## Own measurement (on this tree's stores)

- Live KC4 pool, measured 2026-11-11: 192,104 rows, 0 unparsable, 0 NUL.
- The race, measured on this machine: 2,037 whole-file reads during text-mode
  appends, 0 torn or NUL lines.
- Live GROUNDED step, new code over the shared tree's stores (scratch halt
  board): creation.passes GREEN 23, creation.passes.kc4 GREEN 23,
  tester.registry RED on BTC-USD.CC. **Byte-identical to HEAD's code** on the
  same stores. That RED is pre-existing, filed nightly as
  F-GROUNDED-tester.registry, and is not this row.
- The 2026-11-04 failure reproduced on HEAD with the exact error text.

## Simulation

`scripts/mc_cl556_grounded_unreadable.py`, through the real
`grounded_live.grounded_step` over real files in a temp estate. Damage is
drawn per world (none, NUL tail of 1 to 4 rows, torn tail, one garbled line,
and a torn screen document in 5% of worlds), with citations to intact trials,
to trials whose only row the damage destroyed, and to never-registered ids.
Six invariants (I1 never raises; I2 never accuses when every record exists;
I3 a hallucination never reads GREEN; I4 a healthy world matches the
pre-fold verdict; I5 every damaged line is named; I6 a torn screen reads one
ERROR) are read against the world's own draw.

- As built: **GREEN, 600 worlds** on fixed seeds 20261111, 556 and 7, and
  **GREEN, 800 worlds** with fresh seed 1111
  (`artifacts/cl556_grounded_unreadable/mc_cl556_2026-11-11.json`).
- `--plant-raise` (the pre-fold resolver): RED, I1 in 426 worlds.
- `--plant-silent` (skip bad lines, no downgrade — the obvious fix): RED,
  I2 in 50 worlds (false hallucination accusations), I5 in 426.
- `--plant-no-guard` (the nightly calling the bare step): RED, I1 in 18
  worlds (the torn screen document).

Scenario coverage against the research: Pillai's garbage tail is covered by
nul_tail and torn_tail, RFC 7464's malformed middle text by garbled, RFC 7464
§2.4's truncated top-level scalar by torn_tail (a cut row), and Gray's
containment by the torn screen. Not covered, and deliberately so: damage
that still parses (a valid JSON row with wrong content). That is a
content-integrity question (I34 REPEAT/FUTURE, the receipt chain), not a
parse one.

## Break-test before adopting (the seven items)

- **Reused holdout / hindsight labels / small N per cell / uncounted
  trials:** none apply. No strategy, no selection and no statistic; the gate
  is a deterministic correctness simulation, and its worlds are labelled by
  construction before the step runs.
- **Cost differences:** none. No money path.
- **A settled ruling it re-opens:** checked. H34 (findings never freeze) is
  kept, because AMBER is the channel. R-12 (I34 AMBER only) is untouched.
  The GROUNDED RED/halt rule is kept for every readable failure. CL-544's
  ruling is not touched: it is not ruled, and its scope is the loops' readers.
- **An existing module it duplicates:** checked. `row_integrity.scan_store`
  reads the same faults for a different purpose: it counts, for an estate-wide
  receipt, and does not return rows. Reusing it would mean reading the 122 MB
  pool twice. `alerts/outbox.read_with_torn` is the outbox's own reader. The
  new `read_rows` lives with the health resolvers and is the shape CL-544 can
  adopt for the loops, which this note recommends to F98 rather than doing.
- **What broke and was fixed:** the first plant design read the silent policy
  as harmless until I2 was written against the TRUE pool. The existing wiring
  test (`tests/test_health_grounded_live.py`
  `test_the_nightly_grounds_the_live_emitters_not_a_constant`) counted
  `grounded_receipts` calls in the nightly. It was edited by function
  identity to count `grounded_step`, and its intent (exactly one live
  grounding call, no literal citation) is unchanged.

**Agreement:** all three legs agree that a damaged tail must be expected and
read past (Pillai A; measured on 2026-11-04 in addendum 1069; the nul_tail and
torn_tail worlds). The research and the simulation agree that silent
tolerance is the harm: RFC 9413, and the 50 false accusations under
`--plant-silent`. They disagree on one point, which is recorded rather than
smoothed over: the race measurement found no torn read on this machine,
while the research says one is possible. The re-read-once rule is kept for
the research's reason, at a measured cost of zero.

## Leftovers

- CL-544 (F98, OPEN, prod-49): the loops' own readers still raise on the same
  NUL tail. Not this fold. `read_rows` is offered to it.
- The pre-existing tester.registry RED (BTC-USD.CC cited but not in the screen
  store) is filed nightly as F-GROUNDED-tester.registry and is not this row.
