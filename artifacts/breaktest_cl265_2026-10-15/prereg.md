# Pre-registration — break test of the CL-265 ruling proposal (2026-10-15, session prod-07)

Written BEFORE any simulation run, after reading `adaptive_apex/alerts/ask.py` (`read_rung`,
`write_rung`, `compute_rung`, `_read`), `scripts/loop_alerts.py` (`run_plant_sweep`,
`plant_sweep_due`), `adaptive_apex/alerts/telegram.py` (the ask gate) and the two live ledgers
(read-only). Asked for by prod-35 under Hussain's standing rule that a ruling is break-tested
before it is presented. No code is changed by this test.

## What is being chosen
What the ask tier's gate reads when `data/alerts/ask_rung.json` is MISSING or UNREADABLE.

## Facts read before the run (they shape the arms; none is a result)
- F1. The rung changes ONLY inside `run_plant_sweep` (weekly, `PLANT_SWEEP_S` = 7 days): read the
  current rung, `compute_rung` at `now`, write only if it changed. The ask gate reads the file on
  every free-text message.
- F2. `compute_rung` windows are `start <= at < end`, so plant rows written AT a sweep's `now` count
  from the NEXT sweep. Each sweep's time is the `at` of the plant rows it wrote.
- F3. Therefore the rung is a pure function of the two ledgers: replaying `compute_rung` at each
  distinct plant-row time, from the ruled initial ASK, should reproduce the file. Checked on the
  live ledgers as part of this test (check R0) — if it does not reproduce, arm D is void.
- F4. At COMMANDS the gate refuses free text, so no new asks and no new ratings arise; re-earning
  ASK needs >= 10 ratings in a window at >= 0.9 up. The live asks ledger holds 17 asks and 0
  ratings. Re-earn reachability of the INTACT system is therefore measured, not assumed.
- F5. `_read` skips an unparseable line, so a torn LAST line is silently dropped.

## Arms (what a missing / unreadable file reads)
- A. today: ASK on both.
- B. flat fail-closed: COMMANDS on both.
- C. the recommendation sent to prod-35: unreadable -> COMMANDS; missing -> COMMANDS if a stand-down
  condition (a GREEN plant, or a down share > 0.5 on >= 10 rated) held in either of the last two
  windows, else ASK; both ledgers empty -> ASK.
- D. full replay: missing OR unreadable -> replay `compute_rung` over every recorded sweep time from
  initial ASK; both ledgers empty -> ASK.
- E. D plus the evidence floor: if either ledger holds FEWER rows than the newest evidence snapshot
  says it held (the snapshot taken weekly in the simulation), read COMMANDS, said why.
Reference: O, the oracle — the same world with nothing lost.

## Cases (each a loss at a random time L, the world continuing 90 days after)
1. rung file deleted during a stand-down (O at COMMANDS)
2. rung file deleted during ASK
3. everything deleted (`stash --all` / `clean -x`): rung file and both ledgers — during a stand-down
   and during ASK
4. torn: (a) the rung file truncated (unreadable); (b) the plants ledger's last line truncated, file
   intact; (c) both
5. git rewind: the plants ledger (tracked until addendum 706) and the asks ledger rewound to a copy
   k in {7, 21, 35} days old; (a) rung file intact (it was never tracked); (b) rung file deleted too

## World (all draws seeded; common random numbers across arms)
Sweeps every 7 days; 18 plants a sweep, each GREEN with probability g in {0.002, 0.01, 0.03} (the
live record: 1 GREEN in 40 rows). Asks arrive only while the world's gate reads open, at lambda in
{0.3, 2.0} a day; each answered ask is rated with probability r in {0.0, 0.5}; a rating is up with
probability 0.95 (good tier) or 0.4 (bad tier), drawn once per run. Seeds 265 and one fresh draw;
200 runs a cell.

## Measures (per run, over the 90 days after L)
- WRONGLY-OPEN hours: the arm's gate reads ASK/ASK+FORWARD while O's reads COMMANDS.
- WRONGLY-CLOSED hours: the arm reads COMMANDS while O reads open.
- RE-EARN reachability: of runs in which the arm's gate is at COMMANDS at some hour after L, the
  share that read open again later in the horizon; the same for O over the same window.

## Decision rule (fixed now)
- The recommendation C HOLDS if, in every case, no other arm has both fewer-or-equal wrongly-open
  hours AND fewer-or-equal wrongly-closed hours with at least one strictly fewer (C is not
  dominated), and C's wrongly-open hours in cases 1, 3 and 5b are zero.
- C is REFUTED if another arm dominates it in any case, or if it is wrongly open in case 1, 3 or 5b;
  the verdict then names the dominating arm as the changed recommendation, or states the trade if
  none dominates.
- Separately reported, never folded into the verdict: the oracle's own re-earn reachability (F4). If
  it is about 0, re-earning is unreachable as BUILT, which is a finding about ruling (e)'s ratchet,
  not about CL-265.
