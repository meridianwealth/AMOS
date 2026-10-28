# R-CL404: the receipt chain is a live store, and what keeps it from being rewound (F58, CL-404)

Session adaptive-apex-oneclick-prod-2f, 2026-10-27. Cluster F58-TRACKED-LIVE-STORES, its last open row. Pre-registration
and its four amendments: `artifacts/mc_cl404_receipt_chain_anchor/preregistration.md`. Gate:
`scripts/mc_cl404_receipt_chain_anchor.py`. Tests: `tests/test_cl404_receipt_chain_store.py`.

## 1. Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/live_stores.py` `FIXTURE_DIRS` holds `"receipts"`, so
`census_class("data/receipts/chain.jsonl")` reads `F-FIXTURE` and the chain stays tracked. Its writers append.

- **Step 1, our own data.** `git ls-files data/receipts` lists the chain. HEAD's copy holds 10 rows and the tree's
  18. The chain's git history has five commits, two of them `fb81af0` (the CL-358 "base" commit, 15 rows) and its
  repair `dd25f057` (back to 10). The nightly `ARCH.live_store_drift` has read AMBER on
  `tracked_written 1: data/receipts/chain.jsonl` on 2026-10-25, 26 and 27, so detection worked. Nothing acted on it.
- **Step 2, the docstring.** `live_stores.py`: "A file NO rule claims is U-UNCLASSIFIED ... a new store is
  classified by a person reading its writer, once." The chain was claimed by a DIRECTORY rule, not read from its
  writer.
