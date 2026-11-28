# R-CL452 — a hand-off report is recorded only under a key the close can find

*Session adaptive-apex-oneclick-prod-18, 2026-10-29. Cluster F91-SESSION-ACCOUNTABILITY, row CL-452 (logged by
amos-assistant; needs_ruling no). Handed by Hussain, "yes", relayed by amos-assistant, and confirmed by Hussain in this
session ("yes"). Gate: `scripts/mc_cl452_handoff_key.py`. Pin: `tests/test_cl452_handoff_key.py`.*

## 1. The gap, named before the build (R3)

**What is missing.** `adaptive_apex/governance/assignments.py` `record_handoff` checked the five sections and appended
the report under whatever cluster string it was given. Check H of the hand-off close
(`handoff_check.check_handoff`) matches the report's key EXACTLY against the full cluster key.

**What the system does in its absence.** A report recorded under a short key, a typo or an assignment's `KEY#n` is
accepted silently and never found. On 2026-10-28 the assistant recorded prod-c5's F75 report under `F75` and prod-49's
under `F02`, and F75's close then read H FAIL ("no five-section hand-off record ... for
F75-WEEKLY-JOB-RERUNS-ON-RESTART") with the report on file.

**What the mechanism does that the check does not require.**
- The refusal NAMES the key that was meant: the cluster for a `#n` key, every board key a short key begins, or the
  closest spellings.
- The writer and the close agree on what a key is, because the default board is read through the close's own reader
  (`handoff_check.cluster_table`).
- A key the ledger holds but the board does not (a planted cluster, a key since withdrawn) is still accepted.
- The reports already orphaned are named, each with the key to re-record it under (`orphan_handoffs`, and
  `tools/assignments.py orphans`). The record is append-only, so they are re-recorded, never edited.

## 2. Sources, graded

The grade is the first column. **A**: normative specification, vendor documentation or peer-reviewed. **B**:
practitioner documentation from maintainers (none sells a product here).

| Grade | Source | What it says, and what it decides or shapes |
|---|---|---|
| A | IETF RFC 9413, "Maintaining Robust Protocols" (Thomson and Schinazi, 2023) | Tolerating malformed input lets two implementations interpret the same input differently, and that divergence becomes entrenched. Its advice is to fail early and visibly. **Decides** the refusal: the writer and the close read a key two ways, which is that divergence |
| A | IETF RFC 1122 §1.2.2, the robustness principle ("be liberal in what you accept") | **Contrary**: it would accept `F75` and resolve it. Not taken: `F75` is unambiguous today, but a short key that two clusters share (the gate draws such keys) would be resolved by a guess, and a guess is the defect's own shape |
| A | Python documentation, `difflib.get_close_matches` and `SequenceMatcher.ratio` | The closest matches above a ratio cutoff, 0.6 by default. **Shapes** the third rule of `nearest_keys` |
| B | Git documentation, `help.autocorrect` (git-config) | Git refuses an unknown command and lists the similar ones; it runs a guess only when the user has opted in. **Shapes** the design: suggest, never correct silently |

## 3. Measured on our own stores (2026-10-29, HEAD f111f46e)

- **The live board:** 119 cluster keys. The assignment ledger holds 60 keys, 2 of them off the board: F99-VAULT-READERS-UNPINNED, handed and then withdrawn. The ledger rule accepts both.
- **The live hand-off record has three orphans**, each now named with exactly one full key:
  - `F95-PAPER-FX-NOTIONAL-FREE#2` (prod-07, 2026-10-20) → F95-PAPER-FX-NOTIONAL-FREE
  - `F02` (prod-49, 2026-10-28) → F02-GATES-THAT-CANNOT-FAIL
  - `F75` (prod-c5, 2026-10-28) → F75-WEEKLY-JOB-RERUNS-ON-RESTART
- **The callers:** every caller in `scripts/` and `tests/` hands its planted key before recording, so the ledger rule
  accepts them. The 348 tests that import the module pass unchanged.

## 4. Simulation (`scripts/mc_cl452_handoff_key.py`)

400 worlds per seed. Each world draws a true key from the live board and a key the assistant might type for it: the
full key, the part before the first hyphen, the key with an assignment's `#n`, or one character of the slug deleted or
replaced. The plant is the PRE-FOLD `record_handoff` loaded from git at f111f46e; the twin is this tree's, on the same
temporary ledger. Fixed seeds 20261029 and 7, fresh seed 4242: **GREEN on K1 to K5** (the record under the CL-452 gate
folder in `artifacts/`).

| Typed key | Worlds (three seeds) | Plant recorded | Twin recorded | Twin named the true key |
|---|---|---|---|---|
| full | 106, 100, 94 | all | all | not refused |
| short | 80, 94, 101 | all | 0 | all |
| `#n` | 108, 105, 98 | all | 0 | all |
| typo | 106, 101, 107 | all | 0 | all |

## 5. The design

- `assignments.handoff_key_check(cluster, known=...)`: None, or the refusal's words with the nearest key(s).
- `assignments.nearest_keys(key, known)`, in order:
  1. the key with its `#n` taken off, when that is known;
  2. every known key that starts with the key and a hyphen;
  3. otherwise up to three `difflib` matches.
- `record_handoff(..., board=None)`: the known keys are the ledger's plus the board's (the live board by default). The section check still comes first, and an unknown key writes nothing.
- `orphan_handoffs(root, board)` and the CLI's `orphans` name the reports written before the refusal.

**Not taken: resolving a unique short key automatically.** It would repair today's three. But a short key shared by two clusters would then need a different answer, and the writer would be guessing (RFC 9413 against RFC 1122).

## 6. Break test

Six planted breakages, each RED, the source restored byte-identical (`tests/test_cl452_handoff_key.py`, 10 tests):

| plant | result |
|---|---|
| no key check (the fault) | 5 failed |
| an assignment number is not taken off | 1 failed (it SURVIVED the first plant, where `difflib` found the base anyway; the test now puts a board key that EXTENDS the base beside it, where the prefix rule alone names the wrong cluster) |
| no prefix rule | 3 failed |
| the ledger's own keys are not known | 1 failed |
| the board is not read | 6 failed |
| every report is listed as an orphan | 1 failed |

Also checked:
- nothing is fitted, and the one threshold (K4's 95%) was chosen a priori, with the reasoning in the gate's docstring;
- no ruling is re-opened;
- no module is duplicated: the board is read through `handoff_check.cluster_table`.

## 7. Known gaps

- The three orphans stay in the append-only record. The assistant re-records each under its full key; nothing here
  edits the record.
- `record_ruled` also takes a cluster string without checking it against the board. It is not the close's lookup key
  (a ruling is matched by row), so no close fails on it, and it is not changed here.

**Agreement:** the three legs agree. The A source (RFC 9413) says to refuse input two readers interpret differently,
and the measurement shows exactly that: three reports the writer accepted and the close cannot find. The simulation
shows the pre-fold writer recording every short, numbered and mistyped key, and the build refusing all of them while
naming the true key in every world. They disagree once: the robustness principle (RFC 1122) would accept a short key
and resolve it. The build refuses and names it instead, which is git's convention (B), because a short key two clusters
share has no single answer.
