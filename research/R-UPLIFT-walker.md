# R-UPLIFT — what found the problems, what I missed, and the standing walker that would have caught most of them

*2026-09-22. Research at Hussain's ask ("is there a way we can uplift you so you can do this?"). Measured against the register's own record of his three walkthroughs of 2026-09-18.*

## 1. What the record says (measured, not recalled)

Twelve register entries carry Hussain's own diagnosis, each verified in Chromium afterwards. His words, verbatim from the register, fall into five classes:

| His words | Register entries | What it is | Why my reading missed it |
|---|---|---|---|
| *"it seems to be static"*, *"the crew section is not dynamic either"*, *"the timestamps, they're static while they should be giving you live updates"* | B-013, B-027, B-031, B-037, B-035, C10's residual, F13 | a value that never changes between two emits or two days | I read the code once; a literal and a bound value look alike in one render. Only a second render with different data shows which is which |
| *"five, six buttons, but they don't lead us anywhere"*, *"if I need to open a certain message, it doesn't open"* | B-011, B-012, B-014, B-020, B-024, B-058 | a control whose handler ends in a toast or nothing | I never traced every handler to its end (a record write, a navigation, a read-only inspector, or nothing) |
| *"if there is something that's not built, say so"*, the "+2 evidence points" reading | B-016, B-029, B-050, B-053 | a claim of success or a score no record carries | I trusted the sentence the page printed instead of asking which key carries it |
| *"where do these numbers come from?"* | B-034, B-035, B-038, B-041, X1 | a figure with no source, or an implausible one beside a flag | no provenance was demanded per number, and no plausibility bound existed on the measurer |
| *"does the machine still match its constitution?"* over six self-picked rows | B-015, B-032 | a page answering a smaller question than its heading asks | I never compared a heading's question with the keys the section reads |

The one class no detector catches: **the wrong question** (row 5) still needs a person who knows what the page is for. The other four are mechanical.

## 2. The uplift: a standing walker that does the four mechanical classes on every page and lens

`verify/research/mc_walk.js` — Playwright, the same served bridge the other gates use, every page × every lens × two widths:

1. **Token provenance.** Every number, date, percentage and currency amount in the rendered text is matched against the served L's values (as strings, with the page's own formatters). A token with no source key is listed. *(Would have caught B-031, B-035, B-037, "41 s", "14:10", "6 m 40 s", F13.)*
2. **Temporal diff.** Render once with L, once with L′ (every date shifted a day, every number perturbed, every string suffixed) and list the visible tokens that did NOT change. Static copy is allowed; a static number or date is flagged. *(Would have caught every "static" find above and C10's engine.)*
3. **Control census.** Every `[onclick]` classified by where its handler ends: a ledger write (`sign`/POST), a navigation, a read-only inspector, a toast only, or nothing. Toast-only and nothing are listed with their label. *(Would have caught B-011, B-012, B-014, B-020, B-024, B-058, B-029, B-050.)*
4. **Total-claim scan.** Every "all", "every", "N/N", "100 %", "complete", "verified", "live" in rendered text must sit beside a population read from a key, and the population must be the full census. *(Would have caught B-015, B-030, B-053.)*
5. **Contradiction scan.** The same key rendered at two sites must agree; a caption's word must match its number (the rendered-text form of `check_invariants`). *(Would have caught B-008, B-009.)*
6. **Plausibility bounds** on the measurer (emitter side, F23): a metric outside a ruled band inherits the series' UNRELIABLE flag. *(Would have caught X1.)*

Each run writes a per-page census (`data/walk/<page>_<lens>.json`) and a words-on-top summary; the gate is RED on any new unsourced number, static number or date, toast-only control, or unpopulated total claim, against a baseline the walk itself established the first time. Plants: a literal date, a toast button, an "all live" with no population — each must go RED.

## 3. What it does not replace

Row 5. A page can pass every check above and still answer the wrong question. So the ten-page walk stays a joint act: the walker runs first and hands you a census with the mechanical finds already listed; you read each page for the question it should answer; I measure your claims. That is the division that worked on 2026-09-18, with the mechanical half no longer yours to do.

## 4. Proposal

Build order row **F40 · the walker** placed BEFORE the ten-page walk (F31), because it multiplies every later session: run it on the ten unaudited pages first and the walk starts from a census, not from zero. Estimated: one session for the walker with its plants; then the ten pages at one per session, each starting from its census.
