"""The BLIND READ AT CLOSE: a separate session reads each folded row of a closed cluster blind (F149 / CL-619).

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL619-close-blind-read.md section 3). FIX_DRILL step 16 asks
a different session to name a row's gap from a pack that carries no diagnosis. For the work that actually
happens, CL rows closed through `tools/close_queue.py`, nothing ran one, nothing recorded one and nothing
graded one: `blind_read_runner` had no caller, and `fix_judgement.reader_event` takes only the checker's live
FX rows. Step 16 was skipped, or done by an in-session subagent, which is not a separate session.

WHAT THIS DOES, BEYOND THE CHECK.
  * `plan` reads every row of the closing hand against the vault register and makes each one a CASE through
    `role_cases.resolve`, the same blindness the RP-BLIND-2 qualification used (the parent of the fix,
    stripped of the ledger, research/, tests/ and every .md file; a case whose id survives in that tree, or
    whose pack names an answer stem, is EXCLUDED, never redacted). A row it cannot read is recorded with its
    reason, so a skipped read is visible.
  * `read_case` runs the reader role through `blind_read_runner.run_role`, the one guarded door, and grades
    the answer against the fix's own files with `agent_roles.grade_blind_read` (R-CL616-3; CL-618's rule:
    the file agrees, the class is recorded beside it). Every read is a FRESH case no draw has used.
  * ADVISORY ONLY. No model holds the blind reader role (CL-616, the bar of 0.60 under addendum 1122), so a
    read never changes a close's verdict and `tally` assigns nothing: a forward qualification needs a
    pre-registered block (R-CL619-2), because a running bound that is checked after every read inflates
    the false-qualification rate (scripts/mc_cl619_close_blind_read.py I1).

SPEND IS HUSSAIN'S. `READ_MODEL` is the model he ruled (R-CL619-1, "opus"). With no model, `run_close` records
each readable case as `NOT_RUN` with the reason and starts nothing. With a model, a read is bounded per run
(`blind_read_runner.RUN_BUDGET_USD`), per close (`MAX_READS_PER_CLOSE`) and per day (`DAILY_USD_CAP`).

THE RECORD, `RECORD_REL`, is append-only: `planned` (one per row, with its status), `intent` (written before
a model starts), `read` (its result) and `not_run` (why a readable case was not read). An `intent` with no
`read` after it is a read that DIED and is reported as such.

No clock: the date and time are parameters. The git callable and the runner are injected.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.governance import role_cases as RC

RECORD_REL = "data/governance/blind_reads.jsonl"

#: R-CL619-1 RULED by Hussain, "opus", option (a) (dated note under addendum 1162, 2026-11-12): the exact
#: model id a close's blind read runs on, about USD 0.36 a read (RP-BLIND-2's measured cost). None would mean
#: no read is run and no money is spent; the read stays ADVISORY either way.
READ_MODEL: Optional[str] = "claude-opus-5-5"
#: R-CL619-1: reads started for one close, at most. A priori: a hand folds one to four rows (the board,
#: 2026-11-11), and the second read is where a perspective rotation first pays (Basili 1996).
MAX_READS_PER_CLOSE = 2
#: R-CL619-1: USD per UTC day across all closes, at most. Proposed for Hussain, with its basis, in
#: research/R-CL619-close-blind-read.md section 9; inert while READ_MODEL is None.
DAILY_USD_CAP = 5.00
#: The perspective a close's read takes: the one RP-BLIND-2 qualified under, so a forward read is the same
#: task the qualification measured.
PERSPECTIVE = "consumer"
#: F149 / CL-1215, FIX_DRILL step 16: "a disagreement takes a second reader; two disagreements send the row to the
#: sitting". The second reader reads from another of step 16's perspectives, so it is a different read of the row,
#: not the same task run twice.
SECOND_PERSPECTIVE = "store"

READABLE, EXCLUDED, NOT_A_CASE, UNKNOWN_COMMIT = "READABLE", "EXCLUDED", "NOT_A_CASE", "UNKNOWN_COMMIT"
OUTCOMES_READ = ("CLOSED", "NOT_CLOSED")
#: Closes that finished before this instant predate the mechanism and are not planned: chosen a priori as the
#: build's own day, so the first runner after the deploy does not plan forty finished closes at once.
READ_FROM = "2026-11-11T00:00:00Z"

Git = Callable[[Sequence[str]], Tuple[int, str]]


def _cl(row: str) -> str:
    s = str(row).strip()
    return s if s.startswith("CL-") else f"CL-{s}"


def plan(rows: Iterable[str], register_text: str, fault_class: Dict[str, str], git: Git) -> List[dict]:
    """One entry per row of the hand, in order: its status and, where READABLE, the case."""
    by_cl = {c.cl: c for c in RC.candidates(register_text, fault_class)}
    out: List[dict] = []
    for r in dict.fromkeys(_cl(x) for x in rows):
        cand = by_cl.get(r)
        if cand is None:
            out.append({"cl": r, "status": NOT_A_CASE,
                        "why": "the register row is not done with a fix commit and a named module"})
            continue
        case = RC.resolve(cand, git)
        if case is None:
            out.append({"cl": r, "status": UNKNOWN_COMMIT, "why": "git does not know the fix commit",
                        "fix_commit": cand.fix_commit})
            continue
        out.append({"cl": r, "status": READABLE if case.eligible else EXCLUDED, "why": case.why,
                    "fix_commit": case.fix_commit, "parent": case.parent, "case": case})
    return out


def truth(case: RC.HistoryCase) -> Dict[str, object]:
    return {"klass": case.klass, "locus": case.loci[0], "loci": list(case.loci)}


def export_tree(commit: str, dest: str, *, repo: str, strip: bool = True) -> str:
    """`git archive` of `commit` into `dest` with `.claude/` removed and, with `strip`, every record file
    `role_cases.strip_this` names: the reader's blind tree. One copy of this, shared with the replay."""
    from adaptive_apex.governance.git_env import scrubbed
    tar_path = dest + ".tar"
    subprocess.run(["git", "archive", "--format=tar", f"--output={tar_path}", commit], cwd=repo,
                   check=True, env=scrubbed())
    with tarfile.open(tar_path) as tf:
        tf.extractall(dest)
    os.remove(tar_path)
    shutil.rmtree(os.path.join(dest, ".claude"), ignore_errors=True)
    if strip:
        for root, _dirs, files in os.walk(dest):
            for f in files:
                full = os.path.join(root, f)
                if RC.strip_this(os.path.relpath(full, dest).replace("\\", "/")):
                    os.remove(full)
    return dest


