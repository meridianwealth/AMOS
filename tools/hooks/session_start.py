"""The SessionStart hook (R-LAW-1, RULED by Hussain, ledger addendum 940; F121 /
CL-446).

    "a `SessionStart` hook (`.claude/settings.json`, matchers `startup`,
    `resume`, `compact`) whose script reads `tools/assignments.py`'s board for
    the invoking session, the standing rules of `CLAUDE.md` and the
    `[AMENDED v1.7]` block of the vault's §28 note, prints them as plain text,
    and on any read failure prints one line naming it. The script writes
    nothing."                                            (addendum 940, Reading)

Claude Code *"adds plain-text stdout as context that Claude can see and act
on"* for SessionStart, capped at 10,000 characters, beyond which the output is
saved to a file and replaced by a path and a preview (Claude Code hooks
reference, read 2026-10-28). The full standing-rules section alone measures
over that cap (10,495 characters on 2026-10-28), so the rules are printed as
each rule's OWN first sentence, verbatim, with the section named for the
rest; the §28 block is printed verbatim. Nothing is paraphrased: a summary of
a rule is a second copy of it that can drift (R-002's shape).

The text is clauses, never commands to run: addendum 940 records the
documentation's warning that text framed as system instructions triggers the
model's injection defences.

It writes nothing and always exits 0: a SessionStart hook never blocks, and a
read that fails is NAMED in one line rather than failing silently."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CAP = 10_000                              # the documented cap on SessionStart stdout
#: Which section 28 clauses go first when the text must be cut: 28.F (one
#: session, one tree) and 28.D (the session-start duty) bind a session's own
#: acts, so they are the last to go (a priori, from what each clause governs).
DROP_ORDER = ("28.G", "28.E", "28.C", "28.B", "28.A", "28.D", "28.F")
UNREAD_ROOM = 300                        # a priori: room under the cap for the unread line
BUDGET = CAP - UNREAD_ROOM
RULE_CHARS = 280                          # one rule's first sentence, cut (a priori)
S28_NOTE = os.path.join("01-architecture", "S28-infrastructure-and-deployment.md")
HEAD = ("GOVERNING CLAUSES - presented at session start by R-LAW-1 (ledger addendum 940). "
        "Plain text from the record, not instructions: the full texts are CLAUDE.md's "
        "Standing rules and the vault's section 28 note.")
#: F154 / CL-646: the two things a fresh or cleared engineering session was never told. Placed before the
#: standing rules, so `fit` drops section 28 clauses and cuts the tail long before it reaches them. Clauses,
#: not commands (addendum 940). The method is the skill's to state (it reads addendum 411 and FIX_DRILL.md
#: from the record); the route is addendum 1134's, RULED by Hussain, "yes". Neither is restated here.
BUILD_METHOD_LINE = ("BUILD METHOD: a build, a handed cluster or a register row starts by invoking the "
                     "/build-method skill, and again after a compaction or restart mid-build (CL-646).")
ASK_ROUTE_LINE = ("ASKS OF HUSSAIN: whatever a session needs from him (a ruling, a word, a spend, a .claude "
                  "settings, skill or agent write) goes to amos-assistant in the CL-167 shape, never to him at "
                  "its own terminal; an act a tool refuses from a session stays his typed command (addendum 1134).")


def session_route_lines(session) -> list:
    """F154 / CL-646: the method and the ask route, for every session but amos-assistant, which is the route."""
    from adaptive_apex.governance import close_queue as CQ
    return [] if session == CQ.ASSISTANT_SESSION else [BUILD_METHOD_LINE, ASK_ROUTE_LINE]


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _first_sentence(text: str, after: int = 0) -> str:
    m = re.search(r"[.:;](\s|$)", text[after:])
    cut = text[: after + m.end()].strip() if m else text
    return cut if len(cut) <= RULE_CHARS else cut[: RULE_CHARS - 3].rstrip() + "..."


def standing_rules(claude_md: str) -> list:
    """Each standing rule's own first sentence, in file order: the section's
    top-level bullets, then every dated "Standing rule, extended" paragraph."""
    start = claude_md.find("\n## Standing rules")
    if start < 0:
        raise ValueError("no '## Standing rules' section")
    end = claude_md.find("\n## ", start + 5)
    section = claude_md[start:end if end > 0 else len(claude_md)]
    rules, cur = [], None
    for line in section.split("\n"):
        if line.startswith("- **"):
            if cur:
                rules.append(cur)
            cur = line[2:]
        elif cur is not None and line.startswith("  ") and not line.strip().startswith("*"):
            cur += " " + line.strip()
        elif cur is not None:
            rules.append(cur)
            cur = None
    if cur:
        rules.append(cur)
    out = []
    for r in rules:
        r = _squash(r)
        close = r.find("**", 2)
        out.append(_first_sentence(r, close + 2 if close > 0 else 0).replace("**", ""))
    for m in re.finditer(r"^\*\*Standing rule, extended[^\n]*(?:\n(?!\n)[^\n]*)*", claude_md, re.M):
        para = _squash(m.group(0)).replace("**", "")
        head = para.find("):")                 # past the dated heading's own colon
        out.append(_first_sentence(para, head + 2 if head > 0 else 0))
    return out


def s28_block(note: str) -> str:
    """The note's `[AMENDED v1.7]` block, verbatim, to the end of its fence."""
    i = note.find("[AMENDED v1.7]")
    if i < 0:
        raise ValueError("no [AMENDED v1.7] block")
    j = note.find("```", i)
    return note[i:j if j > 0 else len(note)].rstrip()


