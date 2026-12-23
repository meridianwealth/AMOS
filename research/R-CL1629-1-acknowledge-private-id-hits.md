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

## 2. Step 2 — sources, fetched and quoted from full text

Fetched 2026-12-23 ~20:45Z (full page text read, HTTP 200 for both).

| # | Source | Grade | Full text | Bears on |
|---|---|---|---|---|
| S1 | GitHub Docs, "Setting repository visibility", markdown source, https://raw.githubusercontent.com/github/docs/main/content/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility.md | B (GitHub sells Advanced Security / Secret Protection) | yes | what O1 does and does not recall |
| S2 | GitLab Docs, "Push mirroring", https://docs.gitlab.com/user/project/repository/mirror/push/ | B (GitLab sells its hosted and self-managed tiers) | yes | when a push reaches the downstream mirror |

**S1, verbatim:** *"Current forks will remain public and will be detached from this repository."* and *"Public
forks are not made private."* The page says nothing about clones or caches made while public. So O1 stops new
readers through GitHub; it does not recall what was fetched or forked while public (the parent note's S1,
`research/R-CL1129-account-id-public-tree.md` section 2, says the same of history rewrites).

**S2, verbatim:** push mirrors *"only receive changes when:"* *"Commits are pushed to the upstream GitLab
repository."* and *"Push mirrors passively receive copies of the commits made to the upstream repository."*
So the downstream GitHub copy receives exactly what the nightly pushes, on the push itself. With O1 done that
copy is private; before O1, K1 would have republished there.

**The other way.** S1 argues against leaning on O1 alone: forks made while public stay public and detached, so
O1 is no recall. That bounds what any option here can do; it does not separate K1 from K2 once O1 holds,
because the three hits add no value the remote heads do not already carry (step 1).

**Graded leg:** S1 and S2 are both B, both read in full; nothing here is decided on a C or an abstract.

## 3. Step 3 — refined, and the recommendation

**Fact from Hussain (via amos-assistant, 2026-12-23 ~20:40Z):** asked *"have you made the GitHub mirror
private yet?"*, he answered *"yes"*. So O1 holds, and K2's condition is met: K1 and K2 now name the same act.

**RECOMMEND: acknowledge the three exact hits (K2, its condition met), and keep the push guard as it is for
everything else.** Three `Acknowledged` entries in `adaptive_apex/governance/backup.py`, keyed exactly:

| Commit | Path | Line | Kind |
|---|---|---|---|
| 04a8a99a8d0592f026da4541f0a209ff235bd1a3 | research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md | 132 | private_id |
| 04a8a99a8d0592f026da4541f0a209ff235bd1a3 | research/data/R-FOLDREAD/vault_open_items_blob_over_3f107e248.md | 702 | private_id |
| e16543a64f7118c3cb8b1239b4f7d93fc0705b1e | 05-build/open-items.md | 702 | private_id |

each with value sha256 prefix `df599123ab578e58` and his words as the ruling.

**Why.** (a) The three lines add no value the remote does not already hold: both remote heads carry it
today, in the same vault rows (step 1). (b) Under O1 the downstream copy is private, and the GitLab push
mirror receives only what is pushed (S2). (c) K3 keeps the off-machine backup of both repositories stopped,
which is a standing loss with no disclosure saved. (d) An exact entry passes only that (commit, path, line,
kind, value): the next addition anywhere else still refuses (CL-727's design).

**Built either way, engineering's (CL-1629's own build, not this ask):** the X03 and CL-102 vault cells
masked forward, so the register's whole-row rewrites stop re-adding the value; and a refusal at commit time,
so the next addition is caught when it is made, not at the night's push.

**Alternative: K3, keep refusing,** if he would rather the remote never receive the three lines even
privately. The cost is no off-machine backup until he says otherwise.

**What this does not do (S1):** it recalls nothing published while the mirror was public; forks made then
stay public.

## 4. Pre-registration (committed before any gate code)

**Gate:** `scripts/mc_r_cl1629_1_ack.py`, committed ALONE after this section and not edited before the results.
It runs `backup._range_findings` (the guard's own G4 path, with `private` armed from `private_values` of the
live tree) over each target's REAL outgoing range (remote head by ls-remote .. local ref), as
`scripts/run_backup.py` does, three ways:

- **(a) healthy (the recommendation):** with the three candidate `Acknowledged` entries of step 3. PASS iff
  both targets give 0 G4 findings and the acknowledged list is exactly the three (commit, path, line, kind).
- **(b) red plants (exactness):** each candidate perturbed alone, four ways (line + 1, another path, another
  commit, a wrong value sha256): 12 plants. PASS iff every plant leaves a G4 finding on its target.
- **(c) disarmed control:** no entries. PASS iff both targets refuse with G4, as measured in step 1.
- **(d) leak:** PASS iff the value occurs nowhere in the gate's output or record.

**Decision rule.** If (a), (b), (c) and (d) all PASS, the recommendation stands as stated. If (a) fails (a hit
beyond the three, or a G5/G1 finding the three do not explain), the ask is NOT sent as written: the extra
finding is reported and step 3 restated. (b) or (c) failing means the gate cannot tell; the ask is held.
Other guard findings (G1, G5) are reported either way; they are not this ask's.

**Record:** `artifacts/R-CL1629-1/gate_2026-12-23.json`. Seeds: deterministic (no draw); the R24 literal
records fixed seed 1629 and the run day as the fresh seed for the plant order only.

## 5. Step 3 (restated) — the acknowledge route does not admit `private_id` today

