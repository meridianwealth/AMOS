# R-CL1696 — the release replay's `unchanged` and `unmeasured` lists name strategies, not leg keys (F16 / CL-1696, session A15, 2026-12-24)

Base: 7a37fef22 (master, synced 2026-12-24 21:17Z). Row logged by session A9 (F308), read 2026-12-24 at f43cee9f9.

## 1. Route (R4)

**The claim** (vault `05-build/open-items.md`, row CL-1696): *"The release replay's `unchanged` and
`unmeasured` lists split each leg key on `|`, but a multi-leg key is `S::instrument`, so a multi-leg
strategy is listed by its leg keys rather than its id"*. FILE `tools/release.py`, `replay_against_current`;
QUOTE `"unchanged": sorted({k.split("|", 1)[0] for k, v in diff.items() if v["status"] == "UNCHANGED"} - set(changed))`.

  * Step 1, our own cached data: the recorded release stamps (section 6). No stamp so far carries a
    multi-leg key, so the defect has not yet shown in a record: it is LATENT, not refuted.
  * Step 2, the failing thing's own docstring: `replay_against_current` says it reads *"which strategies'
    decisions the candidate changes"*; the lists are meant to be by strategy. The writer of the keys,
    `adaptive_apex/testing/leg_keys.py` `leg_key`, returns `f"{strategy_id}{LEG_SEP}{instrument}"` with
    `LEG_SEP = "::"` for a multi-leg strategy, and its module calls itself the key's one grammar.
  * Step 3, provenance and scope: `scripts/replay_decisions.py` line 82 keys each leg with `leg_key(sid,
    inst, legs)`, so a multi-leg strategy reaches the replay as `S::inst`.
  * Step 4, who consumes the value: `tools/release.py` `cmd_build` prints `len(unchanged)` and
    `len(unmeasured)` and stamps the block into `RELEASE.json` under `gate.replay`; the promotion gate
    reads `changed` and the per-status `legs` count (F308). Nothing decides on the two lists. The claim's
    "nothing decides" half SURVIVES.
  * Step 6, the ledger: CL-1058 (F16) fixed the same split in `strategies_to_restart` and moved six
    readers onto `strategy_of`. Its note says it grepped `adaptive_apex/`, `scripts/` and `tools/` for
    `split("|"` *"in strategy-membership use"*; these two comprehensions matched the grep but were not
    counted among the readers, so the census reached the file and the filter dropped them.

The steps did not explain the claim away: it SURVIVES as stated, latent on today's stores.

## 2. Check what exists

`tools/capability_inventory.py --check strategy_of`: one module, `testing/leg_keys.py`, *"THE LEG KEY'S ONE
GRAMMAR"*, cites R-CL-26. `adaptive_apex/testing/window_restart.py` holds `diff_replays` and
`strategies_to_restart`; no function there or elsewhere builds the other two lists. The fix is a reader of
the existing grammar, next to the reader that builds `changed`.

## 3. Differential

  * (a) The two comprehensions use the wrong separator: the key's grammar is copied by hand instead of
    read from `leg_keys.strategy_of`. Evidence for: the quote; `strategies_to_restart` beside it already
    reads `strategy_of`.
  * (b) The lists are wrong by DESIGN, not only by separator: subtracting `set(changed)` from a set built
    per leg cannot express "a strategy any of whose legs changed", and a strategy with one leg UNCHANGED
    and one UNMEASURED appears in both lists, which `diff_replays`' own docstring forbids (*"never counted
    as unchanged"*). Evidence: on single-leg ids the two coincide, so only a multi-leg strategy separates
    them. The build closes both: the lists are read per strategy over all its legs.
  * (c) Rejected: that the same split in `scripts/loop_bars.py` (lines 217, 477, 531) and
    `adaptive_apex/runtime/bar_orders.py` (line 128) is the same defect. `loop_bars.holders_from` keys its
    holders `f"{r['strategy_id']}|{inst}"` itself (line 117), so those readers split the key their own loop
    wrote; they never see a replay leg key. Not this row.

## 4. Gap (R3)

**Missing:** a reader that turns the replay's per-leg reading into the `unchanged` and `unmeasured` lists
BY STRATEGY, through the leg key's one grammar, with the three lists a partition of the strategies.
**Today:** `tools/release.py` splits each key on `|`; a two-leg strategy is listed as `S::A` and `S::B`; a
strategy with one leg changed is also in `unchanged` under its other leg; one with an unreplayable leg is
in `unchanged` and `unmeasured` at once.

## 5. Classification

A record field on the release stamp. No money, venue order, universe, compliance, amendment,
append-only rewrite, external send, or new number in a decision path: nothing decides on the two lists
(section 1, step 4). Within the delegation interval.

## 6. Measurement on our stores

Measured 2026-12-24 on this tree, read-only, over every `C:\dev\AdaptiveApex\releases\r*\RELEASE.json`
(17 releases): 11 carry a RUN replay with 15 to 49 legs; **0 leg keys contain `::`**, 0 names in
`unchanged` or `unmeasured` contain `::`, 0 strategies in both lists. Derived from data: on every recorded
release the old and new lists are identical (all ids single-leg), so the change moves no recorded figure;
the defect is reached only by the first multi-leg strategy in the replay.

## 7. Research (graded)

