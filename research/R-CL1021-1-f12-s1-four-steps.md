# R-CL1021-1 — what f12's S1 asserts after CL-362: the four steps (F118 / CL-1021, session A7)

Opened 2026-12-03, session A7, worktree wt-A7, at amos-assistant's request. The ask had been self-resolved
in research/R-CL990-1-breach-cures-four-steps.md section 9 (build 6fcc8534, addendum 1563), and that note's
four steps answer R-CL990-1, not this id.

**Four-step: step 1 of 4**

**The ask.** `scripts/mc_f12_station.py` checks the ensemble station. Its invariant S1 was pre-registered
(`research/R-F12-station-build.md` 0.2) as *"S1 gross, the station equals `average_streams` of the members'
gross streams exactly (the identity 803 relied on)"*. CL-362 (RATIFIED, ledger 8e7c4dc9; built 2a3f3a9c,
addendum 1291) made the station earn the constant mix ln(1 + p̄(e^r − 1)). Between 0 and 1 that is not the
weighted sum. What should S1 assert now?

**The options.**
- **(a)** restate S1 as built at 6fcc8534. On every bar the station's gross equals the constant mix of the
  previous p̄, computed from the gate's own formula, and is never below the weighted sum of the members'
  gross (concavity of the log). Tolerance 1e-12, as pre-registered. Plant `--plant-linear-mix`.
- **(b)** revert to the old identity (the gate as it stood before 6fcc8534).
- **(c)** drop S1. The other invariants stand.

## 1. Step 1 — each option broken alone, on the stores

**Measured on this tree (derived from data).** `research/measure_r_cl1021_1_options.py`:
- every real cell of the gate (`real_cells`, run-on 2026-12-03, the live cache): 150 cells, 145 of them
  multi-member;
- each station built twice: as shipped (constant mix), and under `--plant-linear-mix` (the station earns p̄ · r
  again);
- 4,468 s, at 67bacae0.

Cells where each check fails:

| Check | Shipped (ruled) station | Planted (reverted) station |
|---|---|---|
| (a) S1 restated | **0** | **124** |
| (b) the old identity | **124** | **0** |
| S0 (one-member station = single_returns) | 0 | 0 |
| S2 (net never below the members' average net) | 0 | 0 |
| S2b, the gate's pooled form: RED only if NO cell is strictly cheaper | 124 cheaper, GREEN | 56 cheaper, GREEN |

The cells the shipped station fails under (b) are exactly the cells the plant fails under (a) (150 of 150
agree).

**Breaks.**
- **(a)**
  - (a-1) **Blind where members agree.** 21 of the 145 multi-member cells (`vrp_timing`, `low_vol_rank`,
    `intraday_momentum` and `abnormal_day_momentum` on all five series, plus EURUSD `dead_cat`) never hold
    0 < p̄ < 1. There the two forms are identical by construction, and no form check can see a reverted
    form. This also holds for (b). It is a limit of any S1, not of (a).
  - (a-2) **Tolerance.** It carries 0.2's 1e-12. On the shipped station: 0 false bars on 150 cells. A8's
    unit test uses 1e-15 on toy data. Not a break on our stores.
  - (a-3) **The pin.** The plant pins this one form. A future ruled change of form must restate S1 again,
    and nothing forces it. That is the gap that produced this ask: 2a3f3a9c restated the unit test, not the
    gate.
  - (a-4) **The prediction it makes.** It treats the concavity bound as a property. The form equality is
    the full oracle; the inequality is redundant with it on every bar the equality passes. It earns its
    place only if the form check is ever loosened. Stated, not a break.
- **(b)**
  - (b-1) **Permanently RED on the ruled code.** It fails 124 of 150 cells. Every finished run reads RED: 7
    of 7 RED commits since 2026-11-17 contain 2a3f3a9c, and 0 of 12 GREEN commits do (`gate_verdicts.jsonl`,
    R-CL990-1 section 9). A gate that is always red tests nothing, and a red there is charged to whatever
    close selects it.
  - (b-2) **Reads the reverted station GREEN** on all 150 cells. It certifies exactly the arithmetic CL-362
    struck.
  - (b-3) **Re-opens a settled ruling.** It asserts the form CL-362 ratified away.
- **(c)**
  - (c-1) **Nothing else catches the revert.** Under the plant, S0 and S2 fail 0 cells, and S2b stays GREEN
    with 56 cells still strictly cheaper. With S1 dropped, a station that silently reverts to p̄ · r passes
    the whole gate. S3 to S5, D0 and G1 read bets, linkage, clusters, the ledger and the hold, not the
    station's return, so they cannot see it either. S5's inputs (member net maps) are not the station's
    gross.
  - (c-2) **Loses the identity 803 relied on.** No invariant would tie the station's gross to its members
    any more.
  - (c-3) **Removes a pre-registered invariant** with no replacement. That is a change to the check, which R3
    forbids taking alongside a build.

**Carried from earlier notes.** R-CL990-1 section 9 holds the route, the differential (G1 stale check, G2
station mis-built, G3 data), the gap and the pre-mortem. This step does not repeat them.
