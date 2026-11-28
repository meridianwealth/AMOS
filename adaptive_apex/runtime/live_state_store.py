from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any


STATE_SCHEMA_VERSION = "live_state_v1"


class LiveStateStore:
    def __init__(self, path: str = "data/live_state.json"):
        self.path = Path(path)

    def save(self, state: dict[str, Any]) -> dict:
        self.path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "schema_version": STATE_SCHEMA_VERSION,
            "saved_ts": time.time(),
            "state": state,
        }

        tmp_path = self.path.with_suffix(self.path.suffix + ".tmp")

        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, sort_keys=True)

        os.replace(tmp_path, self.path)

        return payload

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {
                "status": "MISSING_STATE",
                "fail_closed": True,
                "state": None,
            }

        try:
            with self.path.open("r", encoding="utf-8") as f:
                payload = json.load(f)
        except Exception as exc:
            return {
                "status": "CORRUPTED_STATE",
                "fail_closed": True,
                "reason": str(exc),
                "state": None,
            }

        if payload.get("schema_version") != STATE_SCHEMA_VERSION:
            return {
                "status": "UNSUPPORTED_STATE_VERSION",
                "fail_closed": True,
                "state": None,
                "found_version": payload.get("schema_version"),
                "expected_version": STATE_SCHEMA_VERSION,
            }

        return {
            "status": "STATE_LOADED",
            "fail_closed": False,
            "saved_ts": payload.get("saved_ts"),
            "state": payload.get("state"),
        }