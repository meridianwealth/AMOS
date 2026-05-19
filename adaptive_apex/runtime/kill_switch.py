from __future__ import annotations

import json
from pathlib import Path


class KillSwitch:
    def __init__(self, path: str = "data/kill_switch.json"):
        self.path = Path(path)

    def check(self) -> dict:
        # Missing file = SAFE DEFAULT (enabled)
        if not self.path.exists():
            return {
                "status": "MISSING_FILE_DEFAULT_ENABLED",
                "enabled": True,
                "fail_closed": False,
            }

        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception as exc:
            return {
                "status": "CORRUPTED_FILE",
                "enabled": False,
                "fail_closed": True,
                "reason": str(exc),
            }

        enabled = bool(data.get("enabled", False))
        return {
            "status": "OK",
            "enabled": enabled,
            "fail_closed": not enabled,
        }