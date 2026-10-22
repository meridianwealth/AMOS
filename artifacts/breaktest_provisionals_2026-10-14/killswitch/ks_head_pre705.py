from __future__ import annotations

import json
import re
from pathlib import Path


def _sanitize_scope_key(key: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", key)


class KillSwitch:
    def __init__(
        self,
        path: str | None = None,
        scope: str = "GLOBAL",
        scope_id: str | None = None,
    ):
        self.scope = scope
        self.scope_id = scope_id

        if path is not None:
            # Explicit path always wins — preserves every existing call site
            # (run_live_loop.py, run_paper_live_loop.py) unchanged regardless
            # of scope.
            self.path = Path(path)
        elif scope == "GLOBAL":
            # Default scope keeps the exact pre-Milestone-7 path so the
            # single-scope contract is preserved as the default.
            self.path = Path("data/kill_switch.json")
        else:
            key = scope if scope_id is None else f"{scope}_{scope_id}"
            self.path = Path(f"data/kill_switch_{_sanitize_scope_key(key)}.json")

    def check(self) -> dict:
        # Missing file = SAFE DEFAULT (enabled)
        if not self.path.exists():
            return {
                "status": "MISSING_FILE_DEFAULT_ENABLED",
                "enabled": True,
                "fail_closed": False,
                "scope": self.scope,
                "scope_id": self.scope_id,
            }

        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception as exc:
            return {
                "status": "CORRUPTED_FILE",
                "enabled": False,
                "fail_closed": True,
                "reason": str(exc),
                "scope": self.scope,
                "scope_id": self.scope_id,
            }

        enabled = bool(data.get("enabled", False))
        return {
            "status": "OK",
            "enabled": enabled,
            "fail_closed": not enabled,
            "scope": self.scope,
            "scope_id": self.scope_id,
        }