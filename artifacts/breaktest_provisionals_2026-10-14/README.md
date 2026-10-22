# Break tests of 13 provisional rulings — 2026-10-14 (session prod-35)

Thirteen self-resolved, provisional rulings from the 2026-10-14 folds (addenda 705–712) had been built and
gated but never break-tested: a passing mechanism gate (planted faults go RED) tests the build, not the
choice the ruling made. Each was attacked here with its alternatives measured, against a refutation rule
written down BEFORE the run (`prereg*.md` in each folder). Verdicts: HOLDS / HOLDS WITH LIMIT / REFUTED.

Ruled by Hussain 2026-10-15 — see the ledger addendum that cites this folder.

The run copies were made in the session scratchpad; this folder keeps the pre-registrations, scripts and
results under 500 KB. Left out (size, or a copy of a live store): the 497 MB `real_inputs.pkl` of the
thresholds test, the F77 breadth stream pickles (about 6 MB each, rebuildable with `f77/load_streams.py`), the
F58 scratch repositories and store copies. `MANIFEST.sha256` hashes every file kept.

| Ruling | Folder | Verdict | Finding |
|---|---|---|---|
| R-CL230-2 | `killswitch/` | HOLDS | a body that parses but is not a JSON object reads CORRUPTED (stopped) |
| R-CL230-3 | `killswitch/` | HOLDS WITH LIMIT | a non-boolean `enabled` reads CORRUPTED, never coerced (`"true"` and `1` included); a re-arm must write the JSON literal `true`; the alert names the value found |
| R-CL251-1 | `killswitch/` | HOLDS WITH LIMIT | P0 only while a live order runner holds the account lock, or on two consecutive bad polls; otherwise P1 |
| R-CL243-2 | `thresholds/` | stated reason REFUTED, value kept | `SEAM_MIN_BARS` 3 is a trade against session drift: served-raw falls 28/22/13/3/0 for k = 1..5; 5 is the alternative |
| R-F66b-5 | `thresholds/` | stated reason REFUTED, value kept | no real hold exceeded 0.031 s and every budget from 0.5 to 30 s published 100%; 5.1 s is a margin |
| R-F08-2 | `f08/` (`report.md`) | REFUTED as worded under the pre-registered rule | central R = 2.40, about break-even at the estate's near-null base rate; kept as a stated cost choice, earlier looks weighted by effective breadth, buy-and-hold-explained refusals recorded DRIFT-REFUSED, reopen above own-grid KC4 pass rate 0.22 |
| R-CL237-1 | `f58/` | HOLDS WITH LIMIT | the store is really class D; same disposition |
| R-CL237-2 | `f58/` | 3 of 4 hold | `bg_trusted_prefix.json` is S, not M; `ask_rung.json` fails open when missing |
| R-CL237-3 | `f58/` | HOLDS (moot) | a RED acts as AMBER, so RED would freeze nothing either |
| R-CL240-1 | `f58/` | value HOLDS, silent fail-open REFUTED | a wedged lock holder lets the creation loop start unchecked and silently; record a not-judged note, never stop a running loop on it |
| R-F77-1 | `f77/` | HOLDS | anchored yearly; a rolling schedule drifts up to 145 days |
| R-F77-3 | `f77/` | HOLDS WITH LIMIT | an off-schedule record is read against the newest scheduled one; its AMBER is interim |
| R-F77-4 | `f77/` | HOLDS WITH LIMIT | 7 days detects a frozen feed, it does not bound the record's error; re-read before a series with multi-day closures (KRX Chuseok, 8–11 days) joins |

## Fault candidates found (not yet logged; logging is through `tools/log_fault.py` only)

1. A re-arm written with a BOM reads CORRUPTED: 7 of 13 PowerShell 5.1 write methods emit one (`killswitch/census*`).
2. One transient unreadable read latches the live loop (cancels orders, exits); a ~0.3 s retry removes it (`killswitch/race*`).
3. Deleting an exposed class-E store flips the drift receipt GREEN; needs a manifest-against-disk check (`f58/drift_loss.py`).
4. A wedged floor lock gives a silent, unchecked loop start (R-CL240-1's refuted half).
5. About 440 planted split errors per seed independent of `SEAM_MIN_BARS`: thin first-session stale prints (`thresholds/seam_planted*`).
6. The `REP_CUT_RHO` cluster boundary moves never-fall by about 0.45–0.50 (`f77/`).
7. The GATE door treats correlated earlier looks as independent (`f08/report.md`).
