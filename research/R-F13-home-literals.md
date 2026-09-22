# R-F13 — the home page's own literals, and the two holes in the gate that was supposed to catch them

**Basis: MEASURED against the live emit** (`state/L.json`, `meta.seq` 8752, emitted 2026-09-22T15:21:40,
contract 1.12.0) and against the page source at `ui/apex_v107.html`. Every figure below was read out of
one of those two files, never recalled. Ruled method: research, break-test the research, then build.

---

## 1. What the build order asked for

Addendum 22 and addendum 23 named **four home-page literals**, found by C10's source scan and never
followed up:

1. `Everything is okay.` — the family lens
2. `measured: median 6 m 40 s, worst 11 m 12 s` — the `ok` status narrative
3. `one twitchy test quarantined — replacement · this week` — a Degraded row
4. `Next check: Friday 17:00.` — the home guide card

## 2. What is actually there — each literal against the key that already carries the truth

| # | Literal | It says | The emitted key says | Verdict |
|---|---|---|---|---|
| 1 | `vFamily` — "Everything is okay." | the estate is fine | `L.status` = **`"attention"`**; `L.checkers` has **Correct failing**, Alive / Capability / Productive on **watch**, Harmony **not graded** | **LIVE FALSE CLAIM**, rendered right now |
| 2 | `PEEK.ok` — "10 parts, 10 heartbeats, all alive" | 10 and 10 | `L.parts` has **6**, all live; `L.heartbeats.total` = **5**, missed 0 | wrong, and **unreachable** (see §3) |
| 2 | `PEEK.ok` — "(15 min), measured: median 6 m 40 s, worst 11 m 12 s" | 15 / 6:40 / 11:12 | `L.alive.deadline` = **"5 min"**, `.median` = **"5.0 min between cycles (median of 287 gaps…)"**, `.worst` = **"5.0 min worst gap…"** | wrong three times over, and unreachable |
| 3 | "one twitchy test quarantined — replacement · this week" | one test quarantined | — | **ALREADY GONE.** The only two "twitchy" strings left describe what the Quarantine capability *does*, each with a count of **0**. A mechanism description is not a claim. **The build order row is stale and is struck, not built** |
| 4 | `guide()` — "Next check: Friday 17:00." | Friday, 17:00 | `PREF.checkins` carries **08:30** and **17:00** and **no day at all** | the time is a record, **the weekday is invented** |

**R2 applies to row 3.** The evidence that it is already fixed is complete, so it closes here with a dated
disposition rather than being carried forward as work.

## 3. Break-testing the research: the row named four, and four was the wrong number

Reading the four sites meant reading what surrounds them, and that is where the research stopped agreeing
with the build order.

**Four of the ten explainers are dead.** `PEEK` holds ten entries; `pk(event,'…')` is called with six of
them. `money`, `pace`, `ok` and `status` are opened from nowhere. So literal 2 — the one the build order
named — **cannot be reached by any operator**. Binding it to `L.alive` would have been work on a surface
nobody sees. It is a deletion, with the call-site scan as the source check, which is F16's class arriving
early.

**Two of the six LIVE explainers contradict the very rows they are attached to.** This is worse than the
row the build order named, and it was not on any list:

| Explainer | The row already renders | The popup says |
|---|---|---|
| `worst`, opened from "Worst month so far" | `L.perf.worst` = **"-0.1% worst paper leg"**, and ceiling `L.perf.ceiling` = **"no ruled drawdown ceiling on the paper book — T2's budget gate is the money bound"** | **"Worst month: −4.2%"** and **"The designed ceiling is −8%."** |
| `verd`, opened from "Evidence maturity" | `L.verdicts.due` = **"none scheduled — no verdict-maturation store exists yet"** | **"41 strategies under exam."** and **"First verdicts Sep 16."** — `L.strategies` has **8** |

The row states the measurement and the popup one tap away states an invented one that contradicts it.

## 4. Why the gate did not catch any of this — two holes, both measured

