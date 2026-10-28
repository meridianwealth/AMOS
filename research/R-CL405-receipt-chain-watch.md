# R-CL405: who is told when the receipt chain would refuse its next append (F116, CL-405)

*Session adaptive-apex-oneclick-prod-7a, 2026-10-28. Gate
`scripts/mc_cl405_receipt_chain_watch.py`; pre-registration
`artifacts/mc_cl405_receipt_chain_watch/preregistration.md`, written and hashed
before any code (sha1 fe32f3ac, LF-normalised), with one dated amendment.*

## 1. Route (R4), and what station 1 restated

CL-405 says nothing alerts when the chain stops verifying, and suggests "an
alert rule raising on a non-VALID, non-EMPTY chain". Read on HEAD cf60a200:

1. **Our own record.** `tools/receipt_anchor.py status` on the live chain:
   anchor FIRST (21 rows, no mirror), verify VALID. No store records a refusal:
   the tester's backfill result is discarded (`scripts/loop_tester.py`, the
   `receipt_events.run(...)` call inside `except Exception: pass`), the executor
   writes `"receipt refused: ..."` into a run's detail
   (`adaptive_apex/runtime/command_executor.py` `_receipt`) and marks the run
   UNVERIFIED — correct, and seen only by whoever opens that run.
2. **The module's own docstring** (`adaptive_apex/reporting/receipts.py`): repair
   "stays an operator act"; nothing in it tells the operator.
3. **Who consumes the posture.** `reporting/l_emitter.py` `_learned`: a non-VALID
   chain gives `learned_gate([])`, an empty page (law 10). No module under
   `adaptive_apex/alerts`, `adaptive_apex/health` or `scripts/loop_*.py` reads
   the chain (searched: `chain_path`, `reporting.receipts`, `chain.jsonl`; the
   only hits are `closure_chain.jsonl` substrings and `release_authority.py`,
   which reads the release-acts chain). The row's ABSENCE claim holds.

**The row's suggested remedy does not survive the module as it now is.** CL-404
(addendum 927, `HEAL_POLICY = "heal"`) landed after CL-405 was logged. Since
then `append` first runs `_sync_anchor`, and the refusal set is no longer the
posture word:

* a chain that verifies **VALID** is refused when it has DIVERGED from its
  mirror, or when the mirror is missing and the newest evidence snapshot holds
  more rows;
* a chain that verifies **TORN** is *not* refused when its partial tail is a
  byte prefix of the mirror's row — the next append completes it.

So the condition worth paging is **"the next append would be refused"**. The
gate below measures how far the row's rule is from it (§4).

**Measured on our own stores, and routed (R4 step 5):** the live anchor reads
FIRST because no code with the heal has yet written the live chain —
`scripts/daemon_manager.py status` shows every standing loop, the alert loop
and the tester included, on release `r20261017-556c49d`, whose `receipts.py`
predates both CL-393's lock and CL-404's heal. Not a defect of the anchor;
it also bounds this fold (§6).

## 2. Gap (R3)

**Missing:** any reader that tells a person the chain has stopped taking
receipts, and why. **Today:** fill, lesson and drill receipts wait silently
(the backfill is idempotent, so they are taken after a repair), a run receipt
is lost for good (the run reads UNVERIFIED), the learned page is empty, and
nobody is told to repair it.

**What the mechanism does that a check would not require:** it reads the
append's own decision, so it pages on a VALID chain that refuses and stays
quiet on a broken chain that heals itself; it never writes (not the mirror,
not an event, not a lock file); it names the operator act for each cause; and
it puts the chain's word in the daily digest whether or not it refuses.

## 3. Sources, graded

