# R-F44 — a ledger correction carried in BOTH its forms (CL-144)

*Cluster `F44-LEDGER-CORRECTION-MERGED`, 2026-10-08. Module
`adaptive_apex/governance/merged_correction.py`; wired into
`adaptive_apex/governance/ledger_stage.py` (refuses) and
`adaptive_apex/health/checkers/architecture.py` (records, SHADOW); gate
`scripts/mc_f44_merged_correction.py`; tests `tests/test_f44_merged_correction.py`.*

## 1. The gap (R3), named before the build

**Missing:** any check that sees a corrected line standing beside the line it
corrected. **What the estate did in its absence:** addendum 640's block held
four superseded lines directly above their four corrections, committed in
`bd78883`, and every append-only check passed — they ask whether a HEAD line
was LOST, and a line duplicated by a variant loses nothing. It was found by a
human grep.

## 2. Station 1 — the row re-measured

The row (vault `05-build/open-items.md`, CL-144) carried two states: its
original text says *"THE CAUSE IS NOT LOCATED"*; its dated note says the cause
is located (the `bd78883` restoration) but leaves open that *"an earlier
contributor may also be real"* because *"`bd78883` restored four lines and the
block held both forms across five spans"*. Measured from git, per commit, with
the five span names counted in addendum 640's block:

| commit | ledger lines | backticked form, each span | re-spelled form |
|---|---|---|---|
| `346b10c` (11:08, a whole-tree WIP snapshot) | 78,963 | 1 each | 0 |
| `bd78883` (11:59, the ledger commit that restored) | 79,071 | 1 each | 1–2 each |
| `c3ea867` onward | — | 0 | 1–2 each (the strike form) |

**The earlier-contributor question is CLOSED by measurement.** The five spans
sit on FOUR lines (`collin.py`, `break_partial_pooling.py` and
`break_five_arms.py` share a two-line run; the fifth is the L28 FILES line), so
four restored lines carry all five. The line counts agree to the line:
`bd78883`'s message proves *"every one of the 79,067 working-tree lines
survives in order with exactly 4 insertions"*, and the row's measurement (d)
reads *"79,071 -> 79,067"* after removing those four. And the stager's refusal
that day, quoted in `bd78883`'s message — *"3 HEAD line(s) are not in the
working tree and no struck correction keeps their words"* — is reproduced
exactly by rebuilding the pre-restore state from the commit (3 lost; the
fourth, the L28 line, was a struck correction and so not lost).

**The mechanism is therefore one chain, each step correct on its own record:**
`346b10c` committed the block; the F24 session re-spelled four lines IN PLACE
(a replacement, no strike, per its own dated note); the F01 session's
`tools/stage_ledger.py` reported the four as lost HEAD lines — true; that
session restored them byte-equal after their HEAD predecessors — the remedy the
refusal invites; the block now held both forms; and the proof, *"no HEAD line
missing"*, read OK. **No lock failed and no concurrency writer is implicated;**
R4 clause (b) is answered, not dropped.

Also measured, beyond the row: **7 earlier ledger commits** carried HEAD lines
replaced in place without a strike (`9e8f5d8` 2026-08-06, `a7628e6`,
`554a25d`, `2f0fb6b`, `ac917c9`, `623de3d`, `0bbd441` 2026-10-03) — all before
the stager existed (`8b6cf39`, 2026-10-06). The unstruck replacement is a
recurring act, so the remedy matters as much as the detector.

## 3. The row's own remedy, break-tested first — REFUTED in its static form

The row proposes *"a check that an addendum's block contains no line that is a
near-duplicate of its neighbour"*, and itself notes a prototype false-positive
at 0.77. Measured on the live ledger: **103 adjacent line pairs score token
Jaccard ≥ 0.5 with no merge in them** (tables, FILES lists, test-count lines),
21 of them ≥ 0.7. `bd78883`'s merged ledger reads 103 too — the four twins are
lost in that population. A file alone cannot say which of two similar lines is
a correction; only a BASE can, because a twin is new text beside a line the
base kept. The guard is relative to a base, by construction.

## 4. Derived from data — the real history, every ledger commit

