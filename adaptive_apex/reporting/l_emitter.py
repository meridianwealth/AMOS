"""The L emitter — render_pages for the APEX wiring charter (Session 3).

Emits the MONITORING SLICE ONLY (eleven keys + meta) each tester cycle into
the charter's state/L.json, atomically. The charter (sibling repo, D1) owns
the contract; this module reads contract_version from the charter's own
l.schema.json — one truth, never a second copy.

THE GAP, NAMED (R3): the estate's records had no projection an interface
could read; every "how is it doing" question needed a session. What the
mechanism does that the check does not require: honest absence — a checker
that has not reported renders as not reporting; a joint without measured
cadence carries no median (the crew graph's pulse rate IS the median, so an
invented number becomes an invented animation); zero money is emitted as
zero because there IS no live book (Stage 1), not stubbed to look alive.

Wall-clock note: this is REPORTING, not a decision path — the clock is used
to measure heartbeat staleness and stamp nothing else; drift.surveyed is the
layer map's own nightly derivation time, never now() (CR-008). `now` is
threaded as a parameter so tests stay deterministic.

Emission cadence (charter D2): once per tester loop pass (the one_cycle hook)
plus an immediate emit when the constant watcher files alarms — the closest
thing the estate has to receipt.filed/kill.engaged bus events today. The
full event bus is future work and is reported as such, not simulated.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Optional

from adaptive_apex.governance.vault_path import vault_root as _vault_root
from adaptive_apex.reporting import receipts
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _charter_root_default() -> str:
    """The charter is a SIBLING of the LIVE tree (`C:\\dev\\AdaptiveApex\\
    apex_wiring_charter_v41`). CL-244's release model (addenda 717/783): this
    module may run from a frozen release under `<parent>\\releases\\<id>`,
    whose own parent holds no charter — the first path inventory (2026-10-17)
    read the tester and the executor looking for it beside the RELEASE. The
    sibling is taken beside the live tree the release's stamp names; in the
    working tree the two are the same directory."""
    base = REPO
    try:
        from adaptive_apex.governance import live_root as _LR
        base = str(_LR.live_root(REPO))
    except Exception:
        pass
    return os.path.join(os.path.dirname(base), "apex_wiring_charter_v41", "charter")


CHARTER_ROOT = os.environ.get("APEX_CHARTER_ROOT", _charter_root_default())

#: The emitted keys. Anything else is ABSENT from the emit by design — the
#: UI keeps its fixture for those and marks them [SIM]. Deliberately NOT
#: here (2026-09-12 fan-out): strategies/learners/runbooks/sched/stress
#: (their shapes demand numbers no store measures yet — emitting would
#: invent them), orders/fills/recon/schedules/money-book (CR-gated),
#: positions/universe (unwitnessed prices with no per-row sim field, law
#: 11), kk (SPEC SILENT, CR-021), cal/inbox/alloc/appgrid (missing, CRs).
SLICE = ("heartbeats", "alive", "checkers", "joints", "harmony", "wip",
         "tasks", "learned", "components", "drift", "money", "status",
         # fan-out, sessions 4+ (2026-09-12):
         "goal", "changes", "asOf", "tick", "perf", "lq", "attest",
         "authority", "arch", "nearmiss", "verdicts", "workorders",
         "escal", "trials", "tiers", "exams", "targeting", "buckets",
         "fabric", "edge", "gaps", "dataNeeds", "remedy", "effects",
         "loops", "latency", "envelopes",
         # close-out (2026-09-13): the last two honestly wireable keys
         "parts", "sharia",
         # one-shot (2026-09-14, CRs signed): collectors, registers, the
         # money surfaces as honest empties, the paper book
         "cal", "inbox", "alloc", "kk", "runbooks", "compliance", "recon",
         "orders", "schedules", "fills", "appgrid", "positions",
         "learners", "sched", "stress",
         # measured 2026-09-14 (scripts/measure_strategy_metrics.py):
         "strategies",
         # CR-027, signed 2026-09-16: the MX-07 chain projection
         "receipts",
         # 2026-09-18, charter UI track (charter research/R-RULINGS.md):
         # the signed-inputs ledger the bridge owns (B-070, CR-030 proposed)
         # and the vault's section graph (ruling B1, CR-029 proposed).
         "inputs", "vault",
         # C1 (2026-09-19, charter build order): the executor's run store —
         # server-owned command states the run room renders (CR-031 proposed).
         "runs",
         # C5 / C6 (2026-09-19, charter build order): the crews' probes
         # (per-crew, per-lens fold of the nightly receipts — CR-036) and
         # the crew narrative (newest row per crew ledger, its own stamp
         # verbatim — CR-037).
         "probes", "posts",
         # C11 (2026-09-19, charter build order): the inbox's read / saved /
         # archived marks as a ledger fold (signed preference records —
         # CR-040), never a device's memory.
         "inboxState",
         # C3 (2026-09-19, charter build order): the learner report cards
         # as a fold of the H32 receipts - per learner group the newest
         # heavy day, five answers with an explicit unmeasured state, the
         # estate's own word (CR-041 proposed). `learners` (CR-015) is
         # derived from the same fold.
         "learnerCards",
         # C9 (2026-09-19, charter build order; B-060 item 2): what each loop
         # DID with its failures, from the loops' own records - failed ->
         # response -> effect, learned only where the effect is measured
         # (CR-042 proposed).
         "failureLearning",
         # C10 (2026-09-20, charter build order; B-014's residual): the crew
         # page's activity from the crews' own ledgers - three figures, the
         # newest rows, rows per day ending at the store's newest day; the
         # incident, the drill and the quarantine from the health estate's
         # own records (CR-043 proposed).
         "crewActivity",
         # F3 / Q2 (2026-09-20, charter build order addendum 21; B-031): how
         # many of the registry's parts the health estate measures - tested,
         # named by a graded capability, receipted by module - per crew, with
         # the unnamed named (CR-044 proposed).
         "partCoverage",
         # B-036 (2026-09-19, charter build order): the signed plan — a
         # bounded standing authorisation read from the ledger (CR-033).
         "plan",
         # A3b (2026-09-19, charter build order): per-strategy R-CL-16
         # stop-out distance per paper leg (CR-034 proposed).
         "stopouts",
         # D2 (2026-09-19, charter build order): lessons keyed per RECORD —
         # the forward lessons ledger by strategy id (CR-035 proposed).
         "lessons")

#: The governance vault (ARCH-06 and the DR/FIX records). READ ONLY here:
#: the vault is reference, this repo is code and evidence — nothing is ever
#: written into it. Granted to sessions via --add-dir; env override for
#: test worlds.
# F100 / CL-342: the one resolver. The charter bridge's APEX_VAULT_ROOT is
# honoured there only when it names the same folder (vault_path.AGREEING_ENVS).
VAULT_ROOT = str(_vault_root())

#: H28's ruled WIP cap (a priori, ruled — not measured here).
WIP_CAP = 8

#: Goal figure: goal contract HZ2 (GBP 100k horizon), ratified v5
#: (ledger addendum 262). A-priori constant citing the ratified record.
GOAL_GBP = 100_000


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def _count_lines(path) -> Optional[int]:
    try:
        with open(path, encoding="utf-8") as fh:
            return sum(1 for line in fh if line.strip())
    except OSError:
        return None


def _tail_jsonl(path, n=300) -> Optional[list]:
    """None = the store is ABSENT/unreadable; [] = present but empty.
    Conflating the two lets a missing ledger read as a quiet one — the
    exact dishonesty the chaos drill exists to catch."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            start = max(0, size - 200_000)
            fh.seek(start)
            chunk = fh.read().decode("utf-8", "replace")
        # Drop the first line ONLY when the seek landed mid-file (it is
        # then a partial line). Unconditional [1:] silently lost the
        # FIRST ROW of every store smaller than the window — found by
        # G-09's V-gate 2026-09-16: a one-row drill store emitted [].
        lines = chunk.splitlines()
        if start > 0:
            lines = lines[1:]
        rows = []
        for line in _jsonl_rows.lines(lines):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return rows[-n:]
    except OSError:
        return None


def _paper_book(root: str) -> Optional[list]:
    """CURRENT paper book: t1_state.jsonl is append-with-history, so the
    truth is the LAST row per strategy key — reading every row renders
    history as open positions (the 1281-positions bug the Chrome page
    test caught, 2026-09-14)."""
    path = os.path.join(root, "data/tester/t1_state.jsonl")
    if not os.path.exists(path):
        return None
    latest = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                latest[r.get("strategy_id")] = r
    except OSError:
        return None
    return list(latest.values())


class SeqUnreadable(RuntimeError):
    """The emit counter exists and could not be read: the emit is SKIPPED,
    never minted from zero (CL-201)."""


#: Read retries for a counter that exists but cannot be read — a writer's
#: rename racing a reader that lacks FILE_SHARE_DELETE. The first four steps
#: of `durable_replace.RETRY_DELAYS_S` (Git's own schedule, B), a priori: the
#: race window measured in that module is 33 ms.
_SEQ_READ_DELAYS_S = (0.0, 0.001, 0.010, 0.020, 0.040)


def _emit_seq_path() -> str:
    """The ONE place the counter file is named."""
    return os.path.join(CHARTER_ROOT, "state", "emit_seq.txt")


def _next_seq() -> int:
    """CR-023: a monotonic emit sequence, persisted beside the state it
    orders. A page that ever sees this number go BACKWARDS is looking at a
    replayed or torn emit and must say INTEGRITY, never LIVE.

    CL-201 (F22, 2026-10-09). The first version wrote with `open(path, "w")`,
    which TRUNCATES before it writes, and read with `except (OSError,
    ValueError): pass` leaving the counter at 0. A reader landing between the
    truncate and the write read `""`, and the counter was rewritten as 1. The
    live counter fell from at least 27,759 (the charter checker's own memo,
    2026-10-05) to ~9,900; three concurrent callers left a temp counter at 9
    after 9,000 calls (`scripts/mc_f22_harness_hygiene.py`, arm SEQ).
    Now: the new value is written to a private temp file and RENAMED over the
    counter (`durable_replace`), so a reader sees the old value or the new one
    and never an empty file; and a counter that EXISTS but cannot be read
    raises `SeqUnreadable` — the emit is skipped, which is honest, rather
    than minted from zero, which reads as a replayed emitter. Only an ABSENT
    file starts at 0.
    What this does NOT do: make two unlocked callers exact. A read-modify-
    write without the emit lock can still mint the same value twice (a lost
    update, never a fall of more than the number of racing callers); the
    lock is what serialises, and `render_l` is the only caller."""
    from adaptive_apex.runtime import durable_replace as _dr
    path = _emit_seq_path()
    seq = None
    last: Optional[BaseException] = None
    for delay in _SEQ_READ_DELAYS_S:
        if delay:
            time.sleep(delay)
        try:
            with _dr.open_shared(path) as fh:
                seq = int(fh.read().strip())
            break
        except FileNotFoundError:
            seq = 0
            break
        except (OSError, ValueError) as exc:
            last = exc
    if seq is None:
        raise SeqUnreadable(f"{path} unreadable after "
                            f"{len(_SEQ_READ_DELAYS_S)} reads, not reset: "
                            f"{last!r}")
    seq += 1
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(str(seq))
        _dr.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return seq


def _contract_version() -> Optional[str]:
    schema = _read_json(os.path.join(CHARTER_ROOT, "contract",
                                     "l.schema.json"))
    return (schema or {}).get("contract_version")


#: EVERY store each section reads, declared in one place — the module is
#: self-describing (modularity review, 2026-09-13): the chaos drill kills
#: each source and asserts honest degradation, and liveness tooling can
#: derive key -> source from code instead of documents. A builder reading
#: a store not declared here is a defect the drill will expose.
SECTION_SOURCES = {
    "heartbeats": ["data/health/watcher_heartbeat.json",
                   "data/health/harness_ledger.jsonl"],
    "alive": ["data/health/watcher_heartbeat.json",
              "data/health/watcher_cadence.jsonl"],   # C4: the cadence history
    "checkers": ["data/health/full_assurance_report.json"],
    "joints": ["data/prospecting/targeting_table.json",
               "data/loop_state/bg_passes.jsonl",
               "data/tester/registry.jsonl", "data/tester/t2_status.json",
               "data/health/findings.jsonl",
               "data/health/work_orders.jsonl"],
    "harmony": ["data/health/full_assurance_report.json"],
    "wip": ["data/health/work_orders.jsonl"],
    "tasks": ["<charter>/contract/changes",
              # F2 / Q1 (2026-09-20): class-I work orders via the closure chain
              "data/health/closure_chain.jsonl",
              "data/health/work_orders.jsonl"],
    "learned": ["data/receipts/chain.jsonl"],   # via the gate (CR-007)
    "components": [],   # code-derived: scans the adaptive_apex tree +
                        # test-import index, not a killable data store
                        # (was capability_matrix.json; completeness
                        # replaced it with the full census, 2026-09-16)
    "drift": ["data/health/drift_surveys.jsonl",
              "data/health/layer_map.json"],
    "money": [],                         # ruled constants (HZ2) + true zeros
    "status": ["data/health/harness_ledger.jsonl"],
    "goal": ["data/health/goal_contract.json"],
    "changes": ["MILESTONE_LEDGER.md"],
    "asOf": [],                          # A11 (2026-09-18): the emit stamp
                                         # ALONE — the tester cycle moved to
                                         # loops.cycle_on (B-009's root)
    "tick": [],                          # emit stamp
    "perf": ["data/tester/t1_state.jsonl"],
    "lq": [],                            # CR-015 ruled constants
    "attest": ["data/health/harness_ledger.jsonl",
               "data/health/append_only_snapshots.json"],
    "authority": ["data/health/authority_ladder.json"],
    "arch": ["data/health/full_assurance_report.json",
             "data/health/full_assurance_report.txt",
             "<charter>/contract/changes"],
    "nearmiss": ["data/health/harness_ledger.jsonl"],
    "verdicts": [],                      # honest absence by construction
    "workorders": ["data/health/work_orders.jsonl",
                   "data/health/findings.jsonl"],
    "escal": ["data/health/findings.jsonl"],
    "trials": ["data/trials/kc4_pool.jsonl",
               "data/loop_state/bg_passes.jsonl",
               "data/prospecting/bucket_cut_v1.json"],
    "tiers": ["data/tester/registry.jsonl", "data/tester/t2_status.json"],
    "exams": ["data/loop_state/bg_passes.jsonl"],
    "targeting": ["data/prospecting/targeting_table.json"],
    "buckets": ["data/prospecting/bucket_cut_v1.json"],
    "fabric": ["data/prospecting/targeting_table.json",
               "data/prospecting/table_k.json"],
    "edge": ["data/health/opportunity_list.json"],
    "gaps": ["data/tester/t2_status.json"],
    "dataNeeds": [],                     # B-item record restatements
    "remedy": [],                        # curated ledger restatements
    "effects": [],                       # curated ledger restatements
    "loops": ["data/loop_state/bg_passes.jsonl",
              "data/loop_state/bg_failures.jsonl",
              "data/tester/registry.jsonl", "data/tester/t2_status.json",
              "data/loop_state/bg_progress.jsonl",
              "data/tester/loop_progress.jsonl"],
    "latency": ["data/health/work_orders.jsonl",
                "<charter>/contract/changes"],
    "envelopes": ["data/tester/t2_status.json",
                  "data/tester/registry.jsonl",
                  "data/compliance/authority_signoff.json"],
    "parts": ["data/tester/loop_progress.jsonl",
              "data/loop_state/bg_progress.jsonl",
              "data/prospecting/targeting_table.json",
              "data/health/watcher_heartbeat.json",
              "data/health/full_assurance_report.json"],
    "sharia": [],                        # ruled tuples imported from code
    "cal": ["data/prospecting/table_k.json"],
    "inbox": ["data/health/work_orders.jsonl", "<charter>/contract/changes"],
    "alloc": ["data/tester/t2_status.json"],
    "kk": ["data/loop_state/bg_passes.jsonl",
           "data/loop_state/bg_failures.jsonl"],
    "runbooks": [],                      # in-code RUNBOOK + vindication store
    "compliance": ["data/compliance/authority_signoff.json"],  # + dossiers dir (G-10)
    "recon": ["data/forward/fills_unattributed.jsonl"],
    "orders": [],                        # honest empty: nothing trades live
    "schedules": [],                     # honest empty: no plans exist
    "fills": ["data/forward/fills_unattributed.jsonl",
              "data/receipts/chain.jsonl"],
    "appgrid": [],                       # gated-empty per MX-12
    "positions": ["data/tester/t1_state.jsonl",
                  "data/tester/registry.jsonl"],
    "learners": [],                      # derived from learnerCards (C3): one fold, two keys
    "sched": ["data/tester/telemetry.jsonl"],   # T-R16 batches (G-08)
    "stress": ["data/health/adversarial_runs.jsonl"],   # drills (G-09)
    "strategies": ["data/tester/strategy_metrics.json",
                   "data/tester/registry.jsonl",
                   "data/tester/t2_status.json",
                   "data/tester/t1_state.jsonl"],
    "receipts": ["data/receipts/chain.jsonl"],       # CR-027
    # 2026-09-18 (charter UI track): the bridge's own append-only ledger of
    # signed inputs — the UI was rendering its in-file FIXTURE receipts as
    # verified on the live page because this never reached it (B-070).
    "inputs": ["<charter>/state/inputs.jsonl"],
    # Ruling B1: the constitution renders the VAULT. Parsed by the mandated
    # tool (tools/sectiongraph.py), never a second parser. The source is the
    # architecture index note; the vault absent -> key omitted, honestly.
    "vault": ["Documents/AMOS-vault/01-architecture/00-ARCH-06-index.md"],
    # C1 (2026-09-19): the executor's append-only run store and its
    # heartbeat — server-owned command states (MX-04, CR-031 proposed).
    "runs": ["data/runs/runs.jsonl", "data/runs/executor_heartbeat.json",
             "data/runs/command_map.json"],
    # B-036: the signed plan is a record on the bridge's inputs ledger.
    "plan": ["<charter>/state/inputs.jsonl"],
    # C11: the inbox marks are signed preference records on the ledger.
    "inboxState": ["<charter>/state/inputs.jsonl"],
    # C5: the crews' probes fold the nightly harness receipts per crew.
    "probes": ["data/health/harness_ledger.jsonl"],
    # C3: the learner report cards fold the H32 receipts on the same ledger.
    "learnerCards": ["data/health/harness_ledger.jsonl"],
    # C9: one line per failure-response mechanism, from its own record.
    "failureLearning": ["data/loop_state/bg_hunt_allocation.jsonl",
                        "data/loop_state/bg_failures.jsonl",
                        "data/loop_state/bg_data_gate.json",
                        "data/prospecting/fabric_ledger.jsonl",
                        "data/prospecting/frontier.json",
                        "data/forward/lessons.jsonl",
                        "data/forward/lesson_resolutions.jsonl",   # F5
                        "data/health/findings.jsonl",
                        "data/health/work_orders.jsonl"],
    # C10: the crew page's activity from the crews' own ledgers, the
    # incident / drill / quarantine from the health estate's own records.
    "crewActivity": ["data/prospecting/fabric_ledger.jsonl",
                     "data/prospecting/loop_progress.jsonl",
                     "data/prospecting/targeting_table.json",
                     "data/loop_state/bg_failures.jsonl",
                     "data/loop_state/bg_passes.jsonl",
                     "data/loop_state/bg_hunt_allocation.jsonl",
                     "data/tester/loop_progress.jsonl",
                     "data/tester/t2_status.json",
                     "data/health/full_assurance_report.json",
                     "data/health/harness_ledger.jsonl",
                     "data/health/work_orders.jsonl",
                     "data/health/authority_ladder.json",
                     "data/health/daemon_starts.log"],
    # F3 / Q2: the three coverage ladders' records (the census is code-derived).
    "partCoverage": ["data/health/capability_matrix.json",
                     "data/health/harness_ledger.jsonl"],
    # C6: one post per crew from that crew's own ledger, stamp verbatim.
    "posts": ["data/prospecting/fabric_ledger.jsonl",
              "data/loop_state/bg_passes.jsonl",
              "data/loop_state/bg_failures.jsonl",
              "data/tester/loop_progress.jsonl",
              "data/health/full_assurance_report.json",
              "data/health/harness_ledger.jsonl"],
    # A3b: the paper legs' equity histories and their instruments.
    "stopouts": ["data/tester/t1_state.jsonl", "data/tester/registry.jsonl"],
    # D2: the tester's forward lessons ledger, keyed by strategy id.
    # F21 (2026-09-22): the resolution store is a source of this key. `_lessons` joins it;
    # a key that reads a file and does not declare it is a key nobody can audit.
    "lessons": ["data/forward/lessons.jsonl",
                "data/forward/lesson_resolutions.jsonl"],
}


