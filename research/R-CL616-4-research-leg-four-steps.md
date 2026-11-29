# R-CL616-4: role 4 (the research leg), decisions 2 to 4, the four steps run fresh

F149 / CL-616. Session A10, worktree wt-A10, 2026-11-29. **Status: research. Nothing is built.**

**Four-step: step 1 of 4**

**Why a fresh note.** `research/R-CL616-role-4-research-leg.md` (A1, 2026-11-16 to 11-17) ran a break test,
research, refinement and a simulation for decisions 2 to 4 (its section 10). `tools/ask_readiness.py` reads that
note NOT READY: it has no step headings and no results heading, and its simulation was fixed before reading but
not before running (its own correction under 10.4). A late rename cannot cure the order (CL-922). Under
Hussain's direction 0766b79b, ruling-held work runs the four steps and is then built provisionally, so they are
run here fresh. Each step is its own commit. The A1 note is a source; it is not re-opened, and decision 1 (the
definition, ruled 7ed71b49) is not touched.

**The three open decisions** (ledger addendum 1358, read 2026-11-29; no CL-616 ruling after it, and
`tools/rulings_tickets.py` lists none):
- **D2, the citation check:** who re-fetches the external sources an ask rests on, before Hussain reads it.
- **D3, the runner and tier:** how the leg is started (`in_session` through the placed file, a general-purpose
  sub-agent, or `separate_session`) and its tier.
- **D4, the qualifying replay RP-RES-1:** its cases, its grader and its pilot.

## 1. Step 1: break each option alone, on our stores

Every figure below is measured on 2026-11-29 by session A10. The store and the method are named in each row.

### 1.1 What the stores say before any option is read

| # | Measure | Value | Store and method |
|---|---|---|---|
| M1 | Figure-check runs at presentation, 2026-11-13 to 11-20 (the one-week experiment) | 49 finished runs; 508 VERIFIED, 263 UNVERIFIABLE, **96 WRONG**, 8 STALE; USD 1.899; 16 runs skipped at the daily cap | `data/governance/figure_checks.jsonl`, 126 rows, counts summed per row |
| M2 | Figure checks since the week closed | **0 runs**. 11 rows read "window_closed", the latest 2026-11-22. No keep-or-drop was presented. Logged as **CL-989** (vault 874ce50c) | same store; a ledger search after the experiment's note under addendum 1182 |
| M3 | Ruling notes that record a figure-checker verdict | **0 of 33** amos-assistant RULED notes dated 2026-11-17 to 11-29 | `MILESTONE_LEDGER.md`, regex over each RULED note's line |
| M4 | Presentation drafts that carry an external URL | **0 of 49**; 3 of 49 name a `research/` note; median 1,561 characters | `figure_checks.jsonl`, the `draft` field |
| M5 | Re-fetch check of a leg's citations, measured once | 22 rows: 20 VERIFIED, 1 PARTIAL (B1), 1 UNFETCHABLE (B5); 3 further prose slips around correct quotes | the A1 note, section 10.4 |
| M6 | Citations defective before any check (addendum 391) | 2 of 5 load-bearing citations | `MILESTONE_LEDGER.md` addendum 391 |
| M7 | Agent spawns in session transcripts since 2026-11-17 (deduplicated by tool-use id) | **research-leg 123**, general-purpose 33, Explore 25, web-fetch 11, claude-code-guide 2 | `~/.claude/projects/*/*.jsonl` modified since 2026-11-17, 476 files; one count per `Agent` tool-use id |
| M8 | General-purpose spawns whose description names source research | about 9, **all dated 2026-11-16 or 11-17**; none found after 2026-11-17 (by description) | same; the descriptions read by A10. The file `research-leg.md` was placed on 2026-11-17 (050fa396) |

M7 and M8 count spawns, not research quality. Descriptions were read by hand, and a research leg described in
other words could be missed. The count is a lower bound on the deviation, stated as such.

### 1.2 D2, the citation check

