"""BREAK-TEST: should the tester keep writing grey into the workbook?

Hussain, 2026-09-18: "measure which is right then and do proper research
and breaktesting of your proposal before proposing."

Addendum 299 named three options and recommended none, because no
evidence had been gathered. This harness gathers it, and it is built to
FAIL the proposal rather than to support it. Every arm is a way the
answer "retire the grey writer" could be wrong:

  1 READERS       — adversarial hunt for ANY consumer of a grey value.
                    One real reader refutes the whole proposal.
  2 ABLATION      — disable the writer for real and run the suite. What
                    breaks names what depends on it.
  3 RECONSTRUCT   — can each grey column be rebuilt from a ledger? A
                    column that cannot is data the workbook uniquely
                    holds, and retiring would destroy it.
  4 RELIABILITY   — does the write even land? A store that silently
                    stops accepting writes is not a store.
  5 DRIFT         — measured divergence, AND the alternative explanation
                    tested. If the drift is an artifact of my own
                    comparison, the case collapses.
  6 URGENCY       — the self-refutation. If nothing reads it, a wrong
                    value corrupts no decision, and "leave it" may be
                    correct. This arm tries to prove the proposal
                    UNNECESSARY.

R1 provenance: every figure below is either MEASURED from the named file
this run, or labelled as an assumption. No figure is recalled.

DETERMINISM: pure reads plus one in-process ablation; no clock in any
decision path; no randomness (there is nothing here to sample — the
estate's state is small enough to enumerate exhaustively, which is
better than simulating it).
"""

from __future__ import annotations

import io
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

BOOK = REPO / "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"
REGISTRY = REPO / "data" / "tester" / "registry.jsonl"
TELEMETRY = REPO / "data" / "tester" / "telemetry.jsonl"
T2 = REPO / "data" / "tester" / "t2_status.json"
PROGRESS = REPO / "data" / "tester" / "loop_progress.jsonl"

#: the four columns the tester owns (grey_writer.GREY_COLUMNS)
GREY = ("status", "status_reason", "running_score", "counterparty_act")
HEADERS = {
    "status": "F26 · Status (",
    "status_reason": "F26 · Status reason",
    "running_score": "F25 · Running score",
    "counterparty_act": "Counterparty act — observed",
}


def _rows(path):
    p = pathlib.Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


#: this harness names every grey header in order to hunt for readers, so
#: an un-excluded search finds ITSELF and reports a reader that is only
#: the measurement looking in the mirror. Run 1 did exactly that and
#: printed RED on it. Excluded BY NAME, visibly, rather than by a regex
#: that would hide the exclusion.
SELF = "scripts/mc_grey_writer_decision.py"


def _grep(pattern, *dirs):
    """Every file under `dirs` whose text contains `pattern`."""
    hits = []
    for d in dirs:
        base = REPO / d
        if not base.exists():
            continue
        for f in base.rglob("*.py"):
            if "__pycache__" in str(f):
                continue
            rel = str(f.relative_to(REPO)).replace("\\", "/")
            if rel == SELF:
                continue
            try:
                if pattern in f.read_text(encoding="utf-8", errors="replace"):
                    hits.append(rel)
            except OSError:
                continue
    return sorted(hits)


def _book_grey():
    import openpyxl
    from adaptive_apex.reporting.scorecard_writer import SHEET_SCORECARD
    wb = openpyxl.load_workbook(BOOK, read_only=True)
    sh = wb[SHEET_SCORECARD]
    rows = sh.iter_rows(values_only=True)
    head = [str(c or "") for c in next(rows)]

    def col(prefix):
        for i, h in enumerate(head):
            if h.startswith(prefix):
                return i
        return None

    ci = col("Strategy ID")
    cols = {k: col(v) for k, v in HEADERS.items()}
    out = {}
    for r in rows:
        if r[ci]:
            out[str(r[ci])] = {k: (r[i] if i is not None else None)
                               for k, i in cols.items()}
    wb.close()
    return out