# ------------------------------------------------------------------ sections

def _heartbeats(root: str, now: float) -> dict:
    """total/missed over the estate's live pulses, staleness vs each source's
    own cadence (x3 grace); lastIncident = the newest WATCH receipt."""
    sources = (
        (os.path.join(root, "data/health/watcher_heartbeat.json"), 300 * 3),
        (os.path.join(root, "data/tester/loop_progress.jsonl"), 3600 * 3),
        (os.path.join(root, "data/loop_state/bg_progress.jsonl"), 3600 * 3),
        (os.path.join(root, "data/prospecting/targeting_table.json"),
         86400 * 8),
        (os.path.join(root, "data/health/full_assurance_report.json"),
         86400 * 2),
    )
    missed = 0
    for path, limit in sources:
        try:
            age = now - os.path.getmtime(path)
        except OSError:
            age = None
        if age is None or age > limit:
            missed += 1
    led = _tail_jsonl(os.path.join(root,
                                   "data/health/harness_ledger.jsonl"))
    incident = ("harness ledger absent — not reporting" if led is None
                else "none on record")
    for r in reversed(led or []):
        qid = str(r.get("question_id", ""))
        # An INCIDENT is an alarm, never a green receipt — a healthy pulse
        # check reported here would misname health as incident (review gap 2).
        if qid.startswith("WATCH.") and r.get("outcome") in ("AMBER", "RED"):
            incident = (f"{r.get('run_on')} · {r.get('outcome')} {qid} · "
                        + str(r.get("detail", ""))[:120])
            break
    return {"total": len(sources), "missed": missed, "lastIncident": incident}


#: C4: the alive tile's window over the cadence history — 24 h of a 5-min
#: task (a priori, the task's own cadence × a day).
ALIVE_WINDOW_ROWS = 288


