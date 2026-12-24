"""The impure half of `red_cause`: the git readers, the clean-tree probe, the board lookup and `close_causes`
(F140 / CL-599). Imported only by the close itself (`tools/handoff_check.py`), never by anything a standing loop
reaches, so `red_cause` stays pure for the alerts layer (see its docstring)."""
from __future__ import annotations

from typing import Callable, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.governance.red_cause import (ABSENT, MAX_REDS, UNKNOWN, Cause, Event, gate_causes, hint_is_stale,
                                                locate_test_red,
                                                merge_timeline, node_absent_in)


# ------------------------------------------------------------------ the estate's readers (impure)
def _git(repo, *args: str) -> str:
    import subprocess
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=git_env.scrubbed())
    return r.stdout if r.returncode == 0 else ""


def day_start(day: str) -> int:
    """Epoch seconds of `day` (YYYY-MM-DD) at 00:00 UTC. From the date, never from a clock."""
    import datetime as _dt
    return int(_dt.datetime.fromisoformat(day).replace(tzinfo=_dt.timezone.utc).timestamp())


def history(repo, head: str, t0: int, label: str) -> Tuple[Optional[str], List[Event]]:
    """(the newest first-parent commit before t0, the first-parent commits at or after t0, oldest first)."""
    rows = _git(repo, "log", "--first-parent", "--reverse",
                "--format=%H%x1f%ct%x1f%(trailers:key=Commit-Session,valueonly,separator=%x2c)", head)
    before, events = None, []
    for ln in rows.splitlines():
        parts = ln.split("\x1f")
        if len(parts) < 3:
            continue
        sha, t, who = parts[0], int(parts[1] or 0), parts[2].strip().split(",")[0].strip() or None
        if t < t0:
            before = sha
        else:
            events.append(Event(label, sha, t, who))
    return before, events


def ending_at_head(selected: Sequence[Event], code_ev: Sequence[Event]) -> List[Event]:
    """CL-674 (`research/R-F140-rerun-pin-and-env-label.md` E1): the code commits a red's window walks, ending at
    the PINNED HEAD. `selected` are the commits the test selector maps to the red's file; `code_ev` is every
    first-parent commit of the window, oldest first, ending at the head. When the newest selected commit is not
    the head, the head is appended: `find_turn` probes the window's LAST state first and reads green there as ENV
    "at the same commits", which was false whenever the commit that broke the test selects nothing (a test that
    reads files by glob, not import). With the head as the last event, ENV means green at the pinned commit, and a
    red there is located over every first-parent commit by `refine_code_turn` (CL-609)."""
    out = list(selected)
    if code_ev and (not out or out[-1].sha != code_ev[-1].sha):
        out.append(code_ev[-1])
    return out


def cluster_of_from(state) -> Callable[[str, int], Optional[str]]:
    """The cluster a session held at an instant, from the board: handed on or before that day and not closed
    before it. The newest such hand wins; None when the board records none."""
    import datetime as _dt

    def cluster_of(session: str, t: int) -> Optional[str]:
        day = _dt.datetime.fromtimestamp(t, _dt.timezone.utc).date().isoformat()
        best = None
        for key, hist in (state or {}).items():
            for x in hist:
                if x.session == session and (x.handed_on or "") <= day and (
                        x.state == "OPEN" or (x.closed_on or "9999") >= day):
                    if best is None or (x.handed_on or "") >= best[0]:
                        best = (x.handed_on or "", key)
        return best[1] if best else None
    return cluster_of


