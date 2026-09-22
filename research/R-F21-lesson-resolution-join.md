# R-F21 — per-item lesson resolution, and the count that was nineteen times too big

**Basis: MEASURED** against the live stores on 2026-09-22 (`data/forward/lessons.jsonl`,
`data/forward/lesson_resolutions.jsonl`) and the live emit (`state/L.json`, contract 1.12.0). Ruled
method: research, break-test the research, then build.

---

## 1. What the row said

Addendum 26 named it in one line: *"per-item resolution on `L.lessons` (D2): a small bind reading the
resolution store"*.

## 2. Where the work actually was

**The page was already built.** `learnRec` renders each lesson row and already read `r.resolved`,
printing `· resolved` beside a row that carried it. Nothing on the page needed a bind.

**The emitter was reading the wrong file.** `_lessons` computed resolution as
`bool(r.get("resolved"))` where `r` is a row of **the lessons ledger** — and that ledger, by design,
carries no resolution field. F5 built a separate append-only store for exactly that reason, and
`CLAUDE.md`'s own pointer says so in its own words: *"the lessons ledger itself carries no resolution
field and is never written."*

The consequence, measured on the live emit before the fix:

| | |
|---|---|
| `recent` rows carrying a `resolved` flag | **50 of 50** |
| of those, reading `true` | **0** |
| strategies where `unresolved` equalled `n` | **10 of 10** |
| resolutions actually recorded, with dated evidence | **13** |

The resolution store was listed as a source of the key. It had never been read.

## 3. Break-testing the research: a second defect the row did not mention

Reading the store meant reading the ledger, and the ledger does not hold what the key says it holds.

```
data/forward/lessons.jsonl        1,025 rows, 1,023 REAL — and 53 DISTINCT lesson ids
                                  T0-PARITY-S-BG-7685-2026-09-18 appears 88 times
data/forward/lesson_resolutions   209 rows — and 13 distinct lesson ids
```

**Both stores re-file every cycle.** So `count: 1023` was a filing count rendered as a lesson count,
about nineteen times the number of lessons; `n: 108` for a strategy with **7** lessons; and `recent`
could show the same lesson five times over, which it did.

The cause mix was wrong in the same way. By filings it read `intake_mismatch 746 · data_revision 277`,
which says data revisions are 27% of what the estate learns from. By lessons it is `45 · 8` — **15%**.

## 4. What is built

**The join.** `_lesson_resolutions(root)` reads the store into `{lesson_id: newest row}` — append-only,
so the last row per id wins — and `_lessons` marks a lesson resolved iff its id is in that map. A
resolved row now carries **`resolved_on`** and the **evidence** that closed it, so the page can say when
and on what rather than just the word.

**A lesson is an id, not a filing.** `count` and `n` count distinct lessons; `rows` carries the filing
volume beside them, so nothing is hidden; `recent` is deduplicated newest-first; the cause mix counts
lessons.

**No contract change.** `lessons` is typed `{"type": "object"}` with no declared properties and no
`additionalProperties`, so the added fields are lawful. Checked before the shape was touched, which is
the lesson F23 paid for.

**The page renders what the key now carries** and computes nothing: `· resolved 2026-09-11`, the closing
evidence on the right, and `· filed N times` when a lesson was re-filed.

*What this does that the row did not require:* the row asked for a bind. The bind alone would have
surfaced 13 resolutions against a lesson count that was still nineteen times too big, and a `recent`
list that repeats. The count correction is the difference between "1,023 lessons, none resolved" and
"53 lessons, 13 resolved".

## 5. The two-way proof

```
WITH the join     : 1 resolved | 1 lessons / 4 filings
WITHOUT the join  : 0 resolved   <- the pin fails here
```

Five pins in `tests/test_lessons_emit_join.py`. One of them files a lesson row that **claims**
`resolved: true` on the ledger and has no row in the store; it must still read unresolved, because the
ledger is not the record of resolution.

## 6. Limitations, stated

- Resolution is keyed on `lesson_id` alone. If two lessons ever shared an id, they would resolve
  together. The id embeds strategy and date (`INTAKE-DEFECT-S-BG-7669-2026-09-11`), and all 13 resolved
  ids matched a ledger id exactly, so nothing is ambiguous today.
- `rows` counts filings **inside the window** (last 5,000 ledger rows, REAL only), not for all time.
  The window is stated in the key, as before.
- The 13 resolutions are all `intake_mismatch`. No `data_revision` lesson has ever resolved — that is
  the estate's state, not a gap in the join, and the cause mix now shows it honestly.

---

## 7. What the full suite found: two tests that pinned the old key, one of them the defect itself

The unit pins passed immediately. The **full** suite did not, and what it caught was worth the twelve
minutes:

```
FAILED tests/test_l_emitter_lessons.py::test_lessons_are_keyed_by_strategy_newest_first_real_only
FAILED tests/test_l_emitter_lessons.py::test_lessons_on_the_live_emit_with_declared_sources
```

**The first pinned the defect.** It wrote a lessons-ledger row carrying `resolved=True` and asserted the
emitter believed it (`unresolved == 2`, `recent[1]["resolved"] is True`). That is precisely the behaviour
F21 exists to remove: the ledger is not the record of resolution. The test is replaced **by function
identity**, keeping the same row that claims `resolved=True` and requiring it now to be **disbelieved** —
the property inverted, with a dated docstring saying what it used to assert and why.

**The second was right about an obligation I had broken.** It asserts
`SECTION_SOURCES["lessons"] == ["data/forward/lessons.jsonl"]`. `_lessons` now reads a second file, so the
declared sources were a lie. Fixed in the emitter first — *a key that reads a file and does not declare it
is a key nobody can audit* — and the test now pins both files, the exact key set including `rows` and
`resolved`, and three new invariants (`rows >= count`, `unresolved <= n`, and `recent` holding one row per
lesson).

Three test functions in that file before, three after; both replacements by function identity, never by
span.

## 8. The suite numbers, and why the collected count moved by more than this build

```
4,834 passed · 7 skipped · 0 failed   on 4,841 collected
```

The previous measurement was 4,819 passed on 4,826 collected, so collection rose by **15** while this
build adds **5** tests. The other ten are not mine and were not a mystery worth leaving alone: a
**concurrent session** committed market-impact work to the same repository during this one (15:43, 15:56
and 16:22), and its `tests/test_impact_estimate.py` collects exactly ten. Confirmed by collecting with my
own emitter and with the committed one — both 4,841, so this build adds nothing to collection beyond its
own file.

Worth carrying: **in a shared tree, a suite delta is not evidence about your own change until the other
session's commits are subtracted.** Commit by explicit path list, and account for the difference before
writing a number into the record.
