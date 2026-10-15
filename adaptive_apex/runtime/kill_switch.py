from __future__ import annotations

import json
import re
import time
from pathlib import Path

#: CL-268, ruled by Hussain 2026-10-15 (ledger addendum 724, verbatim
#: "accept"): a CORRUPTED or MISSING reading is re-read once "after about
#: 0.3 s" before the live loop halts. The figure is the ruling's; its break
#: test (`artifacts/breaktest_provisionals_2026-10-14/killswitch/race*`) put
#: one write's vulnerable window near 0.2 ms, three orders of magnitude
#: inside it.
REREAD_AFTER_S = 0.3

#: The readings `check_settled` re-reads. A written `false` (status OK) is
#: NOT here: a deliberate stop halts at once, never after a retry.
_REREAD_STATUSES = ("CORRUPTED_FILE", "MISSING_FILE_FAIL_CLOSED")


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

        Self-resolved with it, and RATIFIED by Hussain 2026-10-15 (ledger
        addendum 715; R-CL230-3 with the wording its break test forced:
        "a re-arm writes the JSON literal `true`; the alert names the value
        it found" — every CORRUPTED reason below quotes what was read)
        (`research/R-CL230-kill-switch-missing-file.md` §6, §8):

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
        return self._evaluate()[0]

    def check_settled(self, *, sleep=None, reread_after_s: float = REREAD_AFTER_S) -> dict:
        """The LIVE LOOP's reading (F73 / CL-268, ruled by Hussain 2026-10-15,
        ledger addendum 724): `check`, except that a CORRUPTED or MISSING
        reading is read ONCE more after `reread_after_s` before the loop acts
        on it. One file rewrite caught mid-write (an empty or locked read) no
        longer cancels every working order and ends the loop; a switch still
        unreadable on the second read halts exactly as before, about 0.3 s
        later — the ruled price.

        A written `false` is never re-read: it halts at once. So no
        DELIBERATE stop is ever turned into a go; only a reading that was not
        a switch at all can become one, and only if a well-formed switch is
        on disk 0.3 s later. `sleep` is injected for tests; the loop passes
        none and the real one is used.
        """
        first = self.check()
        if first["status"] not in _REREAD_STATUSES:
            return first
        (sleep or time.sleep)(reread_after_s)
        second = self.check()
        return {**second, "reread": True, "first_status": first["status"],
                "first_reason": first.get("reason")}

    def observe(self) -> dict:
        """The reading every OBSERVER of this switch takes — the health
        watcher, the alert rule, the nightly monitor — so none of them parses
        the file itself (F73 / CL-251).

        Before this, three observers re-parsed `data/kill_switch.json` with
        their own rules and disagreed with `check`: a file the bot reads as
        STOPPED (a non-boolean `enabled`, a body that is not an object) raised
        no alarm, and a JSON scalar body raised TypeError inside the observer.

        It returns `check`'s result, from the SAME single read, plus:

        * `state` — one word for what an operator needs to know:
          `ARMED` (trading allowed), `TRIPPED` (stopped by a written
          `false`), `MISSING` (a global file absent: stopped, CL-230),
          `UNREADABLE` (stopped because the file is not a switch: corrupted,
          or an object with no `enabled` key), `NEVER_FIRED` (a scoped file
          absent: allowed);
        * `record` — the parsed object when there is one, else `{}`, so an
          observer can name who tripped it without a second read.

        Every state but `ARMED` and `NEVER_FIRED` is one in which `check`
        stops trading; that equivalence is the point and is tested.
        """
        result, data = self._evaluate()
        status = result["status"]
        if status == "MISSING_FILE_DEFAULT_ENABLED":
            state = "NEVER_FIRED"
        elif status == "MISSING_FILE_FAIL_CLOSED":
            state = "MISSING"
        elif status == "CORRUPTED_FILE":
            state = "UNREADABLE"
        elif "enabled" not in data:
            state = "UNREADABLE"
            result = {**result, "reason": "the object carries no `enabled` key"}
        else:
            state = "ARMED" if result["enabled"] else "TRIPPED"
        return {**result, "state": state,
                "record": data if isinstance(data, dict) else {}}

    def _evaluate(self) -> tuple:
        """`check`'s result and the parsed object (None when there is none),
        from ONE read."""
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
                               '{"enabled": true} to it, `true` the JSON literal '
                               '(CL-230)'),
                    **where,
                }, None
            return {
                "status": "MISSING_FILE_DEFAULT_ENABLED",
                "enabled": True,
                "fail_closed": False,
                **where,
            }, None
        except Exception as exc:
            return _corrupted(str(exc), where), None

        # CL-267, ruled by Hussain 2026-10-15 (ledger addendum 724): a UTF-8
        # BOM is decoded before parsing — 7 of 13 PowerShell 5.1 write methods
        # emit one, so an operator's re-arm read CORRUPTED. Every other rule
        # is unchanged; a UTF-16 file still fails to decode and reads
        # CORRUPTED.
        if text.startswith("\ufeff"):
            text = text[1:]

        try:
            data = json.loads(text)
        except Exception as exc:
            return _corrupted(f"{exc}; found {_found(text)}", where), None

        if not isinstance(data, dict):
            return _corrupted(
                f"the file is JSON but not an object ({type(data).__name__}); "
                f"found {_found(text)}", where), None

        if "enabled" in data and type(data["enabled"]) is not bool:
            return _corrupted(
                f"`enabled` is {json.dumps(data['enabled'])}, not the JSON "
                "literal true or false", where), data

        enabled = data.get("enabled", False)
        return {
            "status": "OK",
            "enabled": enabled,
            "fail_closed": not enabled,
            **where,
        }, data


def _found(text: str, limit: int = 60) -> str:
    """What was read, quoted for an operator: the first `limit` characters,
    `repr` so an empty file, a BOM or a control byte is visible."""
    return repr(text[:limit]) + ("..." if len(text) > limit else "")


def _corrupted(reason: str, where: dict) -> dict:
    return {
        "status": "CORRUPTED_FILE",
        "enabled": False,
        "fail_closed": True,
        "reason": reason,
        **where,
    }