All 616 ledger commits, 615 consecutive pairs, blocks paired by number and
heading:

* **Interior insertions** into an existing block: 6 events in 615 pairs; the 3
  in `bd78883` score Jaccard 0.556–0.75 with their HEAD neighbour, the other 3
  (legitimate late notes) ≤ 0.115.
* A **per-line** rule (any added line, nearest neighbour) raised five spurious
  twins, 0.69–0.92, every one a single line deep inside an appended note of
  **43 to 319 lines** echoing something above it. → the **run rule**
  (`RUN_SHARE` 0.5): a run is merged only when at least half its comparable
  lines twin, positionally, on one side. Under it the only candidates
  anywhere in 615 pairs, even with the floor at 0.3, are the four lines of
  `bd78883` (0.467, 0.556, 0.75, 0.75).
* **Character ratio**, added after the gate's path worlds missed: over all 210
  added runs, every floor from 0.7 to 0.9 flags only `bd78883`'s runs; with
  both readings combined the highest share any other run reaches is **0.057**
  (`0b9ae36`, a 35-line run) against the 0.5 bar.
* **The wired stager over all 615 pairs:** `merged` fires on exactly one
  commit, `bd78883`; `replaced` annotates exactly the 7 commits above, each
  already refused on its lost lines — no commit gains a refusal it did not
  have, except the instance.

## 5. Sources — graded, and one argues the other way

| A | Shapiro, Preguiça, Baquero & Zawirski, *A comprehensive study of Convergent and Commutative Replicated Data Types*, INRIA RR-7506 (2011), §3.3.1–3.3.2, read in full text | *"The simplest solution is to avoid remove altogether. A Grow-Only Set (G-Set) ... supports operations add and lookup only."* The 2P-Set *"combines a G-Set for adding with another for removing; the latter is colloquially known as the tombstone set."* | The stager's premise (`ledger_stage.py`, R-F21) is that the ledger is a G-Set merged by union. A replacement is remove + add; a G-Set has no remove, so union keeps both. The strike IS this estate's tombstone. CL-144 is a remove expressed without its tombstone — the merge did exactly what the data type says |
|---|---|---|---|
| A | Khanna, Kunal & Pierce, *A Formal Investigation of Diff3*, FSTTCS 2007, read in full text | diff3 *"is widely considered the gold standard"*, yet *"a number of seemingly natural intuitions are incorrect in general"*; Fact 4.2.2, *"Diff3 is not idempotent"* | A clean line-level merge is not evidence of a correct one — which is why the check reads the RESULT against its base rather than trusting that no line was lost |
| B | git, `gitattributes(5)`, the `union` merge driver (the git project; sells nothing; practitioner documentation, not peer-reviewed) — **the source arguing the other way** | *"take lines from both versions, instead of leaving conflict markers ... the user should verify the result. Do not use this if you do not understand the implications."* | Keeping both versions is an endorsed, shipped merge for line-oriented files. Reconciled: for a file where both sides are WANTED (a changelog of independent entries) union is right; for a line and its CORRECTION, both can never be wanted — the estate's correction rule already expresses "both" on ONE line (struck old, new after). The guard refuses only two lines that are one line's two forms |
| C | Ghiotto, Murta, Barros & van der Hoek, *On the Nature of Merge Conflicts*, IEEE TSE 46(8), 2020 — **CITED AND NOT QUOTED**: read only through a review site and a search summary whose percentages disagree with each other | developers resolve most conflicting chunks by choosing one side, some by concatenating both | shapes nothing |

## 6. Simulation — the gate

`scripts/mc_f44_merged_correction.py`, 35 cells × 200 worlds, ledgers
assembled from REAL addenda, truth known by construction; R24: four plants,
fixed seed 20261008, fresh seed on demand. Results at the fixed seed:

* merges at ≤ 20% of words changed: restore-after 200/200 at every size;
  restore-before 199/200; struck twin 200/200. Every miss is EXPLAINED — each
  planted pair scores 0 under all three readings (the generator replaced a
  whole backticked identifier with one word: a new line, not a correction).
  At 50% of words changed recall falls to 34/200 — that is a rewrite.
* replaced-in-place named: 389/390, 365/368, 400/401; no unnamed replacement a
  twin reading sees.