def _alive(root: str) -> dict:
    """C4 (charter build order, 2026-09-19): the watcher's cadence is ruled
    (5-min scheduled task); its gap DISTRIBUTION comes from the cadence
    history the watcher now appends each cycle (health/watcher.append_
    cadence). Median and worst gap over the last ALIVE_WINDOW_ROWS cycles,
    in minutes, with the count of gaps measured; fewer than two rows is a
    stated start, never a guess. The heartbeat file alone still says
    whether the watcher is reporting at all."""
    hb = _read_json(os.path.join(root, "data/health/watcher_heartbeat.json"))
    deadline = ("5 min — 'AMOS Health Watcher' scheduled task; "
                "H76 data-freshness live")
    if not hb:
        deadline = "not reporting — watcher heartbeat absent"
    rows = _tail_jsonl(os.path.join(root, "data/health/watcher_cadence.jsonl"),
                       n=ALIVE_WINDOW_ROWS)
    if rows is None:
        absent = ("not reporting — cadence history not yet stored (the "
                  "watcher appends it from 2026-09-19; first row at its "
                  "next cycle)")
        return {"deadline": deadline, "median": absent, "worst": absent}
    epochs = [float(r["epoch"]) for r in rows
              if isinstance(r.get("epoch"), (int, float))]
    gaps = [b - a for a, b in zip(epochs, epochs[1:]) if b >= a]
    if not gaps:
        started = str((rows[0] if rows else {}).get("day", "?"))
        note = (f"cadence history started {started}: {len(epochs)} cycle(s) "
                "recorded, no gap yet")
        return {"deadline": deadline, "median": note, "worst": note}
    srt = sorted(gaps)
    med = srt[len(srt) // 2] if len(srt) % 2 else (srt[len(srt) // 2 - 1] + srt[len(srt) // 2]) / 2
    return {"deadline": deadline,
            "median": f"{med / 60:.1f} min between cycles (median of "
                      f"{len(gaps)} gaps, last {len(epochs)} cycles)",
            "worst": f"{max(gaps) / 60:.1f} min worst gap (same window; the "
                     f"ruled cadence is 5 min)"}


def _checkers(root: str) -> list:
    report = _read_json(os.path.join(root,
                                     "data/health/full_assurance_report.json"))
    words = (report or {}).get("checker_words") or {}
    if not words:
        return [["Assurance", "not reporting"]]
    return [[name.replace("_", " ").title(), word]
            for name, word in sorted(words.items())]


def _harmony(root: str) -> str:
    report = _read_json(os.path.join(root,
                                     "data/health/full_assurance_report.json"))
    word = ((report or {}).get("checker_words") or {}).get("HARMONY")
    if not word:
        return "not reporting — no assurance run on record"
    return (f"{word} — the harmony checker's own word from the last "
            f"assurance run ({(report or {}).get('run_on', 'undated')})")


#: C8 (2026-09-16): the minimum distinct dates before a cadence median is
#: trustworthy — a priori, so clustering cannot manufacture a fast pulse.
_CADENCE_MIN_DATES = 5


def _median_cadence_h(dates) -> Optional[float]:
    """Median inter-event interval in HOURS from a list of ISO date
    strings (day granularity). Returns None where there are fewer than
    _CADENCE_MIN_DATES distinct dates — an honest 'no cadence', never a
    fabricated 0. Deterministic; malformed dates are skipped."""
    import datetime as _d
    days = set()
    for s in dates or []:
        try:
            days.add(_d.date.fromisoformat(str(s)[:10]))
        except (ValueError, TypeError):
            continue
    if len(days) < _CADENCE_MIN_DATES:
        return None
    ordered = sorted(days)
    gaps = [(ordered[i] - ordered[i - 1]).days
            for i in range(1, len(ordered))]
    gaps = [g for g in gaps if g > 0]
    if not gaps:
        return None
    gaps.sort()
    med_days = gaps[len(gaps) // 2]
    return round(med_days * 24.0, 1)


def _cadence_note(h) -> str:
    return (f"median {h} h" if h is not None
            else "no cadence history — not pulsing")


def _dates_from(root, path, field):
    rows = _tail_jsonl(os.path.join(root, path), n=20_000)
    if rows is None:
        return []
    return [r.get(field) for r in rows if isinstance(r, dict)]


def _joints(root: str) -> list:
    """Real hand-off counts from the stores each joint writes/reads. C8:
    medians are DERIVED from the dated events already in those ledgers
    (bg_passes.run_on, registry.verified_on, findings dates); a joint with
    fewer than 5 distinct dates stays honestly pulse-less."""
    passes = _count_lines(os.path.join(root,
                                       "data/loop_state/bg_passes.jsonl"))
    admitted = _count_lines(os.path.join(root,
                                         "data/tester/registry.jsonl"))
    targeting = _read_json(os.path.join(root,
                                        "data/prospecting/targeting_table.json"))
    t_rows = len(targeting.get("rows", targeting)
                 if isinstance(targeting, (list, dict)) else []) \
        if targeting is not None else None
    t2 = _read_json(os.path.join(root, "data/tester/t2_status.json"))
    n_t2 = len(t2.get("status") or {}) if t2 is not None else None
    promoted = (sum(1 for s in (t2.get("status") or {}).values()
                    if s.get("state") in ("PROMOTED", "LIVE", "RAMPING"))
                if t2 is not None else None)
    findings = _count_lines(os.path.join(root,
                                         "data/health/findings.jsonl"))
    orders = _count_lines(os.path.join(root,
                                       "data/health/work_orders.jsonl"))

    # An absent store must READ absent — a zero where nothing was counted
    # is a plausible number the store does not back (review gap 4).
    def line(text, *needs):
        if any(n is None for n in needs):
            return "store absent — not reporting"
        return text

    # C8: derive each joint's cadence from its own dated event stream.
    cad_make = _median_cadence_h(
        _dates_from(root, "data/loop_state/bg_passes.jsonl", "run_on"))
    cad_prove = _median_cadence_h(
        _dates_from(root, "data/tester/registry.jsonl", "verified_on"))
    cad_work = _median_cadence_h(
        _dates_from(root, "data/health/findings.jsonl", "run_on")
        or _dates_from(root, "data/health/findings.jsonl", "date"))
    return [
        ["Look → Make", line(
         f"{t_rows} targeting rows feed the creation queue · "
         + _cadence_note(cad_make), t_rows)],
        ["Make → Prove", line(
         f"{passes} passes → {admitted} admitted · reconciled via the "
         "scorecard authority · " + _cadence_note(cad_prove),
         passes, admitted)],
        ["Prove → gate", line(
         f"{n_t2} strategies at the T2 gate · {promoted} promoted · "
         "no cadence history — not pulsing (T2 is a snapshot store)",
         n_t2, promoted)],
        ["Health → work", line(
         f"{findings} findings → {orders} work-order rows · "
         + _cadence_note(cad_work), findings, orders)],
    ]


def _wip(root: str) -> Optional[dict]:
    """open=0 with the store MISSING would look healthy (review gap 4) —
    an absent store omits the key instead; the UI keeps its fixture and
    marks it [SIM], which is the honest state."""
    rows = _tail_jsonl(os.path.join(root,
                                    "data/health/work_orders.jsonl"),
                       n=10_000)
    if rows is None:
        return None
    open_n = sum(1 for r in rows
                 if str(r.get("status", "")).upper() == "OPEN")
    return {"cap": WIP_CAP, "open": open_n}


def _cr_status(path: str) -> Optional[str]:
    """The CR's status from its HEAD (first 8 lines), not its first line.
    B4 (charter build order, 2026-09-18): every real CR (CR-027..030)
    carries `**Status: ...**` on line 3, and this module read line 1 only,
    so no real draft ever reached the owner's task list or the approval
    queue — the queue was blind by construction. SIGNED wins over a
    'was PROPOSED' history note on the same line."""
    try:
        with open(path, encoding="utf-8") as fh:
            head = [fh.readline() for _ in range(8)]
    except OSError:
        return None
    for line in head:
        if "SIGNED" in line:
            return "SIGNED"
        if "PROPOSED" in line:
            return "SPEC SILENT" if "SPEC SILENT" in line else "PROPOSED"
    return None


def _cr_brief(path: str) -> tuple:
    """(title, what-changes) from the CR text: the H1 minus its id, and
    the first paragraph under a heading naming 'What changes' — else the
    first paragraph after the status block. Bounded; never invented."""
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return ("", "")
    lines = text.splitlines()
    title = ""
    for ln in lines:
        if ln.startswith("# "):
            title = re.sub(r"^#\s*C[AR]-\d+\s*[·:-]?\s*", "", ln).strip()
            break
    what = ""
    m = re.search(r"^##[^\n]*What changes[^\n]*\n+(.+?)(?:\n\s*\n|\Z)",
                  text, flags=re.S | re.M)
    if m:
        what = m.group(1)
    else:
        paras = [p for p in re.split(r"\n\s*\n", text)
                 if p.strip() and not p.lstrip().startswith(("#", "**Status"))]
        what = paras[0] if paras else ""
    what = re.sub(r"\s+", " ", what).strip()
    return (title[:120], what[:280])


def _cr_signatures() -> dict:
    """Signatures FILED AT THE UI: rows of the bridge's inputs ledger whose
    payload reads 'Ratified CR-0NN ...'. The ledger is the store B4 asked
    for — append-only, bridge-owned, already carried in L.inputs. A filed
    signature is evidence of the act, never the ratification itself: the
    CR's status line and the dated ledger addendum remain the record."""
    rows = _tail_jsonl(os.path.join(CHARTER_ROOT, "state", "inputs.jsonl"),
                       n=400) or []
    out = {}
    for r in rows:
        m = re.match(r"\s*Ratified\s+(C[AR]-\d+)", str(r.get("payload", "")))
        if m:
            out[m.group(1)] = (str(r.get("id")), str(r.get("ts") or ""))
    return out


def _cr_counts() -> tuple:
    """(proposed drafts, spec-silent questions) from the charter's changes
    dir — the ONE derivation every builder that mentions CR counts uses
    (review gap 7: two builders hardcoded '10' while a third computed it)."""
    changes = os.path.join(CHARTER_ROOT, "contract", "changes")
    proposed, questions = [], []
    try:
        for name in sorted(os.listdir(changes)):
            if not name.endswith(".md"):
                continue
            st = _cr_status(os.path.join(changes, name))
            if st == "PROPOSED":
                proposed.append(name[:-3])
            elif st == "SPEC SILENT":
                questions.append(name[:-3])
    except OSError:
        pass
    return proposed, questions


def _tasks(root: Optional[str] = None, today: Optional[str] = None) -> list:
    """What waits on Hussain's SIGNATURE or INPUT — not everything open.
    The charter's own unsigned CR drafts and SPEC SILENT questions, read
    from the charter repo, PLUS (F2 / Q1, 2026-09-20) the OPEN work orders
    whose newest closure-chain row carries runbook fix class I — input from
    Hussain — read from the health estate's own records
    (reporting/owner_tasks). Before F2 the key was empty exactly when no CR
    was unsigned, which is why B-026 read it as "always empty"."""
    proposed, questions = _cr_counts()
    out = []
    if root is not None:
        from adaptive_apex.reporting import owner_tasks as _ot
        out.extend(_ot.project(root))
    if root is not None and today is not None:
        out.append(_rulings_task(root, today))      # CL-1342
        pt = _proposals_task(root, today)           # CL-1127
        if pt:
            out.append(pt)
    if not proposed and not questions:
        return out
    if proposed:
        out.append({
            "do": f"Sign or amend {len(proposed)} draft CR(s): "
                  + " ".join(proposed),
            "wy": "missing and wrong-shape rows stay unwired until signed; "
                  "change control is owner-only (charter law 2).",
            "t": f"{max(len(proposed), 1) * 2} min"})
    for q in questions:
        out.append({
            "do": f"Answer {q} — a SPEC SILENT question",
            "wy": "wiring skips the key until the design side answers "
                  "(charter law 5).",
            "t": "1 line"})
    return out


def _rulings_task(root: str, today: str) -> dict:
    """CL-1342 (F35, session A2, 2026-12-11): the rulings queue and the provisionals awaiting his word, as one task.
    Measured 2026-12-10: L.json's `tasks` showed 2 items while the queue held 244 and the presentation list 91,
    because no L.json key read them. A queue that cannot be read is said, never dropped (a silent zero)."""
    try:
        from adaptive_apex.alerts import rulings as _rl
        q = _rl.queue(root)
        pl = _rl.presentation_list(root, run_on=today)
    except Exception as exc:                                    # noqa: BLE001 - said, never dropped
        return {"do": f"The rulings queue could not be read ({type(exc).__name__}: {exc}); ask the assistant",
                "wy": "the record of decisions reserved to you is unreadable, so this list may be short (CL-1342).",
                "t": "1 line"}
    old = max(pl, key=lambda r: r.get("age_days") or 0) if pl else None
    oldest = (f", the oldest {old.get('age_days')} days ({old.get('id')})" if old else "")
    return {"do": f"Rule or confirm what waits on you: {len(q)} ruling item(s) on the sitting queue and "
                  f"{len(pl)} provisional(s) awaiting your word{oldest}",
            "wy": "the rulings queue and the presentation list are the record of decisions reserved to you; "
                  "the assistant presents them one by one (CL-1342).",
            "t": "the sitting"}


def _proposals_task(root: str, today: str) -> Optional[dict]:
    """F53 / CL-1127 (2026-12-22, A1): the universe proposals that wait on his hand, with the day each lapses.
    Stage-1 measure 7 counts a universe occasion only when he APPLIES the proposal by hand inside its horizon
    (`shadow_proposals.claim_can_count`), and nothing asked him: all 4 resolved by 2026-12-09 were UNRESOLVABLE.
    None when none is open; an unreadable record is said, never dropped."""
    try:
        from adaptive_apex.research import shadow_proposals as _sp
        rows = _sp._jsonl(os.path.join(root, _sp.RECORD_REL))
    except Exception as exc:                                    # noqa: BLE001 - said, never dropped
        return {"do": f"The universe proposal record could not be read ({type(exc).__name__}: {exc})",
                "wy": "measure 7 counts only proposals you apply in time, so this list may be short (CL-1127).",
                "t": "1 line"}
    decided = {r.get("proposal_id") for r in rows if r.get("kind") == "decided"}
    resolved = {r.get("proposal_id") for r in rows if r.get("kind") == "resolved"}
    due = sorted((str(r.get("horizon_on", ""))[:10], str(r["proposal_id"])) for r in rows
                 if r.get("kind") == "raised" and r.get("proposal_id")
                 and r["proposal_id"] not in decided and r["proposal_id"] not in resolved
                 and str(r.get("horizon_on", ""))[:10] >= str(today)[:10])
    if not due:
        return None
    return {"do": f"Apply or refuse {len(due)} universe proposal(s) before each lapses: "
                  + ", ".join(f"{pid} by {on}" for on, pid in due[:6]),
            "wy": "Stage-1 measure 7 counts an occasion only when a proposal is applied by your hand inside its "
                  "horizon; one left undecided resolves UNRESOLVABLE and is never counted (CL-1127).",
            "t": "1 line each"}


#: CR-007's contract shape (contract 1.7.0): the only fields a published
#: learned row carries. The gate checks more than it publishes.
LEARNED_FIELDS = ("t", "crew", "who", "what", "ev", "eff", "rcp")


def _text(v) -> str:
    return str(v if v is not None else "").strip()


def _value(v):
    """A CR-007 value as a comparable sorted list of strings, or None when
    no value is stated. A list is a value even when empty (an empty set is
    a set); a blank string or None is not."""
    if v is None:
        return None
    if isinstance(v, (list, tuple, set)):
        return sorted({str(x) for x in v})
    t = str(v).strip()
    return [t] if t else None


def cr007_refusal(e: dict, resolve=None):
    """Why candidate `e` fails signed CR-007, or None when it passes.

    CR-007: *"A learning event is emitted ONLY when all five are true: a
    named component changed a parameter or a label; the evidence is citable
    (window, n, source); a downstream effect is nameable; a receipt exists;
    and the change is reproducible from the ledger."* (CL-381, ruled by
    Hussain in ledger addendum 886, option a.)

    Each condition is read as a condition, not as a key:
      1. ``who`` names the component and ``param`` the parameter or label;
         ``old`` and ``new`` both state a value and they DIFFER;
      2. ``window`` and ``source`` are stated and ``n`` is an int >= 1;
      3. ``eff`` names a downstream effect;
      4. ``rcp`` names a receipt;
      5. ``reproduce`` names a store, a field and the ledger rows of each
         side, and ``resolve(store, ids)`` returns those rows, whose
         ``field`` values ARE ``old`` and ``new``. The gate recomputes the
         change from the ledger rather than trusting the receipt, so a
         receipt whose rows are gone or disagree stops publishing.
    No resolver means the ledger cannot be read, so nothing is reproducible
    and nothing passes (fail closed). ``what`` and ``ev`` must be non-empty
    because the page renders them (CR-007's display rule)."""
    if not isinstance(e, dict):
        return "not a candidate"
    for k in ("who", "param", "what", "ev"):
        if not _text(e.get(k)):
            return f"no {k}"
    old, new = _value(e.get("old")), _value(e.get("new"))
    if old is None or new is None:
        return "no old or no new value: nothing is shown to have changed"
    if old == new:
        return "old and new are the same: it moved, it did not change"
    n = e.get("n")
    if not _text(e.get("window")) or not _text(e.get("source")):
        return "evidence not citable: no window or no source"
    if type(n) is not int or n < 1:
        return "evidence not citable: n is not a count of at least one"
    if not _text(e.get("eff")):
        return "no downstream effect named"
    if not _text(e.get("rcp")):
        return "no receipt"
    rep = e.get("reproduce")
    if not isinstance(rep, dict):
        return "no ledger rows named to reproduce the change"
    store, field = _text(rep.get("store")), _text(rep.get("field"))
    old_ids, new_ids = rep.get("old_ids"), rep.get("new_ids")
    if not store or not field or not isinstance(old_ids, list) \
            or not isinstance(new_ids, list) or not new_ids:
        return "reproduce names no store, field or rows"
    if resolve is None:
        return "no ledger reader: the change cannot be reproduced"
    sides = []
    for ids in (old_ids, new_ids):
        rows = resolve(store, ids, rep.get("event")) if ids else []
        if rows is None:
            return "a named ledger row does not exist: cannot reproduce"
        sides.append(sorted({str(r.get(field)) for r in rows}))
    if sides[0] != old or sides[1] != new:
        return "the ledger does not reproduce the recorded old and new values"
    return None


def learned_gate(candidates: list, resolve=None) -> list:
    """CR-007 AS MECHANISM, not comment (review gap 1; CL-381): an entry
    passes only when ALL of CR-007's conditions hold, read by
    `cr007_refusal` as conditions, not five non-empty keys. Before CL-381
    the gate checked that who, what, ev, eff and rcp were non-empty, and
    it published 39 decay-monitor observations that each said "Not a
    retirement". Anything less is a move, and moves are not emitted. Every
    future wiring of a learning-event source MUST route through this gate.
    A passing entry is published with CR-007's contract fields only
    (`LEARNED_FIELDS`)."""
    out = []
    for e in candidates or []:
        if cr007_refusal(e, resolve) is None:
            out.append({k: e.get(k) for k in LEARNED_FIELDS})
    return out


_ENTRY_ID = re.compile(r'"entry_id":\s*"([^"]*)"')

#: The resolver's index, kept across emits: (store realpath, event literal)
#: -> {"size": bytes indexed (whole lines only), "head": the first 4 KiB,
#: "rows": {entry_id: row}}. An emit only reads the bytes appended since the
#: last one, because `render_l` runs from three loops and a full scan of the
#: fabric ledger costs ~3.6 s (measured 2026-11-12, 76 MB, 112,084 rows).
#: A store that SHRANK or whose first 4 KiB changed is re-indexed from the
#: start. Stated limit: a same-or-larger in-place rewrite that keeps the
#: head is not seen here; the fabric ledger is append-only by its own
#: writer, and an in-place rewrite of a store is the append-only and
#: store-floor monitors' to catch, not this reader's.
_RESOLVE_INDEX: dict = {}
_HEAD = 4096


def _index_for(path: str, event):
    """The (path, event) index brought up to the file's current end, or None
    when the store cannot be read."""
    import io as _io
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            head = fh.read(_HEAD)
    except OSError:
        return None
    key = (path, event)
    ix = _RESOLVE_INDEX.get(key)
    if ix is None or size < ix["size"] or head[:len(ix["head"])] != ix["head"]:
        ix = {"size": 0, "head": b"", "rows": {}}
        _RESOLVE_INDEX[key] = ix
    if size > ix["size"]:
        try:
            with open(path, "rb") as fh:
                fh.seek(ix["size"])
                data = fh.read(size - ix["size"])
        except OSError:
            return None
        whole = data[:data.rfind(b"\n") + 1]   # a torn tail waits for its \n
        needle = f'"{event}"' if event else None
        text = whole.decode("utf-8", errors="replace")
        for line in _jsonl_rows.lines(_io.StringIO(text)):
            if needle is not None and needle not in line:
                continue
            m = _ENTRY_ID.search(line)
            if m is None:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("entry_id") is not None:
                ix["rows"][str(row["entry_id"])] = row
        ix["size"] += len(whole)
        ix["head"] = head
    return ix


def ledger_resolver(root: str):
    """`resolve(store, ids, event=None)` for the gate: the rows of `store`
    (a path relative to `root`, never outside it) whose ``entry_id`` is in
    `ids`, or None when any id is absent or the store cannot be read. When
    the receipt names the reproducing rows' `event`, only lines carrying
    that literal are indexed (744 of 112,084 for the fabric's
    FOCUS_DECISION rows); either way the index is kept across emits and
    only appended bytes are read (`_RESOLVE_INDEX`)."""
    base = os.path.realpath(root)

    def resolve(store, ids, event=None):
        rel = str(store).replace("\\", "/")
        if os.path.isabs(rel) or ".." in rel.split("/"):
            return None
        path = os.path.realpath(os.path.join(base, rel))
        if not path.startswith(base + os.sep):
            return None
        ix = _index_for(path, str(event) if event else None)
        if ix is None:
            return None
        want = sorted({str(i) for i in ids})
        if any(i not in ix["rows"] for i in want):
            return None
        return [ix["rows"][i] for i in want]

    return resolve


def _learned(root: str = None) -> list:
    """Candidates are CHANGE receipts on the MX-07 chain (CL-381, ruled in
    addendum 886, option a): each names the component, the parameter or
    label, its old and new values, the evidence (window, n, source), the
    downstream effect and the ledger rows that reproduce it, all written by
    `scripts/receipt_events.py` at the event. Lesson receipts stay on the
    chain as evidence and are NOT offered: a lesson is an observation, and
    the 39 published before CL-381 each said "Not a retirement". The gate
    stands between the candidates and the emit, and reads the ledger to
    reproduce each one. This function offers, the gate decides."""
    if root is None:
        return learned_gate([])
    path = receipts.chain_path(root)
    if not os.path.exists(path):
        return None      # store ABSENT -> key omitted (fixture + [SIM]);
                         # [] is reserved for a chain that EXISTS and
                         # holds no qualifying change — the chaos drill
                         # holds the two apart (2026-09-16)
    if receipts.verify(path)["posture"] != receipts.VALID:
        return learned_gate([])
    rows, _ = receipts._read_rows(path)
    cands = []
    for r in rows:
        if r.get("kind") != "change":
            continue
        ev = r.get("event") or {}
        if not isinstance(ev, dict):
            continue
        cands.append({"t": r.get("t"),
                      "crew": str(ev.get("crew", "")),
                      "who": str(ev.get("component", "")),
                      "param": ev.get("param"),
                      "old": ev.get("old"), "new": ev.get("new"),
                      "what": str(ev.get("what", "")),
                      "window": ev.get("window"), "n": ev.get("n"),
                      "source": ev.get("source"),
                      "ev": (f"window {ev.get('window')}, n={ev.get('n')}, "
                             f"source {ev.get('source')}"),
                      "eff": str(ev.get("effect", "")),
                      "rcp": receipts.receipt_id(r) + " (unsigned)",
                      "reproduce": ev.get("reproduce")})
    return learned_gate(cands, resolve=ledger_resolver(root))


def _test_import_index(root: str) -> set:
    """C9: module paths (dotted) IMPORTED by any file under tests/. Built
    once per emit from the live tree, so it never goes stale. An import is
    a real dependency; a bare mention in a comment is not (break-test)."""
    idx = set()
    tdir = os.path.join(root, "tests")
    try:
        names = os.listdir(tdir)
    except OSError:
        return idx
    for fn in names:
        if not fn.endswith(".py"):
            continue
        try:
            with open(os.path.join(tdir, fn), encoding="utf-8") as fh:
                for ln in fh:
                    s = ln.strip()
                    if s.startswith("import ") or s.startswith("from "):
                        idx.add(s)
        except OSError:
            continue
    return idx


def _grade_component(root: str, row: dict, test_imports: set) -> tuple:
    """(grade, basis) for one part. present+tested -> ok; present+untested
    -> watch; any ref missing -> absent. Real, reproducible; never a
    maturity claim dressed as health."""
    refs = row.get("implementation_refs") or []
    if not refs:
        return "watch", "no implementation refs to check"
    missing = [r for r in refs
               if not os.path.exists(os.path.join(root, r))]
    if missing:
        return "absent", f"{len(missing)} of {len(refs)} ref(s) missing"
    # tested = some test IMPORTS a module derived from any ref path
    mods = set()
    for r in refs:
        if r.endswith(".py"):
            mods.add(r[:-3].replace("/", ".").replace("\\", "."))
    # require a real import LINE (defense in depth, per C9 MC): a bare
    # mention in a comment must never count as test coverage.
    tested = any(
        (imp.startswith("import ") or imp.startswith("from "))
        and any(m in imp for m in mods)
        for imp in test_imports)
    if tested:
        return "ok", f"{len(refs)} ref(s) present, imported by a test"
    return "watch", f"{len(refs)} ref(s) present, no test imports it"


#: subpackage -> crew, so every real module maps to one of the four
#: crews. Complete cover of the adaptive_apex tree (2026-09-16).
_AREA_CREW = {
    "prospecting": "Look", "data_vendors": "Look", "series": "Look",
    "features": "Look", "indicators": "Look",
    "runtime": "Make", "execution": "Make", "connectors": "Make",
    "strategy": "Make", "alpha": "Make",
    "testing": "Prove", "strategy_testing": "Prove", "research": "Prove",
    "stats": "Prove", "replay": "Prove",
    "health": "Health", "governance": "Health", "compliance": "Health",
    "contracts": "Health", "evidence": "Health", "reporting": "Health",
}


def _first_doc_sentence(path: str) -> str:
    """First sentence of a module's docstring — its own description of
    what it is. Cheap parse; no import."""
    try:
        src = open(path, encoding="utf-8").read(4000)
    except OSError:
        return ""
    import re
    m = re.search(r'"""(.+?)"""', src, re.S) or \
        re.search(r"'''(.+?)'''", src, re.S)
    if not m:
        return ""
    doc = " ".join(m.group(1).split())
    for stop in (". ", " — ", " - "):
        if stop in doc:
            return doc.split(stop)[0][:100]
    return doc[:100]


def _components(root: str) -> Optional[dict]:
    """C9 + completeness (2026-09-16): the FULL component census — every
    module under adaptive_apex/ (the harness `scenarios/` excluded), not
    the curated 65-row capability matrix which missed the regime
    estimator, backtester, cost registry, connectors and more. Each is
    graded REALLY: present+tested (ok) vs present+untested (watch),
    measured from the filesystem + the test-import index. Crew is the
    module's own subpackage. A missing tree omits the key (fixture [SIM])."""
    import glob
    base = os.path.join(root, "adaptive_apex")
    if not os.path.isdir(base):
        return None
    test_imports = _test_import_index(root)
    graded = watch = 0
    sample = []
    registry = []
    paths = sorted(glob.glob(os.path.join(base, "**", "*.py"),
                             recursive=True))
    for p in paths:
        rel = os.path.relpath(p, root).replace("\\", "/")
        if rel.endswith("__init__.py") or "/scenarios/" in rel:
            continue
        area = rel.split("/")[1] if rel.count("/") >= 1 else "runtime"
        crew = _AREA_CREW.get(area, "Make")
        grade, basis = _grade_component(root, {"implementation_refs": [rel]},
                                        test_imports)
        # a scanned module always EXISTS, so grade is ok|watch, never absent
        if grade == "ok":
            graded += 1
        else:
            grade = "watch"
            watch += 1
        name = rel[len("adaptive_apex/"):]
        desc = _first_doc_sentence(p) or basis
        health = "fine" if grade == "ok" else "watch"
        registry.append([name, desc, crew, health, 0])
        if len(sample) < 4:
            sample.append([name, grade, basis])
    return {"total": len(registry), "graded": graded, "watch": watch,
            "notGraded": 0, "sample": sample, "registry": registry}


def _component_crew(row: dict) -> str:
    """A part's crew, derived from where its code lives — real, not a
    fixture label. Look=prospecting, Make=creation/research,
    Prove=testing, Health=assurance/health/runtime."""
    # the component NAME is the authoritative area (its own module
    # namespace); refs are a weaker fallback since a part can import
    # across areas (health.ledger imports a prospecting helper, but it
    # is a Health part).
    name = str(row.get("name") or "").lower()
    refs = " ".join(row.get("implementation_refs") or []).lower()
    for area, crew in (("health", "Health"), ("assurance", "Health"),
                       ("prospect", "Look"), ("fabric", "Look"),
                       ("catalogue", "Look"),
                       ("testing", "Prove"), ("tester", "Prove"),
                       ("scorecard", "Prove"),
                       ("research", "Make"), ("creation", "Make"),
                       ("background", "Make"), ("spawn", "Make")):
        if name.startswith(area) or ("." + area) in name:
            return crew
    for area, crew in (("prospect", "Look"), ("testing", "Prove"),
                       ("research", "Make"), ("creation", "Make"),
                       ("background", "Make"), ("health", "Health")):
        if area in refs:
            return crew
    return "Health"


def _drift(root: str) -> dict:
    """surveyed = the layer map's own nightly derivation time (its mtime),
    NEVER now() at emit (CR-008). Chain rows are emitted only where the
    clause -> repo -> test chain is COMPLETE and backend-real ('a line is
    drawn only where the chain is complete'); every row here is aligned, so
    no why/wo is owed. The non-aligned candidates wait on real work orders
    rather than invented ids."""
    # G-18 (2026-09-16): surveyed reads the RECURRING survey's newest
    # walk (scripts/run_drift_survey.py, nightly). The layer-map mtime
    # stays as the fallback so an estate that has never surveyed still
    # states a real timestamp of a real derivation, clearly labelled.
    surveys = _tail_jsonl(os.path.join(root,
                                       "data/health/drift_surveys.jsonl"),
                          n=1)
    if surveys:
        surveyed = (f"{surveys[-1].get('run_on')} "
                    f"(recurring survey, {surveys[-1].get('aligned')}/"
                    f"{surveys[-1].get('chains')} aligned)")
    else:
        lm_path = os.path.join(root, "data/health/layer_map.json")
        try:
            surveyed = time.strftime(
                "%Y-%m-%d %H:%M",
                time.localtime(os.path.getmtime(lm_path))) \
                + " (layer-map fallback; no survey has run)"
        except OSError:
            surveyed = "never — layer map absent"
    candidates = [
        {"cl": "C-1.1", "f": "envelopes",
         "repo": "adaptive_apex/execution/cost_registry.py",
         "test": "tests/test_cost_registry_conformance.py (side "
                 "validation: no short side)", "st": "aligned"},
        {"cl": "C-1.2", "f": "orders",
         "repo": "adaptive_apex/execution/cost_registry.py",
         "test": "tests/test_cost_registry_conformance.py (BUY|"
                 "SELL_TO_CLOSE only)", "st": "aligned"},
        {"cl": "C-2.1", "f": "compliance",
         "repo": "adaptive_apex/runtime/pipeline.py",
         "test": "tests/test_screening_as_of.py", "st": "aligned"},
        {"cl": "C-3.1", "f": "money",
         "repo": "adaptive_apex/execution/cost_registry.py",
         "test": "tests/test_cost_registry_pipeline_integration.py",
         "st": "aligned"},
        {"cl": "C-3.2", "f": "changes",
         "repo": "MILESTONE_LEDGER.md (append-only, strike-with-note)",
         "test": "tests/test_claude_md_makes_no_stale_claims.py",
         "st": "aligned"},
        {"cl": "C-3.3", "f": "gaps",
         "repo": "adaptive_apex/execution/cost_registry.py (stated_gaps)",
         "test": "tests/test_cost_registry_conformance.py (t7: gaps "
                 "declared, never zero)", "st": "aligned"},
    ]
    # 'aligned' is DERIVED at emit, not asserted at authorship (review
    # note): a row stays in the chain only while its repo artefact and its
    # named test file both still exist on disk — a deleted pin drops the
    # row rather than leaving L claiming an alignment nothing enforces.
    # (PASS state is the suite's job; existence is this walk's.)
    chain = []
    for row in candidates:
        repo_file = row["repo"].split(" ")[0]
        test_file = row["test"].split(" ")[0]
        if os.path.exists(os.path.join(root, repo_file)) \
                and os.path.exists(os.path.join(root, test_file)):
            chain.append(row)
    return {"surveyed": surveyed,
            "by": "surveyed: layer map's own nightly derivation (H35a); "
                  "chain: backend enforcement joins re-verified on disk at "
                  "each emit (existence, not pass state — the suite owns "
                  "pass state)",
            "chain": chain}


def _money() -> dict:
    """Zeros are the truth: no live book exists (Stage 1, goal contract M5
    gates it). The goal is the ratified HZ2 figure. Nothing here is [SIM] —
    zero money is a real, witnessed zero."""
    return {"total": 0, "goal": GOAL_GBP, "month": 0, "pace": 0}


def _status(root: str, today: str) -> str:
    rows = _tail_jsonl(os.path.join(root,
                                    "data/health/harness_ledger.jsonl"))
    if rows is None:
        return "not reporting — harness ledger absent"
    todays = [r for r in rows if r.get("run_on") == today]
    if any(r.get("outcome") == "RED" for r in todays):
        return "attention"
    if any(r.get("outcome") == "AMBER" for r in todays):
        return "watch"
    return "on-track"


# ------------------------------------------------- fan-out (sessions 4+)

def _goal(root: str) -> Optional[dict]:
    versions = _read_json(os.path.join(root, "data/health/goal_contract.json"))
    if not isinstance(versions, list) or not versions:
        return None
    v = versions[-1]
    lines = v.get("lines") or []
    unratified = [l for l in lines if not l.get("ratified")]
    milestones, transitions = [], []
    for l in lines:
        lid = str(l.get("line_id", ""))
        dm = str(l.get("done_measure") or "")[:120]
        if lid.startswith(("M", "P")):
            milestones.append([lid,
                               "ratified" if l.get("ratified") else
                               "provisional", dm or "no done-measure"])
        elif lid.startswith("HZ"):
            transitions.append([lid, str(l.get("text") or "")[:100]])
    version = str(v.get("version") or v.get("contract_version")
                  or f"v{len(versions)} (list position — no version "
                     "field in the record)")
    ratified_by = v.get("ratified_by")
    return {"version": f"GC-{version}",
            "visionGaps": len(unratified),
            "deskQ": ((f"none open — every line ratified"
                       + (f" (ratified_by: {ratified_by})" if ratified_by
                          else ""))
                      if not unratified else
                      f"{len(unratified)} line(s) await ratification"),
            "milestones": milestones or [["none", "—", "no lines parsed"]],
            "transitions": transitions or [["none", "no horizon lines"]]}


def _changes(root: str) -> Optional[list]:
    """Last ledger addenda, newest first — headers only, verbatim titles."""
    path = os.path.join(root, "MILESTONE_LEDGER.md")
    if not os.path.exists(path):
        return None
    heads = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r"## Addendum (\d+) — (.+?) \((\d{4}-\d\d-\d\d)\)",
                             line)
                if m:
                    heads.append(m.groups())
    except OSError:
        return None
    return [{"t": f"Addendum {n}: {title[:110]}", "tags": ["ledger"],
             "when": when} for n, title, when in heads[-4:]][::-1]


def _as_of(root: str, now: float) -> str:
    """A11 (2026-09-18, charter build order): ONE date. This used to pack
    the emit stamp AND the tester cycle into one string ("Fri 18 Sep, 14:30
    · tester cycle 2026-09-03"); two consumers each picked a different
    date and the masthead disagreed with the greeting by fifteen days
    (charter B-009). The cycle now lives in loops.cycle_on."""
    return time.strftime("%a %d %b, %H:%M", time.localtime(now))


def _tester_cycle(root: str) -> str:
    lp = _tail_jsonl(os.path.join(root, "data/tester/loop_progress.jsonl"),
                     n=1)
    return str(lp[-1].get("cycle_on")) if lp else "no cycle on record"


def _tick(now: float, n_sections: int) -> str:
    return (f"render_pages · {time.strftime('%H:%M:%S', time.localtime(now))}"
            f" · ledgers → L · {n_sections} sections live · one file, "
            "re-read each tick")


def _perf(root: str) -> Optional[dict]:
    rows = _paper_book(root)
    if not rows:
        return None
    eqs = [r.get("equity") for r in rows if isinstance(r.get("equity"),
                                                       (int, float))]
    bench = next((r["equity"] for r in rows
                  if r.get("strategy_id") == "BH-ISUS-001"), None)
    mean = sum(eqs) / len(eqs) if eqs else 1.0
    return {"ret": f"{(mean - 1) * 100:+.1f}% mean paper equity "
                   f"({len(eqs)} legs) — PAPER, no live book",
            "bench": (f"{(bench - 1) * 100:+.1f}% ISUS benchmark twin (paper)"
                      if bench else "benchmark twin not on the book"),
            "worst": f"{(min(eqs) - 1) * 100:+.1f}% worst paper leg"
                     if eqs else "not measured",
            "ceiling": "no ruled drawdown ceiling on the paper book — "
                       "T2's budget gate is the money bound",
            # Full-liveness mandate 2026-09-16: the gaps page's
            # "currently −x%" figure stops being fixture — this is the
            # book-mean's REAL drawdown from its own history peak,
            # measured from the same store as everything above.
            "dd_now": _paper_dd_now(root)}


def _paper_bar_series(root: str) -> Optional[dict]:
    """{state key: [(bar date, equity), ...]} over the WHOLE paper store,
    one point per bar (`L12 CR-FORWARD-EXPOSURE`, 2026-10-07, CL-08).

    The two readers below took `_tail_jsonl(..., n=5000)`, which reads the
    last 200 KB whatever `n` says — about 1,000 rows, one and a half data
    days at ~690 cycle snapshots a day — and treated each SNAPSHOT as a
    point. The drawdown therefore spanned a bar or two and aligned
    strategies by ROW INDEX, and the 30-point sparkline was 30 copies of
    the same few bars. None = the store is absent, never an empty book."""
    path = os.path.join(root, "data/tester/t1_state.jsonl")
    if not os.path.exists(path):
        return None
    out: dict = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                sid, eq = r.get("strategy_id"), r.get("equity")
                pts = r.get("bar_equity")
                if not sid:
                    continue
                if isinstance(pts, list) and pts:
                    for d, e in (x for x in pts if isinstance(x, list)
                                 and len(x) == 2):
                        out.setdefault(sid, {})[str(d)] = float(e)
                elif (isinstance(r.get("last_date"), str)
                      and isinstance(eq, (int, float))):
                    out.setdefault(sid, {})[r["last_date"]] = float(eq)
    except OSError:
        return None
    return {k: sorted(v.items()) for k, v in out.items() if v}


def _paper_dd_now(root: str) -> str:
    series = _paper_bar_series(root) or {}
    if not series:
        return "not measured — no paper history"
    # the book mean BY BAR DATE: each strategy enters on its first bar and
    # carries its last equity across a date it has no bar for
    dates = sorted({d for v in series.values() for d, _ in v})
    last, means = {}, []
    for d in dates:
        for k, v in series.items():
            for dd, e in v:
                if dd == d:
                    last[k] = e
        if last:
            means.append(sum(last.values()) / len(last))
    peak, dd = -1e9, 0.0
    for m in means:
        peak = max(peak, m)
        dd = min(dd, (m - peak) / peak * 100 if peak > 0 else 0.0)
    cur = (means[-1] - peak) / peak * 100 if peak > 0 else 0.0
    return (f"current {cur:+.2f}% from book-mean peak · worst "
            f"{dd:+.2f}% (paper, measured from t1 history, "
            f"{len(dates)} bar dates)")


def _lq() -> list:
    """H32's five questions, order fixed by CR-015 — order is contract."""
    return ["improving", "disciplined", "not overfitting", "not frozen",
            "forgets correctly"]


def _attest(root: str, today: str) -> Optional[dict]:
    rows = _tail_jsonl(os.path.join(root,
                                    "data/health/harness_ledger.jsonl"),
                       n=5000)
    if rows is None:
        return None
    todays = [r for r in rows if r.get("run_on") == today]
    seeded = sum(1 for r in todays if r.get("seed") is not None)
    snaps = _read_json(os.path.join(root,
                                    "data/health/append_only_snapshots.json"))
    return {"line": f"harness ledger: {len(todays)} receipts dated {today} "
                    f"(tail window) · append-only snapshots "
                    f"{'tracked' if snaps else 'ABSENT'} · "
                    f"{seeded}/{len(todays)} receipts carry seeds "
                    "(counted, not asserted)",
            "gap": "per-component grading not yet stored (components card "
                   "reads not-graded); learner report cards fold the H32 "
                   "receipts (learnerCards) - five spec learners have no "
                   "analyzer yet"}


def _authority(root: str) -> Optional[dict]:
    ladder = _read_json(os.path.join(root,
                                     "data/health/authority_ladder.json"))
    if not ladder:
        return None
    suites = []
    for name, s in sorted(ladder.items()):
        suites.append([name, f"mutation recall {s.get('mutation_recall')} · "
                             f"false alarms {s.get('false_alarms')} · "
                             f"rung {s.get('rung')}"])
    return {"suites": suites}


def _arch(root: str, today: str = "") -> Optional[dict]:
    rep = _read_json(os.path.join(root,
                                  "data/health/full_assurance_report.json"))
    if not rep:
        return None
    v9 = rep.get("v9_surfaces") or {}
    # The vault-scan figures are READ from the report's own VAULT line
    # (regenerated nightly) — never restated as constants (review gap 4).
    gov = "vault scan not present in the last assurance report"
    try:
        txt = open(os.path.join(root,
                                "data/health/full_assurance_report.txt"),
                   encoding="utf-8").read()
        m = re.search(r"VAULT.*?:\s*(.+)", txt)
        if m:
            gov = "vault scan (last run): " + m.group(1).strip()[:160]
    except OSError:
        pass
    proposed, questions = _cr_counts()
    n_cr = len(proposed) + len(questions)
    props = ([[f"Sign the {n_cr} open CR draft(s)",
               "WAITING · unblocks missing/wrong-shape keys",
               "owner: Hussain"]] if n_cr else
             [["none waiting", "—", "—"]])
    from datetime import date

    from adaptive_apex.compliance.eligibility_registry import (
        INTERIM_HOLD_EXPIRES_ON, interim_hold_status,
    )
    # `X02 CP-G5LAPSE`: DERIVED from the owning constant, with the
    # countdown, so the blocker cannot read the same on the last day
    # as it did three months out.
    _g5 = (interim_hold_status(date.fromisoformat(today)) if today
           else {"state": "NO AS-OF",
                 "line": f"G5 interim hold acceptance lapses "
                         f"{INTERIM_HOLD_EXPIRES_ON.isoformat()}; no "
                         f"as-of date supplied, so no countdown"})
    return {"drift": f"{v9.get('h35a_scope', 'spec scope not reported')} · "
                     "layer map RATIFIED, rows derived nightly (H35a)",
            "gov": gov,
            "props": props,
            "blockers": ([[f"CR signatures ({n_cr})",
                           " ".join(proposed + questions)[:80]
                           + " — owner: Hussain"]] if n_cr else [])
                        + [[f"G5 interim hold acceptance [{_g5['state']}]",
                            _g5["line"][:160] + " — dated clause, vault "
                            "open-items"]]}


def _nearmiss(root: str) -> Optional[dict]:
    """DERIVED from the harness ledger's alarm receipts (review gap 9: a
    frozen sentence can never show the next near-miss)."""
    rows = _tail_jsonl(os.path.join(root,
                                    "data/health/harness_ledger.jsonl"),
                       n=5000)
    if rows is None:
        return None
    ambers = [r for r in rows if r.get("outcome") in ("AMBER", "RED")
              and str(r.get("question_id", "")).startswith("WATCH.")]
    if ambers:
        last = ambers[-1]
        tester = (f"{len(ambers)} watcher alarm(s) in the ledger tail; "
                  f"latest {last.get('run_on')} {last.get('outcome')} "
                  f"{last.get('question_id')}: "
                  + str(last.get("detail", ""))[:110])
    else:
        tester = ("no watcher alarms in the ledger tail window — quiet, "
                  "as measured")
    return {"tester": tester,
            "silences": "no silence register exists — a channel without "
                        "alarms is an UNPROVEN channel, not a calm one "
                        "(store not built; honest absence)"}


def _verdicts(root: str) -> dict:
    return {"due": "none scheduled — no verdict-maturation store exists "
                   "yet (backend_map: due/maturation tracking not found)",
            "sample": [],
            "channels": "not reporting — channel precision/recall begins "
                        "with the first matured verdicts"}


def _workorders(root: str) -> Optional[list]:
    wo_path = os.path.join(root, "data/health/work_orders.jsonl")
    if not os.path.exists(wo_path):
        return None
    findings = {}
    for r in (_tail_jsonl(os.path.join(root,
                           "data/health/findings.jsonl"),
                          n=10_000) or []):
        fid = r.get("finding_id")
        if fid:
            findings[fid] = r
    wo_rows = _tail_jsonl(wo_path, n=10_000)
    if wo_rows is None:
        return None
    rows = [r for r in wo_rows
            if str(r.get("status", "")).upper() == "OPEN"]
    rows.sort(key=lambda r: -(r.get("severity") or 0))
    out = []
    for r in rows[:12]:
        fid = (r.get("finding_ids") or [None])[0]
        f = findings.get(fid, {})
        out.append({
            "id": str(r.get("order_id", "?")),
            "c": str(f.get("component_label")
                     or f"component {r.get('origin_component_no')}"),
            "lens": ",".join(r.get("lenses") or []) or "?",
            "sev": str(r.get("severity", "?")),
            "sym": str(f.get("likely_cause") or fid or "finding on file")[:120],
            "ev": str(f.get("evidence") or "see finding row")[:120],
            "loc": str(f.get("locator") or r.get("locator_commit") or "?")[:80],
            "env": "per finding do-nots",
            "ver": "full verification mandatory (H28)",
            "dont": str(f.get("do_not") or "not recorded")[:100],
            "cls": str(f.get("fix_class") or "?"),
            "origin": str(f.get("loop") or "health"),
        })
    return out


def _escal(root: str, today: str) -> Optional[dict]:
    rows = _tail_jsonl(os.path.join(root, "data/health/findings.jsonl"),
                       n=10_000)
    if rows is None:
        return None
    from collections import Counter
    from datetime import date, timedelta
    cutoff = (date.fromisoformat(today) - timedelta(days=28)).isoformat()
    recent, all_classes = Counter(), Counter()
    for r in rows:
        cls = str(r.get("gap_class") or r.get("lens") or "?")
        all_classes[cls] += 1
        fid = str(r.get("finding_id") or "")
        m = re.search(r"(\d{4}-\d\d-\d\d)", fid)
        if m and m.group(1) >= cutoff:
            recent[cls] += 1
    escalated = [c for c, n in recent.items() if n >= 3]
    top = all_classes.most_common(3)
    return {"chart": "finding-class counts (H33; 3-in-28-days escalates): "
                     + " · ".join(f"{c}: {n}" for c, n in top)
                     + f" · escalated this window: "
                       f"{', '.join(escalated) if escalated else 'none'}",
            "fixes": ([f"{c}: {recent[c]} findings in 28d — over the "
                       "escalation line" for c in escalated]
                      or ["no class over the 3-in-28-days line this "
                          "window"])}


def _trials(root: str) -> Optional[dict]:
    raw = _count_lines(os.path.join(root, "data/trials/kc4_pool.jsonl"))
    if raw is None:
        return None
    passes = _tail_jsonl(os.path.join(root,
                                      "data/loop_state/bg_passes.jsonl"),
                         n=1000)
    ids = {p.get("strategy_id") for p in (passes or [])}
    cut = _read_json(os.path.join(root,
                                  "data/prospecting/bucket_cut_v1.json"))
    clusters = len(set((cut or {}).get("bucket_of", {}).values())) or 0
    return {"raw": raw, "eff": len(ids),
            "clusters": clusters,
            "kc4": "KC4/SPA is the judge's own door (hansen_spa.spa_"
                   "decompose); every registered trial counts against it",
            "zero": []}


def _tiers(root: str) -> dict:
    # CL-546 (F22, 2026-11-11): an ABSENT record is never the count 0.
    # `_count_lines` and `_read_json` return None for exactly that, and the
    # `or 0` / `or {}` here turned a missing paper registry, or a missing T2
    # status, into "admitted 0" / "holding at T1 0" on the page. Each figure
    # now reads from its own record or says the record is absent, by name.
    reg_path, t2_path = "data/tester/registry.jsonl", "data/tester/t2_status.json"
    reg = _count_lines(os.path.join(root, reg_path))
    t2 = _read_json(os.path.join(root, t2_path))
    status = t2.get("status") if isinstance(t2, dict) else None
    if isinstance(status, dict):
        states = [s.get("state") for s in status.values() if isinstance(s, dict)]
        holding = str(sum(1 for s in states if s == "HOLDING_AT_T1"))
        promoted = str(sum(1 for s in states
                           if s in ("PROMOTED", "LIVE", "RAMPING")))
    else:
        holding = promoted = f"ABSENT (no readable {t2_path})"
    admitted = str(reg) if reg is not None else f"ABSENT (no {reg_path})"
    return {"split": "stations T0 parity -> T1 paper -> T2 gate (the "
                     "ruled tester ladder)",
            "survival": f"admitted {admitted} · holding at T1 {holding} · "
                        f"promoted past T2 {promoted}",
            "next": "n>=30 fill floor (T-R3) gates promotion — weeks of "
                    "paper accrual remain"}


def _exams(root: str) -> Optional[dict]:
    passes = _tail_jsonl(os.path.join(root,
                                      "data/loop_state/bg_passes.jsonl"),
                         n=50)
    if passes is None:
        return None
    sample = []
    for p in [x for x in passes if x.get("final_pass")][-3:]:
        doors = p.get("g1_doors") or {}
        ok = sum(1 for v in doors.values() if v == "PASSED")
        sample.append({
            "s": f"{p.get('strategy_id')} · {p.get('family')} on "
                 f"{p.get('instrument')}",
            "gates": f"G1 doors {ok}/{len(doors)} passed",
            "dsr": "DSR not scored at the judge (KC4/SPA is the door)",
            "n": f"effective trials {p.get('effective_trials', '?')}",
            "pbo": "PBO not scored at the judge",
            "kc": (f"KC1 ratio {round(p['kc1_ratio'], 2)}"
                   if isinstance(p.get("kc1_ratio"), (int, float))
                   else "KC1 not recorded")
                  + f" · KC4 SPA p={p.get('kc4_spa_p', 'not recorded')}",
            "f28": "F28 break-points registered at admission, not at the "
                   "judge"})
    return {"sample": sample,
            "multi": {"name": "none",
                      "verdict": "no multi-asset strategy admitted",
                      "parts": "the singles book is the whole book today"},
            "checklist": [["Rule identity", "governed — checklist §E "
                           "(what IS the rule, what fills gaps §E15a)"],
                          ["Provenance", "governed — R1: basis in the "
                           "same breath as the figure"],
                          ["Cost assumption", "governed — registry "
                           "no-default rule reaches paper"]]}


def _targeting(root: str) -> Optional[list]:
    t = _read_json(os.path.join(root,
                                "data/prospecting/targeting_table.json"))
    if not t:
        return None
    rows = t.get("rows") or []
    out = []
    for i, r in enumerate(rows[:8], 1):
        sym = r.get("symbol") or r.get("instrument") or "?"
        out.append([f"{sym} · {r.get('asset_class', '?')}",
                    f"generated {t.get('generated_on')}",
                    f"ranked {i} — index {round(r.get('index_value', 0), 4)}"
                    f" · mode {t.get('mode')}"])
    return out


def _buckets(root: str) -> Optional[dict]:
    cut = _read_json(os.path.join(root,
                                  "data/prospecting/bucket_cut_v1.json"))
    if not cut:
        return None
    from collections import Counter
    counts = Counter(cut.get("bucket_of", {}).values())
    fams = [[str(b), f"{n} members",
             f"membership {cut.get('version', 'v?')}"]
            for b, n in counts.most_common(6)]
    return {"fams": fams or [["unbucketed", "0", "no cut recorded"]],
            "tfs": [["1d", "hunted, all classes"],
                    ["15m/1h", "hunted, crypto only (vendor tier blocks "
                               "non-crypto intraday, addendum 161)"]],
            "census": f"{len(cut.get('bucket_of', {}))} instruments in the "
                      "bucket cut"}


def _fabric(root: str) -> Optional[dict]:
    t = _read_json(os.path.join(root,
                                "data/prospecting/targeting_table.json"))
    k = _read_json(os.path.join(root, "data/prospecting/table_k.json"))
    if not (t or k):
        return None
    return {"universe": "hand file senior · synced + discovered merge "
                        "under it (fail-closed screens decide)",
            "frontier": f"targeting table: {t.get('row_count', '?')} rows, "
                        f"generated {t.get('generated_on', '?')}, mode "
                        f"{t.get('mode', '?')}" if t else "not reporting",
            "density": (f"K={k.get('k')} ({k.get('week')}): "
                        + str(k.get('basis', ''))) if k
                       else "not reporting",
            "coverage": "creation hunts every (instrument, interval) cell "
                        "round-robin; attention front-loads table rows"}


def _edge(root: str) -> dict:
    opp = _read_json(os.path.join(root,
                                  "data/health/opportunity_list.json"))
    if opp is None:
        missed = [["ruled opportunity list",
                   "store absent — not reporting (never a zero from a "
                   "file that was not read)"]]
    else:
        n_opp = len(opp) if isinstance(opp, list) else \
            len(opp.get("opportunities", []))
        missed = [["ruled opportunity list",
                   f"{n_opp} entries replayed through stage probers "
                   "(fix class I) — per-stage receipts in the harness "
                   "ledger"]]
    return {"pred": "no fabric rank-IC measurement on record — the "
                    "predictor vindication ledger is not built",
            "missed": missed,
            "gaps": ["crowding unmeasured", "edge is G6-2's lower-bound "
                     "NET Sharpe — nothing matured to score it yet"]}


def _gaps(root: str) -> list:
    """DERIVED (review gap 6): interim-schedule count read from the cost
    registry itself; budget non-viability read from t2_status; the
    store-absence gaps are structural absences (safe direction)."""
    out = []
    try:
        from adaptive_apex.execution.cost_registry import (
            build_default_registry)
        interim = sum(1 for s in build_default_registry().schedules
                      if "UNMEASURED" in s.schedule_id.upper())
        if interim:
            out.append(f"{interim} cost schedules interim/UNMEASURED — "
                       "stated gaps carried on every resolve")
    except Exception:
        out.append("cost registry unreadable — schedule gap state unknown")
    t2 = _read_json(os.path.join(root, "data/tester/t2_status.json")) or {}
    nv = [b for b in (s.get("budget") for s in
                      (t2.get("status") or {}).values())
          if b and not b.get("viable")]
    if nv:
        out.append(f"{len(nv)} T2 budget(s) NOT VIABLE — e.g. "
                   + str(nv[0].get("basis"))[:120])
    out.append("no per-component grade store; no learner-observation "
               "store; no verdict-maturation store (honest absences)")
    return out


def _data_needs(root: str) -> dict:
    return {"status": [["B1 · fundamentals", "priced, not purchased "
                        "(addendum 234) — appetite grid waits"],
                       ["B2 · volume", "OHLCV cached; venue volume "
                        "single-witness"],
                       ["B7 · intraday non-crypto", "vendor 403 on current "
                        "tier (addendum 161)"],
                       ["B8 · corporate actions", "no owner (recon gap, "
                        "CR-020)"]],
            "ranked": "ranked: B1 unlocks the appetite grid (MX-12 wake); "
                      "B7 unlocks non-crypto intraday hunting"}


def _remedy(root: str) -> list:
    """CURATED restatements of durable ledger records (each row cites its
    addendum and carries its own date) — NOT a live feed; a remedies store
    does not exist yet, and these rows never gain a fourth entry until one
    does (reviewed 2026-09-13, accepted as record-restatement)."""
    return [["fx crosses at T1 (2026-09-11)", "cost schedule was absent "
             "(registry no-default rule)", "remedy APPLIED 2026-09-11: "
             "interim schedules registered + ratified (addenda 266-267)"],
            ["T1 data freeze (2026-09-01..11)",
             "pinned run_on froze every daily cache",
             "remedy APPLIED 2026-09-11: calendar-advance fix + H76 "
             "freshness sensor (addenda 264, 268)"]]


def _effects(root: str) -> list:
    """CURATED cause->effect pairs from dated ledger addenda (same
    record-restatement status as _remedy; an effects store does not
    exist yet)."""
    return [["addendum 264 (2026-09-11) · freeze fix",
             "effect that day: T1 stepped 2026-09-01 -> 09-10 in one "
             "catch-up pass (t1_state rows are the evidence)"],
            ["addendum 265 (2026-09-11) · scorecard regeneration",
             "effect that day: the 5 halted strategies admitted; intake "
             "starvation cleared on the next funnel day"],
            ["addenda 266-267 (2026-09-11) · fx schedules ratified",
             "effect that day: 4 forex strategies entered paper; the "
             "blocked snapshot emptied"]]


def _loops(root: str, now: float) -> dict:
    passes = _count_lines(os.path.join(root,
                                       "data/loop_state/bg_passes.jsonl"))
    fails = _count_lines(os.path.join(root,
                                      "data/loop_state/bg_failures.jsonl"))
    reg = _count_lines(os.path.join(root, "data/tester/registry.jsonl"))
    t2 = _read_json(os.path.join(root, "data/tester/t2_status.json")) or {}
    promoted = sum(1 for s in (t2.get("status") or {}).values()
                   if s.get("state") in ("PROMOTED", "LIVE", "RAMPING"))
    # daemon liveness MEASURED by progress-file freshness (< 3h), not
    # asserted (review gap 5).
    fresh = 0
    for p in ("data/loop_state/bg_progress.jsonl",
              "data/tester/loop_progress.jsonl",
              "data/prospecting/targeting_table.json"):
        try:
            if now - os.path.getmtime(os.path.join(root, p)) < 3 * 3600:
                fresh += 1
        except OSError:
            pass
    # R-HC-VIS fix 3 (2026-09-17): the funnel's THROUGHPUT, from the one
    # measurement the watcher and the nightly also read
    # (health/creation_funnel.py). Lifetime counts above cannot show eight
    # days of zero passes; the window can. The detail is >= 12 chars so
    # the section dot lands by fingerprint (addendum 276). Absent ledgers
    # say so — never an empty recs that reads as "nothing to recommend".
    from adaptive_apex.health.creation_funnel import measure_creation_funnel
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    try:
        funnel = measure_creation_funnel(root, today)
    except OSError:
        funnel = None
    if funnel is None:
        recs = [["Creation funnel", "store absent — not reporting "
                 "(bg_passes/bg_failures unreadable)"]]
        window = ""
    else:
        recs = [[f"Creation funnel: {funnel['state']}",
                 str(funnel["statement"])]]
        window = (f" · {funnel['window_days']}d window: "
                  f"{funnel['passes_in_window']} passes / "
                  f"{funnel['judged_in_window']} judged")
    recs.extend(_door_rows(root, now))
    return {"line": f"{fresh}/3 loops with fresh progress (<3h) · "
                    f"{passes or 0} final passes / {fails or 0} judged "
                    f"failures · {reg or 0} admitted to paper · "
                    f"{promoted} promoted to live{window}",
            "recs": recs}


#: C8 RULED 2026-09-19 (addendum 317): a read-only replay per door. Basis
#: per door from research/robustness_gate.assemble (R-CL-15's doors):
DOOR_BASIS = {
    "sample_sufficiency": "threshold: the MinTRL (minimum track record "
                          "length) per trial - R-CL-15 door 1",
    "drawdown_envelope": "threshold: R-CL-16's calculated drawdown limit "
                         "per trial (research/drawdown_limit)",
    "cost_speed_limit": "threshold: the family cost ceiling - UNMEASURED "
                        "(open item #36); a ceiling is not invented to let "
                        "the door pass, so CANNOT_EVALUATE is the honest "
                        "verdict today",
    "parameter_plateau": "threshold: parameter_plateau.evaluate's verdict "
                         "- R-CL-15 door 2",
    "regime_lag": "threshold: regime-lag test - R-CL-15 door 3",
    # break-test 2026-09-19: the KC doors' thresholds were paraphrased here
    # from their names, which is invention; they now point at their owner.
    "kc1_risk_gate": "threshold: as assembled by research/robustness_gate "
                     "(KC1) - not restated here",
    "kc2_return_floor": "threshold: as assembled by research/robustness_gate "
                        "(KC2) - not restated here",
    "kc3_fragility": "threshold: as assembled by research/robustness_gate "
                     "(KC3) - not restated here",
}


#: C8b: the replay's STEP per door — a priori, UNRULED, stated with its
#: unit; the C8 ruling reserves threshold CHANGES for rulings, this is a
#: read-only replay of the judged rows at threshold ± one step. `cmp` is
#: the door's own comparison (value cmp threshold passes), as assembled in
#: research/robustness_gate. Verdict-only doors have no replay.
DOOR_STEP = {
    "sample_sufficiency": (">=", 1.0, "one observation"),
    "regime_lag": ("<", 1.0, "one bar"),
    "drawdown_envelope": ("<=", 0.01, "one percentage point of loss"),
    "cost_speed_limit": ("<=", 0.1, "0.1 SR/yr of cost"),
    "kc1_risk_gate": (">", 0.05, "0.05 of the risk ratio"),
    "kc2_return_floor": (">", 0.05, "0.05 of the return ratio"),
}


#: THE SCALE EACH STEP IN `DOOR_STEP` WAS MEASURED ON (L05, 2026-10-05). A
#: step is a quantity in a unit, and a record now DECLARES what its pair is
#: measured in: where the two differ, the step is not taken. `DOOR_STEP` keeps
#: its three-tuple shape so nothing that unpacks it changes.
#:
#: WHY THIS IS NEEDED. KC1 and KC2 each have three arms and the arms do not
#: share a scale: the sign-crossed arm compares two return-per-maxDD figures
#: directly, the ratio arm compares a ratio against 1.0. A step of "0.05 of the
#: risk ratio" has no meaning on the first. On the 2,192 records measured on
#: 2026-10-05, 354 KC1 and 342 KC2 were having that step taken on them anyway
#: — and `pass_now` was being reported opposite to their stored state.
DOOR_SCALE = {
    "sample_sufficiency": "observations",
    "regime_lag": "bars",
    "drawdown_envelope": "fraction of equity",
    "cost_speed_limit": "SR/yr",
    "kc1_risk_gate": "ratio",
    "kc2_return_floor": "ratio",
}


def _passes(cmp: str, value: float, threshold: float) -> bool:
    return {">=": value >= threshold, ">": value > threshold,
            "<=": value <= threshold, "<": value < threshold}[cmp]


def door_replay(rows: list, door: str) -> dict:
    """The ±1-step replay for one door over judged rows that persisted
    values (C8b). looser: passes if the threshold moved one step in the
    passing direction; tighter: one step the other way. Rows without a
    numeric value AND threshold are counted apart, never guessed.

    AMENDED 2026-10-05 (L05 `CR-DOOR-SELF-STATING`, fault CL-79). The
    comparison is READ FROM THE RECORD where the record declares one, instead
    of being taken from `DOOR_STEP` for every row of the door. Three counts
    are new and the old ones keep their names:

    * `pass_now` uses each record's OWN comparison, so it can no longer read
      opposite to the stored state;
    * `step_absent` counts records whose declared SCALE is not the one this
      door's step was measured on. **Those contribute no digits** — not to
      `pass_looser`, not to `pass_tighter`, not to `pass_now` — because a step
      of 0.05 "of the risk ratio" taken on a difference of return-per-maxDD is
      a number with no basis, and the estate's rule for that is ABSENT with the
      reason, never a figure;
    * `legacy` counts records written before the declaration existed. They fall
      back to `DOOR_STEP`'s comparison, which is what produced them, and are
      REPORTED as legacy rather than read as verified.

    AMENDED 2026-11-19 (F02 / CL-79, ruling R-CL79-1 = L05.a, RULED B-s,
    ledger note 5a50f593). A record whose declared `branch` is one the rule's
    owner declares GATE-FREE for this door
    (`kill_criteria.GATE_FREE_BRANCHES`, the difference arms) is counted in
    `structural`, never in `step_absent`: the gate does not enter its
    expression, so a step of the gate moves none of them — a known zero, not
    an absence. `structural_pass` is how many of them pass at every step.
    They are NOT folded into `pass_looser` / `pass_tighter`, so the stepped
    figures stay the sensitivity of the records a step can move.
    """
    from adaptive_apex.strategy_testing.kill_criteria import (
        GATE_FREE_BRANCHES)
    spec = DOOR_STEP.get(door)
    if spec is None:
        return {"replay": None, "note": "verdict-only door: no value to replay"}
    cmp, step, unit = spec
    step_scale = DOOR_SCALE.get(door)
    gate_free = GATE_FREE_BRANCHES.get(door, frozenset())
    sign = 1.0 if cmp in (">=", ">") else -1.0     # looser = lower bar for >= doors
    with_values = no_values = step_absent = legacy = 0
    structural = structural_pass = 0
    now_pass = loose_pass = tight_pass = 0
    for r in rows:
        dv = ((r.get("g1_door_values") or {}).get(door)) or {}
        v, t = dv.get("value"), dv.get("threshold")
        if not isinstance(v, (int, float)) or not isinstance(t, (int, float)):
            no_values += 1
            continue
        declared = dv.get("comparison")
        scale = dv.get("scale")
        if declared is None and "comparison" not in dv:
            # pre-declaration record: DOOR_STEP's comparison IS what wrote it.
            legacy += 1
            declared, scale = cmp, step_scale
        elif declared is None:
            # the record declares it has no single comparison (a verdict the
            # pair does not express). Nothing to replay, and nothing invented.
            step_absent += 1
            continue
        if dv.get("branch") in gate_free:
            # R-CL79-1: the gate does not enter this arm; a step moves none.
            structural += 1
            structural_pass += _passes(declared, v, t)
            continue
        if step_scale is not None and scale not in (step_scale, None, ""):
            step_absent += 1
            continue
        with_values += 1
        now_pass += _passes(declared, v, t)
        loose_pass += _passes(declared, v, t - sign * step)
        tight_pass += _passes(declared, v, t + sign * step)
    return {"replay": {"with_values": with_values, "no_values": no_values,
                       "pass_now": now_pass, "pass_looser": loose_pass,
                       "pass_tighter": tight_pass, "step": step, "unit": unit,
                       "cmp": cmp, "step_absent": step_absent,
                       "legacy": legacy, "step_scale": step_scale,
                       "structural": structural,
                       "structural_pass": structural_pass},
            "note": None}


def _door_rows(root: str, now: float, window_days: int = 7) -> list:
    """Per G1 door, over the funnel's window: FAILED / PASSED /
    CANNOT_EVALUATE counts from the judged rows, the threshold's basis, and
    the replay's honest state. The judged rows carry VERDICTS, not the
    values and thresholds each trial faced, so a replay at +-1 step is NOT
    computable from them - stated, never estimated. Persisting door values
    is build order C8b."""
    rows = _tail_jsonl(os.path.join(root, "data/loop_state/bg_failures.jsonl"),
                       n=4000)
    if rows is None:
        return [["Doors", "judged rows unreadable - not reporting"]]
    cutoff = time.strftime("%Y-%m-%d", time.localtime(now - window_days * 86400))
    counts = {}
    n = 0
    windowed = []
    for r in rows:
        if str(r.get("run_on", ""))[:10] < cutoff:
            continue
        n += 1
        windowed.append(r)
        for door, verdict in (r.get("g1_doors") or {}).items():
            counts.setdefault(str(door), {})
            v = str(verdict)
            counts[str(door)][v] = counts[str(door)].get(v, 0) + 1
    out = []
    for door, c in sorted(counts.items(), key=lambda kv: -kv[1].get("FAILED", 0)):
        rp = door_replay(windowed, door)
        # R-CL79-1 (ruled B-s, ledger note 5a50f593): the difference-arm
        # records are a declared STRUCTURAL count, printed with the limit the
        # contrary source names (the arm switch is not measured here).
        structural_txt = ""
        if rp["replay"] is not None and rp["replay"].get("structural"):
            R = rp["replay"]
            structural_txt = (
                f" · {R['structural']} rows on a difference arm do not read "
                f"the gate: a step of it moves none of them "
                f"({R['structural_pass']} pass at every step; addendum 130, "
                f"R-CL79-1); their verdict turns on the comparator's sign, "
                f"which this line does not measure")
        if rp["replay"] is None:
            replay_txt = " · replay at ±1 step: " + rp["note"]
        elif rp["replay"]["with_values"] == 0 and not rp["replay"].get("structural"):
            R = rp["replay"]
            replay_txt = (" · replay at ±1 step: no judged row in the window "
                          "persisted this door's value yet (C8b persists them "
                          "from 2026-09-19; " + str(R["no_values"])
                          + " rows pre-date it)"
                          # L05: a window where EVERY record is on another
                          # scale is not an absence of values — say which.
                          + (f" · and {R['step_absent']} rows declare a "
                             f"comparison on another scale than this step's "
                             f"({R['step_scale']}): ABSENT, not zero"
                             if R.get("step_absent") else ""))
        else:
            R = rp["replay"]
            replay_txt = (f" · replay at ±1 step ({R['unit']}, over "
                          f"{R['with_values']} rows with values): pass now "
                          f"{R['pass_now']} · looser {R['pass_looser']} · "
                          f"tighter {R['pass_tighter']}"
                          + (f" · {R['no_values']} rows pre-date value "
                             "persistence" if R["no_values"] else "")
                          # L05 (2026-10-05, fault CL-79): the rows WITHHELD
                          # from the step, and why. A step measured on one
                          # scale taken on another is a number with no basis,
                          # and the estate's rule for that is ABSENT with the
                          # reason — so the reason is printed, never implied by
                          # a smaller denominator.
                          + (f" · {R['step_absent']} rows WITHHELD: their arm "
                             f"declares a comparison on another scale than "
                             f"this step's ({R['step_scale']}), so no ±1 step "
                             f"is taken on them"
                             if R.get("step_absent") else "")
                          + structural_txt
                          + (f" · {R['legacy']} rows pre-date the declaration "
                             f"and are read under this door's own table"
                             if R.get("legacy") else "")
                          + " · a threshold change is a ruling, not a dial")
        out.append([f"Door {door}",
                    f"{window_days}d window, {n} judged: FAILED "
                    f"{c.get('FAILED', 0)} · PASSED {c.get('PASSED', 0)} · "
                    f"CANNOT_EVALUATE {c.get('CANNOT_EVALUATE', 0)} · "
                    + DOOR_BASIS.get(door, "threshold: see robustness_gate")
                    + replay_txt])
    return out


def _latency(root: str) -> dict:
    wip = _wip(root) or {"cap": WIP_CAP, "open": "?"}
    proposed, questions = _cr_counts()
    n_cr = len(proposed) + len(questions)
    return {"constraint": (f"binding constraint: {n_cr} CR draft(s) await "
                           "the owner's signature (charter change control)"
                           if n_cr else
                           "no CR drafts waiting — constraint is paper "
                           "accrual toward the T-R3 fill floor"),
            "wip": f"work orders OPEN {wip['open']} vs cap {wip['cap']} — "
                   + ("OVER CAP" if isinstance(wip["open"], int)
                      and wip["open"] > wip["cap"] else "inside cap"),
            "lanes": "tester hourly · watcher 5 min · nightly 02:30 · "
                     "emits per cycle + on alarms"}


def _envelopes(root: str) -> Optional[list]:
    """CR-019 shape, all real: per-class rows from the T2 budget objects
    and the sign-off's class coverage. sim=true throughout — the cost
    model is interim/unmeasured (law 11)."""
    t2 = _read_json(os.path.join(root, "data/tester/t2_status.json"))
    so = _read_json(os.path.join(root,
                                 "data/compliance/authority_signoff.json"))
    if t2 is None and so is None:
        return None
    try:
        from adaptive_apex.testing.asset_access import asset_class_of
    except Exception:
        asset_class_of = lambda inst: None            # noqa: E731

    # Instrument per T2 strategy, so each budget lands under its REAL class.
    inst_of = {}
    for r in (_tail_jsonl(os.path.join(root,
                           "data/tester/registry.jsonl"),
                          n=1000) or []):
        inst_of[r.get("strategy_id")] = r.get("instrument")

    by_class = {}
    for sid, s in ((t2 or {}).get("status") or {}).items():
        cls = asset_class_of(inst_of.get(sid) or "") or "unknown"
        by_class.setdefault(cls, []).append(s)

    covered = set((so or {}).get("classes_covered") or [])
    #: sign-off class tokens per asset class — read against the REAL file.
    signoff_token = {"equity": "spot_equity", "crypto": "spot_crypto",
                     "fx": "spot_fx", "commodity": "physical_metal"}
    rows = []
    for cls in sorted(set(list(by_class) + ["equity", "crypto", "fx"])):
        strategies = by_class.get(cls, [])
        budgets = [s.get("budget") for s in strategies if s.get("budget")]
        token = signoff_token.get(cls, cls)
        signed = token in covered
        b = budgets[0] if budgets else None
        if so is None:
            st, basis = "gated", ("authority sign-off file absent — no "
                                  "class has a signed go")
        elif not signed:
            st, basis = "gated", (f"sign-off does not cover {token!r} — a "
                                  "signature is missing, not a price "
                                  "(classes_covered: "
                                  + ", ".join(sorted(covered)) + ")")
        elif b is not None:
            st = "open" if b.get("viable") else "not-viable"
            basis = str(b.get("basis"))[:220]
        elif not strategies:
            st, basis = "gated", (f"class signed ({token}) but no "
                                  f"strategy of class {cls!r} is at the T2 "
                                  "gate — envelope unallocated")
        else:
            st, basis = "gated", (f"{len(strategies)} strategies at the "
                                  "gate but none carries a budget object "
                                  "yet")
        rows.append({"cls": f"{cls} ({len(strategies)} at gate)",
                     "slots": None,
                     "floor": (b or {}).get("floor_gbp"),
                     "ceiling": (b or {}).get("ceiling_gbp"),
                     "used": 0, "headroom": 0, "st": st,
                     "basis": basis, "sim": True})
    return rows


def _parts(root: str, now: float) -> list:
    """Per-part cadence table — name, ruled cadence, last seen (its own
    store's mtime), measured state. The same mtime truth heartbeats
    aggregates, itemised."""
    spec = (
        ("Tester loop (T0/T1/T2)", "hourly",
         "data/tester/loop_progress.jsonl", 3 * 3600),
        ("Creation loop", "hourly",
         "data/loop_state/bg_progress.jsonl", 3 * 3600),
        ("Prospecting fabric", "hourly",
         "data/prospecting/targeting_table.json", 8 * 86400),
        ("Constant watcher", "5 min",
         "data/health/watcher_heartbeat.json", 3 * 300),
        ("Nightly assurance", "02:30 nightly",
         "data/health/full_assurance_report.json", 2 * 86400),
        ("L emitter", "per cycle + on alarms",
         os.path.join(CHARTER_ROOT, "state", "L.json"), 3 * 3600),
    )
    out = []
    for name, cadence, path, limit in spec:
        full = path if os.path.isabs(path) else os.path.join(root, path)
        try:
            age = now - os.path.getmtime(full)
            last = time.strftime("%H:%M", time.localtime(now - age))
            state = "live" if age < limit else f"STALE {age/3600:.1f}h"
        except OSError:
            last, state = "—", "absent — not reporting"
        out.append([name, cadence, last, state])
    return out


def _sharia(root: str) -> dict:
    """Every line a ruled record: group counts imported from the ruled
    tuples themselves; purification from the registry's own unresolved
    component; the rest honest absence with its record named."""
    try:
        from adaptive_apex.compliance.crypto_screening import (
            GROUP_A_SPOT_ROUTE, GROUP_B_RESEARCH_ONLY,
            RATIFIED_EXTENSION_2026_08_30)
        shelves = [
            ["Group A — spot route (ruled)", str(len(GROUP_A_SPOT_ROUTE))],
            ["Ratified extension 2026-08-30",
             str(len(RATIFIED_EXTENSION_2026_08_30))],
            ["Group B — research-only, never traded",
             str(len(GROUP_B_RESEARCH_ONLY))],
        ]
    except Exception:
        shelves = [["screening module unreadable", "not reporting"]]
    return {
        "steps": [
            ["1 · Universe admission", "screens decide, fail-closed — "
             "hand file senior; Group B is research-only by ruling"],
            ["2 · Screen on touch", "ShariaComplianceGate per decision, "
             "dated (screening_as_of), lookahead-guarded — C-2.1's call "
             "site is real"],
            ["3 · Claim gate", "G1-CERT: AMOS is Sharia-SCREENED, not "
             "compliant — asserting more is gated in code"],
            ["4 · Purification", "explicitly UNRESOLVED in the cost "
             "registry — a gap disclosure, never a zero (Fix 2 §7)"],
        ],
        "shelves": shelves,
        "override": "no sharia-override object exists — the input record "
                    "names one (net-new); today a ruling changes only via "
                    "a dated ledger addendum signed in session",
        # G-10 (2026-09-16): the dossier process EXISTS now — this line
        # carries the same derived queue the compliance key holds, so
        # the sharia chapter stops claiming an absence that ended today.
        "dossiers": (lambda c: c["dossiers"] if c else
                     "dossier derivation unreadable — see compliance key")
                    (_compliance(root)),
        "purif": [["rate", "UNRESOLVED — awaiting Sharia ruling; "
                   "contributes nothing to totals, always a line to "
                   "exclusions (cost registry PURIFICATION_UNRESOLVED)"],
                  ["accrued", "£0.00 — no live income exists to purify "
                   "(Stage 1, no live book)"]],
        "transfer": "Levels do not transfer between instruments (T-R13, "
                    "ruled)",
    }


# --------------------------------------- one-shot close-out (2026-09-14)

#: venue pair -> display symbol (Kraken's own naming, mapped not guessed)
_VENUE_SYM = {"XXBTZUSD": "BTC/USD", "XXLMZGBP": "XLM/GBP",
              "XETHZUSD": "ETH/USD"}


def _cal(root: str, today: str = "") -> Optional[list]:
    """The dated clauses, collected from their owning records (CR-012).

    **`X02 CP-G5LAPSE` (2026-10-03): the G5 row is DERIVED, not written.** It
    carried the literal `2026-11-30` and a flat sentence, so a renewal would
    have moved `INTERIM_HOLD_EXPIRES_ON` and left this announcing the old date,
    and the sentence read the same ninety days out as one day out.
    """
    from datetime import date

    from adaptive_apex.compliance.eligibility_registry import (
        interim_hold_status,
    )
    if today:
        st = interim_hold_status(date.fromisoformat(today))
        out = [[st["expires_on"], st["line"]]]
    else:
        # No date in hand: say the date and say that the countdown is absent.
        # Inventing one from the clock here is what the threading exists to
        # avoid, and a silent omission would hide a dated clause entirely.
        from adaptive_apex.compliance.eligibility_registry import (
            INTERIM_HOLD_EXPIRES_ON,
        )
        out = [[INTERIM_HOLD_EXPIRES_ON.isoformat(),
                "G5 interim hold acceptance lapses — gate then refuses "
                "(GATE_PRECONDITION_EXPIRED_G5); renew or obtain the ruling "
                "before this date. (No as-of date supplied, so no countdown.)"]]
    k = _read_json(os.path.join(root, "data/prospecting/table_k.json"))
    if k:
        out.append([f"weekly ({k.get('week', '?')} ruled "
                    f"{k.get('ruled_on', '?')})",
                    "targeting-capacity K re-rules from measured "
                    "consumption"])
    out.append(["nightly 02:30", "full assurance run rewrites the checker "
                "words and the layer map"])
    # F268 / CL-1301: read from the drill store, not a literal that said
    # "never yet run" beside a drill on record.
    from adaptive_apex.health.scheduled_drills import calendar_line
    out.append(calendar_line(root))
    return out


def _inbox(root: str) -> Optional[list]:
    """Owner triage: SPEC-SILENT questions + the highest-severity OPEN
    work orders, derived from the owning records (CR-013)."""
    out = []
    # Phase 1: blocked-emit identity violations are OWNER items — ignoring
    # one is a visible decision, never a silent repair.
    viol = _tail_jsonl(os.path.join(REPO, "data", "health",
                                    "emit_violations.jsonl"), n=5)
    for v in (viol or [])[-3:]:
        out.append({"t": "EMIT BLOCKED by identity: "
                         + str(v.get("identity"))[:90],
                    "st": "unread",
                    "s1": "An emit violated a declared cross-key identity "
                          "and was withheld (IDENTITIES.md).",
                    "s2": f"Candidate emit stamped: {v.get('on')}",
                    "s3": "Fix the source or strike the identity — never "
                          "bend the emit to pass."})
    # Phase 4: decay-lane findings (soak slope alarms) are owner items.
    soak = _tail_jsonl(os.path.join(CHARTER_ROOT, "state",
                                    "soak_findings.jsonl"), n=3)
    for s in (soak or []):
        out.append({"t": "DECAY: " + str(s.get("metric")) + " trending up",
                    "st": "unread",
                    "s1": str(s.get("sentence"))[:160],
                    "s2": "Slope+t per run recorded beside the finding.",
                    "s3": "memlab (diagnosis only) installs on first "
                          "firing — this is that firing."})
    proposed, questions = _cr_counts()
    # B4 (2026-09-18): a PROPOSED CR is an approval item with a REAL diff
    # (TODAY / IF SIGNED) — charter B-043 filed cards with blank diffs and
    # B-044 a merge that merged nothing. The signature filed at the UI is
    # read back from the bridge's ledger so it survives a reload.
    sigs = _cr_signatures()
    for cr in proposed:
        title, what = _cr_brief(os.path.join(CHARTER_ROOT, "contract",
                                             "changes", cr + ".md"))
        sig = sigs.get(cr)
        out.append({"t": f"{cr} · {title or 'untitled draft'}",
                    "st": "unread",
                    "s1": ("Awaiting your signature"
                           + (f" — signature filed at the UI as {sig[0]}"
                              f" on {sig[1][:10]}; the CR status line and "
                              "the ledger addendum remain the record"
                              if sig else "")),
                    "s2": "TODAY: the contract as it stands — this CR is "
                          "PROPOSED and unsigned; nothing it names is wired",
                    "s3": "IF SIGNED: " + (what or "see the CR text")})
    for q in questions:
        out.append({"t": f"{q}: a SPEC SILENT question awaits the design "
                         "side", "st": "unread",
                    "s1": "Wiring skips the key until answered.",
                    "s2": "Charter law 5: never assume a silent spec.",
                    "s3": "Answer lands as a CR note; the wire follows."})
    wo = _tail_jsonl(os.path.join(root, "data/health/work_orders.jsonl"),
                     n=10_000)
    if wo is None and not out:
        return None
    opens = sorted([r for r in (wo or [])
                    if str(r.get("status", "")).upper() == "OPEN"],
                   key=lambda r: -(r.get("severity") or 0))
    for r in opens[:5]:
        out.append({"t": f"{r.get('order_id')} · severity "
                         f"{r.get('severity')}", "st": "unread",
                    "s1": "lens: " + ",".join(r.get("lenses") or []),
                    "s2": "finding: "
                          + str((r.get("finding_ids") or ["?"])[0])[:80],
                    "s3": f"one of {len(opens)} OPEN vs the H28 cap of "
                          f"{WIP_CAP} — triage is the ask"})
    return out


def _alloc(root: str) -> Optional[dict]:
    t2 = _read_json(os.path.join(root, "data/tester/t2_status.json"))
    if not t2:
        return None
    parts = []
    for sid, s in sorted((t2.get("status") or {}).items()):
        b = s.get("budget")
        if b:
            parts.append(f"{sid}: {'viable' if b.get('viable') else 'NOT '
                         'VIABLE'} (floor £{b.get('floor_gbp')} vs ceiling "
                         f"£{b.get('ceiling_gbp')})")
    if not parts:
        return {"sample": "no allocation decisions on record — nothing "
                          "has reached sizing"}
    return {"sample": "latest T2 sizing decisions — " + "; ".join(parts[:3])
                      + " · counterfactuals begin with the first "
                        "allocation that differs from the gate's default"}


def _kk(root: str) -> Optional[list]:
    """The anomaly catalog (CR-021, corrected reading): the creation
    loop's EFFECTS register with each family's real judge record."""
    passes = _tail_jsonl(os.path.join(root,
                                      "data/loop_state/bg_passes.jsonl"),
                         n=1000)
    fails_n = _count_lines(os.path.join(root,
                                        "data/loop_state/bg_failures.jsonl"))
    if passes is None:
        return None
    from collections import Counter
    passed = Counter(p.get("family") for p in passes
                     if p.get("final_pass"))
    families = ("trend", "ma_crossover", "ma_cross", "breakout",
                "faber_sma", "log_corridor", "stoch_rsi",
                "stretch_reversion")
    out = []
    for fam in families:
        n = passed.get(fam, 0)
        status = (f"{n} final pass(es) through KC4/SPA"
                  if n else "hunted — no survivor yet")
        out.append([fam, "creation EFFECTS register · judged per "
                    "(instrument, interval) cell", status])
    out.append(["all families",
                f"{fails_n or 0} judged failures on record",
                "the graveyard is the evidence the passes are earned"])
    return out


def _runbooks(root: str) -> Optional[list]:
    try:
        from adaptive_apex.health.runbooks import (RUNBOOK,
                                                   VindicationLedger)
        vind = VindicationLedger()
        out = []
        for e in RUNBOOK:
            try:
                label = vind.label(e.entry_id)
            except Exception:
                label = "no resolutions recorded"
            out.append({"sym": e.symptom, "checks": e.checks,
                        "cause": e.likely_cause, "cls": e.fix_class,
                        "vind": label,
                        "act": "resolve per fix class — I/D/R from the "
                               "page; C and G travel with their do-nots "
                               "(H30)"})
        return out
    except Exception:
        return None


def _compliance(root: str) -> Optional[dict]:
    try:
        from adaptive_apex.compliance.crypto_screening import (
            GROUP_B_RESEARCH_ONLY)
        held = len(GROUP_B_RESEARCH_ONLY)
    except Exception:
        return None
    # G-10 (2026-09-16): pending is DERIVED — dossiers on disk crossed
    # with authority_signoff.json classes_covered. The sign-off record's
    # own named gap (currency-pair forex has NO dossier while forex
    # crosses paper-trade) counts as pending too: a dossier owed is the
    # queue's business, not a footnote.
    ddir = os.path.join(root, "data/compliance/dossiers")
    try:
        on_disk = sorted(f[:-3] for f in os.listdir(ddir)
                         if f.endswith(".md"))
    except OSError:
        on_disk = []
    signoff = _read_json(os.path.join(
        root, "data/compliance/authority_signoff.json")) or {}
    covered = set(signoff.get("classes_covered", []))
    unsigned = [d for d in on_disk if d not in covered]
    owed = ["currency_pair_forex (dossier ABSENT — named gap in the "
            "sign-off record; forex crosses cannot reach live until it "
            "exists and is signed)"]
    pending = len(unsigned) + len(owed)
    return {"held": held, "pending": pending,
            "purification": "none due — no live income exists (Stage 1)",
            "dossiers": f"{len(on_disk)} prepared, "
                        f"{len(covered & set(on_disk))} signed "
                        f"({', '.join(sorted(covered & set(on_disk)))}); "
                        f"unsigned: {', '.join(unsigned) or 'none'}; "
                        f"owed: {owed[0]}; held = the {held} Group-B "
                        "research-only instruments (ruled, never traded)"}


def _recon(root: str) -> dict:
    live_fills = _count_lines(os.path.join(
        root, "data/forward/fills_unattributed.jsonl"))
    return {"broker": "count-only reconciler wired (LiveReconciler); "
                      "per-identity engine BUILT 2026-09-16 (runtime/"
                      "reconciler.py, G-11: typed verdicts + cash leg, "
                      "MC-verified) — venue legs unexercised, no live "
                      "session (Stage 1); remediation engine runtime/"
                      f"reconcile.py still UNWIRED (#12/#14) · "
                      f"{live_fills or 0} venue fills held unattributed",
            "corp": "corp-actions ATTRIBUTION engine exists (runtime/"
                    "corporate_actions.py, 2026-08-07 — attributes, "
                    "never adjusts); OWNER still unassigned — dated "
                    "work order filed 2026-09-16 (G-12)",
            "keys": "vendor + venue keys on file under secrets/ — "
                    "existence checked only, contents never read or "
                    "logged (standing rule)",
            "backup": "no backup/restore drill on record — a named gap, "
                      "not a passed one",
            "bind": "bridge 127.0.0.1:8787 · local-only · no telemetry "
                    "(charter law 7)"}


def _orders(root: str) -> list:
    """[] is the truth: nothing trades live, no order rests anywhere.
    The first real order arrives only through the CR-016 store with
    venue-confirmed states."""
    return []


def _schedules(root: str) -> list:
    """[] is the truth: no recurring plan exists; the CR-010 bounded-
    authorisation machinery is unbuilt, and law 9 refuses anything
    less."""
    return []


def _whole_jsonl(path: str) -> list:
    """Every parseable row of a JSON-lines store, a torn tail skipped
    (CL-672); [] when the store is absent. For a reader that must see the
    whole store, not `_tail_jsonl`'s last 200 kB (CL-1368)."""
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                if line.strip():
                    try:
                        out.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
    except OSError:
        return []
    return out


def _fills(root: str) -> Optional[list]:
    rows = _tail_jsonl(os.path.join(
        root, "data/forward/fills_unattributed.jsonl"), n=50)
    if rows is None:
        return None
    out = []
    # F315 / CL-1368: a receipt is shown as attestation only where the chain
    # verifies AND the receipt agrees with the row printed beside it. Read
    # against the WHOLE held store (the tail alone would read every older
    # receipt as orphaned); the panel shows only its tail.
    rec = receipts.reconcile_fills(
        receipts.chain_path(root),
        _whole_jsonl(os.path.join(root, "data/forward/fills_unattributed.jsonl")))
    for f in rows:
        ts = f.get("executed_at")
        try:
            day = time.strftime("%Y-%m-%d", time.localtime(float(ts)))
        except (TypeError, ValueError):
            day = str(f.get("captured_on", "?"))
        key = receipts.fill_key(f)
        state = rec["by_fill"].get(key)
        rc = rec["receipt_of"].get(key)
        vid = f"venue id {f.get('fill_id')}"
        if not rec["attestable"]:
            rcp = (f"UNATTESTED — the receipts chain reads {rec['posture']} "
                   f"({rec['reason']}); no receipt is shown on it; {vid}")
        elif state == receipts.ATTESTED and rc is not None:
            # Phase A of MX-07: chained, signature layer not yet ruled —
            # unsigned is stated, never implied away (R-G03).
            rcp = (receipts.receipt_id(rc)
                   + f" (chained seq {rc['seq']}, attested against this row, "
                     f"unsigned — MX-07 phase A); {vid}")
        elif state == receipts.DRIFTED and rc is not None:
            said = ", ".join(f"{k} {a!r} (row shows {b!r})"
                             for k, (a, b) in sorted(rec["drifted"][key].items()))
            rcp = (f"CONTRADICTED — receipt {receipts.receipt_id(rc)} says {said}: "
                   f"this row is not what was receipted (CL-1368); {vid}")
        elif state == receipts.CONFLICT:
            rcp = (f"CONFLICT — the store holds this id twice with different "
                   f"payloads; neither is attested (CL-1368); {vid}")
        else:
            rcp = ("none — not yet chained (MX-07 phase A backfill "
                   f"pending); {vid}")
        out.append({"t": day,
                    "sym": _VENUE_SYM.get(f.get("symbol"),
                                          str(f.get("symbol"))),
                    "side": str(f.get("side", "?")),
                    "qty": str(f.get("quantity", "?")),
                    "px": str(f.get("price")),
                    "fee": f"{f.get('fee')} "
                           f"({round(f.get('fee_bps', 0), 1)}bps, venue-"
                           "measured)",
                    "rcp": rcp})
    return out


def _appgrid(root: str) -> dict:
    """Gated-empty per MX-12's own defer: cells render gated until the
    B1 feed exists. rows carries the gate, not invented appetites."""
    return {"rows": [["Equities × fundamentals",
                      "data-gated (B1) — priced, not purchased "
                      "(addendum 234)", "gated"]],
            "whatif": "no appetite modelling until B1 lands — the grid "
                      "wakes with the feed (MX-12)"}


def _positions(root: str) -> Optional[list]:
    """The estate's real book IS the paper book (T1). Marks from the
    vendor cache are real measured prices (single witness); every row
    says 'paper' in its attribution."""
    rows_raw = _paper_book(root)
    if rows_raw is None:
        return None
    inst_of = {}
    for r in _tail_jsonl(os.path.join(root, "data/tester/registry.jsonl"),
                         n=1000) or []:
        inst_of[r.get("strategy_id")] = r.get("instrument")
    out = []
    for r in rows_raw:
        sid = str(r.get("strategy_id", "?")).split("::")[0]
        eq = r.get("equity")
        plv = round((eq - 1) * 100, 2) if isinstance(eq, (int, float)) \
            else 0.0
        held = bool(r.get("held"))
        out.append({"sym": str(inst_of.get(sid, sid)),
                    "qty": "1 paper unit" if held else "flat",
                    "cost": r.get("hold_px") or 0,
                    "mark": r.get("hold_px") or 0,
                    "pl": f"{plv:+.2f}% (paper equity)",
                    "plv": plv,
                    "by": f"{sid} · paper book (T1) — no live capital"})
    return out


def _sched(root: str) -> list:
    """G-08 (Builder Track): the scheduler EXISTS — adaptive_apex/
    testing/scheduler.py, T-R16 slot score E×W×D÷F, writing full
    candidate tables to the telemetry store per measurement trigger.
    This projects its latest allocation batch. Where no batch has ever
    run, the row STATES WHY (the appgrid pattern: the gate is the data)
    instead of a bare empty that reads as 'nothing exists'."""
    rows = _tail_jsonl(os.path.join(root, "data/tester/telemetry.jsonl"),
                       n=4000)
    if rows is None:
        return None      # store ABSENT -> key omitted; the explanatory
                         # row below is only honest while the telemetry
                         # store is READABLE and holds no batch
    batches = [r for r in rows
               if isinstance(r, dict) and r.get("candidate_table")]
    if batches:
        b = batches[-1]
        out = []
        for c in b.get("candidate_table", [])[:20]:
            out.append([str(c.get("strategy_id", "?")),
                        str(c.get("score", "?")),
                        str(c.get("why", c.get("slot_class", "?")))])
        return out
    envelope = os.path.exists(os.path.join(root,
                                           "config/slot_envelope.yaml"))
    return [["—", "no allocation batch has ever run",
             "scheduler exists (T-R16, adaptive_apex/testing/"
             "scheduler.py); envelope "
             + ("v1-micro ruled, no measurement trigger has fired yet"
                if envelope else "file absent")]]


def _stress(root: str) -> list:
    """G-09 (Builder Track): projects data/health/adversarial_runs.jsonl
    — every drill row carries its receipt id, run mode and leg results.
    Empty store emits [] (no run is a statement, not a gap, now that the
    store and the drill both exist)."""
    rows = _tail_jsonl(os.path.join(root,
                                    "data/health/adversarial_runs.jsonl"),
                       n=20)
    out = []
    for r in rows or []:
        legs = r.get("legs", {})
        out.append([f"{r.get('clazz', '?')} {r.get('run_on', '?')} "
                    f"[{r.get('mode', '?')}] {r.get('rcp', 'no-rcp')}",
                    f"{r.get('outcome', '?')}: "
                    + ", ".join(f"{k}={'ok' if v else 'FAIL'}"
                                for k, v in legs.items())])
    return out


def _strategy_exam(root: str, sid: str) -> Optional[dict]:
    """C10 (2026-09-16): the dossier exam from the REAL judge record
    (data/loop_state/bg_passes.jsonl g1_doors + kc fields). The 5 gates
    map DATA/COSTS/EDGE/ROBUST/HELD-OUT to the judge's own doors; n and
    kc are real; dsr and pbo are NOT in the judge record and are declared
    absent, never invented. A strategy with no pass row -> None (the
    dossier shows its honest gate)."""
    rows = _tail_jsonl(os.path.join(root,
                                    "data/loop_state/bg_passes.jsonl"),
                       n=5000) or []
    rec = None
    for r in rows:
        if isinstance(r, dict) and r.get("strategy_id") == sid:
            rec = r                          # last pass wins
    if rec is None:
        # honest-absent OBJECT (uniform shape): the dossier renders the
        # gate as "no judge record", never fabricated pass marks.
        return {"g": [], "dsr": "no judge record",
                "n": "no creation-judge pass row for this strategy",
                "pbo": "no judge record", "kc": "no judge record",
                "f28": []}
    d = rec.get("g1_doors") or {}

    # F02 / CL-02 (addendum 622, 2026-10-08): a door RETIRED by ruling is not
    # required. A row judged after the retirement carries no
    # `drawdown_envelope` in `g1_doors`, and requiring it PASSED would have
    # drawn ROBUST red on every new pass for a door that no longer exists; a
    # row judged before it still carries the door and is read as it was.
    from adaptive_apex.research.robustness_gate import RETIRED_DOORS

    def ok(*keys):
        keys = tuple(k for k in keys
                     if not (k in RETIRED_DOORS and k not in d))
        return 1 if all(d.get(k) == "PASSED" for k in keys) and keys \
            else 0
    gates = [
        ok("sample_sufficiency"),                              # DATA
        ok("cost_speed_limit"),                                # COSTS
        ok("kc2_return_floor"),                                # EDGE
        ok("parameter_plateau", "regime_lag",
           "drawdown_envelope", "kc3_fragility"),              # ROBUST
        1 if rec.get("kc4_pass") else 0,                       # HELD-OUT
    ]
    return {
        "g": gates,
        "dsr": "not in the judge record (SPA p-value is the held-out "
               "gate below)",
        "n": f"{rec.get('effective_trials', '?')} effective trials",
        "pbo": "not in the judge record",
        "kc": (f"KC4 SPA p={rec.get('kc4_spa_p', '?')} "
               f"({'PASS' if rec.get('kc4_pass') else 'FAIL'}); "
               f"KC1 ratio {round(rec.get('kc1_ratio', 0), 1)}"),
        "f28": [],   # F28 fragility grid is not in this record
    }


def _strategies(root: str) -> Optional[list]:
    """The databank, all-real: identity from the registry, station state
    from T2, paper weight from the book, and the TEN MEASURED metrics
    from data/tester/strategy_metrics.json (a replay measurement via the
    registered family rules — scripts/measure_strategy_metrics.py, R1
    basis inside the store). No metrics store -> key omitted, never
    invented numbers."""
    store = _read_json(os.path.join(root,
                                    "data/tester/strategy_metrics.json"))
    reg = _tail_jsonl(os.path.join(root, "data/tester/registry.jsonl"),
                      n=1000)
    if not store or reg is None:
        return None
    metrics_by = store.get("metrics") or {}
    # CR-026 (signed 2026-09-16): per-strategy equity SERIES from the
    # paper book's append-with-history rows — real marks in file order
    # (append order IS time order), last 30 points, 4dp. The series is
    # measurement, not decoration: the databank's sparkline and the
    # day-delta both read it.
    # L12 (2026-10-07, CL-08): the last 30 BARS, not the last 30 cycle
    # snapshots — see `_paper_bar_series`.
    series_by = {k: [round(e, 4) for _, e in v][-30:]
                 for k, v in (_paper_bar_series(root) or {}).items()}
    t2 = _read_json(os.path.join(root, "data/tester/t2_status.json")) or {}
    states = t2.get("status") or {}
    book = {r.get("strategy_id"): r for r in (_paper_book(root) or [])}
    out = []
    for s in reg:
        sid = s.get("strategy_id")
        m = metrics_by.get(sid)
        if not m:
            continue                    # unmeasured -> not shown, not faked
        st = (states.get(sid) or {}).get("state", "T1 paper")
        leg = book.get(sid) or {}
        # fixture formats: strings for the ratio/percent columns, numbers
        # for trades and fit — measured values rendered, never re-derived.
        # A1 (2026-09-16): a net flagged unreliable by the metric (dirty
        # or mis-scaled series) shows the GATE, never the fake digits;
        # a reliable multi-decade net is labelled by its CAGR so a large
        # since-inception total is not misread as a recent return.
        _net = (m.get('net_basis', 'unreliable')
                if m.get("net_reliable") is False
                else f"{m['net']:+.1f}% since inception "
                     f"({m.get('cagr', 0):.1f}%/yr, {m.get('n_bars','?')} bars)")
        metrics = {"net": _net,
                   "cagr": f"{m['cagr']:.2f}%",
                   "pf": f"{m['pf']:.2f}",
                   "retdd": f"{m['retdd']:.2f}",
                   "maxdd": f"{m['maxdd']:.1f}%",
                   "trades": m["trades"],
                   "win": f"{m['win']:.1f}%",
                   "stab": f"{m['stab']:.3f}",
                   "cc": f"{m['cc']:.3f} vs underlying",
                   "fit": m["fit"]}
        # F23 / X1 (2026-09-22; B-055): every figure above comes out of the
        # same replay over the same series. If the estate declared that
        # series untrustworthy, none of them may be published as a
        # measurement - only `net`, which carries the reason. Measured:
        # S-BG-7903 published PF 99.00 and Ret/DD 29,278.87 beside a net
        # reading "UNRELIABLE - 866 of 9,561 bars implausible".
        from adaptive_apex.reporting.metric_gate import gate as _gate
        metrics = _gate(metrics, m.get("net_reliable") is not False)
        # I38d (2026-10-04; ruled BUILD at addendum 561): a figure nothing
        # could prove wrong is not a measurement. The falsifier is the
        # forward-evidence block the T2 row already carries (evidence_sizing,
        # the ruled 30 floor); a block with none, or with no reading of it,
        # renders the mark and `net` says why. R-A1's mark stays senior.
        from adaptive_apex.reporting.falsifier_gate import (
            evidence_for as _ev_for, gate as _fgate, t2_row_for as _t2_row)
        metrics, _falsifier_state = _fgate(metrics, _ev_for(t2, sid), _t2_row(t2, sid))
        out.append({
            "id": sid,
            "n": f"{sid} · {s.get('family')} on {s.get('instrument')}",
            "fam": str(s.get("family")), "tf": "1d",
            "sym": str(s.get("instrument")), "st": str(st),
            "w": (f"paper equity {leg.get('equity'):.4f}"
                  if isinstance(leg.get("equity"), (int, float))
                  else "paper book"),
            "rec": f"spec {s.get('spec_hash')} sealed at admission "
                   f"{s.get('verified_on')}",
            "stations": [["intake", "passed (scorecard authority)"],
                         ["T0 parity", "streak running"],
                         ["T1 paper", f"held={leg.get('held')}"],
                         ["T2 gate", str(st)]],
            "exam": _strategy_exam(root, sid),   # C10: real judge record
            "verdicts": [],
            "metrics": metrics,
            # CR-026: [] when a strategy has no history rows yet — an
            # empty series is a statement, never padded.
            "series": series_by.get(sid, []),
        })
    return out or None


def _receipts(root: str) -> Optional[dict]:
    """CR-027 (signed 2026-09-16): the receipts chain, projected — the
    UI's counter and panel stop showing the fixture 456 and show THIS.
    posture is the chain's own verify word; recent carries the newest
    five with their real ids. Absent chain -> None (key omitted)."""
    path = receipts.chain_path(root)
    if not os.path.exists(path):
        return None
    v = receipts.verify(path)
    rows, _ = receipts._read_rows(path)
    # A2 (2026-09-18, charter build order; CR-030 proposed): the chain row
    # already carries its hash and its predecessor's — the inspector was
    # showing a placeholder where the proof belongs (charter B-049).
    # Additive: the CR-027 fields are unchanged.
    recent = [{"id": receipts.receipt_id(r), "kind": r.get("kind"),
               "t": r.get("t"), "signed": bool(r.get("signed")),
               "hash": r.get("hash"), "prev_hash": r.get("prev_hash"),
               "seq": r.get("seq")}
              for r in rows[-5:] if "hash" in r][::-1]
    return {"count": v["rows"], "posture": v["posture"],
            "recent": recent}


def _inputs() -> dict:
    """The bridge's own ledger of signed inputs (charter law 6: append-only,
    one JSON object per line, written by POST /input). Charter B-070
    (2026-09-18): the UI rendered four in-file FIXTURE receipts as
    'verified' on the LIVE records page because this ledger reached no
    surface — facts flow only through L, so it flows here. An absent file
    is a TRUE zero (the bridge creates it on the first signed input), not
    a healthy-looking one, and says so."""
    path = os.path.join(CHARTER_ROOT, "state", "inputs.jsonl")
    rows = _tail_jsonl(path, n=400)
    if rows is None:
        return {"count": 0, "recent": [],
                "ledger": "absent — no input has been signed through the "
                          "bridge yet"}
    out = []
    for r in rows[::-1][:8]:
        what = r.get("payload")
        what = what if isinstance(what, str) else json.dumps(what)
        out.append({"id": str(r.get("id")),
                    "what": what[:160],
                    "purpose": str(r.get("purpose") or "")[:120],
                    "object": r.get("object"),
                    "ts": r.get("ts"),
                    "rev": bool(r.get("rev")),
                    "sim": bool(r.get("sim")),
                    "requester": r.get("requester")})
    return {"count": len(rows), "recent": out, "ledger": "present"}


def _runs(root: str, now: float) -> dict:
    """C1 (MX-04, charter build order, 2026-09-19; CR-031 proposed): the
    executor's run store, folded to the CURRENT picture of every run
    (latest state over its event rows), newest first, plus the executor's
    own heartbeat read as alive / not reporting. Never invents: an absent
    store is a stated absence, an absent heartbeat is 'not reporting'.
    The page renders these states and asserts none of them. Reads the
    reporting-side projection ONLY — importing the executor here dragged
    its runner table into the tester loop's derived closure (found by
    tests/test_health_loop_stages.py the day it was built)."""
    from adaptive_apex.reporting import runs_projection
    return runs_projection.project(root, now=now)


def _plan(obj: dict, now: float) -> dict:
    """B-036 (charter build order, 2026-09-19; CR-033 proposed): the signed
    plan — the newest valid, unrevoked, unexpired `appetite/envelope` record
    on the bridge's ledger, its bounds owned by the reader, caps computed
    here from the emitted envelopes (CR-019's rule), the certain road from
    money. Never invents: no plan is a stated absence."""
    from adaptive_apex.reporting import plan_projection
    return plan_projection.project(CHARTER_ROOT, now=now,
                                   envelopes=obj.get("envelopes"),
                                   money=obj.get("money"))


def _stopouts(root: str) -> Optional[list]:
    """A3b (charter build order, 2026-09-19; CR-034 proposed): per paper
    leg, R-CL-16's stop-out limit against the leg's own drawdown now —
    the RULED calculator (worse-of with the bootstrap half, R-CL-19)
    through `testing/stopout_distance`, never re-derived here. A leg below
    the ruled 30-informative floor is UNMEASURED with its counts, its
    drawdown still reported; the calculator's refusal is a status. Absent
    book → None (key omitted). Percent figures for the page; loss
    fractions are the module's."""
    from adaptive_apex.testing import stopout_distance
    path = os.path.join(root, "data/tester/t1_state.jsonl")
    if not os.path.exists(path):
        return None
    hist = {}
    try:
        with open(path, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                sid, eq = r.get("strategy_id"), r.get("equity")
                if sid and isinstance(eq, (int, float)):
                    hist.setdefault(str(sid), []).append(float(eq))
    except OSError:
        return None
    try:
        from adaptive_apex.testing.asset_access import asset_class_of
    except Exception:
        asset_class_of = lambda inst: None            # noqa: E731
    inst_of = {}
    for r in (_tail_jsonl(os.path.join(root, "data/tester/registry.jsonl"),
                          n=1000) or []):
        inst_of[r.get("strategy_id")] = r.get("instrument")
    pct = lambda x: None if x is None else round(x * 100, 3)   # noqa: E731
    out = []
    for sid in sorted(hist):
        o = stopout_distance.stopout_memo(sid, hist[sid])
        out.append({"sid": sid,
                    "cls": asset_class_of(inst_of.get(sid) or "") or "unknown",
                    "status": o["status"], "n_steps": o["n_steps"],
                    "n_informative": o["n_informative"],
                    "dd_now_pct": pct(o["dd_now"]), "limit_pct": pct(o["limit"]),
                    "room_pct": pct(o["room"]),
                    "bars_to_loss": o["bars_to_loss"],
                    "tuw_limit_bars": o["tuw_limit_bars"],
                    "source": o["binding_source"], "basis": o["basis"],
                    "paper": True})
    return out


def _lesson_resolutions(root: str) -> dict:
    """F21 (2026-09-22): the resolution store, keyed by lesson id.

    F5 put resolutions in their OWN append-only store because the lessons
    ledger carries no resolution field and is never written. The store is
    re-filed each tester cycle, so it repeats: measured 2026-09-22, 209 rows
    carrying 13 distinct lesson ids. The newest row per id wins.

    Absent store -> {} , which reads as "nothing is resolved" and is the
    honest answer when no resolution has ever been recorded."""
    path = os.path.join(root, "data/forward/lesson_resolutions.jsonl")
    out: dict = {}
    if not os.path.exists(path):
        return out
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                lid = r.get("lesson_id")
                if lid:
                    out[str(lid)] = r          # append-only: the last row is the newest
    except OSError:
        return {}
    return out


def _lessons(root: str, per_strategy: int = 5, window: int = 5000) -> Optional[dict]:
    """D2 (charter build order, 2026-09-19; CR-035 proposed): a lesson keyed
    per RECORD. The forward lessons ledger is keyed by strategy id (a lesson
    is "filed against the runner and the data, never the recipe" - its own
    words); REAL rows only, newest `per_strategy` per strategy, counts and
    the cause mix. The chained subset with a named response route is
    `learned` (CR-007) - this is the wider record the page's per-record
    controls open. Absent ledger -> None (key omitted); a lesson keyed to a
    component or an inbox item does not exist and the page says so.

    F21 (2026-09-22), two corrections, both measured:

    1. RESOLUTION IS JOINED, not read from the ledger. This read
       `r.get("resolved")` from the lessons ledger, which by design never
       carries it - F5 put resolutions in their own store for exactly that
       reason. Every row therefore emitted resolved=false and every strategy
       read unresolved == n, while 13 lessons had been resolved with dated
       evidence sitting in `data/forward/lesson_resolutions.jsonl`. Each
       resolved row now carries `resolved_on` and the evidence that closed it.

    2. A LESSON IS AN ID, NOT A ROW. The ledger re-files the same lesson every
       cycle: 1,023 REAL rows carrying 53 distinct lesson ids, one of them
       filed 88 times. `count` and `n` were row counts rendered as lesson
       counts. They now count DISTINCT lessons, `rows` carries the filing
       volume beside them, and `recent` is deduplicated so one lesson cannot
       fill the list five times."""
    path = os.path.join(root, "data/forward/lessons.jsonl")
    if not os.path.exists(path):
        return None
    # FOUND at the first live emit: _tail_jsonl reads the last 200 KB, which
    # is ~half this ledger (472 of 934 REAL rows). The ledger is small; read
    # every row and window by ROW COUNT, as the note says.
    rows = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError:
        return None
    rows = rows[-window:]
    real = [r for r in rows if r.get("kind") == "REAL"]
    res = _lesson_resolutions(root)
    by: dict = {}
    for r in real:
        by.setdefault(str(r.get("strategy_id") or "?"), []).append(r)
    strategies = {}
    for sid, v in sorted(by.items()):
        # newest first, one entry per lesson id - the ledger re-files, and a
        # list of five copies of one lesson is not five lessons.
        seen, uniq = set(), []
        for r in v[::-1]:
            lid = str(r.get("lesson_id") or "")
            if lid in seen:
                continue
            seen.add(lid)
            uniq.append(r)
        recent = []
        for r in uniq[:per_strategy]:
            lid = str(r.get("lesson_id") or "")
            rr = res.get(lid)
            recent.append({"id": r.get("lesson_id"), "date": r.get("date"),
                           "cause": r.get("cause"),
                           "statement": str(r.get("statement") or "")[:200],
                           "route": r.get("response_route"),
                           "resolved": bool(rr),
                           "resolved_on": (rr or {}).get("resolved_on"),
                           "evidence": str((rr or {}).get("evidence") or "")[:200] or None})
        strategies[sid] = {
            "n": len(seen),
            "rows": len(v),
            "unresolved": sum(1 for lid in seen if lid not in res),
            "recent": recent}
    causes: dict = {}
    seen_c = set()
    for r in real:
        lid = str(r.get("lesson_id") or "")
        if lid in seen_c:
            continue
        seen_c.add(lid)
        c = str(r.get("cause") or "?")
        causes[c] = causes.get(c, 0) + 1
    return {"count": len(seen_c), "rows": len(real),
            "resolved": sum(1 for lid in seen_c if lid in res),
            "strategies": strategies, "causes": causes,
            "window": f"last {window} ledger rows, REAL kind only",
            "note": "keyed by strategy id - the ledger's own key; no lesson is "
                    "keyed to a component or an inbox item (stated, not "
                    "invented); the chained subset is `learned` (CR-007). "
                    "`count` and `n` count DISTINCT lessons; `rows` is how "
                    "many times they were filed, because the ledger re-files "
                    "each cycle. Resolution is joined from "
                    "data/forward/lesson_resolutions.jsonl, never read from "
                    "this ledger, which carries no resolution field."}


def _vault_title(rel: str) -> str:
    base = os.path.splitext(os.path.basename(rel))[0]
    base = re.sub(r"^S\d+-", "", base)
    return base.replace("-", " ").strip().capitalize()


def _vault(vault_root: Optional[str] = None,
           repo_root: Optional[str] = None) -> Optional[dict]:
    """Ruling B1 (charter research/R-RULINGS.md, 2026-09-18): the
    constitution page renders the VAULT, not a hand-typed 17-clause copy.
    The graph is produced by the mandated parser (tools/sectiongraph.py,
    imported — never a second implementation) over ARCH-06's 51 canonical
    sections and every note that cites one. Bodies are NOT emitted (the
    page fetches L every 2s; the on-demand body route is CR-029's open
    question). Vault absent -> None, key omitted, the UI prunes and names
    the absence."""
    vault_root = vault_root or VAULT_ROOT
    index = os.path.join(vault_root, "01-architecture",
                         "00-ARCH-06-index.md")
    if not os.path.exists(index):
        return None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "amos_sectiongraph", os.path.join(REPO, "tools",
                                              "sectiongraph.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        g = mod.Graph(vault_root)
    except Exception as exc:                          # noqa: BLE001
        return {"sections": [], "edges": [], "notes": [], "hottest": [],
                "orphans": [], "generated_from": "tools/sectiongraph.py",
                "vault_root": vault_root,
                "error": f"vault present but unparsed: {exc}"[:200]}
    canon = {int(k): v for k, v in g.canonical.items()}
    sections, edges = [], []
    for n in sorted(canon):
        files = [f.replace("\\", "/") for f in canon[n]]
        cites = set()
        for f in canon[n]:
            cites.update(s for s in g.outbound(f) if s in canon)
        cited_by = len(g.backlinks(n))
        sections.append({"n": n, "title": _vault_title(files[0]),
                         "file": files[0],
                         "ambiguous": len(files) > 1,
                         "companions": len(g.companions.get(n, [])),
                         "cites": sorted(cites), "cited_by": cited_by,
                         "bytes": sum(os.path.getsize(
                             os.path.join(vault_root, f)) for f in canon[n])})
        edges.extend([n, s] for s in sorted(cites))
    canon_files = {f for fs in canon.values() for f in fs}
    notes = [{"file": rp.replace("\\", "/"),
              "cites": sorted({s for s, _, _, _ in rs if s in canon})}
             for rp, rs in sorted(g.refs.items()) if rp not in canon_files]
    walk = _vault_walk(repo_root or REPO, sorted(canon))
    for s in sections:
        s.update(walk["per_section"].get(s["n"], {}))
    return {"sections": sections, "edges": edges, "notes": notes,
            "hottest": [[s, c] for s, c in g.hottest(15)],
            "orphans": g.orphans(),
            "generated_from": ("tools/sectiongraph.py + a §-citation walk "
                               f"over {walk['code_files']} code files "
                               f"({', '.join(walk['code_roots'])}) and "
                               f"{walk['test_files']} test files; register "
                               f"{walk['register_status']}; prose citations "
                               "(\"section 46\") are NOT counted. A §N "
                               "qualified by another document's name "
                               "(STRATEGY_HISTORY, MILESTONE_LEDGER, "
                               "checklists, ACS-/SAS-) is that document's "
                               "section, not a citation; recorded "
                               "misnumberings are reported apart, never "
                               "counted; the walk does not count its own "
                               "module or its own pins."),
            "vault_root": vault_root.replace("\\", "/"),
            "ref_edges_total": sum(len(v) for v in g.refs.values())}


#: B3 (charter build order, 2026-09-18): the drift walk against the VAULT.
#: The page's drift section reported "6/6 chains complete" over six invented
#: clause ids (charter B-015/B-032). What Hussain asked it to answer: how
#: much drift, which section has no code behind it, which code is pinned by
#: no test. Measured per canonical section from the estate's own citation
#: convention (`§N` in code and tests — 282 `§46` citations exist)
#: plus the RATIFIED governance register's package -> section claims
#: (config/governance_register.yaml, addendum 245). Never a hand list.
WALK_CODE_ROOTS = ("adaptive_apex", "scripts", "tools")
WALK_TEST_ROOTS = ("tests",)

#: B6 (charter build order, 2026-09-19): a `§N` on a line that names ANOTHER
#: document is that document's section, not ARCH-06's. Found by reading the
#: six "implemented, pinned by no test" sections: S20, S22 and S24 were
#: "implemented" by STRATEGY_HISTORY.md's own S20/S22/S24; the two reconstructed
#: standards cite themselves as ACS-§NN / SAS-§NN (CLAUDE.md, 2026-09-10).
#: Such lines are counted apart (`other_doc_refs`), never as a citation.
WALK_OTHER_DOC_TOKENS = ("STRATEGY_HISTORY", "MILESTONE_LEDGER", "Checklist",
                         "checklist", "CLAUDE.md", "ACS-§", "SAS-§")
#: The instrument does not measure itself: this module (which names sections
#: to exclude) and its own pins (which plant section numbers) are outside the
#: walk. Found 2026-09-19 when the B6 exclusion list itself read as "code
#: citing S22" and the walk's pins as "tests pinning S1/S2/S3".
WALK_SELF_EXCLUDE = ("adaptive_apex/reporting/l_emitter.py",
                     "tests/test_l_emitter_vault_walk.py")
#: Recorded content misnumberings: a bare section symbol whose surrounding
#: words name something the section does not hold. Keyed by the FILES that
#: carry or discuss the record, with the record that found it. Reported
#: (`misnumbered_refs`), never counted. A new entry is a dated finding.
WALK_KNOWN_MISNUMBERED = {
    22: (("adaptive_apex/contracts/regime.py",
          "adaptive_apex/scenarios/family_c.py",
          "adaptive_apex/scenarios/apex_harness_m11.py",
          "adaptive_apex/runtime/pause_state.py"),
         "adaptive_apex/contracts/regime.py:142 — 'AMOS S22' is the regime "
         "vocabulary, which S21 holds; S22 is Resource Allocation (recorded "
         "2026-08-13; family_c.py byte-pinned; the four files discuss that "
         "record)"),
    11: (("adaptive_apex/strategy_testing/kill_criteria.py",),
         "'no re-implementation in throwaway scripts' is not in S11 "
         "Capability Map (source document unidentified; found 2026-09-19)"),
}


def _vault_walk(repo_root: str, sections) -> dict:
    """Per section: code files citing `§N`, test files citing it, packages
    the register maps to it, and a STATE in words. Limits stated in the
    emit: prose citations are not counted (a section cited only as
    'section 46' reads as uncited — the honest failure, not a guess)."""
    def _files(roots):
        out = []
        for r in roots:
            base = os.path.join(repo_root, r)
            for dp, dn, fn in os.walk(base):
                dn[:] = [d for d in dn if d not in ("__pycache__", ".git")]
                for f in fn:
                    if not f.endswith(".py"):
                        continue
                    full = os.path.join(dp, f)
                    rel = os.path.relpath(full, repo_root).replace("\\", "/")
                    if rel in WALK_SELF_EXCLUDE:
                        continue
                    out.append(full)
        return out
    code, tests = _files(WALK_CODE_ROOTS), _files(WALK_TEST_ROOTS)
    pats = {n: re.compile("§\\s?%d(?!\\d)" % n) for n in sections}
    hits = {n: {"code": [], "tests": []} for n in sections}
    other = {n: set() for n in sections}
    misnum = {n: set() for n in sections}

    def _classify(line: str, m, n: int, rel: str) -> str:
        """'cite' | 'other' | 'misnumbered' for one §N match on one line."""
        head = line[:m.start()]
        if head.endswith("ACS-") or head.endswith("SAS-"):
            return "other"
        for tok in WALK_OTHER_DOC_TOKENS:
            if tok.endswith("§"):
                continue
            if tok in head:
                return "other"
        km = WALK_KNOWN_MISNUMBERED.get(n)
        if km and rel in km[0]:
            return "misnumbered"
        return "cite"

    for kind, files in (("code", code), ("tests", tests)):
        for f in files:
            try:
                text = open(f, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if "§" not in text:
                continue
            rel = os.path.relpath(f, repo_root).replace("\\", "/")
            for n, pat in pats.items():
                if not pat.search(text):
                    continue
                kinds = set()
                for line in text.split("\n"):
                    for m in pat.finditer(line):
                        kinds.add(_classify(line, m, n, rel))
                if "cite" in kinds:
                    hits[n][kind].append(rel)
                if "other" in kinds:
                    other[n].add(rel)
                if "misnumbered" in kinds:
                    misnum[n].add(rel)
    # register claims: package -> ["S46 domain H", ...] -> section numbers
    reg_pkgs = {n: [] for n in sections}
    reg_status = "ABSENT"
    try:
        import yaml
        raw = yaml.safe_load(open(os.path.join(
            repo_root, "config", "governance_register.yaml"),
            encoding="utf-8"))
        reg_status = str((raw.get("meta") or {}).get("status", "UNSTATED"))[:40]
        for pkg, entry in (raw.get("packages") or {}).items():
            if str(entry.get("status", "")) not in ("governed", "partial"):
                continue
            for s in (entry.get("sections") or []):
                m = re.match(r"S(\d+)", str(s))
                if m and int(m.group(1)) in reg_pkgs:
                    reg_pkgs[int(m.group(1))].append(pkg)
    except Exception:                                    # noqa: BLE001
        reg_status = "unreadable"
    per = {}
    for n in sections:
        c, t, r = hits[n]["code"], hits[n]["tests"], sorted(set(reg_pkgs[n]))
        if c and t:
            state = "implemented and pinned"
        elif c:
            state = "implemented, pinned by no test"
        elif r:
            state = "governed by register only — no code cites it"
        else:
            state = "no repo artefact cites it"
        per[n] = {"code_refs": {"files": len(c), "sample": sorted(c)[:3]},
                  "test_refs": {"files": len(t), "sample": sorted(t)[:3]},
                  "other_doc_refs": len(other[n]),
                  "misnumbered_refs": ({"files": sorted(misnum[n]),
                                        "basis": WALK_KNOWN_MISNUMBERED[n][1]}
                                       if misnum[n] else None),
                  "register_pkgs": r, "state": state}
    return {"per_section": per, "code_files": len(code),
            "test_files": len(tests), "code_roots": list(WALK_CODE_ROOTS),
            "register_status": reg_status}


# ---------------------------------------------------------------------- emit

def build_l(root: str = REPO, now: Optional[float] = None,
            seq: Optional[int] = None) -> Optional[dict]:
    """Build L. Pure of the emit counter (CL-112, F22, 2026-10-09): `seq` is
    MINTED by `render_l`, under the emit lock, after the build and the
    identity gate, and set on the object it writes. A build that is
    never emitted carries `seq: None` and writes nothing — before this, every
    caller of `build_l` advanced the LIVE counter outside the lock, which made
    each test that called it an unlocked writer of production's sequence
    (CL-201) and made `test_l_metamorphic` assert an exact +1 on a counter
    the running loops also advance. The schema requires only
    `contract_version`, and the charter's P1 identity reads a non-integer
    seq as inapplicable, so a built-not-emitted L says so honestly."""
    now = time.time() if now is None else now
    version = _contract_version()
    if not version:
        return None                     # charter absent: nothing to emit into
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    obj = {
        # CR-023: seq (monotonic, persisted), emitted_at, cadence_s —
        # additive meta the page derives its LIVE/STALE/DEAD/INTEGRITY
        # posture from (law 4: emitted fields only).
        "meta": {"contract_version": version,
                 "seq": seq,
                 "emitted_at": time.strftime("%Y-%m-%dT%H:%M:%S",
                                             time.localtime(now)),
                 "cadence_s": 3600,
                 # A11 (2026-09-18): the tester cycle date, out of asOf.
                 # meta is the one object the schema leaves additive
                 # (CR-023's precedent); loops is closed by the schema, so
                 # putting it there went CHECK RED — measured, not assumed.
                 "tester_cycle": _tester_cycle(root)},
        "heartbeats": _heartbeats(root, now),
        "alive": _alive(root),
        "checkers": _checkers(root),
        "joints": _joints(root),
        "harmony": _harmony(root),
        "wip": _wip(root),
        "tasks": _tasks(root, today=today),
        "learned": _learned(root),
        "components": _components(root),
        "drift": _drift(root),
        "money": _money(),
        "status": _status(root, today),
        # fan-out (sessions 4+, 2026-09-12):
        "goal": _goal(root),
        "changes": _changes(root),
        "perf": _perf(root),
        "lq": _lq(),
        "attest": _attest(root, today),
        "authority": _authority(root),
        "arch": _arch(root, today),
        "nearmiss": _nearmiss(root),
        "verdicts": _verdicts(root),
        "workorders": _workorders(root),
        "escal": _escal(root, today),
        "trials": _trials(root),
        "tiers": _tiers(root),
        "exams": _exams(root),
        "targeting": _targeting(root),
        "buckets": _buckets(root),
        "fabric": _fabric(root),
        "edge": _edge(root),
        "gaps": _gaps(root),
        "dataNeeds": _data_needs(root),
        "remedy": _remedy(root),
        "effects": _effects(root),
        "loops": _loops(root, now),
        "latency": _latency(root),
        "envelopes": _envelopes(root),
        "parts": _parts(root, now),
        "sharia": _sharia(root),
        "cal": _cal(root, today),
        "inbox": _inbox(root),
        "alloc": _alloc(root),
        "kk": _kk(root),
        "runbooks": _runbooks(root),
        "compliance": _compliance(root),
        "recon": _recon(root),
        "orders": _orders(root),
        "schedules": _schedules(root),
        "fills": _fills(root),
        "appgrid": _appgrid(root),
        "positions": _positions(root),
        "learners": [],                  # derived below from learnerCards (C3)
        "sched": _sched(root),
        "stress": _stress(root),
        "strategies": _strategies(root),
        "receipts": _receipts(root),     # CR-027, signed 2026-09-16
        "inputs": _inputs(),             # B-070, CR-030 proposed 2026-09-18
        "vault": _vault(),               # ruling B1, CR-029 proposed
        "runs": _runs(root, now),        # C1 executor, CR-031 proposed
    }
    obj["plan"] = _plan(obj, now)        # B-036, CR-033 proposed (reads envelopes + money above)
    obj["stopouts"] = _stopouts(root)    # A3b, CR-034 proposed
    obj["lessons"] = _lessons(root)      # D2, CR-035 proposed
    # C5 / C6 (CR-036 / CR-037 proposed): the crews' probes and narrative,
    # read by reporting/crew_projection.py from the crews' own ledgers.
    # An absent harness ledger omits `probes` (the page states it); `posts`
    # always carries the crews whose ledgers are absent under `absent`.
    from adaptive_apex.reporting import crew_projection as _crew
    _probes = _crew.probes(root)
    # an absent harness ledger is a STATED absence (SLICE names the key)
    obj["probes"] = _probes if _probes is not None else {
        "day": None, "crews": {}, "components": {},
        "note": "absent - no harness ledger under data/health; no probe is invented"}
    obj["posts"] = _crew.posts(root)
    # C11 (CR-040 proposed): the inbox marks folded from the ledger; an
    # absent ledger is a stated absence (the page keeps its device memory
    # and says so).
    from adaptive_apex.reporting import inbox_projection as _ibx
    obj["inboxState"] = _ibx.project(CHARTER_ROOT)
    # C3 (CR-041 proposed): the learner report cards folded from the H32
    # receipts by reporting/learner_projection.py; the contract's binary
    # `learners` rows (CR-015: all five measured or nothing) come from the
    # same fold, so the two keys cannot disagree. An absent ledger is a
    # stated absence.
    from adaptive_apex.reporting import learner_projection as _lp
    obj["learnerCards"] = _lp.project(root)
    obj["learners"] = _lp.binary(obj["learnerCards"])
    # C9 (CR-042 proposed): what each loop did with its failures, one line
    # per mechanism from its own record; an absent store is listed under
    # `absent`, never drawn.
    from adaptive_apex.reporting import failure_learning as _fl
    obj["failureLearning"] = _fl.project(root)
    # C10 (CR-043 proposed): the crew page's activity from the crews' own
    # ledgers; every stamp a row's own, every window ending at the store's
    # newest day; an absent crew is listed under `absent`, never drawn.
    from adaptive_apex.reporting import crew_activity as _ca
    obj["crewActivity"] = _ca.project(root)
    # F3 / Q2 (CR-044 proposed): how many of the census's parts the health
    # estate measures - from the census already built above (one scan), the
    # capability matrix and the ledger's newest day; absent reads null.
    from adaptive_apex.reporting import part_coverage as _pc
    obj["partCoverage"] = _pc.project(root, (obj.get("components") or {}).get("registry"))
    obj["asOf"] = _as_of(root, now)
    obj["tick"] = _tick(now, sum(1 for k, v in obj.items()
                                 if v is not None and k != "meta") + 2)
    # A section whose backing store is absent returns None and its key is
    # OMITTED — the UI then keeps the fixture and marks it [SIM], which is
    # the honest state (review gap 4). Never a healthy-looking zero.
    return {k: v for k, v in obj.items() if v is not None}


_PIN_UNREAD = object()


def _release_charter_pin():
    """F108 / CL-1243: the charter pin on the stamp of the release this
    module runs from, or None (the working tree, or a release built before
    the pin existed)."""
    try:
        from adaptive_apex.governance import live_root as _LR
        from pathlib import Path as _P
        st = _LR.stamp(_P(REPO)) or {}
        return st.get("charter") or None
    except Exception:                       # noqa: BLE001 - an unread stamp pins nothing
        return None


def _identity_gate(obj: dict, root: str, *, pin=_PIN_UNREAD, charter_root: Optional[str] = None) -> list:
    """Phase 1 (GAP CLOSURE): run the charter's GENERATED invariant checker
    against the candidate emit BEFORE it is written. Violations BLOCK the
    emit and are filed as inbox owner items — never silently repaired.
    Guarded: an absent checker skips (the charter may not carry Phase 1
    yet); an unevaluable checker is itself reported.

    F108 / CL-1243 (session A9, 2026-12-24): in a release whose stamp pins
    the checker (`release.record_charter` at build), the checker runs only
    when its bytes are the pinned ones; an edited or ABSENT checker blocks
    the emit with its reason, the gate's own rule for an unevaluable
    checker. The skip on an absent checker stands only where nothing is
    pinned. The checker is compiled from the bytes just compared and run in
    a fresh module, never through the import system, which would run the
    charter's cached `.pyc` in place of its source (CL-1355's mechanism)."""
    croot = charter_root or CHARTER_ROOT
    path = os.path.join(croot, "scripts", "check_invariants.py")
    if pin is _PIN_UNREAD:
        pin = _release_charter_pin()
    pinned = (pin or {}).get("checker")
    try:
        with open(path, "rb") as fh:
            source = fh.read()
    except OSError:
        if pinned:
            return [f"identity gate checker ABSENT at {path}: the release pinned blob "
                    f"{pinned[:12]} — blocking on the side of caution"]
        return []
    if pinned:
        from adaptive_apex.governance.release import blob_id
        now = blob_id(source)
        if now != pinned:
            return [f"identity gate checker at {path} is blob {now[:12]}, not the {pinned[:12]} "
                    "the release pinned — blocking on the side of caution"]
    try:
        import types
        mod = types.ModuleType("_chk_inv")
        mod.__file__ = path
        exec(compile(source, path, "exec", dont_inherit=True), mod.__dict__)
        # record_seq=False: the gate inspects a candidate that may be
        # retried; only the charter-side checker advances the seq memo.
        return mod.check(obj, record_seq=False)
    except Exception as exc:
        return [f"identity gate unevaluable: {exc!r} — blocking on the "
                "side of caution"]


def _emit_lock_acquire(state_dir: str, wait_s: float = 3.0,
                       stale_s: float = 30.0) -> Optional[str]:
    """C1 (2026-09-19): a second render_l writer now exists (the executor
    emits after every state change beside the tester loop). _next_seq is
    a read-modify-write on emit_seq.txt; two unlocked writers can mint
    EQUAL seqs, which the page reads as 'unchanged' and the checker as a
    stuck emitter. Exclusive-create lock, bounded wait, stale recovery;
    on timeout the emit proceeds WITHOUT the lock (a loop is never
    blocked on reporting).

    CL-1490 (F120, 2026-12-22, session A6): the lock is now held only around
    the seq mint and the write (`render_l`), which take milliseconds, so the
    3 s wait and the 30 s age are again far longer than any holder needs.
    Two further changes, each a plant in tests/test_cl1490_emit_lock_scope.py:
    the lock records `"<pid> <token>"`, and a lock whose holder process is
    GONE is taken at once (promotion's `_pid_alive`, which reads a process it
    may not open as running, and a reused pid created after the lock was
    written as gone); a holder that cannot be read keeps the old age rule.
    Research: research/R-CL1490-emit-lock-scope.md."""
    import uuid
    lock = os.path.join(state_dir, "emit.lock")
    deadline = time.time() + wait_s
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            token = f"{os.getpid()} {uuid.uuid4().hex}"
            os.write(fd, token.encode("ascii"))
            os.close(fd)
            _EMIT_LOCK_TOKENS[lock] = token
            return lock
        except FileExistsError:
            try:
                if (_emit_lock_holder_gone(lock)
                        or time.time() - os.path.getmtime(lock) > stale_s):
                    os.remove(lock)
                    continue
            except OSError:
                pass
            if time.time() > deadline:
                return None
            time.sleep(0.05)
        except OSError:
            return None


#: CL-1490: the token this process wrote into each lock it holds, so a
#: release removes only its own lock (Kleppmann 2016: "atomic
#: delete-if-value-matches to release a lock").
_EMIT_LOCK_TOKENS: dict = {}


def _emit_lock_holder_gone(lock: str) -> bool:
    """CL-1490: True only when the lock names a holder pid that is NOT
    running (or is a reused pid created after the lock was written). An
    unreadable lock, a lock with no pid, or a liveness that cannot be read
    is never 'gone': the age rule decides those, as before."""
    try:
        with open(lock, encoding="ascii") as fh:
            pid = int(fh.read().split()[0])
        written_at = os.path.getmtime(lock)
    except (OSError, ValueError, IndexError):
        return False
    try:
        from adaptive_apex.governance import promotion as _P
        return not _P._pid_alive(pid, written_at=written_at)
    except Exception:                    # noqa: BLE001 - unread is not gone
        return False


def _emit_lock_release(lock: Optional[str]) -> None:
    """CL-1490: remove the lock only while it still carries this process's
    token. A lock another writer took over (after judging ours stale) is
    left to that writer. The read and the remove are two steps, not one:
    a takeover between them is possible only for a holder already past the
    stale age or judged gone, which the fence in `render_l` covers."""
    if not lock:
        return
    token = _EMIT_LOCK_TOKENS.pop(lock, None)
    try:
        with open(lock, encoding="ascii") as fh:
            held = fh.read()
    except OSError:
        return
    if token is None or held != token:
        return
    try:
        os.remove(lock)
    except OSError:
        pass


def _disk_emitted_at(state_dir: str) -> Optional[str]:
    """CL-1490: the `meta.emitted_at` of the L.json on disk, or None when
    there is none or it cannot be read (a fence that cannot read lets the
    write through, as the emit did before)."""
    try:
        with open(os.path.join(state_dir, "L.json"), encoding="utf-8") as fh:
            v = json.load(fh).get("meta", {}).get("emitted_at")
        return v if isinstance(v, str) else None
    except (OSError, ValueError, AttributeError):
        return None


def render_l(root: str = REPO, now: Optional[float] = None) -> bool:
    """Build and atomically write state/L.json. Returns True on a write.
    Never raises into the caller — the loop must not break on reporting.
    Seq allocation, the gate and the write happen under the emit lock
    (C1) so concurrent writers serialise; a missing charter is no emit.

    CL-1490 (F120, 2026-12-22): ~~Seq allocation, the gate and the write
    happen under the emit lock~~ the BUILD and the identity gate run before
    the lock is taken, and only the fence, the seq mint and the write run
    under it. The build is pure of the counter (CL-112) and took 16 to
    141 s on the live stores, against a 3 s wait and a 30 s stale age.
    Because builds now overlap freely, the write is FENCED: a build whose
    `emitted_at` (its own start) is older than the L.json on disk is not
    written and mints no seq, so a slow older build never replaces a newer
    emit (Kleppmann 2016's fencing token, with the build's start time as
    the token; a tie in the same second is written)."""
    lock = None
    try:
        if not _contract_version():
            return False
        state_dir = os.path.join(CHARTER_ROOT, "state")
        os.makedirs(state_dir, exist_ok=True)
        # CL-112 / CL-201: the ONE place a seq is minted, under the lock —
        # and only once the emit is certain to be attempted (below, after
        # the build and the identity gate). Minting first, as the first
        # build of this fix did, burned a seq on every emit that was then
        # not built or was blocked: measured 2026-10-09, the live counter
        # rose ~0.5 a second while L.json was not rewritten.
        obj = build_l(root, now)
        if obj is None:
            return False
        violations = _identity_gate(obj, root)
        if violations:
            try:
                vpath = os.path.join(root, "data", "health",
                                     "emit_violations.jsonl")
                os.makedirs(os.path.dirname(vpath), exist_ok=True)
                with open_append(vpath, "a", encoding="utf-8") as fh:
                    for v in violations:
                        fh.write(json.dumps(
                            {"on": obj.get("asOf"), "identity": v}) + "\n")
                        fh.flush()  # F98 / CL-336: one write call per record
            except OSError:
                pass
            return False                # the emit is BLOCKED, not repaired
        lock = _emit_lock_acquire(state_dir)
        # CL-1490: the fence. ISO-8601 strings of one format order as text.
        # A stamp on disk LATER than the clock reads now was written before
        # the clock stepped back: it fences nothing, or every emit would be
        # skipped until the clock caught up (the note's pre-mortem 1).
        on_disk = _disk_emitted_at(state_dir)
        ours = obj.get("meta", {}).get("emitted_at")
        wall = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())
        if (on_disk and isinstance(ours, str)
                and ours < on_disk <= wall):
            return False                # a newer emit landed: ours is stale
        obj["meta"]["seq"] = _next_seq()
        # A temp file PRIVATE to this process, renamed with the estate's
        # Windows-safe replace (F52 / CL-153: two writers sharing one `.tmp`,
        # and a plain `os.replace` refused while a reader holds the target).
        from adaptive_apex.runtime import durable_replace as _dr
        tmp = os.path.join(state_dir, f"L.json.{os.getpid()}.tmp")
        try:
            with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(obj, fh, ensure_ascii=False, indent=1)
                fh.write("\n")
            _dr.replace(tmp, os.path.join(state_dir, "L.json"))
        except BaseException:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        return True
    except Exception:
        return False
    finally:
        _emit_lock_release(lock)


if __name__ == "__main__":
    ok = render_l()
    print("emitted" if ok else "no emit (charter or schema absent)")
