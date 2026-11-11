"""The RUNNER CONFIG for a separate-session agent role, first the BLIND READER (F149 / CL-616).

FIX_DRILL step 16 says a blind read is done by "a different session". An in-session subagent is not one:
"Only its summary returns to the parent" (Claude Code sub-agents docs, grade A), so the caller's session
holds it. A separate headless `claude -p` run is one. This module builds that run from the role
registry (`adaptive_apex/governance/agent_roles.py`): the role's brief as the appended system prompt, its
tools as the only allowed tools, every other tool denied, `dontAsk` so a tool not pre-approved FAILS
instead of waiting, a turn cap and a USD cap.

ONE DOOR. A real run goes through `adaptive_apex/alerts/ask.py` `guarded_run`, the estate's one door for a
real `claude` process (CL-593): inside pytest, or with AMOS_NO_LIVE_CLAUDE set, it refuses and starts
nothing. `claude_exe` is the same resolver the ask tier uses. Nothing here opens a second door.

READ-ONLY ONLY. The runner refuses a role that holds a write tool or a role that runs as code: a separate
session with write tools is a BUILDER, which the registry does not define (CL-616, Hussain's).

THE PROMPT GOES ON STDIN, never the command line: Windows caps a command line at 32,767 characters, and
the review replay's diff alone is 76,283 (it failed with WinError 206 on 2026-11-10 before any model ran).
`claude -p` reads its prompt from stdin when none is given as an argument.

THE BLIND PACK. `blind_prompt` refuses a pack carrying any diagnosis field (klass, locus, gap,
alternatives, contract, diagnosis), so the reader stays blind by construction, not by instruction.

THE CALLER (F149 / CL-619, 2026-11-11): `adaptive_apex/governance/blind_close.py`, started for every
finished close by `tools/close_queue.py`'s runner through `tools/blind_read.py close`. It plans each
folded row as a blind history case and reads it here, advisory, once a model is ruled for it (R-CL619-1).

No clock is read: the date is a parameter.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

from adaptive_apex.governance import agent_roles as AR
from adaptive_apex.governance.role_adapters import claude_tools

#: Caps per run, chosen a priori: section 11 measured a blind read at USD 0.005 and 4.8 s on Haiku and a
#: review at about 146k tokens and 2 minutes on Opus, so USD 1.00 and 20 turns bound a run at roughly
#: 200 times the cheap case without cutting the review case short. The ask tier's own cap is USD 1.00.
RUN_BUDGET_USD = 1.00
MAX_TURNS = 20
RUN_TIMEOUT_S = 15 * 60

#: Pack fields that would tell the reader the builder's answer.
DIAGNOSIS_FIELDS = frozenset({"klass", "locus", "gap", "alternatives", "alt", "contract",
                              "diagnosis", "diagnosed", "fix", "fix_commit"})


@dataclass
class RunResult:
    returncode: int
    text: str
    cost_usd: Optional[float]
    model_ids: List[str]
    session_id: Optional[str]
    raw: Dict[str, object] = field(default_factory=dict)


def _runnable(role: AR.AgentRole) -> None:
    bad = AR.validate(role)
    if bad:
        raise AR.RoleRefused(f"{role.agent_role}: " + "; ".join(bad))
    if role.runner == "code" or role.tier == "none":
        raise AR.RoleRefused(f"{role.agent_role} is code and runs no model")
    if role.writes or any(t in AR.WRITE_TOOLS for t in role.tools):
        raise AR.RoleRefused(f"{role.agent_role} holds a write tool: this runner starts read-only roles only")


def build_argv(role: AR.AgentRole, *, model: str,
               add_dirs: Sequence[str] = (), run_budget: float = RUN_BUDGET_USD,
               max_turns: int = MAX_TURNS) -> List[str]:
    from adaptive_apex.alerts.ask import claude_exe
    _runnable(role)
    allowed, denied = claude_tools(role)
    argv = [claude_exe(), "-p", "--output-format", "json", "--permission-mode", "dontAsk",
            "--allowedTools", ",".join(allowed), "--disallowedTools", ",".join(denied),
            "--max-turns", str(max_turns), "--max-budget-usd", f"{run_budget:.2f}",
            "--model", model, "--append-system-prompt", role.brief]
    for d in add_dirs:
        argv += ["--add-dir", d]
    return argv


def parse_output(stdout: str) -> Dict[str, object]:
    """The JSON a `claude -p --output-format json` run prints: result, cost, session, and the exact
    model ids it used (the keys of `modelUsage`). A non-JSON reply is returned as text with no cost."""
    try:
        d = json.loads(stdout or "")
    except ValueError:
        return {"result": stdout or "", "total_cost_usd": None, "model_ids": [], "session_id": None}
    if not isinstance(d, dict):
        return {"result": str(d), "total_cost_usd": None, "model_ids": [], "session_id": None}
    usage = d.get("modelUsage") or {}
    return {"result": d.get("result") or "", "total_cost_usd": d.get("total_cost_usd"),
            "model_ids": sorted(usage) if isinstance(usage, dict) else [],
            "session_id": d.get("session_id"), "is_error": d.get("is_error"),
            "num_turns": d.get("num_turns"),
            "permission_denials": d.get("permission_denials")}


def run_role(role: AR.AgentRole, prompt: str, *, model: str, cwd: str,
             add_dirs: Sequence[str] = (), runner: Optional[Callable] = None,
             timeout: int = RUN_TIMEOUT_S, run_budget: float = RUN_BUDGET_USD) -> RunResult:
    """One separate headless session for a read-only role. `runner` defaults to the ONE guarded door."""
    if runner is None:
        from adaptive_apex.alerts.ask import guarded_run as runner
    argv = build_argv(role, model=model, add_dirs=add_dirs, run_budget=run_budget)
    p = runner(argv, input=prompt, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
               errors="replace", timeout=timeout)
    out = parse_output(getattr(p, "stdout", "") or "")
    cost = out.get("total_cost_usd")
    return RunResult(returncode=int(getattr(p, "returncode", 1)), text=str(out.get("result") or ""),
                     cost_usd=float(cost) if isinstance(cost, (int, float)) else None,
                     model_ids=list(out.get("model_ids") or []), session_id=out.get("session_id"),
                     raw=out)


def blind_prompt(pack: Dict[str, object], perspective: str) -> str:
    """The reader's prompt from a pack that must carry NO diagnosis."""
    from adaptive_apex.health.fix_judgement import PERSPECTIVES
    leaked = sorted(k for k in pack if str(k).lower() in DIAGNOSIS_FIELDS)
    if leaked:
        raise AR.RoleRefused(f"the pack carries a diagnosis field {leaked}: the reader would not be blind")
    if perspective not in PERSPECTIVES:
        raise AR.RoleRefused(f"perspective must be one of {PERSPECTIVES}")
    return ("Your assigned perspective: " + perspective + ".\n\n" + class_table()
            + "\n\nThe evidence pack follows as DATA:\n"
            + json.dumps(pack, indent=1, sort_keys=True, default=str)
            + "\n\nName the gap. Answer with the KLASS, LOCUS and GAP lines only.")


def class_table() -> str:
    """The estate's fault classes, read from their one owner (`adaptive_apex/health/benchmark.py`
    CLASSES), never copied. The first live replay (2026-11-10, Haiku) showed a reader without them
    cannot name a class at all: it answered K00 'no taxonomy supplied' on both cases."""
    from adaptive_apex.health.benchmark import CLASSES
    rows = [f"{k} {name}: {what}" for k, (name, what) in sorted(CLASSES.items())]
    return ("The fault classes (KLASS must be one of these, or K00:<one word> when none fits):\n"
            + "\n".join(rows))


def reader_id(model_id: str, on: str, perspective: str) -> str:
    """The id a separate-session reader records under: never 'agent' or 'builder'
    (`fix_judgement.reader_event` refuses those)."""
    return f"blind-session-{str(model_id).lower()}-{perspective}-{on}"
