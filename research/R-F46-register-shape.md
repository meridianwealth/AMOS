# R-F46 — the registers' shape, watched on its own account (CL-146, CL-161)

*2026-10-09, session -29. Cluster `F46-REGISTER-SHAPE-UNWATCHED`, folded as
`L44 CR-REGISTER-SHAPE`. Module `adaptive_apex/governance/register_shape.py`,
gate `scripts/mc_f46_register_shape.py`, tests `tests/test_f46_register_shape.py`.*

## 1. The gap (R3), named before the build

On 2026-10-08 the vault register `05-build/open-items.md` was re-rendered
twice (14:11 and 15:48:53). Every reader failed at once with
`RegisterShapeChanged` and none said why; the obvious repair (a git checkout)
destroys uncommitted rows; the second-obvious (split rows on `|` and rejoin)
freezes the damage and leaves the file parsing. Nothing read the shape for its
own sake, nothing held uncommitted rows anywhere else, and a re-render that
still parses raised nothing at all.

## 2. Station 1 — what the rows said, re-measured (R4, steps 1–5)

| Row claim | Measured | Verdict |
|---|---|---|
| CL-146: the writer is LIKELY VS Code's Markdown All in One | its own `formatTable` (3.6.3, read from `dist/node/main.js`) formats EVERY table, keeps each row's own cell count, measures graphemes; the damaged files changed ONE table, completed every row to the widest, measured UTF-16 | **refuted** |
| (not in the row) | Obsidian 1.14.4's Live Preview `rebuildTable` → `getTableString` (its shipped `app.js`): one table, `"|" + " " + text + " ".repeat(colWidth - len - 1)`, `colWidth = max(5, len + 2)` in `.length`, rows completed with empty cells. Replayed on the vault's committed pre-images: 142 of 143 rows of the 14:11 file byte-identical (the 143rd is CL-140, its owner's uncommitted edit) and the 15:48 file a 158/158 fixed point. `.obsidian/workspace.json` has `05-build/open-items.md` open in Live Preview | **located** |
| CL-146 note: the 14:11 copy "wrapped every logical row across physical lines" | 902 lines, the same as its pre-image | **refuted** |
| CL-146 note: 15:48 was "a DIFFERENT mechanism" | the same writer and the same one table, both times | **refuted** |
| CL-161: `MISSHAPED_ROWS` misses CL-28 and CL-107 | both write their pipes escaped (1 and 3 `\|`); `_cells` reads 10 cells; both writers honour `\|` (the split regex `/((\\\||[^\|])*)\|/` in one, the byte-exact replay in the other) | **refuted** — it counted escaped pipes |
| CL-161: `_cells` is "the only reader that splits that table correctly" | `alerts/rulings.py` `_fault_rows` splits on `" \| "`; it agrees with `_cells` on 163 of 163 rows today | **refuted**, latent |
| (not in either row) | the live register still carried the 10-08 repair's padded delimiter row (line 538, 23,500 chars, 15 cells under a 10-cell header): GFM does not recognise such a table, every check passed it | **found, repaired** |
| (not in either row) | `retired-items.md` carried a COMMITTED residue in four tables: rows retired "verbatim" (327c60c) from the legacy table while it was aligned (502b6f0, 2026-08-07, to 0a4156d) | **found, repaired** |
| `scripts/measure_register_row_shape.py`, the provenance `MISSHAPED_ROWS` cites | raised `RowShapeUnknown` on the first row it measures | **found, repaired** |

## 3. Sources, graded (primary first; quoted from source this session)

| Grade | Source | What it says | What it decides |
|---|---|---|---|
| A | GitHub Flavored Markdown Spec v0.29-gfm (2019), §4.10 | *"Include a pipe in a cell's content by escaping it, including inside other inline spans"*; *"If there are greater, the excess is ignored"*; *"The header row must match the delimiter row in the number of cells. If not, a table will not be recognized"* (ex. 203). Normative; replicated by both writers measured here and by markdown-it (`\| 1 \| x \|y\| 2 \| 3 \|` renders 1, x, y) | the escape is markup, not words; a bare-pipe row already renders with cells DROPPED; MALFORMED is a real state |
| A | Kim & Spafford, *The Design and Implementation of Tripwire*, Purdue CSD-TR-93-071 (1993), later USENIX | *"This fingerprint or signature of the file can then be saved instead of the file contents."* | integrity detection by a baseline — and why our baseline must keep CONTENTS: a signature detects and cannot restore, and the gap is the restore |
| A | Cvach, *Monitor alarm fatigue: an integrative review*, Biomed. Instrum. Technol. (2012) — **argues against adding an alarm** | false or non-actionable alarms run 80–99% and desensitise responders | the alarm fires once per damaged content (keyed on its hash), never on SOUND, and its fingerprint was measured at 0 false positives on 686 committed tables |
| B | Thomson & Schinazi, RFC 9413 *Maintaining Robust Protocols* (IAB, 2023) — not selling anything; informational, not peer-reviewed | §5.1 *"Choosing to generate fatal errors for unspecified conditions instead of attempting error recovery can ensure that faults receive attention."* | readers stay fail-closed; the repair is an explicit act that refuses what it cannot prove — never inside a reader |
| B | Obsidian 1.5.0 changelog (vendor's own) | *"Brand new editor for Markdown tables."* | dates the writer's arrival; it does not describe the padding |
| C | Obsidian forum: "Option to Disable Auto-format tables" (2025-03-10); "Liveditor and table cause large obsidian file" (2024-06-20, 72 KB to 1 MB) | users report whole-table padding and no toggle | **shapes nothing**; recorded because the vendor's code agrees |

## 4. What was built, and what it does that no check requires

`register_shape.py`: `diagnose` (SOUND / RERENDERED / MALFORMED /
UNPARSEABLE, with the cause in words and the safe route), `restore` (row by row,
newest baseline first: RESTORED to a baseline's bytes, REBUILT from own cells
when unambiguous, KEPT when already the house style, REFUSED when over-wide and
unheld — the proof checked in the function), `snapshot` (a last-known-good copy
of each SOUND register, taken by the alerts loop every minute), `watch`.
`id_registry.build_index` now adds the diagnosis to `RegisterShapeChanged`.
`alerts/rules.register_shape` raises one P1 per damaged content.
`tools/register_shape.py` is the operator's door.

**Beyond the check:** CL-146 asks only that the shape be watched. The build
also keeps the uncommitted rows recoverable (the snapshot), makes the repair
safe by construction (the per-row proof and the refusal), catches the two
residues no reader could see (a re-render edited over; a padded delimiter
row), and removes the irreversible class at its root (R-F46-2).

## 5. The simulation leg, and what break-testing it found

`scripts/mc_f46_register_shape.py`, GREEN, two runs byte-identical: 180 planted
worlds over fixed seeds 20261009 and 20261010 and fresh 20261011, built from 27
committed register versions, both real writers ported, three snapshot states.
Detection 180/180; **0 WRONG rows**; 0 unexpected refusals (every refusal is
an edited bare-pipe row with no snapshot holding it); a fresh snapshot gives a
byte-exact restore in 60/60; the healthy twin untouched 180/180. Residues: a
delimiter-row residue read MALFORMED 90/90 and restored exactly 90/90; an
edited-over re-render detected 90/90 (the every-line-one-width draft blind on
90/90). History: 121 versions, 686 tables, 0 false positives, 0 false
negatives; margin — the highest padded share of any unflagged table is 0.053
against a threshold of 0.5. Real: the two 2026-10-08 files restored from the
commit then HEAD with 0 content changes and every bare-pipe row byte-exact.
Plants, RED on every seed: git checkout (loses new rows), split-and-rejoin
(freezes `| ρ₁ |`), the whitespace-collapse verifier (passes unrepaired
damage), the one-width detector, the parse-only verifier (passes the residue).

**Seven of this build's own checks or premises came back false, each found by
running, not reading:** (1) the first fingerprint required every line one width
and was blind to VS Code's ragged output; (2) the history leg demanded zero
flags and failed on 48 — true detections of a committed re-render; (3) its
replacement criterion then showed 38 edited-over residues the detector missed;
(4) the residue signal is the history leg's own criterion, so history cannot
validate it — the margin and the planted residues are what can; (5) the first
restore distrusted every padded baseline row and rewrote a lone padded header
the oracle kept (34–44 WRONG rows a seed); (6) the newest-snapshot rule handed
back a snapshot's malformed delimiter row; (7) the real-case oracle first
counted delimiter dashes as content.

## 6. Rulings, self-resolved under the 2026-10-01 delegation — PROVISIONAL

* **R-F46-1** — the alarm's tier is P1 and its key is (register, content
  hash). Basis: the writer is the operator's editor and his Ctrl+Z is the
  cheapest repair; Cvach 2012 for once-per-condition.
* **R-F46-2** — escape the eight content pipes in CL-15, CL-76 and CL-77
  (`\|`). Basis: GFM §4.10 (A) — the escape is markup and the bare form
  already renders with cells dropped; both writers measured to honour it, so
  these rows survive a re-render; un-escaping each new line gives back its old
  line exactly; no reader's output moves except that the three rows become
  readable (`build_index` before and after: 497 issuances, identical
  restatements, collisions and bare census; `rulings.py`'s routing unchanged).
  L08's deferral (addendum 599: *"surfaced and deliberately NOT taken"*) was an
  engineering deferral, not a ruling. Reversible: the HEAD blob holds the old
  bytes. The five retired-items rows are a closed register and are left.
* **R-F46-3** — advice only, the operator's to take: Obsidian has no setting
  to disable the table editor; keep the register in SOURCE mode or closed in
  Obsidian. `markdown.extension.tableFormatter.enabled: false` is still worth
  setting, but it was not the writer.

## 7. Checked before adopting

Reused holdout: none (nothing is fitted). Hindsight labels: the oracle is the
pre-damage text, built before the writer runs, and never calls the module.
Small N: 180 worlds × 2 writers, 686 historical tables, 2 real files.
Uncounted trials: the gate's revisions are listed in §5, not hidden. Cost
differences: none. Settled ruling re-opened: none — R-F46-2 overturns an
engineering deferral, recorded as such. Existing module duplicated: none —
`_cells` is reused, not copied; `ledger_stage`'s base-relative guard (F44) is
a different file and a different claim.

**Agreement:** the three legs agree on the mechanism and disagree usefully on
the remedy. The code (both editors' own source) and our measurement (byte-exact
replay of both incidents, 0 false positives over 686 committed tables) agree
the writer re-renders ONE table and honours `\|`; the literature (GFM, A) says
a bare pipe is already a defect in every renderer. The vault's record (CL-146,
CL-161) disagreed with both on the writer, the mechanism count, CL-28/CL-107
and the only-correct-splitter claim — in each case because it was written from
a whitespace-collapsed comparison and a raw pipe count, the two checks the
simulation now carries as RED plants. Where the legs meet, the build follows
the code and the measurement.
