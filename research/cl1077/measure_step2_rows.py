"""CL-1077 own-measurement leg: what the re-fetch reader sees in each research note's step 2, on this tree.

For every research/*.md with a step-2 heading (ask_readiness.classify), and for its NEWEST step 2 (what R1
reads) and ALL its step-2 sections (what Q1 reads), count:
  rows_now      rows `refetch_record.source_rows` returns today (http(s) URLs only);
  scheme_less   source-shaped rows (table row or list item) with a host/path locator and no http(s) URL;
  id_only       source-shaped rows with an arXiv id or a DOI and no URL;
  graded_bare   rows of a table whose header names a Grade or Source column, with no locator at all.
The first-commit date of each note decides whether R1 binds it (OBLIGATION_FROM). Deterministic: reads git
and files only; no clock. Output: JSON to stdout.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import ask_readiness as AR  # noqa: E402
from adaptive_apex.governance import refetch_record as RR  # noqa: E402

HOST = re.compile(r"(?<![\w@/.-])(?:[a-z0-9-]+\.)+[a-z]{2,}/[^\s)\]|>\"'*`]*", re.I)
FILE_EXT = re.compile(r"\.(py|md|json|jsonl|txt|yaml|yml|csv|parquet|log|toml|ps1|sh)/", re.I)
ARXIV = re.compile(r"\barxiv[:\s]*(\d{4}\.\d{4,5})", re.I)
DOI = re.compile(r"\b(10\.\d{4,9}/[^\s)\]|>\"'*`]+)")


def first_date(rel: str) -> str:
    out = subprocess.run(["git", "log", "--diff-filter=A", "--format=%cI", "--", rel], cwd=ROOT,
                         capture_output=True, text=True).stdout.split()
    return out[-1][:10] if out else ""


def rows(text: str):
    head_cols = None
    for line in text.splitlines():
        if not RR._ROW.match(line) or RR._SEPARATOR.match(line):
            if not line.strip().startswith("|"):
                head_cols = None
            continue
        if line.strip().startswith("|") and head_cols is None:
            head_cols = line.lower()
            continue
        yield line, head_cols


def scan(text: str) -> dict:
    c = {"rows_now": len(RR.source_rows(text)), "scheme_less": 0, "id_only": 0, "graded_bare": 0, "examples": []}
    for line, head in rows(text):
        if RR._NOT_USED.search(line) or RR._URL.search(line):
            continue
        host = [m for m in HOST.findall(line) if not FILE_EXT.search(m + "/")]
        if host:
            c["scheme_less"] += 1
            c["examples"].append(host[0][:70])
        elif ARXIV.search(line) or DOI.search(line):
            c["id_only"] += 1
        elif head and ("grade" in head or "source" in head):
            c["graded_bare"] += 1
    c["examples"] = c["examples"][:3]
    return c


def main() -> int:
    out = []
    for p in sorted((ROOT / "research").glob("*.md")):
        text = p.read_text(encoding="utf-8", errors="replace")
        s2 = [h for lv, h in AR.headings(text) if AR.classify(h, lv) == AR.S2]
        if not s2:
            continue
        rel = p.relative_to(ROOT).as_posix()
        newest = scan(AR.section(text, s2[-1]))
        whole = scan("\n".join(AR.section(text, h) for h in s2))
        out.append({"note": rel, "first": first_date(rel), "n_step2": len(s2), "newest": newest, "all": whole})
    bound = [r for r in out if r["first"] >= RR.OBLIGATION_FROM]
    summary = {
        "notes_with_step2": len(out),
        "bound_by_R1": len(bound),
        "bound_newest_zero_rows_but_locators": [r["note"] for r in bound if r["newest"]["rows_now"] == 0 and (
            r["newest"]["scheme_less"] + r["newest"]["id_only"]) > 0],
        "bound_newest_with_scheme_less": [(r["note"], r["newest"]["scheme_less"], r["newest"]["id_only"],
                                           r["newest"]["graded_bare"]) for r in bound
                                          if r["newest"]["scheme_less"] + r["newest"]["id_only"]
                                          + r["newest"]["graded_bare"]],
        "bound_older_step2_rows_unread": [(r["note"], r["all"]["rows_now"] - r["newest"]["rows_now"],
                                           r["all"]["scheme_less"] - r["newest"]["scheme_less"])
                                          for r in bound if r["n_step2"] > 1],
        "all_notes_scheme_less_total": sum(r["all"]["scheme_less"] for r in out),
        "all_notes_rows_now_total": sum(r["all"]["rows_now"] for r in out),
    }
    print(json.dumps({"summary": summary, "notes": out}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
