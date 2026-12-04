r"""Re-fetch an ask's external sources by a checker's own run, and write the note's re-fetch record.
F149 / CL-616 role 4 decision 2, D2-g (session A10, 2026-11-29). PROVISIONAL: R-CL616-4 is asked, not ruled.

    py -3.14 tools/refetch_check.py rows research/R-X.md     # list the external rows step 2 owes, no run
    py -3.14 tools/refetch_check.py run  research/R-X.md     # one headless web-only checker run; writes
                                                              # research/R-X.refetch.json (commit it with the note)
    py -3.14 tools/refetch_check.py run  research/R-X.md --owed   # re-check only rows with no current verdict

The checker is one separate headless `claude -p`: web fetch and web search ONLY (no repository read, no
shell, no write), under `--permission-mode dontAsk` and a per-run budget. It is NOT an agent role in
`agent_roles.py`: entering it there is part of the ruling R-CL616-4 asks for. Its verdicts are taken only
from its own reply (`refetch_record.parse_verdicts`). `ask_readiness` reads the record as obligation R1.
Under pytest or AMOS_NO_LIVE_CLAUDE a real `claude -p` is refused in code (CL-593); tests inject a runner.

THE CAPS, each with its basis (R1):
  MODEL           claude-sonnet-5-5: chosen a priori, a mid-size model for a read-and-compare task. The
                  pilot that measured the check (RP-RFC-1, research note section 5) ran on the harness's
                  web-fetch agent, whose model the record does not name; RP-RFC-1's qualification decides the
                  holder, and until then this is provisional.
  RUN_BUDGET_USD  3.00: chosen a priori. The pilot's run of 20 rows used about 200k tokens (measured); the
                  harness reports tokens, not USD, so the USD figure is UNMEASURED. A run that hits the
                  cap writes nothing, and the note stays NOT READY with the reason printed.
  MAX_TURNS       80: chosen a priori, about four fetches a row for 20 rows (the pilot used 15-16 calls).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Callable, Dict, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import ask_readiness as AR  # noqa: E402
from adaptive_apex.governance import refetch_record as RR  # noqa: E402

MODEL = "claude-sonnet-5-5"
RUN_BUDGET_USD = 3.00
MAX_TURNS = 80
RUN_TIMEOUT_S = 1800
WEB_ONLY = "WebFetch,WebSearch"
DENIED = "Read,Grep,Glob,Write,Edit,Bash,PowerShell,NotebookEdit,Agent"


def step2_text(text: str) -> str:
    """EVERY step-2 section of a note's text, joined, as `ask_readiness` reads it for R1 since CL-1077 (a
    second leg adds sources; it does not retire the first leg's). Before CL-1077 this read the newest only,
    so a first leg's rows were never put to the checker (research/R-F268-live-order-path-four-steps.md)."""
    s2 = [h for lv, h in AR.headings(text) if AR.classify(h, lv) == AR.S2]
    return "\n".join(AR.section(text, h) for h in s2)


def live_runner(prompt: str) -> Dict[str, object]:
    """One headless web-only checker run through the guarded door (`alerts.ask.guarded_run`)."""
    from adaptive_apex.alerts.ask import PERMISSION_MODE, claude_exe, guarded_run
    argv = [claude_exe(), "-p", "--output-format", "json", "--permission-mode", PERMISSION_MODE,
            "--allowedTools", WEB_ONLY, "--disallowedTools", DENIED, "--max-turns", str(MAX_TURNS),
            "--max-budget-usd", f"{RUN_BUDGET_USD:.2f}", "--model", MODEL]
    env = {k: v for k, v in os.environ.items() if k != "AMOS_SESSION"}
    p = guarded_run(argv, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=RUN_TIMEOUT_S, env=env, cwd=os.path.expanduser("~"))
    try:
        d = json.loads(p.stdout or "{}")
    except ValueError:
        d = {}
    if p.returncode != 0 or d.get("is_error"):
        raise RuntimeError(f"the checker run failed (rc {p.returncode}, {str(d.get('subtype') or '')[:60]})")
    usage = d.get("modelUsage") or {}
    return {"text": str(d.get("result") or ""), "session_id": d.get("session_id"),
            "cost_usd": d.get("total_cost_usd"), "model_ids": sorted(usage) if isinstance(usage, dict) else []}


def run_check(note_path: str, note_rel: str, *, runner: Callable[[str], Dict[str, object]] = live_runner,
              owed_only: bool = False) -> int:
    text = Path(note_path).read_text(encoding="utf-8")
    rows = RR.source_rows(step2_text(text))
    current = [k for k, _, _ in rows]
    rec_path = Path(note_path).with_name(Path(note_path).stem + ".refetch.json")
    prior = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    if owed_only and prior:
        held = {r["key"] for r in prior.get("rows", [])}
        rows = [r for r in rows if r[0] not in held]
    if not rows:
        print("nothing owed: no external source row without a current verdict")
        return 0
    out = runner(RR.checker_prompt(rows))
    verdicts = RR.parse_verdicts(str(out.get("text") or ""), len(rows))
    checker = {"session_id": out.get("session_id"), "cost_usd": out.get("cost_usd"),
               "model_ids": out.get("model_ids"), "rows": len(rows)}
    rec = RR.build_record(note_rel, rows, verdicts, checker, prior=prior, current=current)
    RR.write_record(rec_path, rec)
    for i, (_, url, _line) in enumerate(rows, 1):
        v, why = verdicts[f"S{i:02d}"]
        print(f"S{i:02d} {v:13s} {url}  {why}")
    print(f"wrote {rec_path.name}: commit it with the note")
    return 1 if any(v in RR.DEFECT for v, _ in verdicts.values()) else 0


def main(argv: Optional[list] = None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("rows", "run"):
        p = sub.add_parser(name)
        p.add_argument("note")
        if name == "run":
            p.add_argument("--owed", action="store_true")
    a = ap.parse_args(argv)
    note_path = str((ROOT / a.note).resolve()) if not Path(a.note).is_absolute() else a.note
    note_rel = Path(note_path).resolve().relative_to(ROOT.resolve()).as_posix()
    if a.cmd == "rows":
        for k, url, line in RR.source_rows(step2_text(Path(note_path).read_text(encoding="utf-8"))):
            print(f"{k} {url}  {line[:70]}")
        return 0
    try:
        return run_check(note_path, note_rel, owed_only=a.owed)
    except (RuntimeError, ValueError) as e:
        print(f"REFETCH NOT RECORDED: {e}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
