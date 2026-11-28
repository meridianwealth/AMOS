# Break test of the CL-265 ruling proposal — report (2026-10-15, session prod-07)

**Question.** What should the ask tier's gate read when `data/alerts/ask_rung.json` is missing or
unreadable? Today it reads ASK, so the tier is open. Asked for by prod-35 before the question goes to
Hussain. Read-only: nothing in the estate was changed.

**Files.**
- `prereg.md` was hashed before any run (`prereg_sha256.txt`).
- The simulation is `sim.py`. It imports the REAL `compute_rung` and constants from
  `adaptive_apex/alerts/ask.py`.
- The fold is `analyse.py`, which writes `results.json`.
- The raw runs (8 MB, two files) were not kept. Their hashes are in `runs_sha256.txt`, and they rebuild
  with `py -3.14 sim.py --runs 100 --seed <s> --out .` for seed 265 and the fresh seed in
  `fresh_seed.txt`.

**Scale.** 2,400 runs: 12 world cells × 100 runs × 2 seeds. The pre-registration said "200 runs a cell",
read here as 200 over the two seeds; that reading is stated, not hidden. Common random numbers are used
across arms, and the horizon is 90 days after each loss.

## R0 — the rung is derived, and replaying it reproduces the file

Replaying the real `compute_rung` at each recorded sweep time over the LIVE ledgers (40 plant rows, 5
sweeps, 43 ask rows, 0 ratings) gives COMMANDS, which equals the live file (`r0_replay_check.json`). The
file is a cache of a function of the two ledgers. It is not an independent record.

## Results

The two cells in each arm column are: mean wrongly-OPEN hours (runs with any) / mean wrongly-CLOSED hours
(runs with any), over the case's n.

| case | n | A today (ASK) | B flat COMMANDS | C sent recommendation | D replay | E replay + snapshot floor | F* replay + never-lowered floor |
|---|---|---|---|---|---|---|---|
| 1 deleted in stand-down | 2121 | 412 (2121) / 0 | 0 / 0 | **434 (1071)** / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 2 deleted in ASK | 497 | 0 / 0 | 0 / 1356 (497) | 72 (80) / 55 (219) | 0 / 0 | 0 / 0 | 0 / 0 |
| 3a everything deleted, stand-down | 2121 | 896 (2121) / 0 | 0 / 0 | 842 (2121) / 0 | 896 (2121) / 0 | 821 (2121) / 0 | 0 / 0 |
| 3b everything deleted, ASK | 497 | 73 (30) / 0 | 0 / 1545 (497) | 124 (97) / 55 (206) | 73 (30) / 0 | 73 (31) / 84 (497) | 0 / 1545 (497) |
| 4a rung file torn | 2400 | 346 (1903) / 0 | 0 / 281 (497) | 0 / 281 (497) | 0 / 0 | 0 / 0 | 0 / 0 |
| 4b plants last line torn | 2400 | 1.7 (2) / 0 | same | same | same | same | same |
| 4c both torn | 2400 | 350 (1905) / 0 | 0.8 (1) / 281 (497) | 0.8 (1) / 281 (497) | 1.7 (2) / 0 | 2.4 (4) / 6 (261) | 2.4 (4) / 17 (497) |
| 5a ledgers rewound, file intact | 2400 | 15 (30) / 0 | same | same | same | same | same |
| 5b ledgers rewound, file deleted | 2400 | 550 (1933) / 0 | 1.7 (2) / 308 (497) | 463 (1283) / 11 (202) | 73 (156) / 0 | 68 (144) / 17 (481) | 3.8 (8) / 299 (497) |

\* F was added after the smoke run and was NOT pre-registered. It is reported, and it is outside the
decision rule.

**Re-earn reachability.**
- The ORACLE, with nothing lost, never read open again once it had closed after the loss instant, in
  any case (for example 0 of 2,121 in case 1, and 0 of 241 in case 2).
- Arms that "re-open" (C 857 of 2,030 in case 1, E in every case-3 run) are re-opening WRONGLY,
  against an oracle that would not.

## Verdict under the pre-registered rule

**C (the recommendation sent to prod-35) is REFUTED.**
- It is wrongly open in case 1 in 1,071 of 2,121 runs. During a stand-down, the GREEN plant ages out of
  both 28-day windows, but the intact ratchet stays at COMMANDS. C re-derives from the windows, so it
  reads ASK.
- Another arm dominates it in six cases: A in 1, 2 and 3b, B in 3a, and D in 4a and 5b.
- It is also wrongly open in 3a, 3b and 5b, where the rule requires zero.

**No pre-registered arm meets the rule.**
- D (full replay) comes closest. It is zero/zero in cases 1, 2 and 4a, dominated only in 3a (by B),
  and wrongly open only where the HISTORY ITSELF was lost (3a, 3b, 5b): there is then nothing true left
  to replay.
- B (flat closed) is never meaningfully wrongly open. It is wrongly closed for the whole horizon after
  any loss during ASK, because COMMANDS is absorbing.

**Changed recommendation: F, D plus a never-lowered floor.**
- When the file is missing or unreadable, rebuild the rung by replaying `compute_rung` over the
  recorded sweeps.
- If either ledger holds FEWER rows than the most it has ever been seen to hold, read COMMANDS until a
  person restores or accepts it. The floor is kept out of the tree, the way
  `adaptive_apex/governance/store_floor.py` keeps floors for the dedup stores.

What F measured:
- Wrongly open: zero in cases 1, 2, 3a, 3b and 4a, and 3.8 h in 8 of 2,400 runs in 5b. Those 8 are
  rewinds that lost rows written after the floor was last raised.
- Wrongly closed: whole-horizon only where the history was deleted or rewound during ASK (3b, 5b).
  That is the same condition under which every other mechanism here stops a loop and waits for a person.

Because F was not pre-registered, it is a CANDIDATE for Hussain, not a verdict. A confirmation run with
F pre-registered would turn it into one.

Cases 4b and 5a are a property of the LEDGERS, not of the file: a torn or rewound plant row that held
the GREEN which would have closed the tier. They are equal across all arms, and nothing in this choice
reaches them.

## Separate finding, not part of CL-265: the ratchet cannot re-earn

Ruling (e), 2026-10-04, says the tier "is re-earned after a full window at thumbs-up >= 0.9". As built:
- at COMMANDS, the gate refuses free text, so there are no asks and no ratings;
- the live ledger holds 0 ratings in 17 asks.

Measured: the intact ratchet re-opened in 0 of every case's closed runs. The live tier has stood at
COMMANDS since 2026-10-12, after `dialogue.buried` went GREEN on 2026-10-05, and on this design it never
re-opens. That is a fault in ruling (e)'s mechanism, independent of what the file reads. It is to be
logged through the fault door and raised with Hussain.

## Limits

- The world is a model. The ask rate, rating rate and up share are scenario values, not measured; the
  live ledger has 0 ratings, so the rating-driven paths rest wholly on the scenarios.
- The loss instant is the first suitable time after a random warm-up, so a case's n varies: case 2
  needs the oracle at ASK, which is rare because stand-downs absorb.
- E's floor resets at each weekly snapshot because the simulation's snapshot records the shrunken
  ledger. A snapshot that refuses to record a shorter store would make E behave like F.
