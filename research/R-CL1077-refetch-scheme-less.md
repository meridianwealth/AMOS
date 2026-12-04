# R-CL1077 — the re-fetch obligation passes vacuously on scheme-less sources (F149 / CL-1077)

Session A3, worktree wt-A3, 2026-12-04. Hand from amos-assistant (F149-AGENT-ROLE-REGISTRY). Vault row:
`05-build/open-items.md` CL-1077 (written by amos-assistant). No ruling needed for the defect; one
engineering default (WIDEN_FROM, section 6) is PROVISIONAL and goes to amos-assistant with its break-test.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/refetch_record.py`, `source_rows`:
*"a table row or a list item that carries an http(s) URL and is not marked NOT USED"*, through
`_URL = re.compile(r"https?://[^\s)\]|>\"']+")`; and `owed`: `if not rows: return [], {"refetch": "no
external source rows"}`. A step 2 whose sources are written `docs.kraken.com/...` yields no rows, so R1
reads "no external source rows" and holds nothing.

* Step 1 (our cached data): `research/R-F268-live-order-path-four-steps.md` section 2.1 carries 8 graded rows
  with scheme-less locators (`docs.kraken.com/api/docs/rest-api/cancel-all-orders-after`,
  `support.kraken.com/articles/7699391647892`, ...), an arXiv id (`arXiv 1503.06704`) and two rows with no
  locator at all (N1 Finance Magnates, X1 Cboe CFE FIX specification).
* Step 2 (the failing thing's own docstring): the module says what it does — *"It reads the external source
  rows of a note's step 2 (a table row or list item carrying an http(s) URL ...)"*. Its scope is stated; the
  docstring does not claim to read scheme-less rows. So the docstring explains the ABSENCE of the reading,
  and under R4 clause (c) a declared scope explains an absence, never the VALUE: the obligation's own purpose
  (D2-g, ruled "yes" 2026-12-04) is that every external source an ask rests on is re-read.
* Step 4 (who consumes the value): `ask_readiness.judge` (R1), and through it `provisional_build.readiness_of`
  (the close), `fold_claim --provisional`, `handoff_check`, `safe_commit`'s readiness print, the dispatcher.
  A vacuous READY passes every one of them.
* **Clause (a), a contradiction between two owners:** `ask_readiness.judge` reads Q1 over EVERY step-2
  section (`body = "\n".join(section(head_text, h) for h in named[S2])`) and R1 over the NEWEST only
  (`section(head_text, named[S2][-1])`); `tools/refetch_check.py` `step2_text` reads the newest only. On the
  F268 note the newest step 2 is now §12 (the second leg, 9 http rows), so §2.1's rows are never put to the
  checker at all. The contradiction is the finding.

The step that answered: **step 1**, measured (section 5). The defect claim survives.

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check refetch`: 22 modules touch the word; the owner is
`governance/refetch_record.py`, consumed by `governance/ask_readiness.py`, written by
`tools/refetch_check.py`. No other module recognises a scheme-less URL in a note (grep for `arxiv.org/abs` and
`doi.org/` in `adaptive_apex/governance` and `tools`: none). The fix extends the owner; nothing is duplicated.

## 3. Differential (step 4)

* **G1 — the reader's locator pattern is too narrow** (scheme-less host/path, arXiv ids, DOIs unread).
  Evidence for: 24 of 53 bound notes read 0 rows in their newest step 2 while carrying such locators.
* **G2 — a source with NO locator at all passes silently.** Evidence for: graded rows like X1 (Cboe FIX
  spec) carry no URL in any form; widening the pattern alone still passes them.
* **G3 — R1 reads only the newest step 2** (clause (a) above). Evidence for: the F268 note, the only bound
  note with two step-2 sections, has 8 first-leg rows unread while its second leg passes.
* **G4 (rejected) — the authors, not the reader, are at fault; a style rule ("write https://") suffices.**
  Evidence against: the obligation's purpose is a mechanism that holds the ask; a style rule is the memory the
  mechanism replaced (R-CL616-4 §1: the presentation check left no trace on 33 of 33 rulings).

G1, G2 and G3 are one gap seen three ways: R1 has no notion of "this step 2 cites a source the reader did
not see". The build closes all three.

## 4. Gap (R3)

**Missing:** a re-fetch reader that, for every source a step 2 cites, either finds a URL a checker can fetch
or holds the ask for the missing locator; and that reads every step-2 section Q1 reads.
**Today, in its absence:** R1 reads "no external source rows" on a step 2 that cites sources written without
`https://`, and the ask reads READY with no source re-read (the R-CL809-1 ask reached Hussain so).
**What the mechanism does that the check does not require:** the check (the vault row) asks only that
scheme-less URLs be recognised and a zero-row step 2 not pass. The build also (i) reads arXiv ids and DOIs
as fetchable URLs, (ii) holds a graded source row that names no locator at all, and (iii) reads every step-2
section, so a second leg never retires a first leg's rows; and `tools/refetch_check.py` puts the same rows to
the checker that R1 owes.

## 5. Measured on our stores

Measured on this tree (567f5098), `research/cl1077/measure_step2_rows.py`, output
`research/cl1077/measure_step2_rows.out.json` (deterministic; git and files only):

* 121 research notes carry a step 2; **53** are bound by R1 (first committed on or after 2026-11-30).
* **24 of the 53** read 0 rows in their newest step 2 under the old reader while carrying scheme-less
  locators or arXiv/DOI ids: R1 has been vacuous on nearly half the notes it binds, not on one.
* Across all notes, 164 scheme-less rows against 107 rows the old reader saw.
* 1 bound note (the F268 note) has rows in an earlier step 2 that the newest-only reader never reads (8).

The measurement's own count of graded rows with no locator is LOOSER than the build's rule (it took any table
whose header names a "source" column); the build's rule (`unlocated_rows`) takes only tables with a "Grade"
column and skips rows graded D. The verdict counts under the fixed reader are in section 13.

## 6. Classification (step 6)

Not money, a venue order, the universe or compliance; not a §51 or §46.3 amendment; not an append-only
rewrite; no external send. **One new number in a decision path:** `WIDEN_FROM = "2026-12-05"`, a governance
date read from commit dates, never the clock. It is chosen a priori by `OBLIGATION_FROM`'s own rule (*"the
day after this build, so that no note already in flight turns NOT READY"*), and the same pattern as
`FEASIBILITY_FROM` (`ruled_acts.py` HeldSwitch). It is built PROVISIONAL and goes to amos-assistant with its
alternative: hold every bound note now (set `WIDEN_FROM = OBLIGATION_FROM`, one constant).

## 7. Pre-mortem (step 7)

*Assume this fix failed in a month. Why?*
1. **A repository path read as a URL** holds an ask for a "source" that is ours. Guarded: the host may not
   follow `/`, `.`, `-` or a word character, and a host ending in a file extension is refused
   (`test_repository_paths_and_file_names_are_not_read_as_sources`). Residual: a bare `name.tld/x` in prose
   rows that is not a source; the cure is NOT USED or a rewording.
2. **A peer's queued close turns red** because a note in flight flips NOT READY. Guarded by WIDEN_FROM:
   in-flight notes keep the reader they began under; the widened findings are a fact, `refetch_not_held`.
3. **The checker cannot fetch a scheme-less locator as written** (a host that needs `www.`, or http only).
   The checker reads UNFETCHABLE; that is listed for Hussain, never passed — the existing rule.
4. **A step 2 quoting only our own records** (ledger rulings) yields no external row and is held. Under
   addendum 411 step 2 is external sources; such a note is already non-conforming. Stated as a limit.
5. **The new `refetch_not_held` fact goes unread** by the presenter. It sits in the verdict's facts the
   presentation already prints; the hand-off names the 24 in-flight notes so the assistant can run the check.

## 8. Research (step 8), graded

| Grade | # | Source | Seller / standing | Quote (full text) | Bears on |
|---|---|---|---|---|---|
| A | R1 | RFC 3986, *Uniform Resource Identifier (URI): Generic Syntax*, §3.1, https://www.rfc-editor.org/rfc/rfc3986 | IETF standard, the governing text | *"Each URI begins with a scheme name that refers to a specification for assigning identifiers within that scheme."* | A scheme-less locator is not a URI; reading it as one is a choice |
| A | R2 | RFC 3986 §5.1, https://www.rfc-editor.org/rfc/rfc3986 | - | *"Aside from fragment-only references (Section 4.4), relative references are only usable when a base URI is known."* | `docs.kraken.com/x` is a relative reference; the reader SUPPLIES the base (`https://`). Stated as a heuristic |
| B | R3 | GitHub Flavored Markdown spec §6.9, "Autolinks (extension)", https://github.github.com/gfm/ | GitHub sells the platform the spec renders | *"An extended www autolink will be recognized when the text www. is found followed by a valid domain."* | ARGUES THE OTHER WAY: the most-used Markdown dialect autolinks a scheme-less domain only after `www.`, i.e. it judges bare `host/path` detection too false-positive-prone to autolink |
| B | R4 | GFM §6.9, https://github.github.com/gfm/ | GitHub | *"An extended url autolink will be recognised when one of the schemes http://, or https://, followed by a valid domain"* | The narrow form the old reader used is the dialect's own default |
| A | R5 | Jergas & Baethge 2015, PeerJ 3:e1364, doi:10.7717/peerj.1364, cited by `refetch_record.py`'s docstring and graded in `research/R-CL616-4-research-leg-four-steps.md` | meta-analysis | carried there, not re-fetched here | Why the obligation exists at all: misquotation runs at about one reference in four |

**Reading.** R1/R2 (A) settle that a scheme-less locator is a relative reference that needs a base: reading
it as `https://` is a heuristic, not a parse. R3 (B, against) is why the reader is NOT left to a bare-domain
autolink rule alone: its host pattern requires a path after the host, refuses file extensions and refuses a
host following `/`, `.`, `-` or a word character, and its precision on this tree is tested on the notes
themselves (section 5). Where a heuristic misreads, the failure is safe in one direction only: an unfetchable
URL reads UNFETCHABLE and is listed, never passed.

## 9. Reconciliation (step 9)

**Code** (what runs): R1 reads http(s) URLs in the newest step 2. **Vault** (what was ruled): D2-g, ruled
"yes", every external source an ask rests on is re-read before it is READY. **Research**: a scheme-less
locator is a relative reference (A); the safe dialect autolinks it only with `www.` (B). They disagree
because the code's scope was an **unbuilt intent**: the pilot (RP-RFC-1, 20 rows) was written with
`https://` URLs, so the narrow reader was never tested against how notes actually cite. The reconciled
picture: widen the reader, refuse repository paths, and make the residual unreadable case visible (listed),
never silent.

## 10. Simulation leg (step 13)

No figure, threshold or policy of a decision moves except a governance date (section 6), so no `mc_` script
is owed: the "simulation" here is the replay of the fixed reader over every bound note on this tree, section
13, which names each verdict that moves and each that does not.

**Simulation leg (planted run):** tests/test_cl1077_refetch_scheme_less.py (no figure moves; the replay over every bound note, `research/cl1077/replay_verdicts.py`, is section 13).

## 11. Contract (step 11)

* **Goes quiet:** a step 2 citing scheme-less, arXiv or DOI sources, or graded rows with no locator, no
  longer reads "no external source rows" on a note begun from WIDEN_FROM.
* **Must NOT move:** the R1 verdict of every note begun before WIDEN_FROM (the old reader, `http_only=True`,
  on the newest step 2, byte-identical findings); row keys (`row_key` unchanged), so every committed re-fetch
  record keeps its verdicts; `tests/test_cl616_refetch_obligation.py` 11/11.
* **By:** this build's commit.

## 12. Build (step 17)

`adaptive_apex/governance/refetch_record.py`: `locator()` (http(s) first, then scheme-less host/path as
https, arXiv id, DOI); `source_rows(..., http_only)`; `unlocated_rows()` (graded rows with no locator, not
NOT USED, not grade D); `owed(..., http_only)` holds unlocated rows and a step 2 that quotes but yields no
row; `WIDEN_FROM`. `adaptive_apex/governance/ask_readiness.py`: R1 reads every step-2 section under the new
reader from WIDEN_FROM; before it, the old reader holds and the new reader's extra findings are the fact
`refetch_not_held`. `tools/refetch_check.py`: `step2_text` reads every step-2 section.

Plant and twin: `tests/test_cl1077_refetch_scheme_less.py`, 17 tests; on HEAD 567f5098's code 9 RED (the
plants) and 8 green (the twins and guards); on the fix 17 passed.

## 13. Proof and replay on the stores (step 18)

**Replay over every bound note** (`research/cl1077/replay_verdicts.py`, the 53 notes first committed on or
after OBLIGATION_FROM, read from this tree's history; code before the fix = HEAD 567f5098 extracted; records
`research/cl1077/replay_head.json` and `research/cl1077/replay_fix.json`):

* **Verdicts moved: 0 of 53.** READY 50 under both readers; every R1 finding identical. The contract's
  must-not-move holds.
* **The CL-1077 reader's findings, shown not held, on 48 of 53** (`refetch_not_held`), by the first finding:
  26 owe a re-fetch record for rows the old reader never saw; 16 cite a graded external source with no
  locator; 4 quote sources yet yield no row; 2 have rows with no verdict for their current text. 5 owe
  nothing. These are the notes the assistant should re-fetch before presenting any of them.
* **The F268 note** (the row's own case): READY, R1 `6/6 rows checked` (its §12 second leg), and the fact
  names §2.1's unlocated rows (N1 Finance Magnates, X1 Cboe FIX, ...) and its scheme-less rows owed a verdict.
* **One correction during the build, recorded:** the first replay counted rows of tables whose "Grade" column
  holds a label (`B4 (i)`, `O0:`) as sources. The rule now takes only a grade cell that is an external grade
  token A, B, C or E (`_GRADE`), pinned by `test_a_row_whose_grade_cell_is_a_label_or_d_is_not_a_source`.

**Tests.** `tests/test_cl1077_refetch_scheme_less.py`, 17: on HEAD 567f5098's code 9 RED (the plants), the
rest green; on the fix 17 passed. `tests/test_cl616_refetch_obligation.py` 11/11 unchanged. Focused
(`tools/suite_time.py focused`, 9 files for 4 changed paths): **122 collected, 122 passed.**

## 14. Break-test (step 14)

* **Reused holdout / hindsight labels / small N per cell:** not a model; the replay is over every bound note.
* **Uncounted trials:** one reader built, one replay.
* **Cost differences:** a re-fetch run costs about USD 0.4-0.5 per note (R-CL616-4 pilot); the widened reader
  owes more rows per note, so a run costs more on notes begun from WIDEN_FROM. Stated, not a decision cost.
* **A settled ruling it re-opens:** none. D2-g's "yes" is the ruling this enforces; OBLIGATION_FROM is kept.
* **An existing module it duplicates:** none (section 2).
* **Broken and kept:** a note in flight whose sources were never re-read still reads READY under its old
  reader. That is the WIDEN_FROM default; the fact line makes it visible, and the alternative is one constant.

**Agreement:** code, vault and research agree the ask's sources must be findable to be re-read; they
DISAGREE on scope (the code read only `https://` rows of the newest step 2), which this build closes; the one
open disagreement is the date in-flight notes are held from, routed as a provisional.