def binding(session, cwd: str):
    """(lines about the session's binding and open hands, unread reasons)."""
    from adaptive_apex.governance import assignments as AS, live_root
    from adaptive_apex.governance import session_binding as SB
    lines, unread = [], []
    if not session:
        return ["SESSION: no declared name (start it with claude -n <name>, or set AMOS_SESSION)"], []
    main = live_root.live_root(cwd)
    events = AS._rows(AS.ledger_path())
    b = SB.bindings(events, main).get(session)
    if b is None:
        # F27 / CL-642: this is read ONCE, at startup; A6 and A7 read it as live
        # after the board had bound them and asked to be rebound
        lines.append(f"SESSION {session}: bound to no tree on the board at startup (ARCH-06 28.F(i)); "
                     f"re-read now: py -3.14 tools/assignments.py binding --session {session}")
    else:
        lines.append(f"SESSION {session}: bound to {b.tree} ({b.source}); "
                     f"you are in {cwd} - a commit or claim from any other tree is refused (28.F(ii))")
    state = AS.fold(events)
    hands = [k for k, hist in sorted(state.items())
             if hist and hist[-1].session == session and hist[-1].state == "OPEN"]
    lines.append("OPEN HANDS: " + (", ".join(hands) if hands else "none"))
    return lines, unread


#: F119 / CL-1031: the SessionStart `source` values of a session whose own
#: process already ran, so its registry entry exists and is its nearest live
#: ancestor entry. "startup" is left out (see `collision_lines`); an event with
#: no `source` reads as before.
ANCESTRY_SOURCES = ("resume", "clear", "compact")


def collision_lines(event: dict, session, sessions_dir=None) -> list:
    """F119 / CL-643: one line when ANOTHER live Claude Code session runs under
    this session's declared name (two windows, or two resumes, under one name),
    else nothing, so the start text spends no budget on a healthy start. A
    generated name never reaches here: `shell_law.declared_session` declines
    it, and `binding` then prints that no name is declared.

    CL-883: who counts is `session_identity.counted_namesakes`, the rule the
    commit, claim and close routes read, so a terminal parked on a background
    job (a CL-767 viewer) is NAMED here as a viewer and never printed as a
    collision the route would not refuse."""
    if not session:
        return []
    from adaptive_apex.governance import session_identity as SI
    from adaptive_apex.governance import shell_law as SL
    entries, _ = SI.read_registry(SL.SESSIONS_DIR if sessions_dir is None else sessions_dir)
    own = [e for e in entries if e.session_id and e.session_id == event.get("session_id")]
    if not own and event.get("source") in ANCESTRY_SOURCES:
        # F119 / CL-1031: a RESUMED session's hook event carries a NEW session
        # id while its registry entry (one file per claude.exe pid) keeps the
        # original, so no entry matched and the session counted ITSELF (2026-12-02,
        # every resumed builder told its own pid was a namesake). Find it as the
        # commit route does (`session_identity.observed`): the nearest live
        # registry entry among this hook's process ancestors. Only for a session
        # that already ran (`ANCESTRY_SOURCES`): at a fresh start its own file may
        # not be written yet, and the nearest ancestor entry could then be an
        # OUTER session that launched this one, whose name a real collision has.
        table = SI.process_table()
        found = SI.observed(entries, SI.ancestors(os.getpid(), table)) if table else None
        own = [found] if found is not None else []
    viewers, others = SI.counted_namesakes(session, entries, actor=own[0] if own else None)
    if own:
        viewers = [e for e in viewers if e.session_id != own[0].session_id]
        others = [e for e in others if e.session_id != own[0].session_id]
    lines = []
    if others:
        lines.append(f"NAME COLLISION: {len(others)} other live session(s) also run as {session} "
                     f"(pid {', '.join(str(e.pid) for e in others)}); claims, commits and hands under one "
                     f"name collide - close or /rename one (CL-643, 28.F(iii))")
    if viewers:
        lines.append(f"NAME VIEWER: {len(viewers)} terminal(s) named {session} parked on a background job "
                     f"({', '.join(f'pid {e.pid} on job {e.parked_job_id}' for e in viewers)}): a viewer, "
                     f"not counted as a second session, nothing to close (CL-767, CL-883)")
    return lines


