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

THE VERDICT, from the two:
  CAUGHT          class CAUGHT fresh, and the live symptom raised
  CLASS-CAUGHT    class CAUGHT fresh, no live receipt names it (the fault
                  may be fixed, or this instance is not firing — say which
                  the row's Status says)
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


def newest_fresh_grade(history_path: str) -> Dict[str, Tuple[str, str, int]]:
    """class -> (grade, run_on, seed) from the newest history row whose
    fresh rows include the class."""
    out: Dict[str, Tuple[str, str, int]] = {}
    if not os.path.exists(history_path):
        return out
    rows = [json.loads(l) for l in open(history_path, encoding="utf-8") if l.strip()]
    for h in rows:                       # history is append-only: later wins
        for r in h.get("rows", []):
            if r.get("fresh"):
                out[r["klass"]] = (r.get("grade", "?"), h.get("run_on", "?"), r.get("seed"))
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
        if k == "K00":
            verdict = "NOT-A-STORE"
        elif grade and grade[0] in ("CAUGHT", "SHADOW") and hits:
            verdict = "CAUGHT"
        elif grade and grade[0] in ("CAUGHT", "SHADOW"):
            verdict = "CLASS-CAUGHT"
        elif hits:
            verdict = "SYMPTOM"
        else:
            verdict = "MISSED"
        results.append({"fault": cl, "class": klass, "class_name": CLASSES.get(k, ("—",))[0],
                        "fresh_grade": grade[0] if grade else None,
                        "fresh_run": f"{grade[1]} seed {grade[2]}" if grade else None,
                        "tokens": toks, "live_hits": hits[:6], "verdict": verdict,
                        "status": row.get("Status", ""), "register_row": row.get("Register row", "")})
    tally = Counter(r["verdict"] for r in results)
    return {"on": on, "newest_nightly": newest, "faults": len(results), "tally": dict(tally),
            "by_class_fresh": {k: v[0] for k, v in sorted(grades.items())}, "rows": results,
            "basis": ("CLASS = benchmark newest fresh-seed grade per class (history.jsonl); "
                      "LIVE = the newest nightly's non-GREEN receipts naming a token from the "
                      "fault's Where cell; a token match is a reading, not a proof")}


def render_md(res: dict) -> str:
    lines = [f"# Fault log re-scored against the built checker — {res['on']}", "",
             f"Newest nightly read: {res['newest_nightly']}. {res['faults']} faults. "
             f"Tally: {json.dumps(res['tally'], sort_keys=True)}", "",
             f"Basis: {res['basis']}", "",
             "| Fault | Class | Fresh grade | Live receipt(s) naming it | Verdict |",
             "|---|---|---|---|---|"]
    for r in res["rows"]:
        hits = "; ".join(f"{h['question_id']} {h['outcome']} ({', '.join(h['named'][:2])})"
                         for h in r["live_hits"][:3]) or "—"
        lines.append(f"| {r['fault']} | {r['class']} {r['class_name']} | {r['fresh_grade'] or '—'} "
                     f"| {hits} | **{r['verdict']}** |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--on", required=True)
    args = ap.parse_args()
    res = rescore(os.path.expanduser(args.vault), args.on)
    out = os.path.join(REPO, "artifacts", f"health_rescore_{args.on}")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "rescore.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, sort_keys=True, ensure_ascii=False)
    with open(os.path.join(out, "rescore.md"), "w", encoding="utf-8") as fh:
        fh.write(render_md(res))
    print(f"{res['faults']} faults re-scored against nightly {res['newest_nightly']}: "
          f"{json.dumps(res['tally'], sort_keys=True)} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
