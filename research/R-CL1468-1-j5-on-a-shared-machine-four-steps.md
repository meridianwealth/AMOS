# R-CL1468-1 — J5 on a machine that is never quiet (four steps)

F118 / CL-1468, session A4, worktree wt-A4, 2026-12-18. Logged from CL-1095's routing (`research/R-CL1095-red-gates-routed.md`
section 2.7, addendum 1789). Four steps because the row needs a ruling (a 46.3 matter: J5's bar or its reading), and
Hussain's instruction of 2026-12-18, relayed by amos-assistant, is that a ruling never parks a build: four steps to
READY, the step-3 recommendation built PROVISIONAL.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.1 The claim, with its file and its quote (R4)

`scripts/mc_cl351_cache_pair_journal.py:200`: `inv["J5"] = res["shared"]["deferred"] == 0 and res["shared"]["publishes"] >= 10 * max(1, b["publishes"])`.
Its docstring, the CL-469 note: *"J5's 10x bar is unchanged and is READ SOLO: the release and promotion gates run this
gate on its own, never beside other gates of their batch (`release_gates.SOLO_GATES`)."*

The ruling, `MILESTONE_LEDGER.md`, dated note of 2026-11-16 under the CL-469 entries (*"yes for 469"*): *"(1) J5's bar
of 10x stays exactly as fixed before the first run ... (2) It is READ SOLO: the release and promotion gates run this
gate on its own, never in a batch beside other gates. (3) Every run also records the loaded ratio ... as a reading that
gates nothing ... (4) J1 to J4 and J6, J7, the safety invariants, keep holding in any condition."*

Routing (R4): step 2, the gate's own docstring, and step 6, the ledger, answer it. "Solo" was BUILT as solo within a
promotion batch. The ruling's own words ("on its own, never in a batch beside other gates") say the same. Neither says
anything of the rest of the machine: the standing loops, the close queue's two slots and the builders' own runs. That is
the gap, and it is a reading of a ruled bar, so it is a ruling.

### 1.2 Measured (derived from data; the stores named)

| Run | Where | SHARED publishes | CONTEND build publishes | Ratio | Busy share | J5 |
|---|---|---|---|---|---|---|
| 2026-10-22 record | `artifacts/mc_cl351_cache_pair_journal/run_2026-10-22.json` | 177 | 12 | 14.75 | not recorded | GREEN |
| Addendum 1015 SOLO (interleaved form, 3 runs) | `artifacts/mc_cl351_cache_pair_journal/j5_interleaved_measurement_2026-10-30.json` | 224-225 | 15-18 | median 13.18 | median 0.092 | (form not adopted) |
| Addendum 1015 LOADED, 64 burners | same | 131-167 | 20-22 | median 7.57 | 1.00 | (form not adopted) |
| 2026-12-18, alone in its batch, other sessions running | `research/cl1095/cl351_alone.txt` (b9d6feca) | 94 | 14 | 6.71 | 0.382 | RED |
| Promotions 2026-12-02 onward (rows 10-38) | promotion record `mc.runs` tails, 300 chars | 40-147 | not in the tail | — | not in the tail | RED |

Two things are measured, not argued:
- The ratio falls with the machine's load, by a factor of about 2 between busy share 0.09 and 0.38 on these runs. It
  has fallen below the 64-burner figure at a third of that load. So the shared-machine reading is not even a
  "loaded" reading in 1015's sense; the old, non-interleaved J5 is the noisier form.
- The same gate file on the same old code read GREEN through 2026-11-26 and RED from 2026-12-02
  (`data/governance/gate_verdicts.jsonl`, route note section 2.7). The input that moved is the machine.

### 1.3 The options, each broken alone

- **O1 — keep as built (batch-solo).** Breaks on the record: RED on every promotion since 2026-12-02, and nothing
  carries it. A gate that is always red cannot tell a CL-351 regression from a busy machine, which is the one thing
  J5 is for.
- **O2 — lower the bar** (to what the shared machine gives, around 5x). Breaks on a SETTLED RULING: CL-469 (1) is
  *"J5's bar of 10x stays exactly as fixed before the first run"*. Re-opening it is a 46.3 route of its own, with its own
  evidence. Dropped here; not re-asked.
- **O3 — machine-solo: before the SHARED and CONTEND arms run, wait (bounded) until the machine's busy share is at or
  under a solo ceiling, then read J5 as ruled.** Keeps the bar and the ruling's word "solo", read at the machine.
  Breaks if the machine is never that quiet within the bound: no store records the machine's busy share over a night
  (the gate records it only for its own arm). The waiting distribution is unmeasured. Owed in step 3.
- **O4 — read J5 only where the measured busy share is at or under the ceiling; otherwise J5 reads
  UNMEASURED-LOAD, a named state the promotion carries, never GREEN.** Keeps the bar. Breaks on clause (c) of R4 if it
  is allowed to stay unmeasured: J5 could go unread for ever and say nothing. It needs a count of consecutive
  UNMEASURED nights that pages once a bound is passed, or it is O1's silence under a new name.
- **O5 — O3 then O4:** wait a bounded time for quiet; if none comes, J5 reads UNMEASURED-LOAD with the busy share and
  the count. Inherits O3's unmeasured waiting distribution and O4's need for a bound on unread nights.

The ceiling is a new number in a decision path. Its basis is addendum 1015's solo median busy share of 0.092, measured.
The candidate 0.20 is about twice that, from the same counting-noise reasoning 1015 used for its 2.0 agreement
factor, and is a candidate only until step 3 measures the waiting distribution.

**Agreement:** the store and the ruling agree on the bar (10x holds solo: 13.18 and 14.75). They disagree on what
"solo" means: the ruling says "never in a batch beside other gates", and the store shows the machine itself is the
load (0.382 alone in its batch).