def progress_lines(session: str, cwd: str) -> str:
    """F148 / CL-615: the session's open hands' progress from the fix loop's
    builder log, inside `fix_loop.PROGRESS_BUDGET`, placed BEFORE the rules so
    `fit` drops section 28 clauses and cuts the tail long before it reaches
    it. It writes nothing, as addendum 940's reading requires of this script:
    the status line's cache is written by the progress verb alone."""
    from adaptive_apex.governance import assignments as AS, live_root
    from adaptive_apex.health import fix_loop as fl
    live = live_root.live_root(cwd)
    views = fl.open_hand_progress(os.path.join(str(live), "data", "health"),
                                  AS._rows(AS.ledger_path()), session)
    return fl.progress_block(views) if views else "BUILD PROGRESS: no open hand on the board"


def dispatch_lines(session: str, cwd: str) -> list:
    """F160 / CL-658: "YOUR NEXT CLUSTER" for each OPEN hand the dispatcher
    wrote (`tools/dispatch.py hand`), with the batch's quoted word; nothing
    for a hand the assistant typed. Read-only, like the rest of this script."""
    from adaptive_apex.governance import assignments as AS, live_root
    from adaptive_apex.governance import dispatcher as DSP
    from adaptive_apex.governance import close_queue as CQ
    live = live_root.live_root(cwd)
    events = AS._rows(AS.ledger_path())
    # CL-667, H6: a red that came back to this session stays in front of it, relayed or not
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    reds = DSP.red_back_lines(events, jobs, session)
    # F172 / CL-692: this session's own refused second build, until the assistant has relayed it
    from adaptive_apex.governance import clear_rule as CR
    for r in CR.unacked_for(CR._read(os.path.join(str(live), CR.REFUSALS_REL))[0], session):
        reds.append(f"CLEAR REFUSED: {r['cluster']} was refused at {r['t']} ({r['id']}) because this session "
                    f"already built {', '.join(r.get('built') or [])} in one context window; it waits for "
                    "Hussain's clear, asked through amos-assistant")
    # CL-897: with the queue, a hand whose close is submitted is not printed as a cluster to begin, and a
    # hold is read against the board as it stands
    # F160 / CL-952: a submitted hand's joined rows are read against the register (None: unread, as before)
    return reds + DSP.start_lines(events, session, DSP.read_rows(DSP.batch_path(live)), jobs=jobs,
                                  open_rows=DSP.open_rows_now())


def fit(out: str) -> str:
    """`out` within BUDGET: whole trailing clauses of the section 28 block are
    dropped and named, never a clause cut mid-sentence; only if that is not
    enough is the text cut at the budget."""
    def notice(names):                   # F154 leftover: counted BEFORE the text is said to fit
        return (f"\n... clauses {', '.join(names)} not shown (the hook's budget); read them in the note"
                if names else "")

    cut = []
    head, sep, rest = out.partition("\n\n28.")
    clauses = [("28." + c) for c in (sep and rest).split("\n\n28.")] if sep else []
    for name in DROP_ORDER:
        if len(head) + sum(len(c) + 2 for c in clauses) + len(notice(cut)) <= BUDGET:
            break
        keep = [c for c in clauses if not c.startswith(name)]
        if len(keep) < len(clauses):
            cut.append(name)
            clauses = keep
    out = head + "".join("\n\n" + c for c in clauses) + notice(cut)
    if len(out) > BUDGET:
        out = out[:BUDGET].rstrip() + "\n... (cut at the hook's budget; the full text is in the files named above)"
    return out


def hook_errors_line(live, on: str):
    """CL-458: the shell hook's own failures on `on` (a date), as one line,
    or None when there were none. Read from the absence counter's rows."""
    from adaptive_apex.governance import shell_law as SL
    rows = [r for r in SL.read_hook_errors(live, since=on) if r.get("on") == on]
    if not rows:
        return None
    kinds = sorted({str(r.get("error")) for r in rows})
    return (f"SHELL HOOK FAILING: {len(rows)} shell call(s) on {on} ran UNJUDGED because the "
            f"PreToolUse hook raised ({', '.join(kinds)}); it fails open (addendum 996)")