**Found while writing the gate, before any gate code ran.** `adaptive_apex/governance/backup.py`
`validate_acknowledged` refuses an entry whose kind is not in `SECRET_RULES` (or `env_file`): *"unknown kind"*.
`SECRET_RULES` holds `private_key`, `telegram_token`, `aws_key`, `assignment`; `private_id` is not among them,
and `_range_findings`' docstring says of O3's hits: *"its hits are never acknowledged or registered away"*.
So the three entries of section 3 would raise `BackupMisuse` and pass nothing. ~~O3 is PROVISIONAL (R-CL1129-1,
addendum 1862, awaiting his confirm), so "never acknowledged" is a provisional design, not a ruled one.~~
*(struck 2026-12-23: O3 was RULED with R-CL1129-1 in addendum 1863, so "never acknowledged" is a ruled design and admitting `private_id` amends it; see the dated correction after section 7.)*

**RECOMMEND (restated): admit `private_id` to the acknowledge route, exactly, and acknowledge the three hits.**
`validate_acknowledged` accepts kind `private_id` (not `private_id_message`: a commit message has no line, and
none is in this range); `acknowledged_by` already matches on the exact (commit, path, line, kind, value
sha256), so nothing else moves. Then the three entries of section 3. Two lines of code plus the entries,
built on his yes; the reasons of section 3 stand (the remote already holds the value; O1 done; K3 stops the
backup; an exact entry passes nothing else).

**Alternative: K3, keep refusing** (no code change, no backup until he says otherwise).

## 6. Pre-registration (re-registered after the restated step 3, before any gate code)

Supersedes section 4, whose gate was never written. **Gate:** `scripts/mc_r_cl1629_1_ack.py`, committed ALONE
after this section and not edited before the results. Over each target's REAL outgoing range (remote head by
ls-remote .. local ref, as `scripts/run_backup.py` reads it), with `private` armed from `private_values` of
the live tree, it collects the G4 hits once (`backup.scan_range`) and judges them:

- **(a0) as written:** the three section-3 entries through the guard's own `_range_findings`. Expected
  (reported, not a pass condition): `BackupMisuse` (unknown kind), the finding of section 5.
- **(a) healthy, the restated recommendation:** the entries validated by `validate_acknowledged` with
  `private_id` admitted (the proposed two-line change, applied in the gate only, to a copy of the kind set),
  hits matched by the guard's own `acknowledged_by`. PASS iff both targets are left with 0 G4 hits and the
  acknowledged list is exactly the three (commit, path, line, kind).
- **(b) red plants (exactness):** each entry perturbed alone four ways (line + 1, another path, another
  commit, a wrong value sha256): 12 plants. PASS iff every plant leaves its hit unacknowledged.
- **(c) disarmed control:** no entries. PASS iff both targets keep their hits (2 repo, 1 vault).
- **(d) leak:** PASS iff the value occurs nowhere in the gate's output or record.

**Decision rule.** (a), (b), (c), (d) all PASS: the restated recommendation stands. (a) fails: the ask is not
sent as written; the extra hit is reported. (b) or (c) fails: the gate cannot tell; the ask is held.
G1/G5 findings are out of scope and not run.

**Record:** `artifacts/R-CL1629-1/gate_2026-12-23.json`. Deterministic: R24 fixed seed 1629, fresh seed the
run day, used only to order the plants.

## 7. Results (under the pre-registration 6d155da6; gate 0ff77014 committed alone)

`py -3.14 scripts/mc_r_cl1629_1_ack.py --fresh 20261223`, 2026-12-23 ~21:05Z; record
`artifacts/R-CL1629-1/gate_2026-12-23.json`. **VERDICT: PASS.**

| Arm | Result |
|---|---|
| a0 as written | `BackupMisuse: ... unknown kind 'private_id'`, as section 5 found: today's guard cannot take the entries |
| a healthy (private_id admitted) | repo 0 hits left, vault 0 left; exactly the three acknowledged. PASS |
| b red plants | 12 of 12 perturbed entries leave their hit standing. PASS |
| c disarmed control | repo 2, vault 1 hits stand, as measured in step 1. PASS |
| d leak | the value occurs nowhere in output or record (0 id-shaped strings in the record). PASS |

**Decision rule applied:** (a)-(d) PASS, so the restated recommendation of section 5 stands. Admit
`private_id` to `validate_acknowledged` exactly, and add the three entries, both on his yes. The
alternative is K3, keep refusing. The arm proves the entries pass these three hits and nothing perturbed;
it does not prove the push then runs, because G1 and G5 were out of scope and not run.

*Dated correction, 2026-12-23 ~21:20Z (V1 run e2bd2da3 found it STALE, checked against the ledger):* section 5
says O3 is *"PROVISIONAL (R-CL1129-1, addendum 1862, awaiting his confirm)"*. That is stale. Addendum 1863
records R-CL1129-1 RULED on 2026-12-22, its recommendation being O1 + O3 now, O2 at his word. So "never
acknowledged" is part of a RULED design, and admitting `private_id` to the acknowledge route amends it. The
recommendation is unchanged, and it is his to make for that reason too. *Quotes checked:* the R1 re-fetch saw
only summaries (SUMMARY-ONLY, both rows). Both pages were fetched with curl the same evening (HTTP 200) and all
five quotes of step 2 were found verbatim: `research/data/R-CL1629-1/quote_check.out`, which carries each
page's sha256. *O1 done* rests on Hussain's answer relayed by amos-assistant (2026-12-23 ~20:40Z), which no
record yet carries (V1 UNVERIFIABLE, listed in the ask).