* legit worlds (a dated note quoting its line, a long note recapping one line,
  a sanctioned strike, an exact repeat, a new addendum): 0 read as merged.
* real leg: `bd78883` refused with 4 twins; the pre-restore state names the 3
  replaced lines; the newest 40 pairs: none merged.
* plants all RED: no guard (every merge passes), static (legit tables read as
  merged; 28 failing conditions), per line (179/200 recap notes read as
  merged), no replaced (0 named). Two runs byte-identical.
* fresh seeds 20261009 and 20261010: GREEN on the final code (20261009 was
  RED on the code before exclusion (4) below — 2 legit worlds — which is how
  that exclusion was found).
* the wired stager over the history once more, final code: 617 pairs (two
  ledger commits landed while it was built), `merged` on `bd78883` only.

**The break test changed the build four times**, each by a measured failure,
and each change is counted here as a trial: (1) run share, from history;
(2) the character ratio, from the gate's one-path worlds; (2b) the
dated-note exclusion, from the gate at 100 worlds (a two-line note quoting
the line above it); (3) the struck-text reading and the repeat exclusion,
from the gate at 200 worlds (5 struck-twin misses, 1 repeat false positive);
(4) the sanctioned-correction exclusion, from the FRESH seed (2 struck table rows in 200 legit worlds read as twins of
the row beside them). A gate generator bug (indentation counted as words) was
found and fixed in between; it moved no rule.

## 7. Before adopting — the checklist

* **Reused holdout / hindsight labels.** The thresholds were read off the same
  615 pairs the zero-false-positive claim is made on, and the only positive is
  ONE instance of four lines. That is in-sample by construction. What is out
  of sample: the gate's planted worlds (independent generator, two fresh
  seeds), where the false-positive rate on legit worlds is measured
  separately. **Grade E, pre-registered:** the next merged correction in the
  wild — caught or missed — is the real test, and a false refusal on a
  legitimate commit is its other half.
* **Small N per cell.** 200 worlds per cell; a 1-in-200 rate is at the edge of
  resolution, which is exactly how the fresh seed found the table-row case.
* **Uncounted trials.** Counted in §6: five rule changes, each named.
* **Cost differences.** Not applicable — governance tooling; the stager's run
  time is unchanged in practice (0.1 s per pair after the prefix/suffix trim;
  the untrimmed whole-file alignment took 21 s).
* **A settled ruling it re-opens.** None. The correction rule (strike in
  place, append a dated note) is what the refusal PRESCRIBES; F41's
  provisional ratchet on struck heading numbers is untouched.
* **An existing module it duplicates.** `tools/capability_inventory.py --check`
  for duplicate / near_dup / similarity / jaccard / SequenceMatcher, and a grep
  for difflib: no near-duplicate line reader exists. Word grammar, `kept_in`
  and `_SANCTION` are the append-only monitor's own, reused; the block pairing
  is the stager's own, lifted out unchanged so both readings share it. *(The
  inventory was run after the first draft of the module, not before — stated,
  not hidden.)*

## 8. What was NOT built, and why

* `tools/fold_pending/note_under_addendum.py` — the cluster's declared
  exclusive file — is **unchanged**. It was the first suspect and is
  exonerated twice: by the row's replay, and by §2 (the writer was a
  restoration through the stager). It inserts only at a block's end under a
  byte-identity proof, so it cannot interleave a twin.
* No pre-commit hook. `346b10c` was a whole-tree WIP commit that bypassed the
  stager; the nightly SHADOW reading is what sees a merge that never goes
  through it. Making the stager mandatory is a workflow decision, not this
  cluster's.
* The SHADOW reading in the nightly does not change a verdict. Promoting it is
  a detector change the detector gate requires to be claimed with evidence.
* The sibling class -10 found the same day (the vault register re-rendered by
  a table formatter — nothing lost, nothing noticed) is a different mechanism
  and is logged as its own row, not folded here.

