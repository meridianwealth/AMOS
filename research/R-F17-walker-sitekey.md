# R-F17a — the walker's site key was not digit-proof, and the cost was a FALSE NEGATIVE

*2026-09-30, eighth session. Not a build row: a CHECK REPAIR, found by running the
six gates on an unchanged HEAD before starting F17. Recorded separately from the
F17 build and committed separately, because R3 forbids repairing a check in the
same act as a build.*

*Route taken before the claim was made (R4): step 1 our own cached data — the
census and the baseline this repo already carries; step 2 the failing thing's own
docstring — `R-F40-walker.md` §11 and `tokens.js`'s comment on `skeleton`, which
is where the false invariant is written down; step 4 who CONSUMES the value —
`mc_walk.js`'s `keyOf`, which is what turned a cosmetic-looking key into a missed
defect. The claim carries its file and its quote below, per R4's form
requirement.*

---

## 1. What went red, and why the gate was suspected before the page

The handover's baseline for 2026-09-30 records `walk, 1600px and 390px — GREEN,
re-baselined today at 1,478 and 1,288`. The first act of this session was to run
the six gates on an unchanged working tree. Five were green. The walk was

    WALK 20 page(s) x 5 lens(es) @ 1600px — unsourced 428 · staticNums 1120 · …
    WALK RED — 25 NEW finding(s) against the baseline

with **no change of any kind** in either repository. The handover's own standing
instruction applies:

> When a gate goes red, first ask whether the gate is right. Reproduce on HEAD
> before you attribute.

Two defects were found, and they turned out to be one root cause.

## 2. Defect 1 — the context window is cut in CHARACTERS, then stripped of digits

`verify/walk/lib/tokens.js:17`

    const ctx = text.slice(Math.max(0, m.index - 28), m.index + tok.length + 28)…

and `skeleton` (same file), which the comment above it described as

> "The alphabetic skeleton of a token's context: what the perturbation CANNOT
>  change (it changes digits, appends a marker and shifts dates)."

and `R-F40-walker.md` §11, which states the invariant the baseline rests on:

> "keyed on `page|lens`, the kind, and the alphabetic skeleton of the surrounding
>  text — **which neither a perturbation nor a re-emit can change**"

Both are false, and for the same reason: the window is 28 **characters** either
side, cut from rendered text with the digits still in it, and the non-alphabetic
characters are removed only *afterwards*. Digits inside the window therefore
**displace letters**, so a neighbouring number's digit-width change moves the
skeleton of the token beside it.

Measured, and isolated to width rather than to value:

| render | text | `skeleton(ctx)` for the token `214` |
|---|---|---|
| base | `…screened 214 of 340 instruments today…` | `hecrewscreenedofinstrumentstodayac` |
| perturbed, 3→4 digits | `…screened 214 of 9999 instruments today…` | `thecrewscreenedofinstrumentstodaya` |
| perturbed, width unchanged | `…screened 214 of 999 instruments today…` | `hecrewscreenedofinstrumentstodayac` |

One extra digit shifted the 34-letter window by exactly one letter. The control
row is what makes this a measurement rather than a story: with the neighbour's
width held fixed the skeleton is byte-identical to the base, so the cause is the
**width**, not the value change.

### Why this is a missed defect and not drift

`mc_walk.js:243`

    const keyOf = t => t.tok + "@" + skeleton(t.ctx);
    …
    if (!afterA.has(key) || !afterB.has(key)) continue;   // it moved under one of them: bound

The same skeleton is how a base token is **matched to the perturbed renders**. A
token whose key moved is not found in `afterA`, so it is read as *"it moved under
one of them: bound"* and is **never listed**. In the table above the literal
`214` — which no render changed, and which no served key sources — was **excused
by the shipped check**.

**Measured cost, on the live page set: `staticNums` 1120 → 1283.** One hundred
and sixty-three static figures, **one in every eight**, were being silently
excused because a number near them changed width. `unsourced` is unchanged at
428, exactly as it should be: that check never used the perturbation match.

That is the gate whose whole job is *"what does the page actually say, and is any
of it invented?"* missing 12.7% of the answer.

## 3. Defect 2 — the KIND was part of the identity, and the kind is data-dependent

15 of the 25 "new" findings had an **identical `page|lens` and an identical
skeleton** to an entry already in the baseline, under the *other* kind:

    baseline   look|owner :: unsourced  :: teslaviewonlybbgooglequity
    this run   look|owner :: staticNums :: teslaviewonlybbgooglequity

The two kinds are mutually exclusive by construction (`findingsFor` lists a token
as `staticNums` only `if (provenance.isSourced(…))`, and skips it `if
(unsourcedSet.has(key))`). So a kind flip means `isSourced` changed for that
token — and `isSourced` is a **value-coincidence** test: it matches leaf values,
formatted forms and array lengths, so a literal `2` on the page reads *sourced*
on any night some served leaf happens to equal 2, and *unsourced* when none does.

The list a site appears in therefore moves with the data while the site does not.
Since the walker **lists and never grades** (its own charter pointer), the
grading cannot be part of the identity.

## 4. The repair

1. **`tokens.js`** — a new `skelAt(text, index, len, span)`: the non-letters are
   removed from the text **before** the window is cut, so no number's width can
   displace a letter, and the two sides are separated by `|` so a site cannot
   borrow its neighbour's tail. `span = 24` letters either side is **chosen a
   priori** (the character window was 28 and letters are the majority of rendered
   text); it is an identity, not a measurement, and **nothing was tuned against
   the finding count**. Every token now carries `skel`.
2. **`provenance.js`** — `unsourced()` carries `skel` through. Dropping it is what
   forced `mc_walk` to re-derive an identity from the *display* string, which
   cannot be done digit-proof.
3. **`mc_walk.js`** — `keyOf` uses `t.skel`; the identity travels **on** the
   finding after a `  ·  #` marker; `siteKey` reads it; `flatten` folds
   `unsourced` and `staticNums` into one site class `numsite`.
