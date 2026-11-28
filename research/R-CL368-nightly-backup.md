# R-CL368 — the nightly backup (F104 `NO-BACKUP`, CL-368)

Session adaptive-apex-oneclick-prod-07, 2026-10-23, handed F104 by Hussain in session. Built on prod-18's proposal and
break-test (`research/SPLIT-backup-and-account.md` §1, commit 43df4cf5) and on the ruling: **option (A), *"yes"*,
ledger addendum 863** (restated alone in 864). Nothing in this note was pushed, registered or copied to D:; those
are Hussain's outward acts (addenda 859 and 863).

Labels: **MEASURED** = run on this tree, the command named; **READ** = quoted; **INFERRED** = reasoning.

## 1. Route (R4) — the defect claim and the step that answered

The claim, with its file and quote: vault `05-build/open-items.md`, row CL-368 — *"Nothing is backed up: a disk
failure loses the live stores, the evidence snapshots, the release folders and weeks of unpushed commits"*.

1. **Our own data.** MEASURED today: `git ls-remote --heads origin` (read-only, 13:25 UTC) gives the trunk at
   `33d3740c`, which is **31** commits behind local HEAD (fast-forward), and the vault master at `28e31b67`,
   **270** behind (fast-forward). The evidence branch is not on the remote. `Get-ScheduledTask` lists four AMOS
   tasks and no backup task. D: holds 385 MB of system folders.
2. **The failing thing's own docstring.** `adaptive_apex/governance/evidence_snapshot.py`: *"WHAT IT DOES NOT DO.
   Push. The branch lives in this clone until a person pushes it; publishing is an outward act and not this
   module's."* The absence is DECLARED, so by clause (c) it explains the absence of a copy and bounds nothing.
3. **Provenance and scope.** The row's evidence cell says *"597 commits ahead"*. That figure was read from a
   stale tracking ref (prod-18 §0 F-2; my own read above gives 31). The row's harm stands. Its figure does not,
   and is corrected in the fold.
4. **Who consumes it.** `tools/release.py`'s adopt checkpoint and rollback both assume the data still exists
   (row, Why).
5–6. **The store and the ledger.** Addendum 859 ruled the split plan's build orders with the backup FIRST.
   Addendum 863 ruled option (A).
7. **External research**: §3.

**Step that answered: 1.** The gap is real and current.

## 2. Differential

- **(a) A missing mechanism: nothing copies off the disk, and nothing records whether a copy exists.** This is
  the row's reading.
- **(b) The copies exist and are not watched.** Pushes do happen (2026-10-02, 10-03 twice, 10-22), so perhaps
  only a liveness alarm is missing.
- **(c) A missing guard.** A copy taken nightly without a content check publishes whatever is in the repository.

What separates them, MEASURED: the stores and the evidence branch have **no** off-disk copy at all, so (b) cannot
explain them. (b) holds only for the two refs, and even there 31 and 270 commits wait. (c) is real and is a
*precondition* of (a), not a rival: the manual push of 2026-10-22 published the poisoned commit `fb81af0`
(author `t <t@t>`, 1,735 files deleted), which `git merge-base --is-ancestor fb81af0 33d3740c` shows is now on
GitLab. The fix is therefore (a) **with** (c), plus (b)'s alarm.