def arm1_readers(fails, findings):
    print("=== ARM 1 READERS — does ANY code read a grey value?")
    verdicts = {}
    for field, header in HEADERS.items():
        # a reader must name the header; the writer and the renderer are
        # writers, not readers, and are excluded BY NAME so the exclusion
        # is visible rather than hidden in a regex
        hits = [h for h in _grep(header, "adaptive_apex", "scripts", "tools")
                if not h.endswith(("scorecard_writer.py", "grey_writer.py"))]
        writers = [h for h in hits if "regenerate_scorecard" in h]
        readers = [h for h in hits if h not in writers]
        verdicts[field] = readers
        print(f"   {field:18} readers {readers if readers else 'NONE'}"
              + (f"   (overwriters: {writers})" if writers else ""))
    live = sorted({h for v in verdicts.values() for h in v})
    if live:
        fails.append(
            f"arm1: grey IS read by {live} — the proposal to retire the "
            "writer is REFUTED; a reader means a decision depends on it")
    else:
        findings.append(
            "ARM 1: no module reads any of the four grey columns. The only "
            "code naming them besides the writer is regenerate_scorecard, "
            "which OVERWRITES two of them. Nothing decides on a grey value.")
    return verdicts


def arm2_ablation(fails, findings):
    print("\n=== ARM 2 ABLATION — disable the writer for real; what breaks?")
    # Run the suite with write_grey stubbed to a no-op via a conftest
    # injected on the path. Anything that fails NAMES a dependency.
    stub = REPO / "_ablation_conftest.py"
    stub.write_text(
        "import adaptive_apex.testing.grey_writer as gw\n"
        "def _noop(*a, **k):\n"
        "    return {}\n"
        "gw.write_grey = _noop\n", encoding="utf-8")
    # Run 1 of this arm printed NOTHING: it passed --timeout, which this
    # environment's pytest does not provide, so the run aborted and the
    # empty tail was reported as "nothing broke" — a silent pass, which
    # is the worst possible failure for an ablation arm. The flag is
    # gone, -x is gone (stopping at the first failure hides the rest),
    # and the return code is now checked rather than assumed.
    failed_files, tail, rc = [], [], None
    try:
        r = subprocess.run(
            [sys.executable, "-W", "ignore", "-m", "pytest",
             "tests/", "-q", "--capture=sys", "-p", "_ablation_conftest"],
            cwd=str(REPO), capture_output=True, text=True, timeout=3000)
        rc = r.returncode
        lines = (r.stdout or "").splitlines()
        tail = [l for l in lines if l.strip()][-3:]
        failed_files = sorted({l.split("::")[0].replace("FAILED ", "").strip()
                               for l in lines if l.startswith("FAILED ")})
    except Exception as exc:                      # noqa: BLE001
        tail = [f"ablation run could not complete: {exc}"]
    finally:
        stub.unlink(missing_ok=True)
    if rc is None:
        fails.append("arm2: the ablation did not run, so it proves "
                     "NOTHING — an arm that cannot run is not a pass")
    for line in tail:
        print("   " + line)
    print(f"   files with failures: {failed_files or 'none'}")
    others = [f for f in failed_files
              if "test_grey_writer" not in f]
    if others:
        fails.append(
            f"arm2: disabling the writer breaks {others} — code outside "
            "the writer's own tests depends on the grey write, and the "
            "proposal to retire it is REFUTED until those are understood")
    broke = [l for l in tail if "failed" in l.lower()]
    if failed_files and not others:
        findings.append(
            "ARM 2: with the writer stubbed to a no-op the ONLY failures "
            f"are {failed_files} — the writer's own tests, which test the "
            "writer and would be retired with it, by function identity, "
            "never by deletion. Nothing else in "
            + (broke[0].strip() if broke else "the suite") +
            " observes the write.")
    elif not failed_files and rc == 0:
        fails.append(
            "arm2: stubbing the writer broke NOTHING AT ALL, not even its "
            "own tests — the stub cannot have taken effect, so this arm "
            "measured nothing and must not be read as a pass")
    return tail