- **Step 4, the consumers.** Three writers append through `adaptive_apex/reporting/receipts.py`:
  `scripts/receipt_events.py` (the tester loop's backfill, which DEDUPES from the chain through `append_once`),
  `adaptive_apex/runtime/command_executor.py` (run receipts) and `scripts/run_kill_drill.py`. The chain is read by
  `adaptive_apex/reporting/l_emitter.py`. Receipt ids are cited in `data/runs/runs.jsonl` (2) and
  `data/health/adversarial_runs.jsonl` (1).
- **Clause (a), twice.** The census and the writers disagree, which is the row. And
  `adaptive_apex/health/loop_stages.py` `EXCLUDED_DATA_DIRS` holds `receipts` as "not ledgers any loop fills".
  That is the same misreading in a second reader, logged as CL-414 (F117), not folded here.

## 2. Gap (R3), and what a rewind actually costs

**Missing:** the chain's ruled class, and anything that sees a rewound chain. **Today:** it is tracked, so a checkout,
reset or restore of an older tree rewinds it silently, and a session that stages it carries loop rows. Worse, a rewound
chain still verifies. `receipts.verify` walks from GENESIS, so every prefix of a valid chain reads VALID.

Measured on the live chain (scratchpad `cl404/rewind_measure.py`): truncate a copy to k rows, then run the REAL
backfill on copies of the live event stores.
- **A rewind to 10 rows or more** heals by deterministic replay: identical hashes.
- **A rewind to 9 rows or fewer** (any tree from before 2026-10-08, or a deleted file) loses both `run` receipts for
  good, changes 11 receipt ids, and leaves 3 cited ids dangling.
- **The posture before the backfill** was VALID at every k ≥ 1.

What the build does that the check does not require (R3):
1. **The fixture walk.** `live_stores.on_disk` pruned every fixture directory, so a reclassified chain would still
   have been absent from the snapshot worklist, the ignore block and the `lost` record. It now walks a fixture
   directory that holds a store read after the census.
2. **The anchor.** An out-of-tree mirror of the chain under git's common directory, kept under the chain's own lock.
   Through `HEAL_POLICY` it can heal a strict byte prefix and refuse a divergence. It ships switched off (§4).
3. **The backfill's refusal is returned in words** instead of being raised into the tester's bare `except`.

## 3. Sources, graded

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Schneier & Kelsey 1999, *ACM TISSEC* 2(2), "Secure audit logs to support computer forensics" | "no cryptographic method can be used to actually prevent the deletion of log entries ... [only] guarantee detection of such deletion, and that is assuming U eventually manages to communicate with T"; without the abnormal-shutdown record "an attacker can silently truncate the log" | truncation is seen only against a commitment held elsewhere |
| A | Crosby & Wallach 2009, *USENIX Security*, "Efficient data structures for tamper-evident logging" | "Tamper-evidence requires auditing. If the log is never examined, then tampering cannot be detected"; rollback and forks are caught against commitments auditors hold; "at least one auditor is assumed to be incorruptible" | the mirror as a cached prior commitment; the audit window (H1) |
| A | RFC 9162 (Certificate Transparency 2.0, obsoletes RFC 6962) §2.1.4, §8.2, §11.3 | the monitor fetches "a consistency proof for the new STH with the previous STH"; split views need gossip, "not defined here" | the mirror plays the remembered previous head; one head does not stop split views |
| A | Ma & Tsudik 2008, DBSec, "A new approach to secure logging" | "truncation attack - ... the attacker deletes a contiguous subset of tail-end log entries"; a hash chain element "only protects data records generated before time i" | the definition the gate plants |
| A | Parno, Lorch, Douceur, Mickens & McCune 2011, *IEEE S&P*, "Memoir" (TLA+-proved) | a rollback serves "an old state snapshot [that] is internally consistent and cryptographically sound"; a crash between the counter's step and the state's write leaves the module refusing for ever | the crash hazard; the write ORDER (amendment 3); why "refuse" wedges |
| A | Matetic et al. 2017, *USENIX Security*, "ROTE" | "A single platform cannot efficiently prevent rollback"; integrity falls only if every participant is reset | the stated limit: a same-account actor rewinds chain and mirror together |
| A | git documentation (git-checkout, git-clean, git-stash, githooks), git 2.53 | "Silently overwrite ignored files when switching branches. This is the default behavior"; `stash --all` cleans ignored files; post-checkout "cannot affect the outcome"; no hook for reset, clean or stash | why untracking alone does not protect the chain, and why no design passes H1 |
| A | DVC data-versioning documentation (vendor: Iterative) | data in `.gitignore`, hashed metafiles in git | supports the shape: the store out of the tree, its history as hashed snapshots |
| C | Willison 2020, "Git scraping" (sells Datasette Cloud); Hammant 2018, "Better practices for audits" | **argue the other way**: git's checksummed history is the record for changing data | the strongest counter-point (§6), not leaned on |

Full quotes and URLs: scratchpad `cl404_literature.md`.

**Reconciliation, not ranking.** The code shows a chain whose own check cannot see a rewind. The vault shows a ruling
(CL-167, 2026-10-12) that put every live record outside git with snapshot history, and a census that missed this one
because it sat in a fixture-named directory. The literature agrees that a hash chain held by one party cannot see its
own truncation. It also agrees that the remedy is a commitment kept where the truncating operation does not reach.
For an accident, that is git's common directory. For an adversary, it is off the machine. All three agree. Where they
add to each other: the literature supplies the write-order hazard (Memoir), which no estate record named, and the
code supplies the fact that the backfill re-receipts under new ids, which no paper could.

## 4. Simulation, and what it decided

`scripts/mc_cl404_receipt_chain_anchor.py` drives the REAL `receipts` module and the REAL backfill through paired
worlds: 120 steps, events, direct `run` and `drill` receipts that are cited, old-tree checkouts, `clean -x`, resets,
session commits, writer crashes, and a divergence plant in the odd worlds. Arms: T (tracked, today), U (the ruled
route only), R (anchor refuses), H (anchor heals). Three fixed seeds × 200 worlds, plus three fresh seeds for the
redesign.

| Run (record) | H1 even worlds failing | H2 | H3 | H4 | H5 | H downtime below R |
|---|---|---|---|---|---|---|
| 1, chain written first (`gate_seeds_20261027_404_7.json`) | 24 of 300 | ok | ok | ok | ok | 599 of 600, p = 4.8e-181 |
| 2, mirror first, fresh seeds (`gate_seeds_20261028_4041_77.json`) | 28 of 300 | ok | ok | ok | ok | 600 of 600, p = 2.4e-181 |
| 2, fixed seeds re-run (`gate_seeds_20261027_404_7_r2.json`) | 24 of 300 | ok | ok | ok | ok | 600 of 600 |

Per arm, run 2 fresh seeds (even worlds for dangling; all worlds for the rest):

| Arm | worlds with a cited receipt dangling | refused steps | false refusals | session commits carrying loop rows |
|---|---|---|---|---|
| T tracked | 299 of 300 | 0 | 0 | 2,389 |
| U untracked only | 300 of 300 | 0 | 0 | 0 |
| R refuse | 184 of 300 | 63,293 | **5,264** | 0 |
| H heal | 28 of 300 | 4,095 (divergence worlds, by design) | 0 | 0 |

All five plants fired on both designs: `no-anchor` (H1, 20 worlds), `heal-overwrites` (H4, 20), `auto-accept` (H1,
20), `refuse-everything` (H3, 4 to 5), `skip-fixture-walk` (the walk misses the chain).

**What failed, and why, found by RUNNING it.**
1. **Run 1.** A writer killed between the chain's fsync and the mirror's left a row the mirror lacked, and a rewind
   healed it away. Redesign (amendment 3, pre-registered before coding): the mirror is written first.
2. **Run 2 still failed H1.** A trace (`run_world(..., trace=[])`, seed 20261028, world 6) shows every cited receipt
   missing at a step's end was back at the next step's end. The failures are rewinds on a world's LAST step, read from
   the raw disk before any append could sync. H1 reads "not on the final chain". No local design passes that without
   a git hook that does not exist. Crosby & Wallach's sentence is the reason: tampering is seen only when the log is
   examined.
3. **R under the mirror-first order wedges on a crash:** 5,264 refusals of chains that had lost nothing. This is
   Memoir's wedge, reproduced.

**Amendment 4's descriptive measures (post-hoc, deciding nothing)** come from records
`gate_seeds_20261028_4041_77_a4.json` and `gate_seeds_20261027_404_7_a4.json`, 600 even worlds in all. H1 failed
again as written (28 and 24 worlds).

| Arm | worlds with a cited receipt LOST FOR GOOD (on neither chain nor mirror) | receipts lost for good | worlds still dangling AFTER ONE MORE SYNC |
|---|---|---|---|
| T tracked | 598 of 600 | 5,455 | 598 |
| U untracked only | 600 of 600 | 6,790 | 600 |
| R refuse | 0 | 0 | 358 (it refuses, so nothing heals) |
| H heal | **0** | **0** | **0** |

The hazard rates were chosen a priori to be extreme: 4% a step for each of checkout, clean and reset, against a
standing rule (CL-167) that forbids all three in this tree. So "every world" measures the arms under stress, not the
estate's real rate. The real rate is how often a session breaks the standing rule. It has happened at least twice:
`fb81af0` (CL-358) and the `dd25f057` repair, which rewound HEAD's copy from 15 rows to 10.

**D1 applied as written: H is NOT adopted.** The fold ships U, the ruled route, with the anchor built and
`HEAL_POLICY = "off"`. H1's specification is raised as a question, never changed in this act (R3). Turning the heal
on is ruling R-CL404-2 (§5).

U is not safer than T on dangling receipts (300 of 300 against 299 of 300). Untracking moves the hazard from "a
tracked file rewound" to "an ignored file deleted or overwritten", exactly as git's documentation says. What U adds:
no session commit carries loop rows (2,389 to 0), `safe_commit` refuses the chain, and the chain gets snapshot history
and the `lost` record. Untracking alone does not protect the chain from a rewind. The anchor does.

## 5. Rulings

- **R-CL404-1 (self-resolved, PROVISIONAL).** The chain is class D, not F: it leaves git, is ignored, and keeps its
  history on the evidence branch. It is read from its writers in `AFTER_CENSUS`, exactly as R-CL237-1 read
  `ask_plants` (ratified 2026-10-15, addendum 715). The CL-167 ruling's own words decide it: "the live record files
  stop being tracked by git". D rather than E because the backfill dedupes from it. **Break test:** the agreement test
  between the census and the census script is untouched (`census_class` still reads F). The gate's T and U arms
  measure what the class change does and does not buy (§4). Every rewind depth was measured on the live chain (§2).
  The class's disposition is identical for D and E, so the D/E choice moves no file.
- **R-CL404-2 (a RULING for Hussain, recommended YES, not self-resolved).** Set `HEAL_POLICY = "heal"`.
  - **For:** 0 false refusals and 0 invented rows in 1,800 heal worlds. A divergence was refused, never healed over,
    in every divergence world. Downtime was below "refuse" in 1,799 of 1,800 paired worlds. Every receipt the gate saw
    missing came back at the next sync. In amendment 4's 600 even worlds, 0 receipts were lost for good and 0 were
    still dangling after one more sync. Under the shipped "off", every world lost receipts for good (6,790).
  - **Against:** H1 as pre-registered fails. Between a rewind and the next append, a reader of the raw chain sees it
    short, and that window is bounded only by the next append (the tester cycle). The heal writes onto the live
    chain, while the evidence snapshot's restore deliberately writes beside it. The heal writes only bytes the module
    wrote, and only onto a strict prefix.
  - **The question raised with it:** whether H1 should read "after the next sync". That is a §46.3-style repair of
    the check, which is never taken in the same act as the build.

## 6. The other side, and the known limits

The strongest argument against untracking is git's own: a committed state survives working-tree destruction. An
ignored file that `clean -x` removes is gone. The answer is the evidence branch, which holds the chain only to its
newest snapshot. So rows since then have detection, through `drift`'s `lost` and `behind_snapshot` and the anchor
when on, but no recovery unless the anchor is on.

Limits, each stated rather than solved:
- A same-account actor can rewind chain and mirror together (ROTE).
- One mirror does not stop split views (RFC 9162 §11.3).
- An unkeyed chain can be recomputed, so the mirror pins a position, not an author (Ma & Tsudik).
- A missing mirror falls back to the newest evidence snapshot as its second witness. Below the snapshot's row count
  it refuses (the literature's E3). Above it, nothing can tell a rewind from a fresh start.

**Agreement:** the three legs agree on the mechanism and on the limit.
- The literature (A-graded, every source) says a one-party hash chain cannot see its own truncation without an outside
  commitment, and that the window before the next audit cannot be closed locally.
- Our own measurement on the live chain shows the truncation reading VALID and the cited receipts it costs.
- The simulation confirms the heal closes the loss and refuses the divergence. It also shows the pre-registered H1 is
  the one property no local design can meet.

The legs disagree on nothing. The simulation adds Memoir's write-order hazard as a measured fact about this code:
24 of 300 worlds under the chain-first order.

## 7. The ruling, and the re-run as shipped (dated 2026-10-28)

R-CL404-2 was RULED by Hussain on 2026-10-28, "yes" (ledger addendum 927): `HEAL_POLICY` is "heal". The fold had
shipped "off" by D1, as §4 records; nothing above is struck, because it was true of what was built and why.

The gate was re-run on the fixed seeds (20261027, 404, 7) after the flip, record
`artifacts/mc_cl404_receipt_chain_anchor/gate_seeds_20261027_404_7_r927.json`. The record now carries
`shipped_policy`, read from the module and not from the gate's arm table: "heal", arm H.
- H arm (600 worlds): 0 receipts lost for good, 0 invented, 0 false refusals, 0 cited receipts dangling after the
  next sync. H2 to H5 hold.
- H1 is RED on 24 of 300 even worlds, as in amendment 4. Every failure is a last-step rewind read before an append.
  H1's wording is unchanged by the ruling. Whether it should read "after the next sync" is a separate §46.3-style
  repair, not taken in this act.
- Off (U) lost 3,371 receipts for good in 300 of 300 even worlds. Tracked (T) lost 2,702 in 299.
- The four arms' figures are identical to amendment 4's record on the same seeds, as a deterministic harness should
  give.
- All five plants still fire.

The live chain read FIRST under the new policy: 20 rows, no mirror yet. Its first anchored append takes the mirror,
and that happens only when a release holding this commit is adopted (F109, Hussain's act).

**Agreement:** unchanged from §6. The ruling acts on the measured record, and the re-run reproduces that record
exactly.
