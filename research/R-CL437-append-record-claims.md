# R-CL437 — a claim on a proven append-only record

*Session adaptive-apex-oneclick-prod-18, 2026-10-28. Cluster F91-SESSION-ACCOUNTABILITY, row CL-437, logged through
the door by amos-assistant and inherited by this session; built on Hussain's "yes", relayed by amos-assistant.*

## 1. The gap, named before the build (R3)

`adaptive_apex/governance/fold_claims.py` gives the session that claims a file WHOLE an exclusive hold on it. A
peer's claim on any part of the file WAITS (`overlap`, read by `decide`), and a peer's commit of it is refused at the
route (`check_commit`: "is claimed WHOLE by ..."). Sessions claim `MILESTONE_LEDGER.md` whole because their addendum
goes into it. But the ledger lands only through `tools/safe_commit.py`, which runs `ledger_stage.prove_stageable` on
the exact bytes it commits (no HEAD line lost, no new duplicate heading, every travelling addendum's seams). It lands
through `git update-ref <new> <old>`, so a moved HEAD refuses. An exclusive claim adds no protection that the proof
and the compare-and-swap do not already give, and it serialises every session that has an addendum to land.

**What the system did in its absence:** a session holding the ledger made every other session's addendum wait.
CL-437's row names three ruling records delayed on 2026-10-28 (prod-e0's F35, prod-7a's F116 and prod-49's F02
claims).

## 2. Measurements on our own stores

- **The claims ledger (MEASURED, `data/governance/fold_claims/claims.jsonl`, 1,115 rows, 2026-10-09 to
  2026-10-28):** 32 claims named the ledger, from 7 distinct sessions. Of 130 recorded waits, 3 involved the ledger.
  In 2 of them, both on 2026-10-28, the ledger was the ONLY collision: removing it leaves no overlap and no alone
  holder. Example: row 1092, prod-c5 (F03) waiting on prod-49 (F02) for `MILESTONE_LEDGER.md` alone.
- **Commit refusals are not recorded:** the route prints them and keeps no row. The three delayed records come from
  the CL-437 row as amos-assistant reported them, and are not a measurement of mine. Stated as a gap (§6).

## 3. Sources, graded

| Grade | Source | What it says, and what it decides or shapes |
|---|---|---|
| A | git-update-ref documentation (`<newvalue> <oldvalue>`: the update happens only if the ref currently holds the old value) | **Decides** that the route's landing is a compare-and-swap. A ledger commit built on a HEAD that moved refuses, and a lock adds nothing to that |
| B | Kung and Robinson, "On Optimistic Methods for Concurrency Control", ACM TODS 6(2), 1981 | Validation at commit beats locking when conflicts are rare and validation is cheap. **Shapes** the choice: an addendum append conflicts with another session's only textually, and the stager's proof is the validation |
| B | The same paper, **contrary:** under high conflict, optimistic schemes pay in restarts | **Bounds** the change: when two sessions land at once, one gets MOVED and rebuilds its blob on the new HEAD (the known loop). A lock would have serialised that wait, not removed it |
| C | `ledger_stage.prove_stageable`'s own docstring and `tests/test_commit_route.py` (a ledger losing a HEAD line is refused and nothing lands) | The proof the exemption relies on, already pinned on the route |
| E | Chosen a priori | The exemption is a CLASS of files the route proves, never a filename: a record joins only with its proof wired, so an unproven append-only file (`STRATEGY_HISTORY.md`) keeps the exclusive claim |

## 4. Reconciling code, vault and research

- **Code:** the ledger's proof runs in `tools/safe_commit.py` `ledger_reasons` on every ledger path, whether from a
  blob or from the working tree.
- **Vault:** the CL-437 row names `check_commit`'s WHOLE refusal as the owner.
- **Research:** the validate-at-commit reading.

The row names only the commit refusal. The measurement (§2) shows the same claim also made a claim WAIT, so the build
covers both. Nothing disagrees.

## 5. The design, its break test and its simulation

- `PROVEN_APPEND_RECORDS` (path → the proof that protects it) and `proven_append_record`. A member's units are
  dropped from both sides of `overlap`, and `check_commit` returns no refusal for a member once a session is named.
  A claim on a member is still written, so who said they were editing it stays on the record.
- **Plants (`tests/test_cl437_append_record_claims.py`):** today's three refusals as worlds, where a peer holds the
  ledger whole and the session's claim is granted and its commit passes. Twins: a code file claimed whole still
  WAITS and REFUSES, and so does `STRATEGY_HISTORY.md`. End to end in a throwaway repository through
  `tools/safe_commit.py`: my blob of my lines lands under a peer's whole ledger claim; a ledger losing a HEAD line is
  still refused; a code file a peer claimed whole is still refused. A class test holds every member to a proof that
  exists and that the route runs.
- **Simulation:** 300 seeded worlds of four sessions claiming random unit sets over the ledger, a code file's
  functions and whole files. Every claim decision equals the old rule with the ledger removed, the ledger never
  refuses, and every whole-claimed non-member still refuses (4,800 commit checks).
- **Break test** (six plants, each RED, source restored byte-identical):

  | plant | result |
  |---|---|
  | the old code (no exemption anywhere) | 8 failed |
  | claim-time skip dropped | 4 failed |
  | commit-time exemption dropped | 5 failed |
  | every whole claim exempted | 4 failed |
  | membership by suffix | 4 failed |
  | exemption ahead of the session check | 1 failed |

  The first plant was written wrong at first: it left the filter on the holder's side, so the claim-time exemption
  survived and only 4 failed. It was re-planted as the real pre-fix code.

## 6. Known gaps

- Commit refusals leave no record, so how often the old rule refused a ledger commit is not measured.
- Two sessions landing at once still collide at the compare-and-swap. One reads MOVED and rebuilds on the new HEAD.
  That is the optimistic cost (§3), and it is unchanged.
- A session that commits the ledger outside `tools/safe_commit.py` gets no proof. That was true before, and the
  nightly's `HC.governance.commit_route` names such a commit.

**Agreement:** the three legs agree. The graded A source shows the landing is already a compare-and-swap. The B
source says validation at commit beats a lock when conflicts are rare and validation is cheap. The measurement shows
the ledger lock causing real waits with no collision of its own, 2 of 3 ledger waits. The simulation shows the change
removes exactly the ledger's collisions and nothing else. The contrary B leg bounds the gain: simultaneous landings
still retry.