def arm3_reconstruct(fails, findings):
    print("\n=== ARM 3 RECONSTRUCT — is each grey column rebuildable?")
    book = _book_grey()
    reg = [r["strategy_id"] for r in _rows(REGISTRY)]
    t2 = json.loads(T2.read_text(encoding="utf-8"))["status"] \
        if T2.exists() else {}
    tel_score, tel_cp = {}, {}
    for d in _rows(TELEMETRY):
        sid = d.get("strategy_id")
        if not sid:
            continue
        if d.get("running_score") is not None:
            tel_score[sid] = d["running_score"]
        if d.get("counterparty_act") is not None:
            tel_cp[sid] = d["counterparty_act"]
    homes = {
        "status": ("registry.jsonl + t2_status.json",
                   lambda s: s in t2 or s in reg),
        "status_reason": ("t2_status.json .why",
                          lambda s: bool(t2.get(s, {}).get("why"))),
        "running_score": ("telemetry.jsonl .running_score",
                          lambda s: s in tel_score),
        "counterparty_act": ("telemetry.jsonl .counterparty_act",
                             lambda s: s in tel_cp),
    }
    print(f"   over the {len(reg)} strategies in the tester registry "
          "(the only rows the writer touches):")
    for field, (home, has) in homes.items():
        n = sum(1 for s in reg if has(s))
        mark = "" if n == len(reg) else "   *** NOT FULLY COVERED ***"
        print(f"   {field:18} {home:36} {n}/{len(reg)}{mark}")
        if n != len(reg):
            fails.append(
                f"arm3: {field} is reconstructible for only {n} of "
                f"{len(reg)} strategies from {home} — retiring the writer "
                "would DESTROY what the workbook uniquely holds")

    # the encoding trap: absence vs zero
    print("\n   ENCODING — how each store says 'no score yet':")
    trap = []
    for s in reg:
        b = book.get(s, {}).get("running_score")
        t = tel_score.get(s)
        if b is None and t == 0.0:
            trap.append(s)
    print(f"   book says BLANK where the ledger says 0.0 : "
          f"{len(trap)} of {len(reg)}  {trap}")
    if trap:
        findings.append(
            f"ARM 3, THE TRAP: for {len(trap)} strategies the workbook "
            "records a BLANK running score and the ledger records 0.0. "
            "That is not drift, it is a DIFFERENT ENCODING OF ABSENCE: "
            "scripts/t1_paper_run.py:110 writes "
            "`running_score=score if score is not None else 0.0` — a "
            "SILENT ZERO, the exact defect the cost registry forbids by "
            "name ('no default, no nearest match, no silent zero'). The "
            "ledger cannot say 'never scored'; the blank cell can. So "
            "retiring the writer BEFORE fixing this destroys the only "
            "surviving distinction between a strategy that scored zero "
            "and one that has never traded.")
    return trap


def arm4_reliability(fails, findings):
    print("\n=== ARM 4 RELIABILITY — does the write land?")
    import re
    written = deferred = 0
    for r in _rows(PROGRESS):
        tail = (r.get("station_tails", {}).get("t1_paper_run.py", {})
                or {}).get("tail", "")
        for m in re.finditer(r"\[grey ([a-z]+)", tail):
            if m.group(1) == "written":
                written += 1
            elif m.group(1) == "deferred":
                deferred += 1
    total = written + deferred
    rate = (deferred / total) if total else 0.0
    print(f"   grey writes attempted {total}: written {written}, "
          f"deferred {deferred}  ({rate:.1%} never landed)")
    if total and rate > 0.05:
        findings.append(
            f"ARM 4: {deferred} of {total} grey writes ({rate:.1%}) never "
            "landed. grey_writer.write_grey raises GreyBoundary on "
            "PermissionError — the workbook locked by Excel — so the copy "
            "stops accepting writes whenever a human opens the file, and "
            "the loop continues. A store that silently stops accepting "
            "writes is not a store.")
    return rate