**Hole 1: the render gate never opens an explainer.** PR1a scans `document.body.innerText` across every
page, and it already makes one exception — B-071 taught it to open the mode sheet, because a surface that
renders only when opened is invisible to a text scan. The explainer popups are the same shape and were
never added. `"first verdicts Sep 16"` has been on the **FORBIDDEN** list since B-007 and the gate has
been GREEN the whole time, with the literal sitting one tap away.

**Hole 2: a forbidden literal can miss its target by one character, and a list that matches nothing reads
exactly like a list that is doing its job.** Both lists are exact-substring tests. Scanning all 57 entries
for phrases that are *listed as removed* yet *still in the page under different punctuation* gives three,
each distinctive (three or more words):

| Listed as removed | Still in the page as | Where |
|---|---|---|
| `measured median 6 m 40 s` | `measured: median 6 m 40 s` | the `ok` explainer — one colon |
| `YESTERDAY 14:10, RESOLVED` | `yesterday 14:10 — resolved` | the embedded fixture's `heartbeats.lastIncident` — case and a dash |
| `verdicts, Sep 16` | `verdicts','Sep 16` | the embedded fixture's `milestones` row |

C10's own comment in the gate says these were removed from the crew page. They were. They were **not**
removed from the home page or the fixture, and the entries written to make sure of that have never matched
anything.

**The fixture is the third finding.** `const L = {…}` at line 1089 is the offline fixture, and it is what
renders before the bridge answers or when it is down. Some of it is honestly marked — the seed strategy is
`FIX-1`, "fixture strategy (schema seed)", "0 effective trials". The rest is not: `heartbeats:{total:10,…,
lastIncident:'yesterday 14:10 — resolved — cause: config flag — now under ruling'}` and
`milestones:[['First matured verdicts','Sep 16','done-measure: 41 verdicts scored…']]` are the exact
fabrications the register removed from the live page, living on where an offline operator reads them as
measurements. This is **not** F48, which is about the eleven keys the fixture does not carry (a stated
absence, ruled honest). This is about fixture values that impersonate measurements instead of declaring
themselves seeds.

## 5. What is built, and what each part does that the check does not require

Ordered so the RED is on record before the fix, which is the only way the gate's two holes are proven
rather than asserted.

**Step 1 — the gate learns to open what an operator can open.** PR1a opens each explainer, reads it and
closes it, exactly as it already does for the mode sheet. *Beyond the check:* every explainer is covered,
including the four this build deletes and any added later — not just the two literals named here.

**Step 2 — the gate's forbidden lists stop missing by a character.** Matching normalises case and runs of
non-alphanumerics on both sides before comparing, so `measured: median…` matches `measured median…`.
*Beyond the check:* it closes the whole class for all 57 entries at once, and for every entry added after
this, rather than re-spelling the three found today.

**Step 3 — the page.** The family lens reads `L.status` through the same `hc()` vocabulary the owner
lens already uses, so one truth has one rendering. The two live explainers read their own rows' keys. The
guide card keeps the time the preference record carries and drops the weekday no record carries. The four
dead explainers are deleted.

**Step 4 — the fixture declares itself.** The two fabricated fixture values become seeds in the same voice
as `FIX-1`, so an offline page states a seed rather than a measurement.

## 6. Limitations, stated

- The four deleted explainers are removed on a **call-site scan of this one file**. The page is a single
  self-contained HTML file with no dynamic dispatch into `PEEK`, so the scan is complete for it; it would
  not be complete for a multi-file build.
- `vEngineer` renders `${L.parts.length} heartbeats` — **6** — while `L.heartbeats.total` reads **5**. Both
  are emitted keys, so no provenance check fires, and which one "heartbeats" means is an emitter question,
  not a page one. Recorded as a finding for the backend track rather than changed here, because changing
  the page would pick an answer the estate has not given.
