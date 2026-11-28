"""ASYNC Stop hook: the coordinator's one-week figure-check experiment (F149 / CL-616 role 2; Hussain
ruled "a"). NOT WIRED: wiring is a .claude settings write, which is Hussain's typed act, and the entry
must carry "async": true so the hook can never hold a turn.

For the coordinator session only, and only on a reply carrying "Recommendation:", it runs the read-only
figure checker on Haiku as a separate headless session and appends its verdicts to
`data/governance/figure_checks.jsonl`, inside the caps of `adaptive_apex/governance/coordinator_figure_check.py`.
Silent, and spending nothing, for every other session, inside the checker's own child session, and on
every error. The clock is read once, in `main`.
"""
from __future__ import annotations

import contextlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

COORDINATOR = "amos-assistant"


def main() -> int:
    try:
        from adaptive_apex.governance import coordinator_figure_check as FC
        if os.environ.get(FC.CHILD_ENV):
            return 0                                 # the checker's own session: never recurse
        event = json.loads(sys.stdin.read() or "{}")
        from adaptive_apex.governance import live_root, locked_append, shell_law as SL
        session, _ = SL.declared_session(event, os.environ, SL.SESSIONS_DIR)
        if session != COORDINATOR or event.get("hook_event_name") != "Stop":
            return 0
        if not FC.is_presentation(str(event.get("last_assistant_message") or "")):
            return 0
        import datetime as _dt                       # the clock is read HERE, once (Standing rules)
        at = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
        live = live_root.live_root(str(ROOT))
        rec = FC.record_path(live)

        def append(row: dict) -> None:
            rec.parent.mkdir(parents=True, exist_ok=True)
            locked_append.append_line(rec, json.dumps(row, sort_keys=True, ensure_ascii=False))

        def lock():
            return locked_append.pair_lock(str(rec) + ".budget")

        def run_role(prompt: str):
            from adaptive_apex.alerts.ask import guarded_run
            from adaptive_apex.governance import agent_roles as AR, blind_read_runner as BR
            env = {k: v for k, v in os.environ.items() if k != "AMOS_SESSION"}
            env[FC.CHILD_ENV] = "1"
            return BR.run_role(AR.ROLES["figure_checker"], prompt, model=FC.MODEL, cwd=str(live),
                               runner=lambda argv, **kw: guarded_run(argv, env=env, **kw),
                               run_budget=FC.RUN_BUDGET_USD)

        FC.run(event, live=live, at=at, run_role=run_role, append=append, lock=lock)
    except Exception:                       # noqa: BLE001 - silent by design, see the docstring
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
