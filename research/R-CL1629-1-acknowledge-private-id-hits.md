# R-CL1629-1 — may G4 acknowledge the three private-id hits that hold tonight's push? (F280 / CL-1629, session A2, 2026-12-23)

**Four-step: step 1 of 4**

**The ask.** G4's `private_id` rule (CL-1129 O3, built 0ef6e9b9) refuses tonight's nightly push of BOTH
repositories. The only route that passes an added line already in the outgoing range is an `Acknowledged`
entry, each one ruled by Hussain (CL-727, ledger note e0247061). Whether to acknowledge, and when, is his.
S11 throughout: the value is never printed; it is carried as its sha256 prefix `df599123ab578e58`.

## 1. Step 1 — each option broken alone, on our stores

**Measured on this tree (wt-A2, 2026-12-23 ~20:40Z), read-only**, by
`research/data/R-CL1629-1/measure_hits.py` (record `hits_2026-12-23.json`) and
`research/data/R-CL1629-1/measure_exposure.py` (record `exposure_2026-12-23.json`):

| Target | Remote head | Outgoing | Exact G4 `private_id` hits |
|---|---|---|---|
| repo | 322584e6731b | 232 commits | 04a8a99a8d `research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md` lines 132 and 702 |
| vault | 07361eb62582 | 57 commits | e16543a64f `05-build/open-items.md` line 702 (the CL-102 row) |

**Already at the remote.** At the remote heads the value already stands: repo 16 occurrences in 7 tracked files
(config/system.yaml among them, as pushed before O2), vault 2 occurrences in 1 file (`05-build/open-items.md`,
rows X03 and CL-102), first published 2026-10-05. The three hits add the value to lines whose text the remote
already holds (the vault row rewritten in place; the blob a copy of the vault file). `git log -S` counts 16
repo commits and 2 vault commits that changed the NUMBER of occurrences; e16543a6 is not among them, because a
row rewritten in place keeps the count while it re-adds the line. So the recurrence is the register's
whole-row rewrites, which a count cannot see and G4's per-line rule does.

**K1 — acknowledge the three hits now.** Three `Acknowledged` entries (commit, path, line, kind, value sha256),
exact, so the same text in another commit or line still refuses. *Broken alone:* the push resumes and the
GitLab remote's push mirror updates the downstream copy on the push itself (step 2); if the GitHub mirror is
still public, the next push republishes, in three more places, a value that is already public there. It
restores the off-machine backup tonight. It does nothing against the next row rewrite: the X03 and CL-102 cells
still carry the value, so the next batch that rewrites either row is a new hit and a new refusal.

**K2 — acknowledge the three hits once O1 (the GitHub mirror made private) is confirmed.** *Broken alone:*
the push waits on his act on his GitHub account; until then there is no off-machine backup (the record already
reads RED, REMOTE_MISMATCH, 2026-12-23). Once O1 holds, the three lines go to a private remote that already
holds the same value. Like K1, it does nothing against recurrence by itself.

**K3 — never acknowledge; the push stays refused.** *Broken alone:* the backup of both repositories stops
for as long as the range carries the hits, and every later commit lands behind them; the only way out is K1/K2
or a history rewrite. It publishes nothing. It is the guard's default, so it costs no build and no ruling,
and it is a standing loss of the off-machine copy.

**K4 — rewrite the two commits out of history.** Refused three times over: S6 (artifacts and records are
append-only), G1 (force push refused by design) and CL-167 (no act that rewinds a tree). Dropped.

**Common to every option (engineering, not his):** the X03 and CL-102 vault cells are masked forward so a
row rewrite stops re-adding the value, and a refusal at COMMIT time (CL-1629's own build) finds the next
addition when it is made rather than at the night's push.
