# R-I58 (CL-110) — an append-only monitor that knows what the ledger's own rules allow

*Research, break tests, simulation and build, 2026-10-06, under Hussain's
standing instruction for health-checker upgrades. Found by the I54 blind read
of `FX-F-MECH-ARCHITECTURE-ARCH.append_only.MILESTONE_LEDGER.md` (addendum
598, store perspective).*

## 1. Route — the claim, with its file and quote (R4)

The receipt read *"MUTATION: MILESTONE_LEDGER.md history rewritten"* RED,
intermittently since 2026-09-19. R4 step 2, the monitor's own code
(`adaptive_apex/health/checkers/architecture.py` `AppendOnlyMonitor`): a
SHA-256 of the raw first N bytes against yesterday's, re-snapshotted every
run, nothing else kept. Step 3, the provenance's scope: CLAUDE.md —
*"append-only. Correct in place, never rewrite wholesale: strike the wrong
text, leave it struck, append a dated note"*. Step 1, our own data: git's
`core.autocrlf` is on and the working ledger carries mixed line endings, so
bytes change with no content change. Two owners disagree — the rule permits
struck corrections, the monitor forbids every byte — and that is the
finding (R4 clause a).

## 2. Gap

**Missing:** a comparison that tells LOST history from a sanctioned
correction and a line-ending change, and a record of what changed.
**What runs today:** a RED on any of the three, indistinguishably, and no
diff — so the RED that matters (the 2026-10-03 clobber) looked like the ones
that did not.

## 3. Differential

(a) The ledger really is being rewritten; (b) the monitor misreads allowed
changes; (c) both. The replay over the 380 ledger commits since 2026-09-15
separates them: 335 pure appends; of 45 changes to earlier text, 28 lose
nothing (three struck corrections, the rest reorderings), and 17 lose lines
with no strike — two of them the 2026-10-03 clobber that dropped two whole
addenda from HEAD until a later commit restored them, the rest in-place
re-wordings, re-wraps and a renumbered heading. (c): both happen.

## 4. Pre-mortem

The fix failed in a month — why? (1) It read a silent rewrite as a
correction and hid it — the dangerous direction. (2) Its previous copy went
missing and it read anything as GREEN. (3) It allowed corrections in the
machine stores, which have no strike convention.

## 5. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Crosby & Wallach, *Efficient Data Structures for Tamper-Evident Logging*, USENIX Security 2009 | a tamper-evident log proves the past was not altered by comparing commitments to the prefix — the prefix comparison the monitor keeps as its fast path |
| A | Schneier & Kelsey, *Secure Audit Logs to Support Computer Forensics*, ACM TISSEC 2(2), 1999 | evidence of tampering must be specific enough to investigate — the reason every change is now recorded with the lines it lost |
| A (contrary) | the same two papers' premise: a tamper-evident log admits NO in-place change at all | an append-only record with sanctioned in-place corrections is weaker than either paper's model. Applied: corrections are allowed ONLY in the text ledger, ONLY where the old words survive struck beside a dated mark; the machine stores allow none |
| B | Git documentation, `core.autocrlf` (the project's own tool documentation) | line endings are rewritten on checkout and commit; a byte comparison across that boundary measures the tool, not the record |
| D | measured on this tree: the 380 ledger commits since 2026-09-15, each diffed against its parent by the new comparator | 335 appends, 28 lossless changes, 17 lossy |
| D | `scripts/mc_append_only_monitor.py` | the raw and new readings over generated ledger lives |

## 6. Reconciliation

Code: a byte prefix. Vault: CLAUDE.md permits struck, dated corrections and
nothing else. Research: tamper-evidence is a prefix commitment, and its
evidence must be specific. The reconciled monitor keeps the prefix
commitment (line-ending normalised) as its fast path, and on a change to a
TEXT ledger diffs against its last-seen text, allowing exactly the rule's
correction and nothing more.

## 7. Classification

Inside the delegation interval: a health receipt's reading and its own
record. The snapshot format is bumped, so each watched store re-bases once
(SKIPPED, named), never a false GREEN.

## 8. Break tests

1. **A silent rewrite** reads RED and names the lost line; the change log
   records it (pinned).
2. **Lose the previous copy:** a text change with no copy reads RED, never
   GREEN (plant 2 RED; the struck correction also reads RED there — the
   fail-safe direction).
3. **Machine stores** (`.jsonl`) allow no correction: a struck "correction"
   in a JSONL row reads RED (pinned).
4. **The old-format snapshot** is re-based once as SKIPPED rather than read
   as a rewrite (pinned).
5. **Re-wraps and renumbered headings** read RED: they are in-place edits
   with no strike, which the rule does not allow — the monitor names them;
   whether one matters is a person's read of the named lines.

**Checked before adopting:** no holdout; no hindsight label; N stated (380
commits; generated lives); no uncounted trial; no cost change; settled
rulings — CLAUDE.md's append-only rule served, not widened; no duplicate
module — the one monitor, extended.

## 9. Simulation — `scripts/mc_append_only_monitor.py` (R24; both plants RED)

60 ledger lives × 40 nights, seed 20261006, RED rate by event kind:

| reader | APPEND | line-ending flip | struck correction | silent rewrite |
|---|---|---|---|---|
| RAW (what ran) | 0.00 | **1.00** | **1.00** | 1.00 |
| **NEW (this build)** | 0.00 | **0.00** | **0.00** | **1.00** |

## 10. Result

The monitor's RED now means history was lost, with the lines named and a
record kept; a line-ending change and a struck correction read GREEN, the
latter with its count.

**Agreement:** the three legs agree. The literature (A) builds
tamper-evidence on a prefix commitment with specific evidence and —
contrary — admits no in-place change, which the build honours for the
machine stores; the replay over 380 real commits shows 28 lossless changes
the old monitor called rewrites and 17 lossy ones, two of them a real
clobber; the simulation shows the false alarms on line endings and struck
corrections go from 1.00 to 0.00 with every silent rewrite still RED.
**Where they disagree, the finding:** the blind reader suspected the RED
days were mostly noise; the replay shows the opposite of "all noise" — the
noise was real, and so were seventeen in-place edits the rule forbids,
including the clobber this session caused on 2026-10-03.