| Grade | Source | What it says (verbatim, read from source) | Used for |
|---|---|---|---|
| A | NIST SP 800-53 Rev. 5, AU-5 and AU-9 (consensus standard; read from NIST's OSCAL catalogue) | AU-5: "Alert [personnel or roles] within [time period] in the event of an audit logging process failure"; AU-9b: "Alert [personnel or roles] upon detection of unauthorized access, modification, or deletion of audit information."; AU-5(1) warns at a storage percentage, before the failure | that an alert is the baseline response, and that a precondition may be alerted on |
| A | Crosby & Wallach 2009, USENIX Security, "Efficient data structures for tamper-evident logging" | "Tamper-evidence requires auditing. If the log is never examined, then tampering cannot be detected." | the gap: a verification nobody reads makes the log not tamper-evident |
| A | Schneier & Kelsey 1999, ACM TISSEC 2(2) (authors' preprint) | "this is a system to detect such manipulations after the fact"; detection is guaranteed only "assuming U eventually manages to communicate with T" | detection needs a reader that communicates |
| A | RFC 9162 (CT 2.0, IETF, Experimental) §8.2, §8.3 | "A monitor MUST at least inspect every new entry"; "The action taken by the auditor, if an audit fails, is not specified" | the checker is a separate duty; the action is ours to choose |
| A | Common Criteria Part 2 (v3.1 R5 FAU_STG.4, para 624, 626; FAU_ARP.1) — **argues the other way** | FAU_STG.4 allows "ignore audited events"; para 624: ignoring "provides better availability ... [and] will also permit actions to be performed without being recorded"; the "other actions" assignment may be "none" | refusing is a choice, not a law; this estate chose to refuse (`append`'s docstring: "a receipt on a broken chain would launder the break"), and an unannounced refusal is the worst of both |
| A | Cvach 2012, Biomed Instrum Technol 46(4); Sendelbach & Funk 2013, AACN Adv Crit Care 24(4) — abstracts only, bodies CITED AND NOT QUOTED — **argue the other way** | "alarm desensitization is ... related to a high false alarm rate, poor positive predictive value"; "72% to 99% of clinical alarms are false" | a page must be exact: zero false pages is an invariant (I1), not a target |
| B | Beyer et al. 2016, *Site Reliability Engineering* ch. 6 (Google, which sells cloud services) | "Every page should be actionable."; "only worry about very definite, very imminent causes" | the act per cause; the precondition, not a symptom, and no second page on the run receipts |
| C | Ewaschuk, "My Philosophy on Alerting" (essay) | "you want rules to know you're walking towards a cliff" | shaped nothing |

Full quotes and URLs: the session's research extraction (sources.md), summarised
here; each quote above was read from the downloaded text.

## 4. Simulation, and what it decided

`scripts/mc_cl405_receipt_chain_watch.py` builds a chain of 0-30 rows with the
REAL `append` (policy heal, its own mirror), applies one of sixteen hazards,
and asks the REAL `append` on a byte copy whether it would refuse — the
oracle. Three detectors read the original: D0 the row's rule, D2 the two
existing readers (`verify`, `anchor_posture`) composed, D1 `append_readiness`.

Measured (record `artifacts/mc_cl405_receipt_chain_watch/gate_seeds_20261028_405_7_1028405.json`):
four seeds x 1,000 worlds, three fixed and the fresh seed 1028405 (amendment 2).
The oracle refused 524, 508, 513 and 519 worlds.

| Arm | Disagreements with the real append (per seed) | Missed refusals (3 fixed seeds) | Pages on an append that is taken (3 fixed seeds) |
|---|---|---|---|
| D0 the row's rule | 320 / 326 / 307 / 307 | 770: diverge 183, snapshot-short 173, corrupt mirror 171, undecodable 158, CRLF 85 | 183: torn tails the mirror heals |
| D2 existing readers | 386 / 413 / 387 / 376 | 256: snapshot-short 173, undecodable 83 | 930: healable rewinds 183, mirror-ahead 182, partial mirror tail 199, chain deleted 182, torn tails 184 |
| D1 readiness | **0 / 0 / 0 / 0** | 0 | 0 |

I1-I5 hold on all four seeds. The five plants each turn their invariant RED
(3 seeds x 200 worlds each): verify-only and no-heal-credit on I1, writes on
I2, unstable-key on I4, swallow on I5.

**Decision (fixed in the pre-registration):** adopt D1 iff I1-I5 hold on every
fixed seed and neither simpler arm is exact. Neither is: D0 misses every
DIVERGED, snapshot-short, corrupt-mirror, undecodable and CRLF refusal and
pages on every self-healing torn tail; D2 adds `anchor_posture` and so pages on
every healable rewind, crash catch-up and partial mirror tail while still
missing snapshot-short refusals. **D1 adopted.**

**Found by running** (amendment 1): readiness first CREATED the chain's
`.rwlock` (I2, seed 7 world 29) — fixed in the code: it locks only where a lock
file exists. And the gate's I2 window first spanned the D2 arm, whose
`anchor_posture` makes the folder and the lock file; the window now spans the
proposal only. That existing reader's write is left as it is: a lock file
beside a store the module owns.

## 5. Rulings

**R-CL405-1, self-resolved, PROVISIONAL (IN FORCE, AWAITING PRESENTATION):
the tier is P1, not P0.** P0 in `alerts/rules.py` is reserved for trading
stopping (kill switch, stuck entry, daemon down). A refusing chain stops
evidence, not orders: fill, lesson and drill receipts are taken by the
idempotent backfill after the repair, the kill drill fails loudly in its own
run, and the one irreversible loss is a run receipt (the run reads UNVERIFIED,
stated on it). P1 honours quiet hours (23:00-08:00); P0 would wake the owner
for a repair that loses nothing overnight but those run receipts. Break test:
the gate's 3,000 worlds give no refusal whose consequence is a trade; the
executor's own record says what a refused run receipt costs. Alternative: P0
on LOCKED only (a held lock also blocks the backfill). Rejected: LOCKED stops
nothing that the other causes do not.

## 6. The other side, and the known limits

* **The alert is not live until a release carries it.** Every standing loop
  runs release `r20261017-556c49d`; adoption is Hussain's (F109). The same
  release writes the chain without CL-393's lock and CL-404's heal.
* **A race the reading cannot close:** readiness reads at one instant; a
  hazard after the poll is read at the next poll (60 s).
* **No lock file, no lock:** where the chain's lock file does not exist,
  readiness reads unlocked rather than create one (amendment 1); a first
  writer mid-write could read as a transient refusal for one poll.
* **A rewind with no mirror and no snapshot is not a refusal** and is not
  paged — CL-404's stated limit; the gate counts those worlds as ready because
  the append takes them.
* **The tester still discards the backfill's return.** Not changed: the alert
  reads the chain directly, which sees every writer's refusal, and a second
  page from the symptom is what the SRE source argues against.

**Agreement:** the three legs agree. The A sources say a verification nobody
reads is no evidence and that an alert is the baseline response; the measured
store shows nobody reads it today and that the posture word is no longer the
refusal condition; the simulation shows the posture rule (and its composed
neighbour) disagree with the real append in both directions while readiness
agrees on every world. The contrary sources set the bar the build is held to
(no false page) rather than arguing against building it.