4. **`skeleton`** is retained, struck in place with the dated note, because it is
   still the identity of the non-numeric kinds, which are keyed on their own text
   and not on a window.

## 5. The self-test, and why it is not a plant

`node verify/walk/mc_walk.js --selftest` — five invariants asserted through the
**real `findingsFor` and `flatten` path**, so a future edit that stops threading
`t.skel` fails here rather than passing quietly. Deterministic, seedless,
browserless: this is a property of the key, not of a render.

| # | invariant | on the shipped code |
|---|---|---|
| 1 | a literal beside a number whose digit width changes is listed | **FAIL** — the false negative |
| 2 | the same literal beside a same-width neighbour is still listed | PASS — the control that isolates width |
| 3 | a served number that moves is not listed as static | PASS — no false positive bought |
| 4 | a re-emit that changes only a served digit width adds no site and removes none | **FAIL** |
| 5 | two distinct sentences do not collapse to one site | PASS — the guard on over-repairing |

A browser plant was **not** the right shape for this one and the reason is worth
recording: a plant proves the pipeline reacts to a defect *on the page*, and this
defect is in the pipeline's own identity function, which no page can exercise
deliberately. Invariants 1 and 4 are the plants' equivalent — each fails on the
code as it stood — and 3 and 5 exist because a repair that widens what "the same
site" means can buy a false positive or blind the gate, and neither may go
unmeasured.

**A finding about my own method.** Invariant 4's first spelling varied the served
number's width *and* its sourcedness together, and failed — for the second
reason, not the first. A number that stops matching a leaf gains a finding of its
own, which is the check working. Had I read that failure as the repair being
wrong I would have chased a defect that was not there; had I read it as noise I
would have deleted the invariant. It is written in the test itself so the next
session does not have to rediscover it.

## 6. What the repair does NOT fix, stated

The remaining 10 of the 25 (`strat` and `analytics`, five lenses each) are **not**
a gate defect. They are numbers embedded in a served PROSE string — a served
sentence that carries digits, e.g. `2 · looser 2 · tighter 2 · 28 rows pre-date
value persistence`, where `pre-date` is in no page literal. The site's identity
for such a number *is* the prose, and served prose changes when the estate's
condition changes. That is the designed behaviour and a deliberate re-baseline is
the designed response — which is what the previous session did and said so
(`Walk baselines re-recorded for two days of ledger drift`).

**This class was not silently absorbed by this session's re-baseline**: it is a
standing class, recorded here and on the register, distinct from the two defects
above. It is also the reason the walk baselines go stale in about two days, and
that cost is unchanged by this repair.

## 7. Verification

The site key's format changed, so every numeric site re-keys and the old baseline
is not comparable — 1,090 "new" against it, which is the format change and not a
finding. Both baselines were therefore **re-recorded deliberately**, and the
chain below is what makes that honest rather than an absorption:

| step | result |
|---|---|
| `--selftest` | **GREEN, 5 invariants** — invariants 1 and 4 are RED on the code as it stood |
| `staticNums` before → after, 1600px | **1120 → 1283 (+163 previously excused)** |
| `unsourced` before → after, 1600px | 428 → 428 (unchanged, as predicted) |
| 1600px re-baseline, then immediate re-run | 1,281 sites written; re-run **GREEN, 0 new, 0 gone** |
| 390px re-baseline, then immediate re-run | 1,107 sites written (`unsourced` 373 · `staticNums` 1074); re-run **GREEN, 0 new, 0 gone** |
| eight plants, each on its own run | **all eight RED** — literal-date 2, static-number 2, toast 1, claim 2, heading 1, overflow 1, verdict 1, stamp 1 |
| `--mc` across seeds | see the ledger addendum |
| sweep · charter audit · dead_code · check_contract | all four still **GREEN** after the repair |

Two figures carry a stated gap rather than a comparison, because the
pre-repair run of that shape was never taken this session and a remembered
number is not a measurement:

* the 390px `staticNums` count before the repair. The handover records the
  390px **baseline site count** (1,288) but not its `unsourced`/`staticNums`
  split, and site counts are not comparable across a key-format change. The
  +163 is measured at 1600px only, and is not assumed to carry across widths.
* whether any of the 163 newly-listed figures is a *legitimately* derived or
  zero-valued number rather than a literal. §9 limitations 1 and 3 of
  `R-F40-walker.md` apply to every one of them exactly as they apply to the
  other 1,120: the walker **lists**, and only a judged walk separates an honest
  derivation from an invention. **The claim here is that 163 sites were being
  excused without being looked at, not that 163 defects exist.**

## 9. Why the baseline site count FELL while the finding count ROSE

1600px: findings `1548 → 1711` (+163), sites `1478 → 1281` (−197). Both
directions are the repair working and it is worth stating why, because a
falling site count is the shape of a blinded gate and here it is not:

* the **fold** (§3) merges each site that appeared under both kinds across runs
  into one, and
* the **letters window** (§2) merges the several character-window spellings of
  one site — the same place, keyed differently on different nights because a
  neighbour's width differed — into one.

So the baseline now holds **fewer, more stable** identities over **more**
findings. Invariant 5 of the self-test is the guard that this merging did not
go one step further and collapse two genuinely different sentences; it is
asserted rather than argued.
