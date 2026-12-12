r"""MC gate for CL-307 act 1: `tools/record_ruling.py` writes a ruling from the ledger.

Pre-registered in `artifacts/mc_cl307_ruling_record/preregistration.md` and
its addendum 1, each hashed before this gate's first run.

Every world runs on a CLONE of the vault at HEAD, and on a fixture repo that
holds a COPY of the ledger. The real vault and the real ledger are never
written. The assignments ledger is a temporary directory.

    py -3.14 scripts/mc_cl307_ruling_record.py --seed 20261017
    py -3.14 scripts/mc_cl307_ruling_record.py --seed 7 --plant keep_lead

Invariants (asserted): W1 refuses unruled, W2 only the named cells, W3 a
replaced lead is recovered and never left written-but-queued, W4 the real five
replayed, W5 the board names the owner and a held cluster refuses, L3 the
sitting's clause carries the addendum. The record is written through
`gate_report.write_record`, so an existing record is never overwritten.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

R24 = {
    "red": [
        "--plant no_rulings_check: step (a) skipped - W1 RED (a row the addendum never rules is written)",
        "--plant whole_file: the writer splits and rejoins every row - W2 RED (301 rows change)",
        "--plant keep_lead: a replaced lead is kept - W3 RED (the ruled row stays blocked)",
        "--plant no_requeue_check: with keep_lead, step (c) skipped - W3 RED (written, still queued)",
    ],
    "green": [
        "W1 an addendum that does not rule the row is refused with the vault bytes unchanged",
        "W2 the working copy and the commit differ from their inputs on exactly the named rows' ruling cells",
        "W3 a replaced lead is recovered from the cell's own tail and the row leaves the queue",
        "W4 the real five on a clone of vault HEAD: CL-279, CL-284, CL-143 and CL-72 leave the queue, CL-48 stays",
        "W5 an assigned row's cluster prints its owner on the board; a cluster OPEN to another session refuses",
        "L3 every written clause the sitting reads carries its addendum number",
    ],
    "same_path": "plants and the clean run call the same ruling_record.plan / commit / assign on the same clone; each plant removes one step",
    "seeds": {"fixed": [20261017, 7], "fresh": "1017, run once and recorded"},
}

OUT = REPO / "artifacts" / "mc_cl307_ruling_record"
from adaptive_apex.governance import vault_path as _VP  # noqa: E402
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402
VAULT = vault_root()                    # F100: the one resolver
SYNTH = 99001
REAL_FIVE = [(751, "CL-279", ""), (765, "CL-284", ""), (759, "CL-143", ""), (768, "CL-72", ""),
             (764, "CL-48", "links 2 and 4 still open; link 3 pends addendum 763/769")]
PLANT_SKIP = {"no_rulings_check": {"rulings_check"}, "whole_file": {"whole_file"},
              "keep_lead": {"keep_lead"}, "no_requeue_check": {"keep_lead", "requeue_check"}}


def clone(dst: Path) -> Path:
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(VAULT), str(dst)], check=True, env=git_env.scrubbed())
    for k, v in (("user.name", "mc_cl307"), ("user.email", "mc@local")):
        subprocess.run(["git", "-C", str(dst), "config", k, v], check=True, env=git_env.scrubbed())
    top_up_owed(dst)                     # CL-1147: never fewer owed rows than the worlds draw
    return dst


def fixture_write(path: Path, text: str) -> None:
    """A fixture file in a temporary clone or repo, never a record. Through the census's own
    writer (`write_record` writes a path outside the artifacts folder as text). The text is
    normalised to LF first, because a text-mode write adds the platform's line ending."""
    gate_report.write_record(text.replace("\r\n", "\n"), path)


def register(vault: Path) -> str:
    return (vault / RR.OPEN_ITEMS_REL).read_bytes().decode("utf-8")

#: CL-1147 (F35, session A2, 2026-12-11; `research/R-CL1147-owed-pool.md`): the worlds draw up to six OWED rows from the
#: cloned register, and the live register's count of owed rows is how many rulings Hussain still owes (3 to 50,
#: measured). A clone holding fewer is TOPPED UP with synthetic owed rows shaped like a real open row, committed in
#: the clone only, so the gate reads the writer and reader it gates and never the queue's length. Live vault untouched.
MIN_OWED = 6


def _owed_count(text: str) -> int:
    n = 0
    for line in text.split("\n"):
        if not line.startswith("| **CL-"):
            continue
        c = line.split(" | ")
        if len(c) == 10 and c[9].strip(" |").upper().startswith("OPEN"):
            if RL.ruling_cell(c[RR.NEEDS_COL])[0] == RL.OWED and RR._lead_ok(c[RR.NEEDS_COL]):
                n += 1
    return n