## 3. Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Schroeder & Gibson, *Disk failures in the real world*, USENIX FAST 2007 (peer-reviewed, best paper; replicated the same year by Pinheiro et al., FAST 2007, on Google's fleet) | field replacement rates "typically exceed 1%, with 2-4% common and up to 13%" a year, against datasheet ≤ 0.88% | the harm is not hypothetical: a single disk is a few-percent-a-year loss |
| A | Bairavasundaram et al., *An Analysis of Data Corruption in the Storage Stack*, FAST 2008 (peer-reviewed; 1.53 M disks, 41 months) | checksum mismatches cluster on a disk and are correlated across disks in one system | **argues against** relying on a same-machine copy; why every copied byte is digested and re-read |
| A | git manual, `git-bundle(1)` (the tool's normative specification; reproduced here) | bundles "can be used to create both incremental and full backups"; `cp -r` of a repository "is discouraged"; they "will not help you backup ... the index, working tree" | full-history bundles in the copy; working files copied separately |
| A | Meli, McNiece & Reaves, *How Bad Can It Git?*, NDSS 2019 (peer-reviewed) | secret leakage into repositories is pervasive; detection must be conservative and checked | a secret scan before anything is published (G4) |
| B | GitLab, *Postmortem of database outage of January 31* (2017; practitioner, sells GitLab) | backups "had failed" silently: notification emails were rejected, so "we were never aware of the backups failing"; "nobody was responsible for testing this procedure"; remedies were backup monitoring and automated restore testing | every run is recorded; a watcher reads the record; the copy is restored, not only written |
| B | CISA, *#StopRansomware Guide* (government guidance, not peer-reviewed) | "maintain offline, encrypted backups"; "regularly test the availability and integrity of backups"; "many ransomware variants attempt to find and subsequently delete or encrypt accessible backups" | **argues against** a D: copy as the only copy: it is online to the same user |
| B | Basak et al., secret-detection tool benchmark (academic; the venue not verified, hence B) | regex scanners trade recall for precision; best precision 75%, Gitleaks 46% at 88% recall | expected noise for G4, against which our measured rate is set (§5) |
| B | GitLab docs, *Protected branches* and *Deploy keys* (vendor) | a read-write deploy key can push to a protected branch; force push is off unless "Allowed to force push" is toggled; deletion only via UI or API | the deploy key, and why the server, not the client, must forbid force and delete |
| B | Borg maintainers on push versus pull backups (practitioner mailing list and docs; sells nothing) | in a push design the source host holds write access to the backup; append-only must be enforced server-side | **argues the other way**: a nightly push from this machine is only as safe as the server's refusal of force and delete |
| C | "3-2-1" vendor pages | three copies, two media, one off-site | not leaned on |

**Decided on A:** a single disk fails at a few percent a year, and failures correlate within a machine. Use git's
own tool for repository copies, and never publish without a content check. **Shaped by B:** record and alarm
every run; restore, don't just write; the D: copy is a convenience, not the off-site copy; the server's refusal of
force and delete is the real guard against a poisoned client.

## 4. Gap (R3)

**Missing:** a scheduled, guarded copy of the estate off its one disk, a record of every run, and an alarm on that
record. **Today, in its absence:** nothing runs. The trunk and the vault reach GitLab when a person remembers;
the stores, the evidence branch and the uncommitted work exist once, on C:. A person who did push on 2026-10-22
published `fb81af0`.

**What the mechanism does that the row's check does not require:**
1. A per-commit poisoning rule and an unknown-identity rule. They catch a range that was poisoned and then
   repaired, which a net-tree rule passes.
2. Full-history bundles on D:, so the copy restores without GitLab.
3. The repository's uncommitted and untracked files.
4. A restore of the copy that compares heads, trees and digests.
5. A copy-first order, so a refused push never costs the night's copy.

## 5. Measured on our own stores

- **G5's 20% (prod-18: chosen a priori), now derived from data.** Over all **68** nightly first-parent ranges of
  this repository (`scripts/mc_cl368_nightly_backup.py` REPLAY), the largest net deletion is 2.8%, except the
  founding restructure of 2026-07-23 (64 of 193 files, 33.2%). Over **1,316** commits, the largest single-commit
  deletions are that restructure (33.2%), `fb81af0` (26.0%), its repair `dd25f05` (12.3%), then 2.8%. The vault's
  26 nights reach 1.7%.
- **Identity.** Of 1,316 commits, 1,315 carry one identity. Two carry `t <t@t>`: `fb81af0` and `a5a3e05`, both
  made in the poisoned window of 2026-10-22.
- **G4.** Over the same 68 nights the NEW rule fires once: 2026-07-28, the real `.env` (`8e81ea73`). OLD also
  fires on 2026-08-05. That hit, read without its value, is `FAKE_KEY = "…"` in `tests/test_vendor_http_client.py`,
  a fixture whose value contains "fake", so NEW's placeholder filter is right there. The measured false-alarm
  rate is 0 of 67 clean nights, against a literature precision of 46–75% (§3). The rule is narrower than a
  general scanner; its recall against an unseen format is NOT measured.
- **Real size.** The gate's `--real-copy` arm copied the live stores and both repositories into a temp directory
  on C: (never D:): **1,588 files, 887 MB, 26.8 s; drill 9.9 s, zero problems** (warm cache). The vendor cache
  is excluded.
- **The first push it would make.** 31 commits on the trunk (fast-forward), 270 on the vault.

## 6. Simulation — `scripts/mc_cl368_nightly_backup.py`

Invariants fixed before the first run. GREEN, 7 of 7, on the fixed seeds 20261023 and 368 and the fresh seed
4242. Each plant has a twin on the same path.

- **GUARD.** A secret, a `.env` file, a diverged remote carrying a secret (G2 **and** G4: prod-18's gap (b)
  closed), a net mass deletion, a poison-then-repair range, a stranger identity, `core.worktree`, a missing
  object, a re-pointed remote URL and an undeclared ref: each is refused. An ordinary change, a one-file deletion
  and a known identity each pass, push, and the remote head matches. OLD, prod-18's prototype ported verbatim,
  passes the poison-then-repair range, the stranger, the `.env` file, the missing object and the re-pointed URL.
- **REPLAY.** NEW refuses 2026-10-22 and OLD passes it. NEW's other refusals: 07-23 (the restructure, the one
  legitimate refusal in the repository's life) and 07-28 (the real secret).
- **COPY.**
  - Plants caught: a flipped byte and a deleted bundle (by the drill); a killed copy, which leaves only a
    `.partial` that `copies` never lists and `prune` clears; a full destination, refused before writing; a
    second run on one date, refused.
  - Twin: the healthy copy restores with zero problems.
  - Clean: no `.env`, cache or lock file is in any copy, and no torn row is copied.
- **RETAIN.** 1,500 worlds per policy per seed. Corruption onsets uniform; detection lags drawn from the
  estate's own record with lognormal jitter.
  - The lags: 0 (`fb81af0`), 3 (CL-103), 5 (the 2026-10-03 stash), 10 (the September data freeze) and 42 (CL-123's
    regime loops).
  - Recovered: keep-7 **52–53%**; keep-30 84–86%; GFS 7/4/6 **99.8–99.9%** holding 13.9 copies; keep-all 100%.
    With lags doubled: keep-7 32–33%, GFS 96%.
  - **n = 5 lags: small N, grade E.** The direction is robust to doubling; the level is not a measurement.
- **READ.** Each planted record reads its state. A secret refusal and a remote mismatch read RED.

**Does the simulation miss what the research covered?**
- Ransomware deleting the D: copy (CISA): not simulated. It is a stated limit: the push is the only off-site copy.
- Correlated corruption on one machine (Bairavasundaram): the drill re-hashes every byte. A fault that corrupts
  C: and D: identically is out of scope.
- Silent non-running (GitLab 2017): covered by READ (NEVER_RUN, STALE).

## 7. Break test before adopting

| Hazard | Finding |
|---|---|
| Reused holdout | The 20% was proposed a priori, then tested on the real history it had not seen. The replay is read-only and nothing was tuned on it: the threshold did not move. |
| Hindsight labels | The poison night is labelled by its own record (addendum 861: repaired `dd25f05`). The restructure night is counted as a false refusal, against the guard. |
| Small N | Retention lags n = 5, grade E, said so. The guard replay is 68 nights and 1,316 commits; one true poisoning is a sample of one. |
| Uncounted trials | The gate ran four times: path, module load, UTF-8 and window fixes, none touching an invariant. The window was widened from 2026-07-01 to the whole history; that ADDED a refusal (07-23) and still passed. |
| Cost | Nightly copy ~1 GB a day (887 MB measured); keep-7 is ~7 GB on a 7.3 TB volume. No money path. |
| A settled ruling it re-opens | Option (A) fixes keep 7, a monthly drill and the vault working tree. **Built as ruled.** GFS and a nightly drill are PROPOSED (R-CL368-1, -2), off by default. The per-commit and identity rules sit inside the ruled G5 ("poisoning") and change no ruled number. |
| An existing module it duplicates | Checked with `tools/capability_inventory.py --check backup`, `push` and `bundle`. None copies the estate. `evidence_snapshot` records D/E stores on a local branch and says it does not push; this module carries that branch inside the repository bundle and never pushes it. `repo_watch` fingerprints the live repository; this module reads git read-only and refuses rather than records. |

Nothing broke that could not be made honest. Nothing was dropped.

## 8. Reconciliation — code, vault, research

- **Code** (what runs): nothing backs up. `evidence_snapshot` declares *"WHAT IT DOES NOT DO. Push."*
- **Vault** (what was ruled):
  - **859 vs 863 on the evidence branch: a contradiction, R4(a).** Addendum 859 summarised the plan as *"push
    both repos and the evidence branch"*. 863 rules option (A): push *"only the repo trunk and the vault master"*,
    with *"an evidence-branch bundle"* on D:.
  - Why they disagree: 859 summarised `SPLIT-breaktest.md` §11, written before prod-18 found strings shaped like
    IBKR account numbers on the evidence branch (`SPLIT-backup-and-account.md` §1.2).
  - 863 is later, specific, and made on that evidence. **Built to 863**: the evidence branch is never pushed.
- **Research**: a single disk fails at a few percent a year, and copies on one machine fail together. It agrees
  with the vault that an off-site copy is owed. It adds that a same-machine copy is a convenience and that an
  unrestored backup is an assertion.
- **The row's figure.** CL-368's *"597 ahead"* was a stale cache (prod-18 F-2). Corrected in the fold.

## 9. Classification (drill step 6)

- **An external send:** the push. Ruled (863), and parked for Hussain's own act: the task, the deploy key and the
  first run are his. This build sends nothing.
- **A new number in a decision path:** the 20% and 26 h are the ruled proposal's (863 rules *"guards G1 to G5"*
  and *"no backup for 26 hours"*).