| Option | What it is | Where it breaks, alone | Found by |
|---|---|---|---|
| D2-b | no check: trust the leg | 2 of 5 defective (M6); 1 hard defect and 3 prose slips in 21 (M5). Errors reach the note | M5, M6 |
| D2-a | the author re-fetches every load-bearing citation itself | **skipped on its first occasion by its own author** (A1, 2026-11-17, 22 rows unchecked, the A1 note 10.1). It is a duty on the party being checked | the A1 note 10.1 |
| D2-e | code only: fetch the page, string-match the quote | catches none of M5's four errors (B1's quote is present and its figure misread; the three slips sit in prose); a PDF that will not extract is unread | M5 |
| D2-d' | the author hands its rows, as text, to a separate checker | the check still starts only if the author starts it, so it breaks as D2-a breaks | D2-a's break |
| D2-d'' | the coordinator runs the checker at presentation, as a duty in its brief (A1's recommendation) | **the coordinator's existing presentation duty, "run the figure checker on the draft", leaves no trace on 33 of 33 rulings (M3), and it ran only while a hook ran it (M1); when the hook's window closed, it stopped and nobody noticed for nine days (M2, CL-989).** A duty in the brief is the same rung as D2-a, held by a different party | M1, M2, M3 |
| D2-h | a hook runs the checker at presentation, as the figure check's hook did | **the presentation text holds no URL (0 of 49, M4).** A hook that reads the reply sees nothing to re-fetch. It would have to find the ask's note and read its rows, and only 3 of 49 drafts name a note. It also inherits the figure check's two failure modes: a daily cap skipped 16 of 65 attempted runs, and a fixed window lapsed silently (M1, M2) | M1, M2, M4 |

**What survives step 1 for D2:** no option survives whole. Every option that is a person's duty broke on our
own record, and the one mechanical option cannot see the citations at the point it runs. The break that decides
is shared by D2-a, D2-d' and D2-d'': **a check that waits on someone remembering it does not run.** D2-h's
break is different: the check runs, but on the wrong text.

### 1.3 D3, the runner and the tier

| Option | Where it breaks, alone | Found by |
|---|---|---|
| D3-1 `in_session` through the placed `research-leg.md`, tier `review` | holds on the record since placement: 123 spawns by that name against about 9 research-like general-purpose spawns, all on or before the placement day (M7, M8). It breaks only when a caller spawns a general-purpose agent instead, and nothing records that; M8 is read from descriptions | M7, M8 |
| D3-2 `in_session` as a general-purpose agent (the practice before placement) | the agent holds every tool its runner holds; the role 7 leg used a shell once against a "no shell" brief (the A1 note 10.1) | the A1 note 10.1 |
| D3-3 `separate_session` | a whole session per question, with a board place the definition says the leg does not have ("no board place and no memory", `agent_roles.py`); no measurement that separation improves a read-only web task | `adaptive_apex/governance/agent_roles.py`, the research_leg entry's comment |

**What survives step 1 for D3:** D3-1, with one gap: a deviation is not recorded anywhere a reader can count.

### 1.4 D4, the qualifying replay RP-RES-1

| Option | Where it breaks, alone | Found by |
|---|---|---|
| D4-1 RP-RES-1 as first proposed (the A1 note section 6: 20 cases, code grades items 1, 2, 4, 5, a blind reader item 3) | **grader item 2 by code fails M5's case:** B1's quote is present, so a string match passes it, and the error was in the figure's meaning. Code cannot grade the defect the check exists for | M5 |
| D4-2 as refined in the A1 note 10.3: the same re-fetch checker grades items 1, 2 and 5 | the checker is itself unqualified: RP-RES-1 would score the leg with an instrument whose own recall is measured once, on 22 rows with 1 defect (M5). A miss by the checker reads as a pass by the leg | M5 |
| D4-3 no replay: the leg holds the role on the caller's model, provisionally, indefinitely | the definition's own rule is that the holder is provisional "until RP-RES-1 has run"; with no replay the provisional never ends, and the leg's error rate stays unmeasured (M6's 2 of 5 is the only figure) | `agent_roles.py`, the research_leg entry; M6 |

**What survives step 1 for D4:** none whole. D4-1's grader is blind to meaning; D4-2's grader is unqualified;
D4-3 measures nothing. The break shared by D4-1 and D4-2 is **the grader**, not the cases.

### 1.5 What step 2 must answer

1. For D2: what makes a check run when nobody remembers it, and where in an ask's path the citations are
   visible to a mechanism (M4 says: not in the reply).
2. For D3: whether recording the runner is enough, or whether separation has measured value for this task.
3. For D4: how a citation-checking instrument is itself qualified before it grades anything (a planted-defect
   key with known answers).