def node_absent_at(repo, code: str, node: str) -> Optional[bool]:
    """F233 / CL-1348: whether `node` cannot exist at code commit `code`, read from that commit's own blob of the
    node's file (`red_cause.node_absent_in`). None when git cannot say (a bad commit, git not runnable): the caller
    then probes as before, so an unreadable state is never taken for an absent one."""
    import subprocess
    from adaptive_apex.governance import git_env
    f = node.split("::", 1)[0]
    try:
        r = subprocess.run(["git", "-C", str(repo), "show", f"{code}:{f}"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=git_env.scrubbed())
    except OSError:
        return None
    if r.returncode == 0:
        return node_absent_in(node, r.stdout)
    # git's own words for a path the commit does not hold; any other failure is not evidence of absence
    if "does not exist in" in r.stderr or "exists on disk, but not in" in r.stderr:
        return True
    return None


class _Laps:
    """CL-1540 O4: a probe's phase seconds from a threaded clock (S8). `mark(key)` books the time since the last
    mark to `key`; `skip()` moves the mark without booking. Untimed (no clock), it books nothing."""

    def __init__(self, clock: Optional[Callable[[], float]]):
        self.clock, self.seconds = clock, {}
        self.t0 = self.t = clock() if clock is not None else 0.0

    def mark(self, key: str) -> None:
        if self.clock is not None:
            now = self.clock()
            self.seconds[key] = round(self.seconds.get(key, 0.0) + (now - self.t), 3)
            self.t = now

    def skip(self) -> None:
        if self.clock is not None:
            self.t = self.clock()

    def total(self) -> dict:
        if self.clock is not None:
            self.seconds["total"] = round(self.clock() - self.t0, 3)
        return self.seconds


def _node_seconds(failed, node: str) -> Optional[float]:
    """CL-1540 O4: the node's own seconds from a `run_pytest(durations=True)` result: the node itself, each of a
    function id's parameters, or each node of a file id. None when pytest reported none for it."""
    mine = [v for k, v in (getattr(failed, "node_seconds", None) or {}).items()
            if k == node or k.split("[", 1)[0] == node or k.split("::")[0] == node]
    return round(sum(mine), 3) if mine else None


def default_probe(repo, vault, link: bool = True, clock: Optional[Callable[[], float]] = None,
                  log: Optional[Callable[[str], None]] = None) -> Callable[[str, str, str], Optional[bool]]:
    """Run one node in a clean worktree at a code commit over a saved vault at a vault commit; with `link=False`
    in an unlinked one, data/ and artifacts/ checked out rather than joined onto the live stores (CL-610).

    F345 / CL-1540 O4 (R-CL1540 RULED, ledger addendum 2047): with `clock` (threaded from the edge, S8) and `log`,
    each probe prints ONE line of its phases (`close_phases.probe_line`: the absence check, the worktree, the vault
    copy, the pytest run and the node's own seconds inside it, the two teardowns, the total), so a week of closes
    says where an hour-long probe goes. The clock only times; no verdict reads it. A phase the probe never reached
    is left off the line (not read, never 0). Untimed, the probe is today's, and pytest is asked for no durations."""
    from pathlib import Path
    from adaptive_apex.governance import close_phases as CP
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import vault_path as VP
    timed = clock is not None and log is not None

    def probe(node: str, code: str, vsha: str) -> Optional[bool]:
        laps = _Laps(clock if timed else None)
        verdict, result = None, "no run"
        try:
            # CL-1348: a node the commit does not carry cannot be red there; say so before paying for a worktree
            absent = node_absent_at(repo, code, node)
            laps.mark("absent")
            if absent:
                verdict, result = ABSENT, "absent"
            else:
                verdict, result = _in_worktree(node, code, vsha, laps)
        except Exception as exc:                            # noqa: BLE001 - a probe that cannot run says so
            verdict, result = None, f"no run ({type(exc).__name__})"
        if timed:
            try:
                log(CP.probe_line(code, laps.total(), result, node))
            except Exception:                               # noqa: BLE001 - a report never breaks a probe
                pass
        return verdict

    def _in_worktree(node: str, code: str, vsha: str, laps: _Laps):
        wt_cm = HC.HeadWorktree(Path(repo), code, link=link)
        wt = wt_cm.__enter__()
        laps.mark("worktree")
        try:
            if wt is None:
                return None, "no run"
            env_cm = VP.gate_environment(source=vault, rev=vsha)
            env = env_cm.__enter__()
            laps.mark("vault")
            try:
                if timed:
                    ok, _tail, failed = HC.run_pytest([node], wt, env=env, durations=True)
                else:
                    ok, _tail, failed = HC.run_pytest([node], wt, env=env)
                laps.mark("pytest")
                if timed and _node_seconds(failed, node) is not None:
                    laps.seconds["node"] = _node_seconds(failed, node)
            finally:
                laps.skip()
                env_cm.__exit__(None, None, None)
                laps.mark("vault_release")
        finally:
            laps.skip()
            wt_cm.__exit__(None, None, None)
            laps.mark("removal")
        if ok:
            return False, "green"
        f = node.split("::")[0]
        return (True, "red") if any(x == node or x == f for x in failed) else (None, "no run")
    return probe


def between_of(repo) -> Callable[[str, str], List[Event]]:
    """CL-609: the unfiltered first-parent code commits after `a` up to and including `b`, oldest first."""
    def between(a: str, b: str) -> List[Event]:
        out = []
        rows = _git(repo, "log", "--first-parent", "--reverse",
                    "--format=%H%x1f%ct%x1f%(trailers:key=Commit-Session,valueonly,separator=%x2c)", f"{a}..{b}")
        for ln in rows.splitlines():
            parts = ln.split("\x1f")
            if len(parts) >= 3:
                out.append(Event("code", parts[0], int(parts[1] or 0), parts[2].strip().split(",")[0].strip() or None))
        return out
    return between


def prior_causes(path=None) -> List[dict]:
    """F233 / CL-878: every located test cause (a node and the commit that turned it) on the close queue's record,
    oldest first: each FINISHED run's own RED CAUSE lines as the runner recorded them (`close_queue`). Read-only;
    an absent or torn record gives fewer hints, never an error. A hint is only ever a guess to re-prove."""
    try:
        from adaptive_apex.governance import close_queue as CQ
        rows = CQ.read(path if path is not None else CQ.record_path())
    except Exception:                                       # noqa: BLE001 - no hints is today's behaviour
        return []
    return [c for r in rows if r.get("event") == "finished" for c in (r.get("causes") or [])
            if isinstance(c, dict) and c.get("kind") == "test" and c.get("commit") and c.get("red")]


_read_prior_causes = prior_causes          # close_causes' keyword of the same name shadows it


def with_hint(selected: Sequence[Event], code_ev: Sequence[Event], vault_ev: Sequence[Event],
              hint_sha: Optional[str]) -> Tuple[List[Event], Optional[str]]:
    """CL-878: the selected code commits, with an earlier close's turn for this node added when it lies in THIS
    window: the hint commit itself and, for a code hint, the first-parent commit before it, so the pair the hint
    is re-proved on is exactly (parent, commit). (selected plus those, oldest first; the hint, or None when it is
    not in the window.)"""
    if not hint_sha:
        return list(selected), None
    if any(e.sha == hint_sha for e in vault_ev):
        return list(selected), hint_sha
    pos = next((i for i, e in enumerate(code_ev) if e.sha == hint_sha), None)
    if pos is None:
        return list(selected), None
    have = {e.sha for e in selected}
    extra = [code_ev[i] for i in (pos - 1, pos) if i >= 0 and code_ev[i].sha not in have]
    return sorted(list(selected) + extra, key=lambda e: (e.t, e.sha)), hint_sha


def close_causes(v: dict, *, closer: str, handed_on: str, repo, vault=None, state=None, vault_head: Optional[str] = None,
                 probe: Optional[Callable[[str, str, str], Optional[bool]]] = None,
                 layout_probe: Optional[Callable[[str, str, str], Optional[bool]]] = None,
                 select_tests: Optional[Callable[[Sequence[str]], Iterable[str]]] = None,
                 log: Callable[[str], None] = print, prior_causes: Optional[Iterable[dict]] = None,
                 clock: Optional[Callable[[], float]] = None,
                 durations: Optional[Iterable[dict]] = None) -> List[Cause]:
    """The causes of a NOT CLOSED close's reds, from its own verdict `v` (`handoff_check.verify`). Test reds are the
    unexcused node ids of `v["reds"]`, at most `MAX_REDS`; gate reds come from `v["gates"]`. Never raises past a
    red: a red whose location failed reads UNKNOWN with the reason.

    F233 / CL-878: `prior_causes` (default: the close queue's record, `prior_causes()`) supplies each node's newest
    earlier turn as a hint, re-proved here; the selector runs once per commit; `clock` (threaded from the edge, S8;
    None leaves the close untimed) times each red and the whole, printed and carried on `Cause.seconds`.

    F233 / CL-1015, R-CL1015-1 option R (PROVISIONAL): `durations` are the suite's own run records
    (`test_durations.read()`, read once, only when a red has a hint). A hint whose node the record shows GREEN after
    it is STALE (`red_cause.hint_is_stale`) and only narrows the search to the states after it. With `prior_causes`
    passed in and no `durations`, no record is read: a caller's hints are judged on the probes alone, as before."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import vault_path as VP
    state = state if state is not None else AS.load()
    cluster_of = cluster_of_from(state)
    out: List[Cause] = []
    reds = [n for n in (v.get("reds") or {}) if n not in (v.get("excused") or {})]

    def now() -> Optional[float]:
        return clock() if clock is not None else None

    def took(t: Optional[float]) -> Optional[float]:
        e = now()
        return round(e - t, 1) if e is not None and t is not None else None
    if reds:
        head = v.get("head") or _git(repo, "rev-parse", "HEAD").strip()
        vroot = vault if vault is not None else VP.vault_root()
        vhead = vault_head or _git(vroot, "rev-parse", "HEAD").strip()   # a replay pins the vault as it was
        t0 = day_start(handed_on)
        cb, code_ev = history(repo, head, t0, "code")
        vb, vault_ev = history(vroot, vhead, t0, "vault")
        if select_tests is None:
            from adaptive_apex.governance import test_select as TS
            select_tests = lambda paths: TS.select(list(paths), repo)["tests"]  # noqa: E731
        paths_of = {e.sha: _git(repo, "show", "--name-only", "--format=", e.sha).split() for e in code_ev}
        # CL-1540 O4: the close's own probes are timed by phase when the close is timed (`clock`)
        run = probe or default_probe(repo, vroot, clock=clock, log=log)
        unlinked = layout_probe or (default_probe(repo, vroot, link=False, clock=clock, log=log)
                                    if probe is None else None)
        selected: dict = {}                 # CL-878: one selection per commit per close, shared by every red

        def selects(sha: str) -> set:
            if sha not in selected:
                selected[sha] = set(select_tests(paths_of.get(sha) or []))
            return selected[sha]
        hints: dict = {}                    # node -> its newest earlier turn (the record is oldest first)
        for c in (prior_causes if prior_causes is not None else _read_prior_causes()):
            hints[str(c.get("red"))] = str(c.get("commit"))
        t_all, n_probes = now(), 0
        for node in reds[:MAX_REDS]:
            t_red = now()
            f = node.split("::")[0]
            picked, hint = with_hint([e for e in code_ev if f in selects(e.sha)], code_ev, vault_ev, hints.get(node))
            mine = ending_at_head(picked, code_ev)      # CL-674: the last state probed is the pinned head
            events = merge_timeline(mine, vault_ev)
            if hint and durations is None and prior_causes is None:
                from adaptive_apex.governance import test_durations as TD
                try:
                    durations = TD.read()
                except Exception:                        # noqa: BLE001 - an unreadable record leaves today's hint
                    durations = []
            stale = bool(hint) and hint_is_stale(node, hint, events, durations or [])
            if cb is None or vb is None:
                out.append(Cause(node, "test", UNKNOWN, "no commit before the hand-out day to start the window at"))
                continue
            log(f"  red cause: locating {node} over {len(events)} commit(s) ({len(mine)} code, "
                f"{len(vault_ev)} vault)"
                + (f", an earlier close's turn {hint[:10]} is GREEN since in the suite record: searching after it"
                   if stale else f", trying an earlier close's turn {hint[:10]} first" if hint else ""))
            c = locate_test_red(node, closer=closer, before=(cb, vb), events=events, probe=run,
                                cluster_of=cluster_of, layout_probe=unlinked, between=between_of(repo), hint_sha=hint,
                                hint_stale=stale)
            c.seconds = took(t_red)
            n_probes += len(c.probes)
            log(f"  red cause: {node} finished in "
                + (f"{c.seconds:.0f} s" if c.seconds is not None else "(untimed)")
                + f", {len(c.probes)} probe(s): {c.label}")
            out.append(c)
        for node in reds[MAX_REDS:]:
            out.append(Cause(node, "test", UNKNOWN, f"not located: over the {MAX_REDS}-red budget"))
        total = took(t_all)
        log(f"  red cause: localisation total " + (f"{total:.0f} s" if total is not None else "(untimed)")
            + f" over {min(len(reds), MAX_REDS)} red(s), {n_probes} probe(s), {len(selected)} commit selection(s)")
    g = v.get("gates") or {}
    if g.get("blocks") or g.get("named") or g.get("peer"):
        rng = g.get("range") or {}
        own = set(rng.get("commits") or [])
        between = [s for s in _git(repo, "rev-list", "--first-parent", f"{rng.get('base')}..{rng.get('head')}")
                   .split() if s not in own] if rng.get("base") and rng.get("head") else []
        facts = []
        for s in between:
            meta = _git(repo, "log", "-1", "--format=%ct%x1f%(trailers:key=Commit-Session,valueonly,separator=%x2c)",
                        s).strip().split("\x1f")
            facts.append({"sha": s, "t": int(meta[0] or 0) if meta and meta[0] else 0,
                          "session": (meta[1].split(",")[0].strip() if len(meta) > 1 else "") or None,
                          "paths": _git(repo, "show", "--name-only", "--format=", s).split()})
        from adaptive_apex.governance import release_gates as RG
        index = RG.gate_index(repo)
        out += gate_causes(g, closer=closer, commits=facts, cluster_of=cluster_of,
                           selects=lambda paths, gate: gate in RG.select(list(paths), index)["gates"])
    return out


# ------------------------------------------------------------------ T's three points (F347 / CL-1463, W3)
def reason_probe(repo, vault, link: bool = False) -> Callable[[str, str, str], Tuple[object, str]]:
    """`default_probe`, also returning pytest's reason for a red (normalised: the probe's own tree masked), for W3's
    same-failure rule. Unlinked by default, as the ruling reads both points (R-CL1463-1 (1), addendum 1905).
    (True, reason) red; (False, "") green; (None, why) could not run; (ABSENT, "") the commit lacks the node."""
    from pathlib import Path
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import t_three_point as TP
    from adaptive_apex.governance import vault_path as VP

    def probe(node: str, code: str, vsha: str) -> Tuple[object, str]:
        if node_absent_at(repo, code, node):
            return ABSENT, ""
        try:
            with HC.HeadWorktree(Path(repo), code, link=link) as wt:
                if wt is None:
                    return None, f"a worktree at {code[:10]} could not be made"
                with VP.gate_environment(source=vault, rev=vsha) as env:
                    ok, _tail, failed = HC.run_pytest([node], wt, env=env)
                why = HC.red_reasons(failed)
                f = node.split("::")[0]
                hit = next((x for x in failed if x == node or x == f), None)
                reason = TP.normalise(why.get(hit or node, ""), [str(wt), str(repo)])
        except Exception as exc:                            # noqa: BLE001 - a probe that cannot run says so
            return None, f"{type(exc).__name__}: {str(exc)[:160]}"
        if ok:
            return False, ""
        return (True, reason) if hit is not None else (None, "the run named no red for this node")
    return probe


def three_points(repo, *, handed_on: str, submitted_at: Optional[str], submitted_t: Optional[str],
                 vault=None, vault_head: Optional[str] = None) -> dict:
    """W3's two points, as commits: {"base": (code, vault) or None, "submit": (code, vault) or None, "why": [...]}.
    The base is the newest first-parent commit before the hand-out day, of the code and of the vault, the window
    start `close_causes` already reads. The submitted head is the code commit the session submitted, with the vault
    as it stood at the submit (its newest first-parent commit before the submit's instant). An unreadable point is
    None with the reason; the caller then fails closed (`t_three_point.judge`)."""
    import datetime as _dt
    from adaptive_apex.governance import vault_path as VP
    out = {"base": None, "submit": None, "why": []}
    try:
        vroot = vault if vault is not None else VP.vault_root()
        vhead = vault_head or _git(vroot, "rev-parse", "HEAD").strip()
        head = _git(repo, "rev-parse", "HEAD").strip()
    except Exception as exc:                                # noqa: BLE001
        out["why"].append(f"the repository or the vault could not be read ({type(exc).__name__})")
        return out
    t0 = day_start(handed_on)
    cb, _ = history(repo, head, t0, "code")
    vb, _ = history(vroot, vhead, t0, "vault")
    if cb and vb:
        out["base"] = (cb, vb)
    else:
        out["why"].append("no code or vault commit before the hand-out day")
    if not submitted_at:
        out["why"].append("no submitted head was given")
        return out
    code = _git(repo, "rev-parse", "--verify", f"{submitted_at}^{{commit}}").strip()
    try:
        ts = int(_dt.datetime.fromisoformat(str(submitted_t).replace("Z", "+00:00")).timestamp())
    except (TypeError, ValueError):
        ts = None
    vs = history(vroot, vhead, ts, "vault")[0] if ts is not None else None
    if code and vs:
        out["submit"] = (code, vs)
    else:
        out["why"].append("the submitted head or the vault at the submit could not be read")
    return out