- **Money, a venue order, the universe, compliance, a §51 or §46.3 amendment, an append-only rewrite:** none.

## 10. Pre-mortem — "it failed in a month: why?"

1. **The task was never registered**, so nothing ran. The watcher grades nothing until the backup folder exists
   (R-CL368-3, the alerts-heartbeat precedent), so this one is caught only by the hand-off and `--status`. From
   registration on, a missing run reads NEVER_RUN, then STALE, AMBER, once a day.
2. **The push stalled on a prompt.** BatchMode SSH and `GIT_TERMINAL_PROMPT=0` make it fail instead, and the
   failure is recorded.
3. **A legitimate new identity** (a deploy bot) is refused once. A person names it with `extra_identities`;
   until then the copy still runs.
4. **D: filled up.** The free-space check refuses before writing, and retention keeps seven.
5. **A long path broke a copy** (MAX_PATH: hit once by this build's own tests). The real-size copy passed under
   `%TEMP%`, and `D:\AMOS-backup` is shorter.
6. **Ransomware or theft took the machine.** Only the push survives that, by design of (A). The stores never
   leave.

## 11. Rulings and provisionals

None raised. (A) is ruled.

Self-resolved, PROVISIONAL, researched and break-tested; each is OFF by default unless stated, so the ruled shape
runs:
- **R-CL368-1: grandfather-father-son retention, 7 daily + 4 weekly + 6 monthly, in place of the ruled
  keep-7.**
  - Evidence: RETAIN, 52% against 99.8% recovered at ~14 copies; ~6 GB more on D:.
  - The ruled keep-7 cannot recover the 42-day lag that already happened (CL-123).
  - Switch: `--keep-weekly 4 --keep-monthly 6`.
- **R-CL368-2: a nightly drill in place of the ruled monthly one.**
  - Evidence: the drill costs 9.9 s at real size.
  - GitLab 2017: an unrestored backup is the failure that goes unseen.
  - Switch: `--drill always`.
- **R-CL368-3 (IN FORCE): the watcher grades the backup only once it is installed.**
  - Installed means the folder that holds its record exists. `scripts/register_backup_task.ps1` creates it, and
    so does any run.
  - From then on: an absent record reads NEVER_RUN and a 26-hour gap reads STALE, both AMBER once a day; a secret
    refusal or a remote mismatch reads RED.
  - Before installation, nothing is graded. This is the alerts-heartbeat precedent (`adaptive_apex/health/watcher.py`:
    *"Absent file = the loop has never run here (nothing to grade)"*).
  - Break-tested against the alternative, alarming before installation: that fails
    `tests/test_health_watcher.py` `test_quiet_cycle_appends_nothing_but_heartbeat` on every planted estate. It
    would also file a nightly work order that no session can act on, because registration is Hussain's.
  - Residual: if the task is never registered, the watcher stays silent. The hand-off names it.

## 12. Limits, stated

- The D: copy shares the machine. Only the push is off-site, and the stores never go off-site (by design of (A)).
- GitLab's server-side protection (force and delete forbidden) is UNVERIFIED. It was measured only on a local
  bare remote with `denyNonFastForwards` and `denyDeletes`.
- The deploy key does not exist. Until it does, the push uses the user's own key.
- G4 is narrow: its recall against an unseen secret format is not measured.
- Cold-disk timings are unmeasured.
- The credentials in `8e81ea73` stay exposed (Hussain, *"leave it"*, 863).

**Agreement:** the three legs agree on the mechanism and its order. The A sources (disk failure rates,
correlated corruption) and our own record (four manual pushes in thirty days, none for the stores) agree that an
off-disk copy is owed. The simulation and the replay agree that the copy must be guarded before it publishes:
the one real poisoning in this repository's life passes the proposal's net-tree rule and is refused by the
per-commit and identity rules, at the cost of one legitimate refusal in 68 nights. **They disagree** on
retention. The ruled keep-7 recovers about half of the corruptions our own detection lags produce, where GFS
recovers nearly all. The ruling stands as built and the alternative goes to Hussain (R-CL368-1). They also
disagree on the D: copy's worth: CISA and Bairavasundaram rate a same-machine copy low; the restore drill shows
it is fast and complete. Both hold, and the push is the only copy that survives the machine.
