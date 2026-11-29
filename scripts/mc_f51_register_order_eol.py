r"""MC gate for F51 / CL-151 — does `tools/register_order.py --write` change the
bytes of ONLY the `Order` cells that move, on every register a writer meets?

    py -3.14 scripts/mc_f51_register_order_eol.py            # fixed seeds
    py -3.14 scripts/mc_f51_register_order_eol.py --seed 99  # a fresh seed

Three writers are run over the same worlds, each on its own copy:

  OLD     HEAD's real writer at the commit before this fix, loaded from git
          (`write_text`, every row rebuilt) — the defect as it ran.
  REMEDY  the same writer with the row's one-argument remedy, `newline=""` —
          the fix the row proposes, break-tested rather than adopted.
  NEW     the writer in the tree.

Worlds are derived from the REAL register (vault `05-build/open-items.md`),
seeded, with k Order cells made stale, in eight shapes: LF, CRLF (what
`git checkout` writes on this machine), MIXED endings, NO final newline,
a cell carrying U+2028 / form-feed (line breaks to `str.splitlines`),
FORMATTER-padded cells (CL-146's shape), the Order column ABSENT, and a
PEER that writes the register between the writer's read and its write.

A world is GREEN for a writer when: no line outside an Order cell changed a
byte, no line ending changed, the column then matches what the register
implies, a second run writes nothing, and (race) the peer's edit survives.

NOT SIMULATED, and stated: a crash or power loss mid-write. The write is in
place because `os.replace` fails on this machine while a reader holds the file
(CL-61); Pillai et al. (OSDI 2014) is the reason that is a real limit.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import random
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools import register_order as RO  # noqa: E402

R24 = {
    "red": [
        "OLD (HEAD's write_text writer, loaded from git) on every world: a "
        "CRLF or MIXED world must show endings changed, and the race world "
        "must lose the peer's edit — the plant that proves the gate can see "
        "the defect at all",
        "REMEDY (newline='') on the CRLF world: every line's ending flipped "
        "to LF — the row's own remedy, refuted in the reverse direction",
        "the U+2028 world under OLD: splitlines shifts the table, so lines "
        "outside an Order cell change",
    ],
    "green": [
        "NEW on all eight world shapes: 0 lines changed outside Order cells, "
        "0 endings changed, column current after, second run writes nothing",
        "NEW on the race world: REFUSED, nothing written, the peer's edit "
        "intact",
    ],
    "same_path": "each writer's real write_column over a temp copy of the "
                 "same seeded world; plant and twin differ only by the writer",
    "seeds": {"fixed": [7, 11], "fresh": "--seed N"},
}

from adaptive_apex.governance.vault_path import vault_file  # noqa: E402
REGISTER = vault_file("05-build", "open-items.md")   # F100: the one resolver
FIX_PARENT = "8b758ef"   # HEAD when this fix was written (2026-10-08)
SHAPES = ("lf", "crlf", "mixed", "no_final_eol", "unicode_sep",
          "formatter_pad", "absent_column", "race")


def _load_old(tmp: pathlib.Path, remedy: bool):
    src = subprocess.run(["git", "-C", str(REPO), "show",
                          f"{FIX_PARENT}:tools/register_order.py"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    line = 'path.write_text("\\n".join(lines) + "\\n", encoding="utf-8")'
    assert src.count(line) == 1, "the old writer's write line moved"
    if remedy:
        src = src.replace(line, line[:-1] + ', newline="")')
    name = "old_remedy" if remedy else "old_writer"
    f = tmp / f"{name}.py"
    f.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_world(base: str, shape: str, rng: random.Random, k: int = 5):
    """`(text, peer_edit)` — the real register, seeded, in one shape."""
    pairs = RO.split_lines(base)
    lines = [b for b, _e in pairs]
    start, header, rows, idx = RO._parse_lines(lines)
    at = header.index(RO.ORDER_COL)
    stale = rng.sample(idx, k)
    for i in stale:                                   # k stale Order cells
        lines[i] = RO._replace_cell(lines[i], at, str(rng.randint(500, 999)))
    ends = [e for _b, e in pairs]
    if shape == "crlf":
        ends = ["\r\n" if e else e for e in ends]
    elif shape == "mixed":
        ends = [("\r\n" if rng.random() < 0.3 else "\n") if e else e
                for e in ends]
    elif shape == "no_final_eol":
        ends[-1] = ""
    elif shape == "unicode_sep":
        # in a NON-table line above the Seq table, so OLD's splitlines shifts
        # every table index by one
        j = rng.randrange(0, start)
        lines[j] = lines[j] + "   \x0c tail"
    elif shape == "formatter_pad":
        # EVERY cell padded, on every STALE row and seven more: the gate's
        # first draft padded rows drawn apart from the stale ones, so a
        # padded row was almost never rewritten and a writer that stripped
        # the rewritten cell's padding passed GREEN (found by planting it)
        rest = [i for i in idx if i not in stale]
        for i in stale + rng.sample(rest, 7):
            first, seps = RO._separators(lines[i])
            for j in reversed(seps):
                lines[i] = lines[i][:j] + "    " + lines[i][j:]
    elif shape == "absent_column":
        lines[start] = _drop_cell(lines[start], at)
        lines[start + 1] = _drop_cell(lines[start + 1], at)
        for i in idx:
            lines[i] = _drop_cell(lines[i], at)
    text = "".join(b + e for b, e in zip(lines, ends))
    peer = None
    if shape == "race":
        # a peer edits a fault-log line (not in the Seq table) mid-write
        j = max(i for i, l in enumerate(lines) if l.startswith("| **CL-"))
        peer = (j, lines[j] + " PEER-EDIT")
    return text, peer


def _drop_cell(body: str, k: int) -> str:
    first, seps = RO._separators(body)
    return body[:seps[k - 1]] + body[seps[k]:]


def _apply_peer(path: pathlib.Path, peer):
    j, new = peer
    pairs = RO.split_lines(path.read_bytes().decode("utf-8"))
    pairs[j] = (new, pairs[j][1])
    path.write_bytes("".join(b + e for b, e in pairs).encode("utf-8"))


def judge(before: str, after: str, shape: str, peer) -> dict:
    b, a = RO.split_lines(before), RO.split_lines(after)
    out = {"lines": len(b), "line_count_changed": len(a) != len(b)}
    if peer:
        out["peer_edit_survived"] = peer[1] in after
        # compare against the peer-edited baseline
        bp = list(b)
        bp[peer[0]] = (peer[1], bp[peer[0]][1])
        b = bp if out["peer_edit_survived"] else b
    eol = outside = 0
    for (bb, be), (ab, ae) in zip(b, a):
        if be != ae:
            eol += 1
        if bb == ab:
            continue
        cb, ca = RO._cells(bb), RO._cells(ab)
        if shape == "absent_column":
            # the inserted cell removed, the line must be the old BYTES
            try:
                if ab.startswith("|") and _drop_cell(ab, 1) == bb:
                    continue
            except (ValueError, IndexError):
                pass
            outside += 1
            continue
        if len(ca) == len(cb) and len(cb) > 1:
            cb, ca = cb[:1] + cb[2:], ca[:1] + ca[2:]
        # a byte change whose CELLS are unchanged is still a change outside
        # Order unless only the Order cell's text moved
        if ca != cb or _strip_order(bb, shape) != _strip_order(ab, shape):
            outside += 1
    out["endings_changed"] = eol
    out["lines_changed_outside_order"] = outside
    try:
        _n, changed = RO.plan_write(after)
        out["column_current_after"] = not changed
    except Exception as exc:                               # noqa: BLE001
        out["column_current_after"] = f"unparseable: {exc}"
    return out


def _strip_order(body: str, shape: str) -> str:
    """The line's bytes with the Order cell's TEXT removed (padding kept)."""
    if not body.startswith("|"):
        return body
    try:
        first, seps = RO._separators(body)
    except ValueError:
        return body
    if len(seps) < 2:
        return body
    if shape == "absent_column":
        return body       # compared by cells only; insertion moves all bytes
    lo, hi = seps[0] + 3, seps[1]
    c = body[lo:hi]
    return body[:lo] + c[:len(c) - len(c.lstrip())] + "\x00" \
        + c[len(c.rstrip()):] + body[hi:]


def run_writer(kind: str, mod, text: str, shape: str, peer, tmp: pathlib.Path,
               tag: str) -> dict:
    p = tmp / f"{tag}_{kind}.md"
    p.write_bytes(text.encode("utf-8"))
    lock = tmp / "lock.md.lock"
    refused = False
    if kind == "new":
        seam = (lambda: _apply_peer(p, peer)) if peer else None
        rc = RO.write_column(p, lock=lock, _between=seam)
        refused = rc == 2
    else:
        if peer:
            real = pathlib.Path.write_text

            def hooked(self, *a, **kw):
                if self == p:
                    _apply_peer(p, peer)
                return real(self, *a, **kw)
            pathlib.Path.write_text = hooked
            try:
                mod.write_column(p)
            finally:
                pathlib.Path.write_text = real
        else:
            mod.write_column(p)
    after = p.read_bytes().decode("utf-8")
    res = judge(text, after, shape, peer)
    res["refused"] = refused
    if kind == "new" and not refused:
        m0 = p.stat().st_mtime_ns
        RO.write_column(p, lock=lock)
        res["second_run_wrote"] = p.stat().st_mtime_ns != m0
    return res


def green(r: dict, shape: str, kind: str) -> bool:
    if shape == "race":
        return bool(r.get("peer_edit_survived")) and (
            r["refused"] or (r["endings_changed"] == 0
                             and r["lines_changed_outside_order"] == 0))
    return (r["endings_changed"] == 0 and r["lines_changed_outside_order"] == 0
            and not r["line_count_changed"] and r["column_current_after"] is True
            and not r.get("second_run_wrote", False))


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    import contextlib
    import io
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--out", default=str(REPO / "artifacts" /
                                         "mc_f51_register_order_eol.json"))
    args = ap.parse_args(argv)
    seeds = [args.seed] if args.seed is not None else R24["seeds"]["fixed"]
    base = REGISTER.read_bytes().decode("utf-8")
    report = {"register_lines": len(RO.split_lines(base)), "seeds": seeds,
              "worlds": {}}
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        writers = {"old": _load_old(tmp, False), "remedy": _load_old(tmp, True),
                   "new": None}
        for s in seeds:
            for shape in SHAPES:
                rng = random.Random(f"{s}:{shape}")
                text, peer = make_world(base, shape, rng)
                for kind, mod in writers.items():
                    with contextlib.redirect_stdout(io.StringIO()):
                        r = run_writer(kind, mod, text, shape, peer, tmp,
                                       f"s{s}_{shape}")
                    r["green"] = green(r, shape, kind)
                    report["worlds"][f"{s}/{shape}/{kind}"] = r
    w = report["worlds"]
    new_green = [k for k in w if k.endswith("/new") and w[k]["green"]]
    new_all = [k for k in w if k.endswith("/new")]
    plants = {
        "old_flips_crlf": all(w[f"{s}/crlf/old"]["endings_changed"] > 0
                              or w[f"{s}/mixed/old"]["endings_changed"] > 0
                              for s in seeds) if os.linesep == "\r\n" else
        all(w[f"{s}/crlf/old"]["endings_changed"] > 0 for s in seeds),
        "old_loses_peer_edit": all(not w[f"{s}/race/old"]["peer_edit_survived"]
                                   for s in seeds),
        "remedy_flips_crlf_world": all(
            w[f"{s}/crlf/remedy"]["endings_changed"]
            == w[f"{s}/crlf/remedy"]["lines"] for s in seeds),
        "old_unicode_sep_moves_lines": all(
            not w[f"{s}/unicode_sep/old"]["green"] for s in seeds),
    }
    report["plants_red"] = plants
    report["new_green"] = f"{len(new_green)} of {len(new_all)}"
    ok = len(new_green) == len(new_all) and all(plants.values())
    n_plants = len(plants)
    report["verdict"] = (
        f"{'GREEN' if ok else 'RED'}: NEW green on {len(new_green)} of "
        f"{len(new_all)} worlds; {sum(plants.values())} of {n_plants} plants "
        f"RED as required, over {len(seeds)} seed(s) x {len(SHAPES)} shapes")
    pathlib.Path(args.out).write_text(json.dumps(report, indent=1,
                                                 sort_keys=True) + "\n",
                                      encoding="utf-8", newline="\n")
    print(report["verdict"])
    for k, v in sorted(w.items()):
        if not v["green"] or not k.endswith("/new"):
            print(f"  {k:28s} green={v['green']!s:5s} eol={v['endings_changed']:4d} "
                  f"outside={v['lines_changed_outside_order']:4d} "
                  f"current={v['column_current_after']} refused={v['refused']}"
                  + (f" peer={v.get('peer_edit_survived')}" if 'race' in k else ""))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
