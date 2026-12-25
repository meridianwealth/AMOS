# R-F285 — the alert queue's incident lifecycle (F285-ALERT-INCIDENT-LIFECYCLE)

**Four-step: step 1 of 4**

Session A7, worktree wt-A7, 2026-12-25. Rows CL-1224, CL-1225, CL-1226, CL-1280, CL-1356
(vault `05-build/open-items.md`). Only CL-1224 carries a ruling cell (**YES**: "whether a standing
P1 re-escalates by age, by impact or by missing owner response, at what cadence, and whether the
digest names standing incidents with their age, is Hussain's call"). It is researched here by the
four steps and built PROVISIONAL (Hussain, ledger 0766b79b; re-stated 2026-12-18). The other four
rows carry `no` and are built outright under the drill.

Measured on the LIVE outbox `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/alerts/outbox.jsonl`
(3,600 rows, 2026-10-03T12:50Z to 2026-12-25T00:53Z, 0 torn), read-only, folded with this tree's
`adaptive_apex.alerts.outbox.fold` at 8005ed96: `research/data/R-F285/measure_outbox.py` and its
output `research/data/R-F285/measure_outbox.out`.

## 1. The options for CL-1224 (a standing, unacknowledged P1)

| | Option |
|---|---|
| O1 | Status quo (addendum 550, ratified 2026-10-03): sent once, repeated ONCE after 24 h if unacknowledged, then `hold` on every poll while it stands; the digest prints the P0/P1 count only |
| O2 | O1, plus a daily STANDING list: each standing P1 named with its original age, days since last sent and sends |
| O3 | Re-send every 24 h while unacknowledged |
| O4 | Re-send on a doubling interval from the first send (24 h, 48 h, 96 h, then every 7 d) |
| O5 | O1, plus a weekly roll-up message listing every standing P1 |

## 2. Step 1 — break every option alone, on our stores

Replay of every P1 key's life on the live outbox, `research/data/R-F285/break_options.py`
(output `research/data/R-F285/break_options.out`), now = 1798160444 (2026-12-25T01:00:44Z).
A key's life runs from its first `sent` row to its first `resolved` or `ack` row, else to now.
Quiet hours and the flood budget are not modelled in this leg (the gate models them).
760 P1 keys had a first send over 82.4 days: **9.22 first sends a day** is the phone's P1 traffic
today (derived from data).

| Option | Re-sends added (82.4 d) | Per day mean / p95 / max | Last 14 d mean | Longest silence of a standing P1 | Break |
|---|---|---|---|---|---|
| O1 | 131 (the one repeat) | 1.56 / 8 / 35 | 3.36 | **55.7 d** | the defect itself: 73 P1 stand now, median age 13.4 d; 44 of 77 open keys silent > 7 d; `WO-2026-09-16-BT-G04` and `input:WO-2026-09-09-0003` open 82.5 d, last sent 42.5 d ago |
| O2 | 0 sends; 1 message a day | — | — | 1 d (in the list) | 73 standing names at ~90 characters is ~6,600 characters, past Telegram's 4,096 (`content.MAX_LEN`); the digest is already cut at that limit with a mark, so the list cannot ride in the digest and must be its own message, ordered, with the remainder counted rather than dropped |
| O3 | 1,843 | 21.94 / 48 / 58 | **42.79** | 1.0 d | 4.6x the phone's whole P1 traffic in the last 14 days; most standing keys are not owner-actionable (`clear_refused:*` ×4 open 35.6 d, `t2:*:VOID`), so the repetition is of noise: the alarm-flood case the release budget (`queue.RELEASE_MAX`) exists for |
| O4 | 424 | 5.05 / 23 / 36 | 8.93 | 7.0 d | roughly DOUBLES the phone's P1 traffic (8.93 added against 9.22 first sends a day); p95 23 a day on bad days; each re-send sounds (`silent=False`), so the noise keys above ring weekly forever |
| O5 | 0 sends; 1 message a week | — | — | 7 d | an incident that began the day after a roll-up is unseen for up to 7 d after its one repeat (day 2 to day 8), which is CL-1224's own failure shortened, not removed; same 4,096 limit as O2 |

Breaks carried from the record: addendum 550 ratified O1's tier design (P1 once, one repeat), so
any other option re-opens a settled ruling (break-test item 6): that is why this row is Hussain's
and why the build is PROVISIONAL. The release flood budget (`RELEASE_MAX` 9 in `RELEASE_WINDOW_S`
600 s, `queue.py`, IEC 62682 / EEMUA 191 as tabulated by IChemE 2021) bounds any option that
sends.
