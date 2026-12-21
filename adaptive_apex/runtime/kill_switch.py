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


# --------------------------------------------------------------------------
# F204 / CL-796 (session A9, 2026-11-19; research/R-CL796-kill-scope-consumers.md)
#
# THE ORDER READING. Before this the VENUE, INSTRUMENT and STRATEGY scopes
# could be written (`kill_conditions.KillSwitchMonitor._write_disabled`, or an
# operator by hand) and NO order sender read them; and a scoped switch built
# without a path lived under the process's cwd, while every live sender since
# F105 reads the GLOBAL file absolute under the registered root, so a writer
# and a reader could not even agree where a scoped stop is.
#
# `order_reading` is the one reading an order sender takes at the moment of an
# order decision (ARCH-06 section 29: kill-switch state is "never cacheable",
# "re-evaluated on every decision"): the GLOBAL switch at `global_path`, then
# the VENUE, INSTRUMENT and STRATEGY switches for THAT order, each placed
# beside the GLOBAL file by `scoped_path`. The first that stops names the
# scope. Every reading keeps `check_settled`'s rules (CL-230, CL-267, CL-268):
# a missing GLOBAL file stops, a missing SCOPED file is never-fired, a
# corrupted file of any scope stops after the ruled 0.3 s re-read.
#
# It only ever HOLDS an order that today's GLOBAL reading would let through;
# it can never release one the GLOBAL reading holds.
# --------------------------------------------------------------------------

#: The scopes an order is read against, in the order they are consulted.
ORDER_SCOPES = ("VENUE", "INSTRUMENT", "STRATEGY")


def scope_id_key(scope: str, scope_id) -> str | None:
    """The one spelling of a scope id, shared by every writer and reader so a
    stop is never written under a key no order carries (the pre-mortem's
    first failure): a venue is lower-cased (`Kraken` and `kraken` are one
    venue), a strategy id is its bare id (the part before `|`, as the order
    journal records it, CL-538), an instrument is the order's own symbol,
    stripped. `None` or blank means the order carries no such key."""
    if scope_id is None:
        return None
    s = str(scope_id).strip()
    if not s:
        return None
    if scope == "VENUE":
        return s.lower()
    if scope == "STRATEGY":
        return s.split("|", 1)[0].strip() or None
    return s


def instrument_keys(symbol) -> list:
    """Every spelling an INSTRUMENT stop for this order may be written under:
    the symbol as the order carries it and, where it carries an exchange
    suffix after its last dot (the vendor spelling the bar loop's orders
    carry, `BTC-USD.CC`; `research/regime_proposals.vendor_symbol` is the
    estate's convention), the bare symbol too (`BTC-USD`, the live loop's
    spelling). A stop under EITHER holds the order. A dotted share class
    carried bare (`BRK.B`) also reads `BRK`: that over-holds, and is a stated
    limit. Alone this UNDER-holds one way: a stop written in the vendor
    spelling never reaches an order carried bare (CL-1473). `order_reading`
    therefore reads `instrument_stop_keys`, which adds those stops."""
    key = scope_id_key("INSTRUMENT", symbol)
    if key is None:
        return []
    out = [key]
    if "." in key:
        bare = key.rsplit(".", 1)[0].strip()
        if bare and bare != key:
            out.append(bare)
    return out


def instrument_stop_keys(global_path, symbol) -> list:
    """The keys an INSTRUMENT stop for this order may stand under, read per order
    (F204 / CL-1473, R-CL796-4 as O4d, PROVISIONAL;
    research/R-CL796-scoped-stop-rulings-four-steps.md): `instrument_keys`
    (the order's spelling and its bare form) and, for an order carried BARE
    (no dot: the live loop's `BTC-USD`), every stop that exists beside the
    GLOBAL file under a dotted spelling whose bare form is the order's
    (`kill_switch_INSTRUMENT_BTC-USD.CC.json`). Before this, a stop written in
    the vendor spelling held the bar loop's `BTC-USD.CC` orders and never the
    live loop's `BTC-USD` one, an under-hold. A full-spelling stop (`SU.PA`)
    now also holds an order carried bare (`SU`), which does not say which
    listing it is: an over-hold, never a hold of another full spelling
    (`SU.TO`). Only files that EXIST are added, so a missing scoped file still
    never stops (CL-230). One directory listing, and only for a bare order."""
    keys = instrument_keys(symbol)
    if not keys or "." in keys[0]:
        return keys
    prefix = f"kill_switch_{_sanitize_scope_key('INSTRUMENT_' + keys[0])}."
    base = Path(global_path).parent
    try:
        names = sorted(p.name for p in base.iterdir()
                       if p.name.startswith(prefix) and p.name.endswith(".json"))
    except OSError:
        names = []
    for name in names:
        suffix = name[len(prefix):-len(".json")]
        if suffix and "." not in suffix:
            key = f"{keys[0]}.{suffix}"
            if key not in keys and scoped_path(global_path, "INSTRUMENT", key).name == name:
                keys.append(key)
    return keys