# ---------------------------------------------------------------------------------------------------------
# the record
# ---------------------------------------------------------------------------------------------------------

def read_record(path) -> List[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def write(path, row: dict) -> dict:
    from adaptive_apex.governance.locked_append import append_line
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    append_line(str(path), json.dumps(row, sort_keys=True))
    return row


def planned_for(rows: Sequence[dict], job_id: str) -> bool:
    return any(r.get("event") == "planned" and r.get("job") == job_id for r in rows)


def due(jobs: Iterable, rows: Sequence[dict], launched: Iterable[str] = ()) -> List:
    """The finished closes whose blind read is still to be planned: DONE, CLOSED or NOT_CLOSED, finished at or
    after `READ_FROM`, not planned on the record and not launched by this runner already. `jobs` are
    `close_queue.Job`s."""
    seen = set(launched) | {r.get("job") for r in rows if r.get("event") == "planned"}
    return [j for j in jobs if getattr(j, "state", None) == "DONE" and getattr(j, "outcome", None) in OUTCOMES_READ
            and str(getattr(j, "finished", "") or "") >= READ_FROM and j.id not in seen]


def forward_read_cls(rows: Sequence[dict]) -> set:
    """Every fault row a forward read has read: R-CL619-2 excludes them from any later history draw, so one
    case is never counted in two qualifications."""
    return {r.get("cl") for r in rows if r.get("event") == "read" and r.get("cl")}


def spent_on(rows: Sequence[dict], day: str) -> float:
    # F149 / CL-1212: a run that did not complete is recorded NOT RUN and may still have spent
    return sum(float(r.get("cost_usd") or 0.0) for r in rows
               if r.get("event") in ("read", "not_run") and str(r.get("t") or "").startswith(day))


def already_read(rows: Sequence[dict], cl: str, fix_commit: str, model: str) -> bool:
    return any(r.get("event") == "read" and r.get("cl") == cl and r.get("fix_commit") == fix_commit
               and r.get("model") == model for r in rows)


def died(rows: Sequence[dict]) -> List[dict]:
    """Intents with no read after them for the same job, row and model."""
    # F149 / CL-1212: an intent ended by a NOT RUN (the run did not complete) is ended, not DIED
    done = {(r.get("job"), r.get("cl"), r.get("model")) for r in rows if r.get("event") in ("read", "not_run")}
    return [r for r in rows if r.get("event") == "intent"
            and (r.get("job"), r.get("cl"), r.get("model")) not in done]


def tally(rows: Sequence[dict]) -> Dict[str, Tuple[int, int]]:
    """model -> (passes, reads) over each row's NEWEST fix commit read by that model: a reopened row's older
    fix is not a label any more (research section 5, pre-mortem 3). Recorded, never an assignment."""
    newest_fix: Dict[str, str] = {}
    # F149 / CL-1215: a second reader's read (step 16) is never a label of the qualified first-perspective task
    rows = [r for r in rows if not r.get("second")]
    for r in rows:
        if r.get("event") == "read":
            newest_fix[r["cl"]] = r.get("fix_commit")
    seen: Dict[Tuple[str, str], bool] = {}
    for r in rows:
        if r.get("event") == "read" and r.get("fix_commit") == newest_fix.get(r.get("cl")):
            seen[(r.get("model"), r.get("cl"))] = bool(r.get("pass"))
    out: Dict[str, List[int]] = {}
    for (m, _cl_id), ok in seen.items():
        k_n = out.setdefault(m, [0, 0])
        k_n[0] += int(ok)
        k_n[1] += 1
    return {m: (k, n) for m, (k, n) in out.items()}


# ---------------------------------------------------------------------------------------------------------
# one close
# ---------------------------------------------------------------------------------------------------------

def read_case(entry: dict, *, model: str, repo: str, run, export=export_tree, tmp_root=None,
              perspective: str = PERSPECTIVE) -> dict:
    """Run one blind read of a READABLE entry and grade it. `run` is `blind_read_runner.run_role`-shaped."""
    from adaptive_apex.governance import agent_roles as AR
    from adaptive_apex.governance import blind_read_runner as BR
    case: RC.HistoryCase = entry["case"]
    prompt = BR.blind_prompt({"row": case.cl, "symptom": case.pack}, perspective)
    where = tempfile.mkdtemp(prefix="blind_", dir=tmp_root)
    try:
        tree = export(case.parent, os.path.join(where, "t"), repo=repo)
        res = run(AR.role("blind_reader"), prompt, model=model, cwd=tree)
    finally:
        shutil.rmtree(where, ignore_errors=True)
    # F149 / CL-1212: a run that did not complete (a non-zero return code, or no text at all) is not a read the
    # reader failed: it is returned ungraded, `completed` False, and `run_close` records it NOT RUN
    if res.returncode != 0 or not str(res.text or "").strip():
        return {"completed": False, "cost_usd": res.cost_usd, "model_ids": list(res.model_ids),
                "returncode": res.returncode, "session_id": res.session_id,
                "why": f"the run did not complete: rc {res.returncode}, "
                       + ("no output" if not str(res.text or "").strip() else "output not graded")}
    ok, detail = AR.grade_blind_read(res.text, truth(case))
    return {"completed": True, "pass": bool(ok), "read": detail.get("read"),
            "class_agrees": bool(detail.get("class_agrees")),
            "why": detail.get("why", ""), "cost_usd": res.cost_usd, "model_ids": list(res.model_ids),
            "returncode": res.returncode, "session_id": res.session_id}


def run_close(job: dict, entries: List[dict], *, record, t: str, model: Optional[str] = READ_MODEL,
              repo: str, run=None, export=export_tree, max_reads: int = MAX_READS_PER_CLOSE,
              daily_cap: float = DAILY_USD_CAP, per_read: Optional[float] = None) -> List[dict]:
    """Record the plan for `job` and read what the policy allows. Returns the rows written. Idempotent:
    a job already planned writes nothing."""
    from adaptive_apex.governance import blind_read_runner as BR
    rows = read_record(record)
    if planned_for(rows, job["id"]):
        return []
    base = {"job": job["id"], "cluster": job["cluster"], "hand": job.get("hand"), "t": t}
    written = []
    for e in entries:
        written.append(write(record, {**base, "event": "planned", "cl": e["cl"], "status": e["status"],
                                      "why": e.get("why", ""), "fix_commit": e.get("fix_commit"),
                                      "parent": e.get("parent")}))
    per_read = BR.RUN_BUDGET_USD if per_read is None else per_read
    started = 0
    for e in entries:
        if e["status"] != READABLE:
            continue
        stop = None
        if not model:
            stop = "spend not ruled: no model is set for the close's blind read (R-CL619-1, Hussain's)"
        elif started >= max_reads:
            stop = f"the close's cap of {max_reads} reads is reached"
        elif spent_on(read_record(record), t[:10]) + per_read > daily_cap:
            stop = f"the day's cap of USD {daily_cap:.2f} would be exceeded"
        elif already_read(read_record(record), e["cl"], e["fix_commit"], model):
            stop = "this model has already read this fix"
        if stop:
            written.append(write(record, {**base, "event": "not_run", "cl": e["cl"], "model": model,
                                          "fix_commit": e["fix_commit"], "why": stop}))
            continue
        written.append(write(record, {**base, "event": "intent", "cl": e["cl"], "model": model,
                                      "fix_commit": e["fix_commit"], "parent": e["parent"],
                                      "perspective": PERSPECTIVE}))
        started += 1
        try:
            got = read_case(e, model=model, repo=repo, run=run or BR.run_role, export=export)
        except Exception as exc:                                # noqa: BLE001 - recorded, never raised
            got = {"completed": False, "error": f"{type(exc).__name__}: {exc}", "cost_usd": None,
                   "why": f"the run did not complete: {type(exc).__name__}"}
        # F149 / CL-1212: only a completed run is a `read` (graded, counted in the block and the tally, and
        # never read again); one that did not complete is NOT RUN with its reason and spend, retried later
        event = "read" if got.pop("completed", True) else "not_run"
        written.append(write(record, {**base, "event": event, "cl": e["cl"], "model": model,
                                      "fix_commit": e["fix_commit"], "advisory": True, **got}))
        # F149 / CL-1215, FIX_DRILL step 16: a completed read that DISAGREES takes a second reader from another
        # perspective, inside the same caps; two disagreements refer the row to the sitting. A second read the
        # caps stop is recorded OWED, never dropped. Advisory, as the first read is: no model holds the role.
        if event != "read" or got.get("pass"):
            continue
        stop = None
        if started >= max_reads:
            stop = f"second reader owed (step 16): the close's cap of {max_reads} reads is reached"
        elif spent_on(read_record(record), t[:10]) + per_read > daily_cap:
            stop = f"second reader owed (step 16): the day's cap of USD {daily_cap:.2f} would be exceeded"
        if stop:
            written.append(write(record, {**base, "event": "not_run", "cl": e["cl"], "model": model, "second": True,
                                          "fix_commit": e["fix_commit"], "why": stop}))
            continue
        written.append(write(record, {**base, "event": "intent", "cl": e["cl"], "model": model, "second": True,
                                      "fix_commit": e["fix_commit"], "parent": e["parent"],
                                      "perspective": SECOND_PERSPECTIVE}))
        started += 1
        try:
            got2 = read_case(e, model=model, repo=repo, run=run or BR.run_role, export=export,
                             perspective=SECOND_PERSPECTIVE)
        except Exception as exc:                                # noqa: BLE001 - recorded, never raised
            got2 = {"completed": False, "error": f"{type(exc).__name__}: {exc}", "cost_usd": None,
                    "why": f"the run did not complete: {type(exc).__name__}"}
        event2 = "read" if got2.pop("completed", True) else "not_run"
        written.append(write(record, {**base, "event": event2, "cl": e["cl"], "model": model, "second": True,
                                      "perspective": SECOND_PERSPECTIVE, "fix_commit": e["fix_commit"],
                                      "advisory": True, **got2}))
        if event2 == "read" and not got2.get("pass"):
            written.append(write(record, {**base, "event": "referred", "cl": e["cl"], "to": "sitting",
                                          "fix_commit": e["fix_commit"], "advisory": True,
                                          "why": "two readers disagree with the fix's locus (FIX_DRILL step 16)"}))
    return written


def report_lines(rows: Sequence[dict], job_id: str) -> List[str]:
    """What a close's relay prints about its blind read: one line per row, advisory."""
    mine = [r for r in rows if r.get("job") == job_id]
    if not mine:
        return []
    out = ["BLIND READ (advisory, CL-619; no model holds the role, so no verdict moves):"]
    reads = {r["cl"]: r for r in mine if r.get("event") == "read" and not r.get("second")}
    skips = {r["cl"]: r for r in mine if r.get("event") == "not_run" and not r.get("second")}
    # F149 / CL-1215: step 16's second reader and referral, printed under the row they belong to
    seconds = {r["cl"]: r for r in mine if r.get("second") and r.get("event") in ("read", "not_run")}
    referred = {r["cl"] for r in mine if r.get("event") == "referred"}
    intents = {r["cl"] for r in mine if r.get("event") == "intent"}
    for p in (r for r in mine if r.get("event") == "planned"):
        cl = p["cl"]
        if cl in reads:
            r = reads[cl]
            got = (r.get("read") or {}).get("locus") or "-"
            word = "AGREES on the file" if r.get("pass") else "DISAGREES"
            out.append(f"  {cl}: {word} ({r.get('model')}, read {got}"
                       + (f", USD {r['cost_usd']:.2f}" if isinstance(r.get("cost_usd"), (int, float)) else "")
                       + (f"; {r['error']}" if r.get("error") else "") + ")")
            s2 = seconds.get(cl)
            if s2 is not None and s2.get("event") == "read":
                out.append(f"    second reader ({s2.get('perspective')}) "
                           + ("AGREES on the file" if s2.get("pass") else "DISAGREES")
                           + f", read {(s2.get('read') or {}).get('locus') or '-'}")
            elif s2 is not None:
                out.append(f"    second reader NOT RUN - {s2.get('why')}")
            if cl in referred:
                out.append(f"    {cl} goes TO THE SITTING: two readers disagree with the fix's locus (step 16; "
                           "advisory while no model holds the role, CL-616)")
        elif cl in skips:
            out.append(f"  {cl}: NOT RUN - {skips[cl].get('why')}")
        elif cl in intents:
            out.append(f"  {cl}: DIED - a read started and wrote no result")
        else:
            out.append(f"  {cl}: {p.get('status')} - {p.get('why') or 'not read'}")
    return out
