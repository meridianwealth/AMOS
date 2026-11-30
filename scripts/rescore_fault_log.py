"""I29 HC-RESCORE — R3's stage gate: every fault in the log re-scored against
the BUILT checker, from the receipts, whichever way it goes.

THE RULE (R3, verbatim): "every scenario bearing on a mechanism built during
a stage is re-scored before that stage is declared finished, and the result
recorded whichever way it goes. A mechanism built and never re-scored is an
assertion that the gap is closed, not evidence of it."

TWO READINGS PER FAULT, each from a record, never from an argument:

  CLASS   the benchmark's newest grade for the fault's class on a seed the
          checker had never seen (artifacts/health_benchmark/history.jsonl)
          — does the checker catch a FRESH instance of this KIND;
  LIVE    the newest nightly's non-GREEN receipts whose words name a token
          from the fault's own row — the file, module or field its "Where"
          cell names — does the checker raise THIS fault's symptom on the
          live estate tonight. The tokens are printed so a match can be
          judged; a token match is a reading, not a proof.

THE THIRD LEG (I42, R-24 (c), 2026-10-03): the TWIN — the benchmark's
healthy twin of the class, planted beside the fault on the same seed. A
class whose detector alarms on the twin too reads INDISCRIMINATE on the
history, and that is a leg DISAGREEING with the other two: the checker
"caught" the fault only in the way it catches everything. CAUGHT needs all
three legs; the legs are printed per fault, and a disagreement is the
finding, not an average.

THE VERDICT, from the three:
  CAUGHT          class CAUGHT fresh WITH its twin quiet, and the live symptom raised
  CLASS-CAUGHT    class CAUGHT fresh with its twin quiet, no live receipt names it
                  (the fault may be fixed, or this instance is not firing)
  INDISCRIMINATE  the class's detector alarmed on the healthy twin too — the
                  legs disagree; the finding is the detector, not the fault
  TWO-LEGS        class CAUGHT fresh but the class has no twin on the record:
                  two legs agree, the third is unmeasured — not CAUGHT
  SYMPTOM         a live receipt names it, the class not caught fresh
  MISSED          neither
  NOT-A-STORE     class K00 (prose / design / measured): no store carries it,
                  not a checker's to catch; counted apart, never as caught

Usage:
    python scripts/rescore_fault_log.py --vault ~/Documents/AMOS-vault --on 2026-10-03
Writes artifacts/health_rescore_<on>/rescore.json and rescore.md (append-only
directory; a re-run on another day is another directory).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from typing import Dict, List, Optional, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health.benchmark import CLASSES, FAULT_CLASS       # noqa: E402

FAULT_LOG = os.path.join("05-build", "open-items.md")
HISTORY = os.path.join("artifacts", "health_benchmark", "history.jsonl")
LEDGER = os.path.join("data", "health", "harness_ledger.jsonl")

_TOKEN = re.compile(r"`([^`]+)`")
_STOP = {"data", "scripts", "adaptive_apex", "health", "research", "json", "jsonl", "py",
         "yaml", "md", "None", "True", "False", "loop_background.py", "run_on"}


def split_row(line: str, width: int) -> List[str]:
    """Cells of a fault-log row, read by the register's own parser.

    *Dated note, 2026-11-30 (F91 / CL-983, session A14):* the copy below
    (`_split_row_before_cl983`) honoured backticks and not the register's
    ESCAPED pipe, so the Where tokens and Status of 12 of 997 live rows were
    read from shifted cells. Cells now come from `id_registry._cells`; a row
    at another width is dropped by `fault_rows`, as before."""
    from adaptive_apex.governance.id_registry import _cells
    return [c.strip() for c in _cells(line)]


def _split_row_before_cl983(line: str, width: int) -> List[str]:
    """CL-983: the struck reader, kept as the record; nothing calls it."""
    cells, buf, in_code = [], [], False
    for ch in line.strip().strip("|"):
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    cells.append("".join(buf).strip())
    if len(cells) > width:
        extra = len(cells) - width
        head, mid, tail = cells[:4], cells[4:len(cells) - 4], cells[len(cells) - 4:]
        mid = ["|".join(mid[:extra + 1])] + mid[extra + 1:]
        cells = head + mid + tail
    return cells


def fault_rows(vault: str) -> List[Dict[str, str]]:
    out, header = [], None
    with open(os.path.join(vault, FAULT_LOG), encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("| ID | Fault |"):
                header = split_row(line, 99)
            elif header and line.startswith("| **CL-"):
                cells = split_row(line, len(header))
                if len(cells) == len(header):
                    out.append(dict(zip(header, cells)))
    return out


def tokens_of(row: Dict[str, str]) -> List[str]:
    """The names the row's Where cell gives: backticked spans, split to
    their file basenames and identifiers, stop-words dropped."""
    out = set()
    for span in _TOKEN.findall(row.get("Where", "")):
        span = span.split(":")[0].strip()
        for part in re.split(r"[\s/()`,;]+", span):
            part = part.strip(".")
            if not part or part in _STOP or len(part) < 4:
                continue
            out.add(part)
            if "." in part:
                out.add(part.rsplit(".", 1)[0])
    return sorted(out)


def newest_fresh_grade(history_path: str) -> Dict[str, Tuple[str, str, int, bool]]:
    """class -> (grade, run_on, seed, twinned) from the newest history row
    whose fresh rows include the class. ``twinned`` is the third leg: the
    healthy twin was planted beside the fault, so a CAUGHT grade says the
    detector told them apart and INDISCRIMINATE says it did not."""
    out: Dict[str, Tuple[str, str, int, bool]] = {}
    if not os.path.exists(history_path):
        return out
    rows = [json.loads(l) for l in open(history_path, encoding="utf-8") if l.strip()]
    for h in rows:                       # history is append-only: later wins
        for r in h.get("rows", []):
            if r.get("fresh"):
                out[r["klass"]] = (r.get("grade", "?"), h.get("run_on", "?"), r.get("seed"),
                                   bool(r.get("twinned")))
    return out


def live_receipts(ledger_path: str) -> Tuple[str, List[dict]]:
    rows = [json.loads(l) for l in open(ledger_path, encoding="utf-8") if l.strip()]
    newest = max(r["run_on"] for r in rows)
    bad = [r for r in rows if r["run_on"] == newest and r.get("outcome") in ("AMBER", "RED", "ERROR")]
    return newest, bad


def rescore(vault: str, on: str, repo: str = REPO) -> dict:
    rows = fault_rows(vault)
    grades = newest_fresh_grade(os.path.join(repo, HISTORY))
    newest, bad = live_receipts(os.path.join(repo, LEDGER))
    results = []
    for row in rows:
        cl = row["ID"].strip("*")
        klass = FAULT_CLASS.get(cl, "K00:unclassified")
        k = klass.split(":")[0]
        toks = tokens_of(row)
        hits = []
        for r in bad:
            text = f"{r.get('question_id','')} {r.get('inputs_note','')} {r.get('detail','')}"
            named = [t for t in toks if t in text]
            if named:
                hits.append({"question_id": r["question_id"], "outcome": r["outcome"],
                             "checker": r.get("checker"), "named": named})
        grade = grades.get(k)
        g = grade[0] if grade else None
        twinned = bool(grade[3]) if grade else False
        legs = {
            "class": g or "unmeasured",
            "live": f"{len(hits)} receipt(s) name it" if hits else "no live receipt names it",
            "twin": ("quiet" if twinned and g in ("CAUGHT", "SHADOW", "MISSED", "NOTICED")
                     else "ALARMED — the detector cannot tell the fault from its twin" if g == "INDISCRIMINATE"
                     else "no twin on the record"),
        }
        if k == "K00":
            verdict = "NOT-A-STORE"
        elif g == "INDISCRIMINATE":
            verdict = "INDISCRIMINATE"
        elif g in ("CAUGHT", "SHADOW") and not twinned:
            verdict = "TWO-LEGS"
        elif g in ("CAUGHT", "SHADOW") and hits:
            verdict = "CAUGHT"
        elif g in ("CAUGHT", "SHADOW"):
            verdict = "CLASS-CAUGHT"
        elif hits:
            verdict = "SYMPTOM"
        else:
            verdict = "MISSED"
        agreement = ("all three legs agree" if verdict == "CAUGHT" else
                     "legs DISAGREE: the detector alarms on the healthy twin" if verdict == "INDISCRIMINATE" else
                     "two legs, the twin unmeasured" if verdict == "TWO-LEGS" else
                     "class and twin agree; the live leg is silent tonight" if verdict == "CLASS-CAUGHT" else
                     "legs DISAGREE: live names it, the class is not caught" if verdict == "SYMPTOM" else
                     "no leg catches it" if verdict == "MISSED" else "outside a store's reach")
        results.append({"fault": cl, "class": klass, "class_name": CLASSES.get(k, ("—",))[0],
                        "fresh_grade": g, "twinned": twinned, "legs": legs, "agreement": agreement,
                        "fresh_run": f"{grade[1]} seed {grade[2]}" if grade else None,
                        "tokens": toks, "live_hits": hits[:6], "verdict": verdict,
                        "status": row.get("Status", ""), "register_row": row.get("Register row", "")})
    tally = Counter(r["verdict"] for r in results)
    return {"on": on, "newest_nightly": newest, "faults": len(results), "tally": dict(tally),
            "by_class_fresh": {k: v[0] for k, v in sorted(grades.items())},
            "by_class_twinned": {k: v[3] for k, v in sorted(grades.items())}, "rows": results,
            "basis": ("THREE LEGS (R-24 (c)): CLASS = benchmark newest fresh-seed grade per class "
                      "(history.jsonl); TWIN = the healthy twin planted beside it was quiet "
                      "(INDISCRIMINATE when it was not); LIVE = the newest nightly's non-GREEN "
                      "receipts naming a token from the fault's Where cell. CAUGHT needs all "
                      "three; a disagreement is the finding; a token match is a reading, not a proof")}


def render_md(res: dict) -> str:
    lines = [f"# Fault log re-scored against the built checker — {res['on']}", "",
             f"Newest nightly read: {res['newest_nightly']}. {res['faults']} faults. "
             f"Tally: {json.dumps(res['tally'], sort_keys=True)}", "",
             f"Basis: {res['basis']}", "",
             "| Fault | Class | Leg 1: class (fresh seed) | Leg 2: twin | Leg 3: live receipt(s) | Verdict | Agreement |",
             "|---|---|---|---|---|---|---|"]
    for r in res["rows"]:
        hits = "; ".join(f"{h['question_id']} {h['outcome']} ({', '.join(h['named'][:2])})"
                         for h in r["live_hits"][:3]) or "—"
        lines.append(f"| {r['fault']} | {r['class']} {r['class_name']} | {r['fresh_grade'] or '—'} "
                     f"| {r['legs']['twin']} | {hits} | **{r['verdict']}** | {r['agreement']} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--on", required=True)
    args = ap.parse_args()
    res = rescore(os.path.expanduser(args.vault), args.on)
    out = os.path.join(REPO, "artifacts", f"health_rescore_{args.on}")
    # F66 / CL-205: a SAME-DAY re-run rewrote this directory (history:
    # 2026-10-03 and 2026-10-04); now it leaves the day's record and goes to
    # scratch, so the docstring's "append-only directory" holds within a day too.
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(res, indent=1, sort_keys=True, ensure_ascii=False),
                             os.path.join(out, "rescore.json"))
    gate_report.write_record(render_md(res), os.path.join(out, "rescore.md"))
    print(f"{res['faults']} faults re-scored against nightly {res['newest_nightly']}: "
          f"{json.dumps(res['tally'], sort_keys=True)} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