**Agreement:** the three legs agree on the mechanism and disagree usefully on
the remedy. The literature (A) says a grow-only merge cannot express a
removal, so a replacement without a tombstone comes back as both lines — the
measured history (D) shows precisely that, once, made by the remedy the
stager's refusal invited; the simulation shows a base-relative, per-run reading
separates it from every legitimate edit tried, and the opposing source (B)
marks the boundary: "both lines" is right when both are wanted, which a line
and its correction never are.

## 9. CL-454 — a dated note's own seam line read as a twin (2026-10-29, session prod-2f)

**The gap (R3).** No rule told a note's BODY from the block's content. Only the opening line of a note was excluded
(exclusion 2). A note that ends with its own FILES line directly under the addendum's FILES line pairs those two lines
positionally. With the opening skipped, that FILES pair was the run's whole comparable half, so it scored 1 of 2, met
RUN_SHARE, and `prove_stageable` refused a sanctioned note. That was addendum 734's shape, score 0.597, prod-07's
direct reproduction at 0df82c6a.

**What the mechanism does that the check does not require.** The row names the FILES line. The build excludes every
line of a note's body, the lines after a MARKED opening up to the run's end or a heading. That also covers a note
whose body QUOTES or re-spells a line above it. The gate's new legit world `note_quote` measures that shape, and the
old rule read it merged in 64 of 200 (seed 20261008) and 68 of 200 (seed 271029).

**Sources.**

| Grade | Source | What it says | What it decides |
|---|---|---|---|
| A | `CLAUDE.md` Standing rules, the append-only bullet (the estate's own primary rule) | *"strike the wrong text, leave it struck, append a dated note saying what was checked and how"* | A dated note is the sanctioned form of commentary ON text above it, so its body may restate that text by design. A merged correction is a copy of a CONTENT line and never arrives under a note opening it did not carry. |
| A | Shapiro et al. 2011 (§5, above) | the tombstone is the only removal a G-Set has | Unchanged. A restored note opens beside the note it duplicates, so its OPENING stays judged (exclusion 2's exception), and a merged note is still seen by its opening. |
| B | `gitattributes(5)` union driver (§5) — **the source arguing the other way** | both versions are kept, and *"the user should verify the result"* | A rule that trusts a form can be fooled by content shaped like the form. Reconciled by measurement: a merged twin under a marked note opening is a corner the gate measures as a LIMIT. |

**Measured.**
- On the live ledger, `DATED_OPENING` matches 678 lines. The 70 without a leading `*`, `_` or `(` are wrapped
  continuation lines, not openings, so a note body starts only at a MARKED opening (`NOTE_START`).
- The first form of the build began the body at any opening. The gate then missed one restore_after@0.2 world: a
  re-spelled line whose first word became "STRUCK" swallowed the restored lines after it. The marked form fixed it.
  Both forms were tested, and the test `test_an_unmarked_opening_word_does_not_start_a_note_body` pins the case.

**Gate** (`scripts/mc_f44_merged_correction.py`):

| Seed | New rule | Old rule (`note_body` stubbed empty) |
|---|---|---|
| 20261008 | GREEN | RED: `note_files` 34/200, `note_quote` 64/200 |
| 271029 (fresh) | GREEN | RED: 35/200 and 68/200 |

- Recall is identical in every gated merge cell at both seeds.
- The ungated re-wrapped LIMIT lost 1 of 200 at two edit sizes at the fixed seed: a re-wrapped chunk can begin with a
  marked opening. It is recorded, not gated.
- All four plants still read RED.
- The real leg is unchanged: bd78883 is refused with 4 twins, the pre-restore reading names 3, and the 40 recent pairs
  read clean.

**Checklist.**
- The holdout was not reused, because the fresh seed was not read before the build was fixed.
- The labels are not hindsight: the legit worlds are by construction.
- The cell size is 200 worlds.
- The trials are counted: two build forms, two seeds, four plants.
- There is no cost difference.
- No settled ruling is re-opened: exclusion 2 stands, extended.
- No existing module is duplicated: `_opens_note` and the stager's pairing are reused.

**Known gap.** A merged correction whose re-spelled line sits after a marked dated opening, inside the same added run,
and whose opening does not itself twin, is not seen. That needs a session to write a correction as a dated note's
body and then restore the original beside it. The ledger's history holds no instance (§4's replay, 615 pairs).
