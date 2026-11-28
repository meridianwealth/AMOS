# R-CL363 — one register index per door call

*F27 FAULT-INTAKE, fault CL-363. Session adaptive-apex-oneclick-prod-49,
2026-10-23. Handed by Hussain in session.*

## 1. The gap (R3, named before the build)

**Missing:** a way for a view that walks many clusters to read the register
ONCE. `tools/fold_clusters.py` `row_modules` called
`id_registry.build_index()` itself, every call, and `surfaces`, `claim_units`,
`conflicts`, `waves`, `build_waves`, `ruling_blocked` and `--hot` all walk the
cluster map through it.

**What the system does today in its absence:** one door proposal
(`fault_intake.propose_clusters`) parses the whole live register once per
cluster — **101 parses** on 2026-10-23 — and `tools/log_fault.py` `run`
computed the proposals **twice** (once to validate, again to print), so one
door call made **202** parses. An open-only surface made **two** per cluster,
because `row_modules(open_only=True)` called `open_in`, which called
`open_rows`, which built the index again.

**What the mechanism does that the check does not require:** the check is a
120 s wait in `tests/test_fault_intake.py`. The build also (a) makes every
cluster view's cost independent of the map's size, not only the door's;
(b) scores every cluster in one answer against ONE snapshot of the register,
where before a write landing mid-walk could score early clusters on the old
register and late ones on the new; (c) proposes once per door call, so what
the door validated is what it printed. None of the three is needed to pass a
120 s timeout on today's register.

**Not changed:** the test, its 120 s, its six processes, or any criterion.
Issuance is untouched: the id is still read from the log's own bytes inside
the door's lock (`log_fault.run`: `text = originals[vault].decode("utf-8")`,
`n = FI.next_id(text)`), never from the proposal's index.

## 2. Station 1 — the row's figures, re-measured

| Row says | Measured 2026-10-23 | How |
|---|---|---|
| build_index 0.31 s clean | 0.317 s (S0), 0.455 s under a running suite | `scripts/mc_cl363_door_index.py` cost leg; scratch timer |
| 1.41 s re-rendered | 1.404 s (S3) — 4.4x | same, S3 = F46's Obsidian render of the fault-log table |
| one parse per cluster | 101 per proposal, 202 per door call (two proposals) | counted reads; `log_fault.run` lines at HEAD 2bc3a442 |
| (not in the row) | 303 reads for every cluster's surface both ways (101 + 2x101 open-only) | gate equivalence leg, old route |
| six doors time out at 120 s on S3 | derived: 202 x 1.404 s = 284 s per door before contention | the row's own observation (prod-8a, 3 of 3) stands as the observed before |

The row's figures held. Its scope was narrower than the defect: the
open-only double read and the double proposal in `log_fault.run` are not in
the row, and both were found by reading the code at station 1.

## 3. Sources, graded

| Grade | Source | What it says, quoted where read | What it decides |
|---|---|---|---|
| A | Berenson, Bernstein, Gray, Melton, O'Neil, O'Neil, "A Critique of ANSI SQL Isolation Levels", Proc. ACM SIGMOD 1995, pp. 1-10 (arXiv cs/0701157, read from the PDF) | A5A Read Skew: *"Suppose transaction T1 reads x, and then a second transaction T2 updates x and y to new values and commits. If now T1 reads y, it may see an inconsistent state, and therefore produce an inconsistent state as output."* History *"r1[x]...w2[x]...w2[y]...c2...r1[y]"*. Table 4: READ COMMITTED permits it. | The old per-cluster read IS this history: cluster 1's surface read from register version x, cluster 101's from a later version. One index per walk precludes it for the walk. |
| B | The git project, `Documentation/technical/racy-git.txt` (git-scm.com/docs/racy-git), practitioner documentation, selling nothing | *"If the modification that follows it happens very fast so that the file's st_mtime timestamp does not change ... Git can incorrectly think files in the working tree are unmodified even though they actually are."* And: the kernel fix *"only fixes the issue for file systems with exactly 1 ns or 1 s resolution. Other file systems are still broken in current Linux kernels (e.g. CEPH, CIFS, NTFS, UDF)"* | Rejects design D2 (an mtime-keyed cache inside `build_index`): this tree is on NTFS, and the register is written by Obsidian, the door and session apply scripts. |
| B | the same document, ARGUING THE OTHER WAY | git keeps its stat cache and makes it safe: when an entry is racily clean *"it also compares the contents with the object registered in the index entry"* | A cache CAN be made honest. Its safeguard is a content re-read — the parse this build removes — so for a 0.3 s parse the honest cache costs what it saves. Shaped D2's rejection; did not decide it. |
| — | Aho, Lam, Sethi, Ullman, *Compilers*, 2nd ed., §9.5 (loop-invariant code motion) | CITED AND NOT QUOTED | shapes nothing |

