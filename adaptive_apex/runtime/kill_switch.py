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
        """Read the switch. Every reading other than a well-formed file
        saying `"enabled": true` stops trading, with one exception: a missing
        SCOPED file.

        F73 / CL-230, ruled by Hussain 2026-10-14 ("recommendation
        ratified", dated note under ledger addendum 665):

        * a missing GLOBAL file reads STOPPED, the same as a corrupted one.
          `run_live_loop.py` then cancels its working orders and halts; a
          person re-arms it by writing the file `{"enabled": true}`, the same
          act as after a trip. Before this it read ENABLED, so a stop
          reverted to go when its record disappeared (the file has been
          git-ignored since addendum 687, so `git clean -x` deletes it);
        * a missing SCOPED file keeps meaning never fired: scoped files are
          written only when a stop fires
          (`kill_conditions.KillSwitchMonitor._write_disabled`), so failing
          closed there would stop every never-fired instrument for good.

        Self-resolved with it, PROVISIONAL until Hussain's confirm
        (`research/R-CL230-kill-switch-missing-file.md` §6):

        * R-CL230-2: a file that parses but is not a JSON object is
          CORRUPTED. Before, `data.get` raised AttributeError here, and
          `run_live_loop.py` catches only KeyboardInterrupt, so the process
          died with its working orders still resting at the venue;
        * R-CL230-3: an `enabled` that is not a JSON boolean is CORRUPTED,
          never coerced. Before, `{"enabled": "false"}` read ENABLED by
          truthiness.

        Unchanged: an unparseable file is CORRUPTED, an object without the
        `enabled` key reads disabled under status OK, and a well-formed file
        reads as written in every scope.
        """
        where = {"scope": self.scope, "scope_id": self.scope_id,
                 "path": str(self.path)}

        # One read, no exists() first: a file removed between a check and
        # the read would otherwise read CORRUPTED in a scoped switch.
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            if self.scope == "GLOBAL":
                return {
                    "status": "MISSING_FILE_FAIL_CLOSED",
                    "enabled": False,
                    "fail_closed": True,
                    "reason": ("the global kill-switch file is absent: trading "
                               "is stopped until a person re-arms it by writing "
                               '{"enabled": true} to it (CL-230)'),
                    **where,
                }
            return {
                "status": "MISSING_FILE_DEFAULT_ENABLED",
                "enabled": True,
                "fail_closed": False,
                **where,
            }
        except Exception as exc:
            return _corrupted(str(exc), where)

        try:
            data = json.loads(text)
        except Exception as exc:
            return _corrupted(str(exc), where)

        if not isinstance(data, dict):
            return _corrupted(
                f"the file is JSON but not an object ({type(data).__name__})", where)

        if "enabled" in data and type(data["enabled"]) is not bool:
            return _corrupted(
                f"`enabled` is {data['enabled']!r}, not a JSON true or false", where)

        enabled = data.get("enabled", False)
        return {
            "status": "OK",
            "enabled": enabled,
            "fail_closed": not enabled,
            **where,
        }


def _corrupted(reason: str, where: dict) -> dict:
    return {
        "status": "CORRUPTED_FILE",
        "enabled": False,
        "fail_closed": True,
        "reason": reason,
        **where,
    }