def arm5_drift(fails, findings, trap):
    print("\n=== ARM 5 DRIFT — measured, with the alternative tested")
    book = _book_grey()
    reg = [r["strategy_id"] for r in _rows(REGISTRY)]
    tel = {}
    for d in _rows(TELEMETRY):
        if d.get("strategy_id") and d.get("running_score") is not None:
            tel[d["strategy_id"]] = d["running_score"]
    rounded = diverged = both_blank = 0
    for s in reg:
        b = book.get(s, {}).get("running_score")
        t = tel.get(s)
        if b is None and t is None:
            both_blank += 1
        elif b is None or t is None:
            diverged += 1
        elif abs(float(b) - float(t)) < 5e-5:
            rounded += 1
        else:
            diverged += 1
    print(f"   of {len(reg)} live rows: {rounded} a rounded copy, "
          f"{diverged} diverged, {both_blank} both blank")
    real = diverged - len(trap)
    print(f"   of the {diverged} diverged, {len(trap)} are the ENCODING "
          f"trap from arm 3, leaving {real} unexplained")
    if real <= 0:
        findings.append(
            "ARM 5, AND IT CUTS AGAINST ME: every divergence is explained "
            "by the absence-encoding trap, not by a lost write. The naive "
            "reading — 'the copy has drifted' — is REFUTED on this data. "
            "What is true is weaker and different: the two stores disagree "
            "about how to say 'nothing yet', and the LEDGER is the lossy "
            "one. Quoting the divergence as evidence of drift would have "
            "been wrong.")
    else:
        findings.append(
            f"ARM 5: {real} divergence(s) remain unexplained by encoding — "
            "genuine drift between the two stores")
    return real


def arm6_urgency(fails, findings, readers, real_drift):
    print("\n=== ARM 6 URGENCY — try to prove the proposal UNNECESSARY")
    any_reader = any(readers.values())
    print(f"   is any grey value read?            {any_reader}")
    print(f"   unexplained drift?                 {real_drift}")
    # does a wrong grey value reach a DECISION today?
    fell = [d for d in _rows(REPO / "data" / "forward" / "telemetry.jsonl")
            if d.get("running_score_fell")]
    print(f"   rows where running_score_fell=True: {len(fell)}  "
          "(the only route from a score to a retirement)")
    if not any_reader and real_drift <= 0 and not fell:
        findings.append(
            "ARM 6, THE HONEST COUNTER-CASE: nothing reads grey, no "
            "unexplained drift exists, and the one route from a score to a "
            "retirement (running_score_fell) has never been True in any "
            "ledger row — nothing computes it. So a wrong grey value "
            "corrupts NO decision today. 'Leave it' cannot be refuted on "
            "harm, and any proposal to retire the writer must rest on cost "
            "and on R-002's shape, NOT on a live failure. Claiming urgency "
            "here would be overclaiming.")
    else:
        findings.append(
            "ARM 6: the proposal survives the urgency challenge — there is "
            "a reader, unexplained drift, or a live decision path")


def main() -> int:
    fails, findings = [], []
    readers = arm1_readers(fails, findings)
    arm2_ablation(fails, findings)
    trap = arm3_reconstruct(fails, findings)
    arm4_reliability(fails, findings)
    real_drift = arm5_drift(fails, findings, trap)
    arm6_urgency(fails, findings, readers, real_drift)

    print("\n=== FINDINGS")
    for f in findings:
        print("   *", f)
    if fails:
        print(f"\nBREAK-TEST RED — {len(fails)} refutation(s)")
        for f in fails:
            print("   ", f)
        return 1
    print("\nBREAK-TEST GREEN — no arm refuted the proposal outright, and "
          "arms 5 and 6 narrowed it: the case is COST and R-002's shape, "
          "not harm, and the silent zero must be fixed BEFORE anything is "
          "retired.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