def top_up_owed(vault: Path, need: int = MIN_OWED) -> int:
    """Synthetic owed rows added to the CLONE's register so it holds `need` owed rows; returns how many were added."""
    text = register(vault)
    have = _owed_count(text)
    if have >= need:
        return 0
    lines = text.split("\n")
    tmpl = next((ln for ln in lines if ln.startswith("| **CL-") and len(ln.split(" | ")) == 10
                 and ln.split(" | ")[9].strip(" |").upper().startswith("OPEN")), None)
    cells = (tmpl.split(" | ") if tmpl else
             ["| **CL-0**", "**[GATES]** x", "`x`", "x", "x", "x", "eng", "x", "-", "OPEN |"])
    add = []
    for i in range(need - have):
        c = list(cells)
        c[0] = f"| **CL-{99901 + i}**"
        c[RR.NEEDS_COL] = ("**YES** - a synthetic owed ruling, a gate fixture (CL-1147): the live register held "
                           f"{have} owed rows, fewer than the {need} these worlds draw")
        c[9] = "OPEN |"
        add.append(" | ".join(c))
    last = max(i for i, ln in enumerate(lines) if ln.startswith("| **CL-"))
    lines[last + 1:last + 1] = add
    fixture_write(vault / RR.OPEN_ITEMS_REL, "\n".join(lines))
    for cmd in (["add", RR.OPEN_ITEMS_GIT], ["commit", "-q", "-m", "gate fixture: synthetic owed rows (CL-1147)"]):
        subprocess.run(["git", "-C", str(vault)] + cmd, check=True, env=git_env.scrubbed())
    print(f"owed pool {have} < {need}: topped up with {need - have} synthetic owed rows (CL-1147, clone only)")
    return need - have