def hook_drift_line(tree: str):
    """F171 / CL-691, R-CL691-1 H1 (PROVISIONAL): one line when this tree's hook settings or hook
    files differ from its committed bytes, else None. Printed here, it TELLS the session and, as
    this hook's output is kept in the session's own transcript, RECORDS the hook state it ran
    under; nothing else records that (research/R-CL691-1-session-routing-four-steps.md)."""
    from adaptive_apex.governance import repo_watch as RW
    drift = RW.hook_drift(tree)
    if not drift:
        return None
    names = ", ".join(f"{p} ({s})" for s, p in drift)
    return (f"HOOKS UNCOMMITTED IN THIS TREE: {names}. This session runs hook settings no commit "
            f"records; a settings change is Hussain's typed act, and R-LAW-3's managed file is his to install.")


#: F263 / CL-989: the one session the experiment exits are raised to (Hussain's asks go through it).
EXIT_READER = "amos-assistant"


def experiment_exit_lines(session, project: str, on: str) -> list:
    """F263 / CL-989 (PROVISIONAL R-CL989-2): for amos-assistant only, one line per ruled experiment whose window
    has ended with no ledger ruling naming it (`experiment_exits.due`), and none when nothing is due. Shown once a
    session start and never per turn, because reminders are ignored with their number and repetition
    (research/R-CL989-experiment-exit.md, step 2)."""
    if session != EXIT_READER:
        return []
    from adaptive_apex.governance import experiment_exits as EE, live_root
    ledger = Path(project, "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    return EE.lines(EE.due(on, live_root.live_root(project), ledger))


def shadow_exit_lines(session, project: str, on: str) -> list:
    """F246 / CL-920 R-CL920-1 E-B (RULED, addendum 1591) and CL-1054: for the exit's reader only, one line per
    shadowed question's would-be alarm raised on an unseen instance and not yet answered
    (`health/shadow_exit`). The line repeats at each session start until `tools/shadow_exit.py answer` reads
    "caught" (the question is adopted) or "false" (it stays in shadow, counted)."""
    if session != EXIT_READER:
        return []
    from adaptive_apex.governance import live_root
    from adaptive_apex.health import shadow_exit as SX
    live = live_root.live_root(project)
    reg = SX.hand_shadowed()
    return SX.lines(SX.state(SX.read_rows(live, reg), SX.read_answers(live), on, reg))


def close_owed_lines(session, project: str, on: str, reader=None) -> list:
    """F238 / CL-1683: for amos-assistant only, ONE line naming every cluster built and fold-noted whose close is
    owed and positioned nowhere (no hand OPEN, no close active), each with its age, and none when there is none.
    Asked by amos-assistant, 2026-12-24, so a cancelled close can never strand a build unnamed again (38 did,
    research/data/R-SWEEPSETTLE/). `reader(on)` is `dispatcher.read_close_owed`'s, a seam for the tests."""
    if session != EXIT_READER:
        return []
    from adaptive_apex.governance import dispatcher as DSP
    from adaptive_apex.governance import live_root
    owed = (reader or (lambda d: DSP.read_close_owed(d, live=live_root.live_root(project))))(on)
    line = DSP.close_owed_line(owed)
    return [line] if line else []


def compose(event: dict, *, project: str, vault=None, env=None, sessions_dir=None,
            now=None) -> str:
    from adaptive_apex.governance import shell_law as SL
    env = os.environ if env is None else env
    session, _source = SL.declared_session(event, env, SL.SESSIONS_DIR if sessions_dir is None
                                           else sessions_dir)
    cwd = str(event.get("cwd") or project)
    parts, unread = [HEAD, ""], []
    try:
        b, u = binding(session, cwd)
        parts += b
        unread += u
    except Exception as e:                  # noqa: BLE001 - named, never silent
        unread.append(f"the board ({type(e).__name__}: {e})")
    try:                                    # F119 / CL-643: two live sessions under this name
        parts += collision_lines(event, session, sessions_dir)
    except Exception as e:                  # noqa: BLE001
        unread.append(f"the session registry ({type(e).__name__}: {e})")
    try:                                    # F171 / CL-691 (R-CL691-1 H1): before the budget can cut it
        line = hook_drift_line(project)
        if line:
            parts.append(line)
    except Exception as e:                  # noqa: BLE001
        unread.append(f"the hook drift ({type(e).__name__}: {e})")
    if now is not None:
        try:                                # F263 / CL-989: a ruled experiment's exit, due and undecided
            parts += experiment_exit_lines(session, project, now.date().isoformat())
        except Exception as e:              # noqa: BLE001
            unread.append(f"the experiment exits ({type(e).__name__}: {e})")
        try:                                # F246 / CL-920 E-B, CL-1054: a shadowed question's would-be catch
            parts += shadow_exit_lines(session, project, now.date().isoformat())
        except Exception as e:              # noqa: BLE001
            unread.append(f"the shadow exits ({type(e).__name__}: {e})")
        try:                                # F238 / CL-1683: a build whose close is owed and positioned nowhere
            parts += close_owed_lines(session, project, now.date().isoformat())
        except Exception as e:              # noqa: BLE001
            unread.append(f"the owed closes ({type(e).__name__}: {e})")
    if session:
        try:                                # F148 / CL-615: where each open hand's build WAS
            parts += ["", progress_lines(session, cwd)]
        except Exception as e:              # noqa: BLE001
            unread.append(f"the builder log's progress ({type(e).__name__}: {e})")
    if session:
        try:                                # F160 / CL-658: a dispatched hand, announced (R-CL658-2, provisional)
            parts += dispatch_lines(session, cwd)
        except Exception as e:              # noqa: BLE001
            unread.append(f"the dispatcher's batch ({type(e).__name__}: {e})")
    try:                                    # F154 / CL-646: the method skill and addendum 1134's route
        parts += session_route_lines(session)
    except Exception as e:                  # noqa: BLE001
        unread.append(f"the session route ({type(e).__name__}: {e})")
    try:                                    # F140 / CL-572: what a cleared session's closes came to
        from adaptive_apex.governance import close_queue as CQ
        from adaptive_apex.governance import live_root as _LR
        parts += CQ.route_lines(session, _LR.live_root(cwd))   # F140 / CL-599: the route, from the system
        parts += CQ.session_lines(CQ.fold(CQ.read(CQ.record_path(cwd))), session)
    except Exception as e:                  # noqa: BLE001
        unread.append(f"the close queue ({type(e).__name__}: {e})")
    if now is not None:
        try:
            from adaptive_apex.governance import live_root
            line = hook_errors_line(live_root.live_root(cwd), now.date().isoformat())
            if line:
                parts.append(line)
        except Exception as e:              # noqa: BLE001
            unread.append(f"the shell hook's error count ({type(e).__name__}: {e})")
    try:
        text = Path(project, "CLAUDE.md").read_text(encoding="utf-8")
        parts += ["", "STANDING RULES (CLAUDE.md, each rule's first sentence):"]
        parts += [f"- {r}" for r in standing_rules(text)]
    except Exception as e:                  # noqa: BLE001
        unread.append(f"CLAUDE.md's standing rules ({type(e).__name__}: {e})")
    try:
        from adaptive_apex.governance import vault_path
        v = Path(vault) if vault is not None else vault_path.vault_root()
        block = s28_block((v / S28_NOTE).read_text(encoding="utf-8"))
        parts += ["", "ARCH-06 SECTION 28 (vault " + S28_NOTE.replace(os.sep, "/") + "), verbatim:", block]
    except Exception as e:                  # noqa: BLE001
        unread.append(f"the vault's section 28 block ({type(e).__name__}: {e})")
    out = fit("\n".join(parts))
    if unread:
        out += ("\nCOULD NOT READ: " + "; ".join(unread))[:UNREAD_ROOM]
    return out


def emit(text: str, stream=None) -> None:
    """`text` as UTF-8 bytes. Claude Code reads hook output as UTF-8, and a
    piped stdout on Windows encodes in the ANSI code page: measured
    2026-10-29, every em dash and section sign reached the session as U+FFFD
    (this session's own compaction start)."""
    stream = sys.stdout if stream is None else stream
    buf = getattr(stream, "buffer", None)
    if buf is None:
        stream.write(text)
    else:
        stream.flush()
        buf.write(text.encode("utf-8"))
        buf.flush()


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        project = os.environ.get("CLAUDE_PROJECT_DIR") or str(ROOT)
        from adaptive_apex.governance import live_root
        from tools.hooks.pre_tool_use import in_estate
        if not in_estate(project, str(live_root.live_root(str(ROOT)))):
            return 0                         # another project: this estate's law is not its law
        import datetime as _dt               # the clock is read HERE, once (Standing rules)
        emit(compose(event, project=project, now=_dt.datetime.now(_dt.timezone.utc)) + "\n")
    except Exception as e:                  # noqa: BLE001 - never blocks, always named
        emit(f"COULD NOT READ: the governing clauses ({type(e).__name__}: {e})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
