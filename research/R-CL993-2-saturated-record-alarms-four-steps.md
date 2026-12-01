# R-CL993-2 — the record-and-diff health questions are saturated alarms: four steps

Session A8, worktree wt-A8, 2026-12-01. F20-HEALTH-ESTATE, row CL-993 (the K03
built-not-called plant missed on fixed seed 1). Follows
`research/R-CL993-benchmark-copied-a-worktree.md` section 8 (commit 5fe438bf) and
ledger addendum 1466, which routed CL-993 to its real cause: HC.reach is a
saturated alarm. Policy for an alarm is four steps before a build (addendum 1466,
"Nothing built for the saturation"). A health-checker upgrade: no ruling wait
(Hussain, 2026-10-05), unless an option retires or closes register rows.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, the class measured, and every option broken alone on our stores

### 1.1 The defect claim, with its file and quote (R4 form)

`adaptive_apex/health/reach.py`, its docstring: *"So the lists are RECORDED the
first night, and what the nightly raises is a module or a function that has
JOINED them since ... The record shrinks when something is wired; it never
grows by itself — a new unreached module is named until a recorded act accepts
it."* And `reach_receipt`: `"; ".join(named[:6]) + more`.

Against it, the live store that records what happened (R4 step 5), measured
this session on `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/health/harness_ledger.jsonl`:
HC.reach read AMBER on **54 of 54** nights since 2026-10-04, its count rising
6 -> 206 against a record dated 2026-10-02 that has never moved. No "recorded
act" that accepts an entry exists: `tools/capability_inventory.py --check "reach
accept"` returns no module, and no file under `adaptive_apex/`, `scripts/` or
`tools/` writes `reach_state.json` other than `reach_receipt` itself (Grep of
`reach_state|STATE_BASENAME`, this session). The docstring's acceptance act is
an **unbuilt intent** (addendum 411's second cause).

So a new unreached module joins a list of 206 already named, behind a constant
AMBER, and past the `[:6]` truncation no receipt text carries it. That is why
the benchmark's K03 plant (`fold_agreement.py`, in the list) is graded MISSED:
`benchmark._alarms_naming` counts a receipt only if its text names the plant.

### 1.2 It is a class, not one question (R4 (a): measured, not assumed)

`reach.py`'s record-and-diff shape is copied in three siblings. Each freezes a
first-night record, raises what joined since, never re-bases, and truncates its
names. Measured on the same live ledger, this session:

| Question | File, the truncation | AMBER nights | Count, first -> last | Nights the count ROSE |
|---|---|---|---|---|
| HC.reach | `health/reach.py` `named[:6]` | 54 of 54 | 6 -> 206 | 28 of 53 |
| HC.field_reach | `health/field_reach.py` `named[:40]` | 54 of 54 | 16 -> 283 | 40 of 53 |
| HC.blank_field | `health/blank_fields.py` `named[:6]` | 51 of 54 | 587 -> 35 | 18 of 53 |
| HC.structure | `health/structure.py` `joined[:6]` | 51 of 53 (1 SKIPPED shadow, 11-30) | 5979 -> 21 | 10 of 52 |

"Nights the count rose" is a LOWER bound on nights with at least one new
arrival: a night where an arrival and a wiring cancel reads flat. All four are
the same mechanism; a fix that touches only `reach.py` leaves three alarms
saturated by the same cause. The three siblings are a fault of their own, logged
through the door (section 1.6), and joined to this cluster.

### 1.3 What the reach list actually holds (the false-positive share)

`entries()` is "the daemon manager's standing loops, and the nightly". A module
a `tools/` script imports, run by sessions every day, reads UNREACHED. Measured
on the live `reach.json` of 2026-12-01 (121 unreached; 16 new since the
record), each module looked up by `git grep` of its dotted path or its short
name in an import line, over `tools/` and `scripts/`:

| | imported by a `tools/` file | by a `scripts/` file only | by neither |
|---|---|---|---|
| all 121 unreached | 23 | 11 | 87 |
| the 16 new since the record | 11 | 2 | 3 |

The three new with no user: `governance/append_census.py`,
`governance/store_read_census.py`, `research/mechanism_proposer.py`. The match
is by name and may over-count a user (a short name shared with another module);
it is an upper bound on the false-positive share, measured, not a proof that
each of the 13 is really run. Even so: **13 of the 16 arrivals that saturate
HC.reach are modules a session's tool or a script imports**, which the
docstring's own LIMITS already name ("a module only such a script uses reads
unreached"). The universe is a second, separate cause of loudness; any option
that leaves it alone will raise on most nights for the estate's ordinary
tool-building.

### 1.4 The options, each broken ALONE on our stores

**O1 — diff against last night, not against the first-night record.** AMBER
only when something is unreached tonight that last night's `reach.json` did not
list; the detail names those first, untruncated; the backlog since the record
is reported as a count.
- *Break 1, still loud:* measured above, the count rose on at least 28 of 53
  nights (reach) and 40 of 53 (field_reach). O1 alone still raises on most
  nights; it narrows each alarm to what is new, but does not quieten the
  question.
- *Break 2, raised once, then silent:* an item raised one night and not acted
  on joins the backlog and is never raised again. The docstring's "named
  until a recorded act accepts it" is dropped, not built.
- *Break 3, a missed night:* if the nightly does not run (or the report is
  torn), the next night diffs against an older report: correct, the window is
  only wider. If NO report exists, every item reads new: one storm night.
- *Break 4, the benchmark:* the copy's `reach.json` is last night's live
  report, so a plant module is new against it and named. A control run in the
  same copy names whatever the live tree gained during the day (on 2026-11-17,
  24); `_alarms_naming` sets aside what the control also names, so this is
  noise, not a false catch.

**O2 — re-base the record every night.** The same raise as O1, and the record
becomes tonight's list.
- *Break:* everything O1 breaks, and the backlog count is lost: no reader can
  say what has been unreached since when. The "since the record of" clause the
  receipts carry today would always name yesterday.

**O3 — build the acceptance act the docstring promises.** A tool records an
accepted entry (who, when, why) into the state; the question raises every
unaccepted entry until accepted.
- *Break 1, the backlog:* 206 + 283 + 35 + 21 = 545 entries to triage before
  the first GREEN night. Until then each question is exactly as saturated as
  today; O3 alone changes nothing for weeks.
- *Break 2, the rubber stamp:* a bulk accept of 545 clears the alarm by fiat.
  Nothing in O3 alone stops it.
- *Break 3, it is the intent:* the only option the code's own docstring
  names. A settled design it re-opens: none.

**O4 — untruncated names, frozen record kept.** Every receipt names all it
holds.
- *Break:* the benchmark would grade K03 CAUGHT (the plant is in the list) on
  a question that is AMBER whether the plant is there or not. That is building
  the check, not the gap (R3): the alarm still says nothing new each night,
  which is the storm the docstring itself warns of. Dropped unless joined to
  an option that makes the AMBER mean something.

**O5 — two tiers: what is NEW raises; the backlog is a dated count.** O1's raise
(new since last night, untruncated, first), plus the frozen record kept as a
backlog that the receipt reports as a count with its oldest date, and O3's
acceptance act to shrink it.
- *Break 1:* inherits O1's "still loud" (28 to 40 of 53 nights) — but each
  raise names only that night's arrivals, so a reader and the benchmark can
  tell tonight's from the backlog. Measured cost of the loudness: open in
  step 3.
- *Break 2:* inherits O1's raised-once-then-silent for anything not
  accepted — the backlog count still carries it, and a backlog that grows is
  itself visible. Whether a growing backlog should raise is a threshold, a NEW
  NUMBER; in a health question it is no delegation-interval class, but it is
  chosen a priori and must be stated as such.

### 1.5 Not yet decided

Which option, and whether the reach universe (`entries()`) should carry
`tools/` — a second gap the step 1.3 measurement sizes — are step 3's.

### 1.6 Door

The siblings (HC.field_reach, HC.blank_field, HC.structure) are drafted at
the door, `tools/log_fault.py --draft` (dry run: "conforms", class K00:design,
cluster F20-HEALTH-ESTATE, owner module `adaptive_apex/health/field_reach.py`).
The `--write` waits: A9 / F230 holds `FAULT_CLASS` and `CLUSTERS`
(`tools/fold_claim.py status`, 2026-12-01). Its id is the door's at write time,
recorded in a dated line below when it lands.
