# CL-1352, CL-1353, CL-1378: the two heartbeats the estate watches its watchers by, read wrongly

Cluster F20-HEALTH-ESTATE. Session A10, worktree wt-A10, 2026-12-10. Three engineering rows (no ruling cell
set) on one mechanism: how a watcher's heartbeat file is WRITTEN and READ. A fourth defect, found while
measuring CL-1265 (`research/R-CL1265-1-out-of-band-route-four-steps.md` section 1.3), sits on the same
reads and is built here: protocol item O1.1 can never pass.

## Route (R4, with file and quote)

- **CL-1352**, `adaptive_apex/health/watcher.py` `run_cycle`: *"ahb = _read_json(os.path.join(root,
  "data/alerts/heartbeat.json"))"* then *"if ahb is not None:"* around BOTH the 30-minute notifier check and
  the 09:00 digest check; `_read_json` *"except (OSError, json.JSONDecodeError, UnicodeDecodeError): return
  None"*. The docstring's own scope: *"Absent file = the loop has never run here (nothing to grade)."* That
  scope is right for a fresh root and wrong for a root where the notifier HAS run (its outbox exists): there
  an absent or torn file is a finding. A JSON value that is not an object (a list, a number) reaches
  `ahb.get(...)` and raises AttributeError out of the cycle: worse than silence.
- **CL-1353**, `scripts/run_health_checker.py` `main`: *"# THE ONE CLOCK READ, at the edge. now =
  time.time()"*, and at step 7: *"hb_age_min = (now - float(hb.get("last_cycle_epoch", 0))) / 60.0"*. The
  file is read an hour or more after `now`, while the watcher keeps rewriting it.
- **CL-1378**, the same lines: *"with open(hb_path, encoding="utf-8") as fh: hb = _json.load(fh)"*, no try,
  at the top level of `main()`; and the writer, `scripts/run_health_watcher.py`: *"with
  open(os.path.join("data/health", HEARTBEAT_BASENAME), "w", encoding="utf-8") as fh: json.dump(heartbeat,
  fh)"*, a truncating write with no temp and no replace. The watcher's own alarm state
  (`WatcherState.persist`, same file) is written the same way.
- **O1.1**, `config/protocol_reference.yaml`: *"exercise: receipt: WATCH.alerts_notifier passed_when:
  [GREEN]"*, while `scripts/run_health_watcher.py` says *"Quiet cycles append nothing to the ledger"*.

Steps 2 and 3 answer each claim and none is explained away: the docstrings state what the code does, and the
code does something else at the boundary each row names. Clause (b): nothing on the record says these were
intended.

## Differential

- **H1, the age is negative because the clocks disagree** (the watcher on one clock, the nightly on another).
  Predicts negative ages of a stable size. **H2, the age is negative because `now` was read at the start.**
  Predicts negative ages that grow with the time the nightly takes to reach step 7 (it varies night to
  night). Measured below: ages from -371 to +4 minutes, varying by night: H2.
- **H3, an absent notifier heartbeat means the notifier never ran** (the docstring's reading) **vs H4, it
  means the file was lost on a root where the notifier runs.** Separated by the notifier's own outbox: on the
  live root it holds 2,348 rows, so H3 cannot hold there.
- **H5, a torn read is too rare to matter** vs **H6, it is a scheduled collision.** The watcher rewrites
  every 5 minutes, the nightly reads once; a collision needs the read inside the write's window (sub-
  millisecond), so H5 for the race, but a watcher killed between truncate and dump leaves an EMPTY file that
  every read until the next cycle hits (up to 5 minutes, and indefinitely if the watcher is not restarted).
  The second is the material one: it is exactly the night on which the watcher is broken.

## Gap

What is missing: (1) a heartbeat age measured against a clock read when the file is read; (2) a read that
grades an unreadable or non-object heartbeat as a finding instead of raising out of `main()` or reading as
"never ran"; (3) a write that cannot leave a torn or empty file; (4) a daily receipt of the notifier's
liveness, GREEN on a healthy night, so O1.1 has something to pass on. What the system does today: a watcher
that stopped during the nightly reads GREEN (61 of 94 receipts are negative); a torn watcher heartbeat
aborts every nightly step after 7; a deleted or torn notifier heartbeat silences both notifier checks; O1.1
reads UNEXERCISED or FAILING every night whatever the notifier does.