def head_blob(vault: Path) -> str:
    return subprocess.run(["git", "-C", str(vault), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"],
                          capture_output=True, check=True, env=git_env.scrubbed()).stdout.decode("utf-8")


def changed_rows(a: str, b: str):
    """(row ids whose line changed, True if any changed cell is not the ruling cell)."""
    out, other = [], False
    for x, y in zip(a.split("\n"), b.split("\n")):
        if x != y:
            out.append(x.split(" | ")[0].strip("| *") if x.startswith("| **") else x[:40])
            cx, cy = x.split(" | "), y.split(" | ")
            if len(cx) != len(cy) or any(cx[i] != cy[i] for i in range(len(cx)) if i != RR.NEEDS_COL):
                other = True
    return out, other or len(a.split("\n")) != len(b.split("\n"))


def owed_rows(text: str, rng: random.Random, k: int = 3):
    """k OPEN fault rows whose cell reads OWED, drawn by the seed."""
    pool = []
    for line in text.split("\n"):
        if not line.startswith("| **CL-"):
            continue
        c = line.split(" | ")
        if len(c) == 10 and c[9].strip(" |").upper().startswith("OPEN"):
            if RL.ruling_cell(c[RR.NEEDS_COL])[0] == RL.OWED and RR._lead_ok(c[RR.NEEDS_COL]):
                pool.append(c[0].strip("| *"))
    return rng.sample(sorted(pool), k)


def fixture_repo(root: Path, rows) -> Path:
    r = root / "repo"
    r.mkdir()
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    led += (f"\n\n## Addendum {SYNTH} — gate fixture: {', '.join(rows)} RULED by Hussain\n\n"
            f"**Ruled (Hussain, verbatim):** *\"yes, as recommended\"*\n\n"
            f"RULINGS: one ruled by Hussain 2026-10-17, verbatim above ({', '.join(rows)}); "
            f"none asked; none self-resolved.\nFILES: none.\n")
    fixture_write(r / "MILESTONE_LEDGER.md", led)
    return r


def replace_lead(vault: Path, row: str) -> None:
    """Give `row` the CL-279 shape (lead replaced, original kept after ` - was: `) and commit it."""
    t = register(vault)
    i, line = RR.find_row(t, row)
    c = line.split(" | ")
    c[RR.NEEDS_COL] = f"RULED 2026-10-17 by Hussain (\"yes\", ledger addendum {SYNTH}) - was: " + c[RR.NEEDS_COL]
    lines = t.split("\n"); lines[i] = " | ".join(c)
    fixture_write(vault / RR.OPEN_ITEMS_REL, "\n".join(lines))
    subprocess.run(["git", "-C", str(vault), "commit", "-q", "-am", "fixture: replaced lead"], check=True, env=git_env.scrubbed())


def board(vault: Path, assign_root: Path) -> str:
    """`tools/fold_clusters.py --blockers` and `--status`, in-process, against the clone and the
    temporary assignments ledger."""
    spec = importlib.util.spec_from_file_location("_fc_gate", REPO / "tools" / "fold_clusters.py")
    fc = importlib.util.module_from_spec(spec)
    sys.modules["_fc_gate"] = fc
    spec.loader.exec_module(fc)
    from adaptive_apex.governance import assignments as A    # F91's (prod-18): imported when used
    old_env, old_repo = os.environ.get(_VP.ENV), A.REPO
    os.environ[_VP.ENV] = str(vault)
    A.REPO = assign_root
    raw = io.BytesIO()
    buf = io.TextIOWrapper(raw, encoding="utf-8", write_through=True)   # the board reconfigures stdout
    try:
        with contextlib.redirect_stdout(buf):
            for argv in (["--blockers"], ["--status"]):
                try:
                    fc.main(argv)
                except SystemExit:
                    pass
        buf.flush()
    finally:
        A.REPO = old_repo
        if old_env is None:
            os.environ.pop(_VP.ENV, None)
        else:
            os.environ[_VP.ENV] = old_env
    return raw.getvalue().decode("utf-8", "replace")


def world(seed: int, plant: str, tmp: Path) -> dict:
    skip = PLANT_SKIP.get(plant, set())
    rng = random.Random(seed)
    res = {"seed": seed, "plant": plant}
    v1 = clone(tmp / "v1")
    rows = owed_rows(register(v1), rng)
    res["rows"] = rows
    repo = fixture_repo(tmp, rows)

    # W1: a row the addendum does not rule
    other = owed_rows(register(v1), random.Random(seed + 1), 6)
    stranger = next(r for r in other if r not in rows)
    before = register(v1)
    try:
        p = RR.plan(str(repo), str(v1), SYNTH, [stranger], on="2026-10-17", by="mc", _skip=skip)
        RR.commit(str(v1), p, message="gate W1\n")
        w1 = False
    except RR.RulingRefused:
        w1 = register(v1) == before
    res["W1"] = w1

    # W2 + L3: the drawn rows, written
    wc0, hb0 = register(v1), head_blob(v1)
    l3 = True
    try:
        p = RR.plan(str(repo), str(v1), SYNTH, rows, on="2026-10-17", by="mc", _skip=skip)
        RR.commit(str(v1), p, message="gate W2\n")
        wc_rows, wc_other = changed_rows(wc0, register(v1))
        hb_rows, hb_other = changed_rows(hb0, head_blob(v1))
        w2 = (sorted(wc_rows) == sorted(rows) and sorted(hb_rows) == sorted(rows)
              and not wc_other and not hb_other)
        res["W2_changed"] = [len(wc_rows), len(hb_rows)]
        for r in rows:
            _, clause = RL.ruling_cell(p.cells[r][1])
            l3 = l3 and f"addendum {SYNTH}" in clause
    except RR.RulingRefused as e:
        w2, res["W2_refused"] = False, str(e)[:160]
    res["W2"], res["L3"] = w2, l3

    # W3: a replaced lead
    v3 = clone(tmp / "v3")
    target = owed_rows(register(v3), random.Random(seed + 2), 1)[0]
    repo3 = tmp / "repo3"; repo3.mkdir()
    led = (repo / "MILESTONE_LEDGER.md").read_text(encoding="utf-8").replace(
        f"verbatim above ({', '.join(rows)})", f"verbatim above ({', '.join(rows + [target])})")
    fixture_write(repo3 / "MILESTONE_LEDGER.md", led)
    replace_lead(v3, target)
    written = left = False
    try:
        p = RR.plan(str(repo3), str(v3), SYNTH, [target], on="2026-10-17", by="mc", _skip=skip)
        RR.commit(str(v3), p, message="gate W3\n")
        written = True
    except RR.RulingRefused as e:
        res["W3_refused"] = str(e)[:160]
    queued = RR.queued_ids(str(repo3), register(v3))
    left = target not in queued
    res["W3_written"], res["W3_left_queue"] = written, left
    res["W3"] = written and left

    # W4 + W5: the real five on a clone of HEAD, the real ledger
    v4 = clone(tmp / "v4")
    aroot = tmp / "assign"
    w4_detail = {}
    for n, row, still in REAL_FIVE:
        try:
            p = RR.plan(str(REPO), str(v4), n, [row], on="2026-10-17", by="mc", still_open=still, _skip=skip)
            if p.changed:
                RR.commit(str(v4), p, message=f"gate W4 {row}\n")
            w4_detail[row] = "written" if p.changed else "unchanged"
        except RR.RulingRefused as e:
            w4_detail[row] = "REFUSED: " + str(e)[:120]
    q4 = RR.queued_ids(str(REPO), register(v4))
    res["W4_detail"] = w4_detail
    # F74 / CL-510 (session A6, 2026-11-18), the row's re-measurement of the ruling-record invariants: CL-48 was
    # the live example of a PARTLY ruled row (still open: links 2 and 4). It was wholly RULED on 2026-11-03
    # (ledger addendum 1037), so the planner now refuses to write a still-open cell over a whole ruling ("would
    # read RULED, not OWED"). That refusal is the invariant itself, so W4 accepts it, NAMED, in place of "stays
    # queued". The four whole rulings must still leave the queue.
    cl48_ruled_since = str(w4_detail.get("CL-48", "")).startswith("REFUSED") and "would read RULED" in str(
        w4_detail.get("CL-48", ""))
    res["W4_CL-48_ruled_since_registration"] = cl48_ruled_since
    res["W4"] = (all(r not in q4 for r in ("CL-279", "CL-284", "CL-143", "CL-72"))
                 and ("CL-48" in q4 or cl48_ruled_since))
    # W5 takes the first of the four whose cluster is still LIVE on the board (a DONE cluster is
    # never listed; on 2026-10-17 F10 closed between the pre-registration and the first run)
    spec = importlib.util.spec_from_file_location("_fc_live", REPO / "tools" / "fold_clusters.py")
    fcl = importlib.util.module_from_spec(spec); sys.modules["_fc_live"] = fcl; spec.loader.exec_module(fcl)
    done = fcl.done_keys()
    n5, row5 = next((n, r) for n, r, s in REAL_FIVE if not s and RR.cluster_of(r) not in done)
    cl = RR.cluster_of(row5)
    from adaptive_apex.governance import assignments as A    # F91's (prod-18): imported when used
    sess = "prod-gate-owner"
    a1 = RR.assign(row5, addendum=n5, by="mc", on="2026-10-17", session=sess, root=aroot / A.STORE_REL)
    out = board(v4, aroot)
    blocked_lines = [l for l in out.split("\n") if "blocked by" in l and row5 in l]
    owner_shown = any(cl in l and f"owner: {sess}" in l for l in out.split("\n"))
    try:
        RR.assign(row5, addendum=n5, by="mc", on="2026-10-17", session="prod-someone-else",
                  root=aroot / A.STORE_REL)
        held_refused = False
    except RR.RulingRefused:
        held_refused = True
    res["W5_detail"] = {"row": row5, "cluster": cl, "assigned": a1.state, "owner_shown": owner_shown,
                        "still_blocking": bool(blocked_lines), "held_refused": held_refused,
                        "CL-284_blocking": any("blocked by" in l and "CL-284" in l for l in out.split("\n"))}
    res["W5"] = (owner_shown and not blocked_lines and held_refused
                 and not res["W5_detail"]["CL-284_blocking"])
    return res


def grade(res: dict) -> dict:
    keys = ("W1", "W2", "W3", "W4", "W5", "L3")
    return {k: ("GREEN" if res.get(k) else "RED") for k in keys}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261017)
    ap.add_argument("--plant", default="", choices=[""] + sorted(PLANT_SKIP))
    a = ap.parse_args(argv)
    tmp = Path(tempfile.mkdtemp(prefix="mc_cl307_"))
    try:
        res = world(a.seed, a.plant, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    g = grade(res)
    body = {"gate": "mc_cl307_ruling_record", "seed": a.seed, "plant": a.plant or None,
            "vault_head": subprocess.run(["git", "-C", str(VAULT), "rev-parse", "HEAD"],
                                         capture_output=True, text=True, env=git_env.scrubbed()).stdout.strip(),
            "prereg_sha1": (OUT / "prereg_sha1.txt").read_text().strip(),
            "prereg_addendum1_sha1": (OUT / "prereg_addendum1_sha1.txt").read_text().strip(),
            "verdicts": g, "detail": res}
    # v2: W5 picks a LIVE cluster and the board lists every OPEN assignment; the v1 record
    # gate_seed20261017.json (W5 RED: F10 had closed) is kept as it was
    name = f"v2_{'plant_' + a.plant if a.plant else 'gate'}_seed{a.seed}.json"
    held = gate_report.write_record(json.dumps(body, indent=1, sort_keys=True), OUT / name)
    for k, v in g.items():
        print(f"{k}: {v}")
    print(f"record: {held}")
    return 0 if all(v == "GREEN" for v in g.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