**Against the build, from the A source itself:** snapshot isolation
*"avoids the ANSI SQL phenomena, but is not serializable"* (Berenson et al.,
§1), and the reason is stated in §4: *"Snapshot Isolation is non-serializable
because a transaction's Reads come at one instant and the Writes at
another."* That is the door's shape exactly: the proposal reads at one
instant and the row is written at another, and one snapshot still permits
write skew. Here that would mean two doors proposing from one register and
both writing. It cannot land a wrong id, because issuance is serialized by
`door_lock` and reads fresh inside it; the gate's I4 and P3 measure exactly
that.

## 4. Reconciliation — code, vault, research

- **Code** (`id_registry.build_index` docstring): *"Determinism: the only
  input is the files' content. No clock is read and nothing is cached."* A
  cache inside `build_index` breaks a stated contract; an index HANDED by the
  caller, or held for exactly one view's block and dropped at its end, does
  not. The idiom already exists: `fault_intake.audit_existing(index=None)`.
- **Vault** (fault row CL-363, cluster note in `tools/fold_clusters.py`): the
  door is the ONLY way to log a fault, and HC-39d keeps the proposal a
  NARROWING a person decides. Nothing in the vault asks the proposal to be
  fresher than the moment the session reads it.
- **Research**: read skew (A) says one snapshot per answer is the correct
  read; racy-git (B) says a timestamp cache is wrong on this file system.

They agree. The only apparent disagreement — the code's "nothing is cached"
against a fix that reads once and reuses — dissolves on reading the scope:
`build_index` still caches nothing; the caller holds one value for one walk.

## 5. Designs considered

| Design | Verdict | Why |
|---|---|---|
| D1 an explicit `index` threaded through `row_modules`, `surfaces`, `claim_units`, `open_rows`, `done_keys`; each view reads one; the door proposes once | built first, GREEN on the gate (record `run_2026-10-23.json`, kept), then **WITHDRAWN** | it changed the CALL SHAPE of `open_rows()` and `row_modules(c, open_only)`, which `tests/test_wave_claims.py` and `tests/test_cluster_intake_rules.py` stub as seams (`monkeypatch.setattr(FC, "open_rows", lambda: set(live))`): five reds in `test_wave_claims.py`, found by session prod-2f. The gate could not see it, because it never stubs a seam |
| D1' a LAZY, SCOPED one-read context (`fold_clusters.one_read`, a `contextvars.ContextVar`): every `build_index` inside one view returns the first read; the seams keep their HEAD call shapes; an explicit `index` stays available; the door proposes once | **ADOPTED** | equivalent answers (I1), cost independent of the map (I2), one snapshot (I5); the index lives for one block and no longer, so `build_index` still caches nothing, and a view whose seams are stubbed reads nothing, as at HEAD |
| D2 an mtime-keyed cache inside `build_index` | rejected | racy-git (B) on NTFS; breaks `build_index`'s own contract; a test that writes the register mid-test would read a stale index |
| D3 raise the test's 120 s | refused | R3: nothing about the check may change to accommodate a build |
| D4 propose only from clusters with OPEN rows | rejected | changes the answer (PROPOSER_MEASURED was measured on the whole map), which is a re-measurement of the proposer, not a repair of its cost |

## 6. Pre-registration (E), fixed before the gate's first run

