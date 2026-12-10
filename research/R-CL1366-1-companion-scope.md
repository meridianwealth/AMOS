# R-CL1366-1 — the point-in-time companion's object: a station's averaged position, its members, or the cited point; and whether it runs on intraday cells (four steps)

F313 / CL-1366, session A7, worktree wt-A7, 2026-12-10. The question is the R10 depth judge's
ruling 12 (group 4, `audit/handbacks/depth_judge/R10 judge scope 4 of 6 (part 2 of 2).txt` line 56,
in the live tree): *"Does the CL-58 (b) companion apply to intraday cells, and for a station does it
run the averaged position, the members, or the cited point?"* The hand (amos-assistant, batch
B-2026-12-10, Hussain "yes") says: build the recommendation PROVISIONAL with a break-test.

**Four-step: step 1 of 4**

## 1. Step 1 — each option, broken alone on our stores

### The question

The companion (`adaptive_apex/research/pit_companion.py`, F199 / CL-58 option (b), RULED in addendum
1316) records, beside a replay of one US-equity trend cell, the population mean Sharpe of *"the same
rule"* over the S&P 500 as it stood at the window's start, departed members included. The live judge
hands it two objects the module was not built for:

- a **station** (`{'station': {members, member_params, bets, weighting}}`, the loop's judged object
  since 2026-10-20, `scripts/loop_background.py` `JUDGED_OBJECT = "station"`), on which `compute` ran
  the point rule `rs.SINGLE[family]` and raised `KeyError: 'N'`;
- an **intraday** window (`'2025-06-17 17:30'..'2026-12-09 21:00'`), compared as text with the cache's
  last date `'2026-12-09'` and read DEFERRED.

### Measured (derived from data, 2026-12-10, the live breadth cache `data/aux/breadth_pit`, copied to a temporary folder first, `refreshes.csv` sha256 5b38e965eafe4083, through 2026-12-09; `research/measure_cl1366_companion_scope.py`, output `research/measure_cl1366_companion_scope.out.json`)

The two live rows that carry a failing companion (`data/loop_state/bg_failures.jsonl`, census
2026-12-10: 263 rows with no companion key, 9 not_applicable, 2 DEFERRED, 1 FAILED, 0 served):

| Case | Live row | Object | Shipped | S-a averaged p̄ | S-b members | S-b mean of means | S-c cited point |
|---|---|---|---|---|---|---|---|
| D | S-BG-34718 ts_momentum CHD.US 1d, 2017-12-13..2026-12-08 | station N=63/126/189/252 | FAILED `KeyError: 'N'` | **0.1332** (505 names, 6.3 s) | 0.0644 / 0.1206 / 0.1666 / 0.1477 | 0.1248 | 0.1477 (N=252) |
| H | S-BG-34769 ma_cross GLD.US 1h, '2025-06-17 17:30'..'2026-12-09 21:00' | station N=50/100/150/200/250 | DEFERRED (text compare) | 0.1057 on DAILY bars (501 names, 98.3 s) | 0.1369 / 0.0840 / 0.1186 / 0.1228 / 0.1006 | 0.1126 | 0.1228 (N=200) |

Case H's daily figures are option I-b (the daily cache over the window's dates, bar params
unchanged). Option I-c (each member's N divided by BARS_PER_DAY = 7, chosen a priori: a US session
stamped hourly, the live row's stamps end on '21:00') gives **0.0847** (members N=7/14/21/29/36).

Invariant I1, measured: the fractional prototype `averaged_engine` run on every member's 0/1 path
equals the shipped point `engine` to at most 2.9e-14 Sharpe on every name (505 in D, 499-501 in H).
So the station engine adds no arithmetic of its own on a 0/1 path.

### The options, each broken alone on these stores

**S-a, the averaged position p̄** (the station's own `position_path`, traded on the one-bar-delay
fractional engine). It is the object the replay itself replays (`pit_replay.replay_window` uses
`step_paper_averaged` for a station, CL-721) and the one T1 trades. Breaks found: (i) **cost**: 6.3 s
for ts_momentum, 98.3 s for the ma_cross station (its members recompute a moving average each bar),
once per key on a standing loop, against 1.8-35.5 s for one point; (ii) a key is the station's whole
spec, so two stations differing in `bets` are two keys and two computations. Neither breaks honesty.

**S-b, each member as a point.** Five figures, not one: the companion would need a rule for which
member the replay is read against, and there is none. The spread is **0.102 (D) and 0.053 (H)
Sharpe**, the same size as the NOW−PIT inflation the companion exists to show (+0.13 to +0.15,
bc727ede). The mean of the member means differs from S-a by −0.008 (D) and +0.007 (H): averaging the
figures is not averaging the positions. **Broken**: it does not name the object judged.

**S-c, the cited point** (the cell's convention candidate). It is one member: +0.0145 above S-a in D
and +0.0171 in H, a figure for an object the judge did not judge. **Broken**: the replay of a station
read against a point's population is a comparison of two different rules, and the error has a sign
the reader cannot see.

**I-a, intraday not computed** (a named state, no figure). Breaks: the guard is absent on every
intraday US trend cell; the absence must not read as "no survivorship inflation" (R4 clause (c)).

**I-b, the daily cache over the window's dates, bar params unchanged.** For H that is a 50-to-250-DAY
moving average, where the cell judged a 50-to-250-HOUR one (about 7 to 36 sessions). **Broken**: the
figure is another rule's. The judge's "Fixed means" (2), *"the date compare is by date, so a same-day
intraday stamp serves"*, presumes this option; the date compare is a correct fix either way, but a
served figure here is the daily rule's.

**I-c, the daily cache with N rescaled.** Moves the figure by −0.021 against I-b (0.0847 vs 0.1057)
on a divisor chosen a priori; rounding makes N=29 and N=36 from 200 and 250. **Broken**: still not
the hourly rule (an hourly MA over 7 sessions is not a 7-day MA: intraday path and overnight gap), and
it puts a new number (BARS_PER_DAY) in the figure.