- Normalised matching is deliberately loose. It can only ever make the lists catch **more**, never less,
  so it cannot hide a defect; it could in principle make an entry match an innocent phrase, which is why
  the near-miss scan that found the three above required three words and eight characters.

---

## 7. What the build actually found — written after running it, not before

**The gate's RED named eight literals, not four.** Running the strengthened gate against the untouched
page is the proof that both holes were real:

| Literal | Hole it slipped through |
|---|---|
| `first verdicts Sep 16` | the popup is never opened — **and** the page writes `First` with a capital F, so the exact test missed it twice over |
| `verdicts, Sep 16` | the embedded fixture's milestone row |
| `YESTERDAY 14:10, RESOLVED` | the fixture's `heartbeats.lastIncident`, in lower case with a dash |
| `measured median 6 m 40 s` | the `ok` explainer, one colon away |
| `crypto majors treatment` | **a second site B-070 never touched** — see below |
| `eta:'~`, `'41 effective'`, `'2 matured'` | none: these were my own normaliser firing on nothing (see §8) |

**B-070 at its second site.** `crypto majors treatment` is on the forbidden list because B-070 removed four
fixture *receipts* that rendered as verified. The same fabrication — `R-CL-26`, `12 Jun`, *Crypto majors
treatment* — also sat in `const RATIFIED`, a **five-row rulings register** rendered on the rules page as
*"Ratified by you — each one a signed diff in its day"* under the owner lens and *"YOUR RULINGS ON
RECORD"* under the scholar lens. The entry missed it by **one capital letter** for as long as it has
existed. Two of the five rows were stamped `'yesterday'` and `'today'`, so the page asserted rulings
ratified on whatever day it was opened.

No ledger key carries a rulings register, and `L.sharia.override` says why in its own words: *"today a
ruling changes only via a dated ledger addendum signed in session"*. So the rows are gone, both shelves
state the absence, and the scholar lens now renders `L.sharia.steps` — the screen ladder the ledger does
carry. The lens lost a fabrication and gained a measurement.

**`hc()` could never return "up".** Building the family-lens fix through the page's own vocabulary helper
exposed a third defect, found only by the pin failing. `HC_GOOD` matches `on\s+track`, with a space; the
emitter writes `on-track`, with a hyphen (`l_emitter._status`, whose four possible values are
`attention`, `watch`, `on-track` and a not-reporting sentence). No status value could ever read as good,
so the owner lens's *"all calm"* was unreachable and the family lens would have said the estate needed
attention even when it did not. The regex now accepts either spelling.

## 8. Break-testing my own fix: normalised matching was too blunt

The first run fired on three entries that name no defect present. `eta:'~` normalises to `eta` and then
matches the bare word anywhere; `'41 effective'` and `'2 matured'` matched teaching prose that uses those
figures as examples. Each of those patterns is a **code token**, where the punctuation *is* the pattern,
not prose whose punctuation drifts.

The separating rule is the one the near-miss scan already used to find the real three: the loose test
applies only to a **distinctive phrase** — three or more alphanumeric words and eight or more alphanumeric
characters. Every true positive above clears that bar with room to spare; all three false ones fall below
it. A check that cries wolf gets ignored, which would have cost more than the hole it closed.

## 9. Three blind spots in the walker, measured

The walker walks all twenty pages under five lenses and reported **zero findings** on `rules|owner`,
`rules|scholar` and `home|family` — before and after this build, identically. It could not see any of
what F13 removed:

| What it missed | Why |
|---|---|
| `yesterday`, `today` as ruling dates | a relative stamp carries no digits, and provenance reads numbers |
| `12 Jun`, `3 May`, `22 Aug` | a date with no year is not matched as a figure |
| "Everything is okay." | a qualitative claim about the whole estate names no key and sits beside no ratio, so neither the claims check nor the contradictions check applies |

The third is the register's own most common defect class. Recorded as **F55**: an eighth walker check for
a claim about state that names no key. It is a build with its own research, not a line to bolt on here.
