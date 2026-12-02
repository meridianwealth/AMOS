# R-CL1015-1 — how a close should use an earlier close's located turn (a hint), four steps (F233 / CL-1015)

Session A5, worktree wt-A5, 2026-12-02. Companion to `research/R-CL987-CL1015-turn-persistence.md` (the build note:
route, graded research, the pre-registered gate `scripts/mc_cl1015_hint_persistence.py` and its four runs). This note
carries the ruling's four steps, each committed on its own, because the build note is not an ask.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 The claim and its route (R4)

FILE `adaptive_apex/governance/red_cause.py`, QUOTE (`find_turn`, the hinted branch at HEAD):
`if probe(hint - 1) is False and probe(hint) is True and probe(hint - 1) is False and probe(hint) is True:
return {"turn": hint, "probes": probes, "hinted": True}`. Nothing between the hint and the head is probed. Answered at
step 2 (the code's own text) and step 5 (the store): `close_runs/F122-20261118T185344Z-264-run1.txt` re-proved state 792
(vault a2502085, 2026-11-18) for an I30 red written 2026-11-29..12-01, with probes `1699:red, 1699:unlinked red,
0:green, 791:green, 792:red, 791:green, 792:red`. The row's evidence: its peer drafts were dropped by the assistant's
word. The settled record: CL-878 built the hint (A13, f22b377e, addendum 1353) with NO ruling on its acceptance rule;
"A localisation time budget is proposed to Hussain, not built" is the only ruling CL-878 raised.

### 1.1 What the stores show before any option is weighed

Derived from data: `research/measure_rcl1015_1_options.py` over the close record's 11 hinted causes, counting the
probes after the head and layout probes each option would spend, **on the best case for every option** (monotone above
the hint, which the record cannot refute because the hinted path probed nothing there):

| | B (no hint) | T (today) | S (narrowed) | G (gallop) |
|---|---|---|---|---|
| probes over the 11 causes | 149 | 55 | 140 | 151 |
| per cause | 12 to 14 | 5 | 9 to 14 | 10 to 15 |

A probe costs about 35 s of checkout and vault copy plus the node, 2 s to 285 s measured (CL-878's note, "Measured").
T's saving over B on the record is 94 probes: roughly 55 min at the cheapest node and over 7 h at the dearest, across
11 reds and about 2 weeks of closes. Of the 11, **2 are known wrong** (F122's two nodes); the other 9 are unknown,
because nothing above their hints was probed. The hint for state 792 was re-used on 3 closes (F48 -205, F150 -207,
F122 -264).

### 1.2 The options, each broken alone

**(T) keep today's hint.**
- Keeps CL-878's saving: 94 probes on the record.
- Broken by F122: the old turn was named for a new red, and peer drafts named the wrong commit and session. The gate:
  wrong in 100% of red-green-red worlds at flake 0 (run 1, every n).
- Variant (T') keeps T but states the limit: the cause's evidence says "pair re-proved only", and the peer draft
  holds rather than names. This does not stop the wrong commit being named in the cause line.

**(S) the hint narrows bisection to (hint-1, n].**
- Measured cost: 140 probes on the record, a saving of 9 over B (6%). CL-878's saving is almost all gone.
- Correctness, gate run 1: 43 to 56% wrong on re-turn worlds. That is bisection's own single-turn premise, better
  than B's 63 to 73% and far better than T's 100%.
- Breaks CL-878's pinned checks: 3 of 17 tests in its test file, and its gate's H2 and H4.

**(G) T, then gallop back from the head.**
- Measured cost: 151 probes on the record, MORE than B.
- Correctness: 6 to 26% wrong on re-turns, the best of all arms. Fails C3 on its worst case under flake (28 probes
  against a bound of 21).

**(B) drop the hint.**
- 149 probes on the record. Correctness as plain bisection: 63 to 73% wrong on re-turns, better than T.
- Undoes CL-878's mechanism and its saving entirely. No new code.

### 1.3 What step 1 leaves for steps 2 and 3

- **Q1 for step 2:** what do the sources say about trusting a prior culprit across RUNS (not within one search), and
  about how long such a prior stays valid? Leg 1 of the build note found no source that measures non-monotone
  histories, and FACF's priors are not earlier turns.
- **A candidate for step 3, not yet broken:** (R) a RECORD check that costs no probe. The close outputs cannot serve
  it: they name a node only when it is red (the 12 closes that mention F122's node all read it red). The suite's own
  store can. `data/governance/test_durations.jsonl` (`test_durations.RECORD_REL`, 7,614 runs) records each run's
  commit, files, `whole_files`, `clean` and `failed`, so a run that ran the node's whole file on a clean tree without
  failing it read the node GREEN.
- **Measured** (`research/measure_rcl1015_1_record_greens.py`, F122's node
  `test_the_written_column_matches_what_the_register_implies`, from 2026-11-18):

  | | 11-19 | 11-20 | 11-23 | 11-24 | 11-26 | 11-27 | 11-30 | 12-01 |
  |---|---|---|---|---|---|---|---|---|
  | GREEN | 0 | 3 | 1 | 1 | 3 | 1 | 1 | 4 |
  | RED | 4 | 5 | 0 | 0 | 0 | 0 | 0 | 1 |

  That is exactly the history the CL-1015 row reconstructs: red until the 11-20 regeneration, green for 11 days, red
  again on 12-01. A rule "drop the hint if the record shows the node GREEN after the hint's time" would have refused
  the 792 hint on F122 at no probe cost.
- What step 3 must break in (R):
  - the row carries the CODE commit only, not the vault commit the node read, so a green is dated, not placed on the
    merged timeline;
  - a green in a dirty or partial run is excluded (`clean`, `whole_files`);
  - a load flake's false GREEN is possible, but cannot name a wrong commit: it only sends the search to S or B.
- **The cost-against-correctness trade is the ruling.** None of T, S, G or B is both cheaper than B and safe on
  re-turns.