def scoped_path(global_path, scope: str, scope_id) -> Path:
    """Where the `scope`/`scope_id` switch lives: BESIDE the GLOBAL file at
    `global_path`, named as `KillSwitch` names a scoped file
    (`kill_switch_<SCOPE>_<id>.json`). One root, one location, for writer and
    reader alike."""
    key = scope_id_key(scope, scope_id)
    name = scope if key is None else f"{scope}_{key}"
    return Path(global_path).parent / f"kill_switch_{_sanitize_scope_key(name)}.json"


def scoped_switch(global_path, scope: str, scope_id) -> "KillSwitch":
    """The scoped `KillSwitch` for writers (an operator's stop, the monitor)
    and readers alike, at `scoped_path`."""
    return KillSwitch(str(scoped_path(global_path, scope, scope_id)),
                      scope=scope, scope_id=scope_id_key(scope, scope_id))


def order_reading(global_path, *, venue=None, instrument=None,
                  strategy_id=None, sleep=None,
                  reread_after_s: float = REREAD_AFTER_S,
                  include_global: bool = True) -> dict:
    """The reading an order sender takes before ONE order. Shaped like a
    `check` result (`enabled`, `fail_closed`, `status`, `reason`, `scope`,
    `scope_id`, `path`) so an existing gate reads it unchanged, plus
    `readings`: one line per switch consulted.

    `enabled` is True only when the GLOBAL switch and every scoped switch the
    order carries a key for read enabled. The first switch that stops, in the
    order GLOBAL, VENUE, INSTRUMENT, STRATEGY, is the one reported, and its
    `reason` names the scope and the id, so a held order says which stop held
    it. Reads no clock; `sleep` is the re-read's, injected for tests.

    `include_global=False` reads the scoped switches only, for a sender that
    has just taken its own settled GLOBAL reading (the live loop, whose
    CL-268 read is kept exactly): the result then says OK when no scope
    stops, and its `readings` carry no GLOBAL line."""
    readings = []
    first_stop = None
    targets = ([("GLOBAL", None, KillSwitch(str(global_path)))]
               if include_global else [])
    for scope, sid in zip(ORDER_SCOPES, (venue, instrument, strategy_id)):
        keys = (instrument_stop_keys(global_path, sid) if scope == "INSTRUMENT"
                else [k for k in [scope_id_key(scope, sid)] if k is not None])
        for key in keys:
            targets.append((scope, key, scoped_switch(global_path, scope, key)))
    for scope, sid, switch in targets:
        r = switch.check_settled(sleep=sleep, reread_after_s=reread_after_s)
        readings.append({"scope": scope, "scope_id": sid, "status": r["status"],
                         "enabled": r["enabled"], "path": str(switch.path)})
        if first_stop is None and (not r["enabled"] or r["fail_closed"]):
            first_stop = (scope, sid, r)
    if first_stop is None:
        return {"status": "OK", "enabled": True, "fail_closed": False,
                "scope": "GLOBAL" if include_global else None, "scope_id": None,
                "path": str(global_path), "readings": readings}
    scope, sid, r = first_stop
    if scope == "GLOBAL":
        return {**r, "readings": readings}
    why = r.get("reason") or ("written false: the stop was set deliberately; "
                              "a person re-arms it by writing "
                              '{"enabled": true} to the file')
    return {**r, "enabled": False, "fail_closed": True,
            "reason": f"the {scope} switch for {sid!r} stops this order: {why}",
            "readings": readings}


def scoped_states(global_path) -> list:
    """Every scoped switch file beside the GLOBAL file at `global_path`, with
    `observe`'s state — so an observer can show a scope that is TRIPPED or
    UNREADABLE before any order has met it (the pre-mortem's orphan-key
    failure). Sorted by file name; the GLOBAL file itself is not listed."""
    base = Path(global_path)
    out = []
    for p in sorted(base.parent.glob("kill_switch_*.json")):
        stem = p.stem[len("kill_switch_"):]
        scope, _, sid = stem.partition("_")
        seen = KillSwitch(str(p), scope=scope, scope_id=sid or None).observe()
        out.append({"path": str(p), "scope": scope, "scope_id": sid or None,
                    "state": seen["state"], "status": seen["status"],
                    "record": seen["record"]})
    return out