## Classification

Health-checker reads and one writer. No money, venue order, universe, compliance, s51 or s46.3 amendment,
append-only rewrite or external send. No new number: the 15-minute watcher bound, the 30-minute notifier
bound (`ALERTS_HEARTBEAT_STALE_S`) and the 09:00 digest hour are existing constants, used unchanged. Health
checker upgrades proceed without a ruling (Hussain, 2026-10-05, the F20 cluster note).

## Pre-mortem

Assume in a month this failed. (1) The second clock read crept into a decision path and broke determinism
(S8): answered by reading it at the edge, in `main()`, and passing it to a pure function. (2) "Installed"
was read from a file that a fresh worktree also has, so every test root pages: answered by reading the
outbox's ROWS (a sent or digest row), not its existence. (3) The new daily GREEN receipt duplicated the
watcher's RED on a bad night and double-counted: answered by a different checker name and question
(`WATCH.alerts_notifier` is written by the nightly once a night; the watcher keeps its own RED with the same
question, both on the same day are the same verdict). (4) The atomic writer refused under a reader's lock
on Windows and the watcher cycle died: `durable_replace` retries sharing refusals (CL-351) and the watcher
already wraps its cadence write; the heartbeat write keeps no wider try than before.

## Sources (graded)

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Python documentation, `os.replace` (https://docs.python.org/3/library/os.html#os.replace); the language's own reference, nothing sold | "If successful, the renaming will be an atomic operation (this is a POSIX requirement)." | CL-1378: write to a temp and replace, so a reader sees the old file or the new, never a truncated one; `durable_replace` is the estate's wrapper of it (CL-336, CL-351) |
| B | Prometheus docs, Alerting practices, Metamonitoring (https://prometheus.io/docs/practices/alerting/), as fetched for R-CL1265-1 | "It is important to have confidence that monitoring is working." | CL-1352, CL-1353, O1.1: a check on the watcher that can read GREEN while the watcher is down, or that a lost file silences, does not give that confidence |

## Own measurement (derived from data, live tree, 2026-12-10 ~22:00Z)

- `data/health/harness_ledger.jsonl`, question `WATCH.heartbeat`: 94 receipts carry
  `heartbeat_age_min`; 61 are negative, from -371.0 to +4.0 minutes; all 94 read GREEN. The last five
  (12-06 .. 12-10): -61, -56, -71, -76, -66.
- `data/alerts/outbox.jsonl`: 2,348 rows (583 sent, 69 digest), so the live root is one where the notifier
  runs and an absent heartbeat there is a finding (H4).
- `scripts/run_health_watcher.py` is the only writer of `watcher_heartbeat.json` and writes it truncating.

## Simulation

None owed: no figure, threshold or policy moves (drill step 13 applies "where a figure, threshold or policy
moves"). The plants below are the proof.

**Simulation leg (planted run):** tests/test_f20_heartbeat_reads.py

## Reconciliation

Code: the reads are as quoted. Vault: CL-89 component 7 ruled a dead-man on the notifier, and O1.1 says it
must fire when the notifier stops. Research: SRE2016's "monitor the monitoring" (the grade-B source O1.1
cites). The three agree on intent and the code falls short of it at four boundaries; no document is stale.
The one disagreement is internal: the watcher docstring's "Absent file = the loop has never run here" is
true of a fresh root and false of the live root, and the code cannot tell them apart. The build makes it
tell them apart by the notifier's own record.

**Agreement:** code, vault and research agree on what the check is for; they disagree only where the code's
"never ran here" reading is applied to a root whose own outbox shows the notifier ran, which is the defect.

## Plants (written before the fix, run on HEAD and seen to fail)

`tests/test_f20_heartbeat_reads.py`: RED plants (a watcher heartbeat read after the nightly's start clock; a
torn and an empty watcher heartbeat; a list-valued notifier heartbeat; an absent notifier heartbeat on a root
with an outbox; an exercise reading for O1.1 on a healthy night) and a GREEN twin for each (fresh heartbeat
read at read time; a fresh root with no outbox reads nothing).