Adopt D1 only if all of I1–I5 hold and all of P1–P4 turn RED
(the `--cl363` section of `scripts/mc_fault_intake.py` carries the full text):
I1 identical surfaces and proposals to the pre-fold route on S0 and S3 for
every live fault row's Where cell; I2 one register read per proposal, still
one with the map doubled, at most one per door dry run; I3 six concurrent
doors succeed inside the unchanged 120 s on S3; I4 a row another door writes
between proposal and lock is seen; I5 the old route can mix two snapshots
and the built route cannot.

## 7. The measurement (simulation leg)

`scripts/mc_fault_intake.py --cl363`, record under
`artifacts/mc_cl363_door_index/`. The legs live in F27's existing gate, not a
file of their own: `tests/test_fault_intake.py`
`test_nothing_unattended_can_call_the_door` (HC-39d) admits the door's gate by
that file's name, and its docstring permits *"its own gate on tmp copies"*. A
second gate file was named as an offender (found by prod-2f); widening the
check's exemption would be changing a check to accommodate a build, which R3
forbids.

## 8. The break-test checklist

| Hazard | Applies? |
|---|---|
| reused holdout | no — no statistic is fitted; the equivalence leg replays every live row, there is no selection |
| hindsight labels | no — the reference answer is the pre-fold code pinned at 2bc3a442, not a label |
| small N per cell | the equivalence N is 362 Where cells x 2 registers x 3 surface kinds; the concurrency leg is 6 processes, the test's own N |
| uncounted trials | the gate's own defects found by running it are §9, counted |
| cost differences | none — no money path is touched |
| a settled ruling re-opened | HC-39d (the checker proposes, a person decides) — kept: the proposal is unchanged in content |
| an existing module duplicated | no — the index is `id_registry`'s own; `audit_existing(index=None)` is the precedent copied |

## 9. Defects in the gate, found by running it

1. The first run crashed before any leg: a pinned module executed without a
   `sys.modules` entry cannot define a dataclass.
2. The second run read P3 RED for the wrong reason: the healthy draft was
   copied from `scripts/mc_fault_intake.py`, which predates the owner-module
   rule (commit 6cfdbd56, 2026-10-08), so EVERY door refused the draft — and
   a plant that a refusal satisfies proves nothing. P3 now reads RED only on
   a duplicate id or the door's refusal of a taken id. The stale draft in
   F27's own gate is logged through the door as its own fault.
3. The third run pointed the door's WRITE target at the re-rendered log as
   well as the proposal's register; the door refused, correctly, by F46's
   design. The row's scenario is a clean log written and a re-rendered
   register proposed from, which is what the test's pinned copy gives.
4. Not the gate's but the BUILD's, and the gate could not have found it: D1
   broke two stubbed seams (§5). Found by a peer reading the suite. The
   transferable lesson is the handover's own: a check that reads your
   artefact — here, tests that stub your functions — is part of its contract.
   The plants were repointed at the defect D1' could actually have (`_index`
   ignoring the scope) and re-run.
5. The fourth run's doors all refused with *"CL-367 already has a
   FAULT_CLASS entry"*: a peer's door call had written its classes into the
   live `benchmark.py` before its vault rows (repo side first, by protocol),
   and the gate copied the two at different moments. The estate COPY now
   drops classes for ids its own log copy has not issued, and the record
   lists which (`classes_ahead_dropped_from_the_copy`). The same transient is
   why the six door tests in `tests/test_fault_intake.py` were red at the
   baseline: their log copy is the ratchet pin, older than three classes.

## 10. Limits

- The proposal reads the RESOLVED vault (`build_index()`), not the log path a
  caller hands the door; in the tests the write goes to a pinned copy while
  the proposal reads the live register. By design and unchanged.
- One index is one snapshot for one answer; a register written between the
  proposal and the session's reading of it is not re-proposed. The proposal
  is advice and the id is issued under the lock.

**Agreement:** the three legs agree. The A source names the old route's
read-skew history and the gate reproduces it on real registers (I5); the B
source rules out the cache that would have been the obvious alternative on
this file system; the measured equivalence over every live row (I1) shows the
built route changes no answer, only its cost and its snapshot.
