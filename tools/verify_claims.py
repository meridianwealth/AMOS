r"""Re-derive an ask's internal claims from the primary stores by a checker's own run, and write the note's
verify record. F149 / CL-616 role 6 decision 1, V3'' (session A14, 2026-12-02). PROVISIONAL: R-CL616-6 is
asked, not ruled.

    py -3.14 tools/verify_claims.py claims research/R-X.md        # list the claims the ask owes, no run
    py -3.14 tools/verify_claims.py run    research/R-X.md        # headless read-only checker runs; writes
                                                                  # research/R-X.verify.json (commit it with the note)
    py -3.14 tools/verify_claims.py run    research/R-X.md --owed # re-check only claims with no current verdict

The claims are the note's newest step 3 and its results, extracted by `verify_record.claims` (the author
selects nothing). Each checker run is one separate headless `claude -p`, READ-ONLY: Read, Grep, Glob and the
read-only git verbs, nothing that writes, no web, under `--permission-mode dontAsk` and a per-run budget, run
in the LIVE tree (`live_root`), where the stores are. It is given the bare claims and never the note. Its
verdicts are taken only from its reply (`verify_record.parse_verdicts`), and the source rule is applied by code
(`verify_record.apply_source_rule`). It is NOT an agent role in `agent_roles.py`: entering role 6 there is
the ruling R-CL616-6 asks for. `ask_readiness` reads the record as obligation V1. Under pytest or
AMOS_NO_LIVE_CLAUDE a real `claude -p` is refused in code (CL-593); tests inject a runner.

THE CAPS, each with its basis (R1):
  MODEL           claude-sonnet-5-5: chosen a priori, the same mid-size model `tools/refetch_check.py` uses for a
                  read-and-compare task. Step 3.2 recommends tier `review`; the pilot (RP-VER-1, note section 5)
                  ran on the harness's Explore agent, whose model the record does not name. RP-VER-1's
                  qualification decides the holder; until then this is provisional.
  BATCH           25 claims a run: chosen a priori, near the pilot's 20 claims a run (about 90k tokens a run,
                  measured, note section 5). Measured on 24 four-step notes on 2026-12-02 (this build's own
                  extractor): median 52 claims an ask, max 106, so an ask takes 2 to 5 runs.
  RUN_BUDGET_USD  3.00 a run: chosen a priori, as refetch_check's. The harness reports tokens, not USD, so the
                  USD figure is UNMEASURED. A run that hits the cap records nothing for its batch; the claims
                  stay owed and the ask stays NOT READY with the reason printed.
  MAX_TURNS       80 a run: chosen a priori; the pilot's runs used 26 and 37 tool calls for 20 claims.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import verify_record as VR  # noqa: E402

MODEL = "claude-sonnet-5-5"
BATCH = 25
RUN_BUDGET_USD = 3.00
MAX_TURNS = 80
RUN_TIMEOUT_S = 1800
READ_ONLY = "Read,Grep,Glob,Bash(git log:*),Bash(git show:*),Bash(git grep:*),Bash(git blame:*)"
DENIED = "Write,Edit,NotebookEdit,WebFetch,WebSearch,Agent,PowerShell"


ask_text = VR.ask_text


def note_date(note_path: str) -> str:
    """The note's newest commit date (YYYY-MM-DD), read from git, never the wall clock. '' if uncommitted."""
    from adaptive_apex.governance.git_env import scrubbed
    p = Path(note_path)
    out = subprocess.run(["git", "-C", str(p.parent), "log", "-1", "--format=%cs", "--", p.name],
                         capture_output=True, encoding="utf-8", errors="replace", env=scrubbed())
    return out.stdout.strip()


def live_runner(prompt: str) -> Dict[str, object]:
    """One headless read-only checker run through the guarded door (`alerts.ask.guarded_run`), in the live
    tree, where `data/` holds the stores."""
    from adaptive_apex.alerts.ask import PERMISSION_MODE, claude_exe, guarded_run
    from adaptive_apex.governance.live_root import live_root
    argv = [claude_exe(), "-p", "--output-format", "json", "--permission-mode", PERMISSION_MODE,
            "--allowedTools", READ_ONLY, "--disallowedTools", DENIED, "--max-turns", str(MAX_TURNS),
            "--max-budget-usd", f"{RUN_BUDGET_USD:.2f}", "--model", MODEL]
    env = {k: v for k, v in os.environ.items() if k != "AMOS_SESSION"}
    p = guarded_run(argv, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=RUN_TIMEOUT_S, env=env, cwd=str(live_root(ROOT)))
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
              owed_only: bool = False, as_of: Optional[str] = None, batch: int = BATCH) -> int:
    text = Path(note_path).read_text(encoding="utf-8")
    items = VR.claims(ask_text(text))
    current = [c["key"] for c in items]
    rec_path = Path(note_path).with_name(Path(note_path).stem + ".verify.json")
    prior = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    if owed_only and prior:
        held = {r["key"] for r in prior.get("claims", [])}
        items = [c for c in items if c["key"] not in held]
    if not items:
        print("nothing owed: no internal claim without a current verdict")
        return 0
    as_of = as_of if as_of is not None else (note_date(note_path) or "the note's date")
    rec = prior
    shown: List[dict] = []
    for start in range(0, len(items), batch):
        part = items[start:start + batch]
        out = runner(VR.checker_prompt(part, as_of))
        verdicts = VR.parse_verdicts(str(out.get("text") or ""), len(part))
        checker = {"session_id": out.get("session_id"), "cost_usd": out.get("cost_usd"),
                   "model_ids": out.get("model_ids"), "claims": len(part), "as_of": as_of}
        rec = VR.build_record(note_rel, part, verdicts, checker, prior=rec, current=current)
        VR.write_record(rec_path, rec)          # each finished batch is kept, so a later failure loses only its own
        shown.extend(r for r in rec["claims"] if r["key"] in {c["key"] for c in part})
    for r in shown:
        tail = f"  [{r['override']}]" if r.get("override") else ""
        print(f"{r['verdict']:12s} {r.get('file') or '-':40.40s} {r['claim'][:70]}{tail}")
    print(f"wrote {rec_path.name}: commit it with the note")
    return 1 if any(r["verdict"] in VR.DEFECT for r in shown) else 0


def main(argv: Optional[list] = None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("claims", "run"):
        p = sub.add_parser(name)
        p.add_argument("note")
        if name == "run":
            p.add_argument("--owed", action="store_true")
    a = ap.parse_args(argv)
    note_path = str((ROOT / a.note).resolve()) if not Path(a.note).is_absolute() else a.note
    note_rel = Path(note_path).resolve().relative_to(ROOT.resolve()).as_posix()
    if a.cmd == "claims":
        items = VR.claims(ask_text(Path(note_path).read_text(encoding="utf-8")))
        for c in items:
            ref = f"  [refers back to: {c['referent'][:50]}]" if c["referent"] else ""
            print(f"{c['key']} {c['claim'][:90]}{ref}")
        print(f"{len(items)} claim(s), {-(-len(items) // BATCH)} run(s) of up to {BATCH}")
        return 0
    try:
        return run_check(note_path, note_rel, owed_only=a.owed)
    except (RuntimeError, ValueError) as e:
        print(f"VERIFY NOT RECORDED: {e}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