The mechanism (a format's writer and readers share one grammar) was researched for CL-1058, fetched by a
research leg on 2026-12-04 and graded in `research/R-CL1058-leg-key-owner.md` section "Research (graded)".
It is reused here and NOT re-fetched; the grades and scopes are carried from that note.

| Grade | Source | Supports | Scope |
|---|---|---|---|
| A | Juergens et al., "Do Code Clones Matter?", ICSE 2009 | copies of one piece of knowledge that fall out of step carry faults | near-match: copy-paste clones, not separately written parsers; replication shares an author |
| A | Wagner et al., SANER 2016 | repeats the finding (17% of type-3 clones faulty) | as above |
| A | **Against:** Rahman, Bird, Devanbu, MSR 2010 (abstract only in R-CL1058, so NOT leaned on here) | duplication as such is not linked to more bugs | clones overall, not drifted copies |
| C | Hunt & Thomas, Tip 15 | one authoritative representation of a piece of knowledge | principle; the press sells the book |
| C | **Against:** Metz, "The Wrong Abstraction" | duplication cheaper than the wrong abstraction | diverging behaviour, not a shared format |
| E | does one owner cut format-mismatch defects? | this row is a datum: a seventh hand-rolled reader of the same grammar was missed by CL-1058's census | pre-register only if the census ever fires |

Decided on the qualified A near-match plus the estate's own record (CL-1058, now this row); C not leaned on.
Shaped by Metz: the new reader carries no per-caller branch; it is the list rule only.

## 8. Reconciliation

The **code** builds `changed` through `strategy_of` and the other two lists by a `|` split. The **vault**
(R-CL-26; open-items CL-1058 and CL-1696) intends per-leg keys `S::inst` read by strategy. The **research**
says writer and readers share one grammar. They disagree because of an **unbuilt intent**: CL-1058 moved
the readers it found onto `strategy_of`; its grep covered `tools/` but it counted only readers "in
strategy-membership use", and these two comprehensions (which list rather than test membership) fell outside
that filter.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1696_replay_lists_by_strategy.py (written before the fix,
run on HEAD 7a37fef2 and seen to fail). No figure, threshold or policy moves, so no `mc_` gate is owed
(drill step 13 is conditioned on one). The plants run the SHIPPED `replay_against_current` with only the two
replay subprocesses stubbed: two unchanged legs, one leg changed, one leg unmeasured, and a mixed estate whose
every listed name must be a strategy id. The twins are bare single-leg ids and legacy `S|inst` keys.

## 10. Break-test (the seven items)

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply; no
figure is fitted or judged. A settled ruling it re-opens: none; ruling 3's restart rule (`changed` restarts)
is untouched, and `diff_replays`' "unmeasured is never counted unchanged" is now applied per strategy as it
was per leg. An existing module it duplicates: none; the reader sits beside `strategies_to_restart` and
reads `leg_keys.strategy_of`, the grammar's one owner.

## 11. Triangulation

**Agreement:** code, vault and research agree that a replay leg key is `S::inst` and that the stamp's lists
are meant to be by strategy; they DISAGREE only where the release tool's two comprehensions kept a hand
copy of the grammar, which section 8 attributes to CL-1058's census filter ("strategy-membership use")
dropping two listing readers. The store
measurement (section 6) agrees the change moves no recorded figure.

## 12. Built (session A15, 2026-12-24, base 7a37fef2)

**What changed.**
  * `adaptive_apex/testing/window_restart.py`: new `replay_lists(diff, changed)` returns
    `{"unchanged", "unmeasured"}` by strategy id through `leg_keys.strategy_of`.
  * `tools/release.py` `replay_against_current`: the two comprehensions replaced by `WR.replay_lists`.

**What the mechanism does that the check does not require (R3).** It makes the three lists a PARTITION of
the strategies (changed, else unmeasured, else unchanged), so a strategy with one leg unreplayable is no
longer listed unchanged at the same time (differential (b)), which no plant of the row's own wording asks
for; and the release tool no longer holds a copy of the key grammar at all, so a future separator change
reaches the stamp through the one owner.

**Limits, stated.**
  * A strategy with one leg CHANGED and another UNMEASURED is listed in `changed` only: it restarts, so the
    unmeasured leg does not hold it back; its per-leg reading stays in `legs`.
  * Latent today: no recorded release carries a multi-leg key (section 6).

**Proof.** `tests/test_cl1696_replay_lists_by_strategy.py`: 9 collected; on HEAD 7a37fef2, 7 RED (4 plants,
the 2 `replay_lists` tests, the source check) and 2 twins GREEN
(`research/data/R-CL1696/plants_on_head_7a37fef2.txt`, reasons in `..._reasons.txt`); after the build 9
passed (`research/data/R-CL1696/plants_after.txt`). Focused set in `research/data/R-CL1696/focused_build.txt`.

## 13. Learn

A correction of an earlier build's reach: CL-1058's reader census (drill step 3, CHECK WHAT EXISTS) found
these sites by its grep and filtered them out as not "strategy-membership use"; a key-grammar census counts
every reader that derives a strategy id from a key, whatever it does with it. (This note first said the
census missed `tools/`; that was wrong, corrected the same session on reading R-CL1058's own text.) The test
`test_the_release_tool_no_longer_splits_leg_keys_itself` pins this one site; a wider census is not built here.
