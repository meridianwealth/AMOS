"""MC gate for CL-1223 D3 (F257, session A9): does the vault commit route refuse a fault-log row SETTLED without a residual declaration?

Pre-registered in `research/R-CL946-close-queue-backlog.md` section 46 (68220be6); labels fixed in section 47
(d6d26d91) before this file existed. It drives the SHIPPED `register_schema.regressions(head, new, allow)`, the call
`tools/safe_commit.py` makes on `05-build/open-items.md`, and nothing else of the build.

- Plants and twins (per seed): rows picked by `random.Random(seed)` from the register at the pinned vault commit
  `VAULT_BASE`; each plant is an edit of ONE row's Status cell. A plant must be refused naming
  `settled-residual-undeclared` and its row; a twin must draw no line of that check.
- Replay (once, seed-independent): every settling commit of `research/cl946/cl1223_settlings.txt` (811 transitions)
  as (first parent's register, commit's register):
  R-a as written, the rows this check refuses equal the commit's transitions, less any whose cell already carries a
      valid declaration (counted, printed);
  R-b with ` Residual: none` appended to each transition's Status, this check refuses nothing;
  R-c a seeded 50 commits that touch the register and settle nothing: this check refuses nothing;
  R-d on every replayed pair, the OTHER checks' lines equal those of the pre-build module (`BASE_MODULE` blob).
- Before the build the check does not exist, so every plant reads NOT refused and R-a reads 0: the gate is RED.
  That is the fault, and it is the run that must be seen first.

Read-only: git runs with `git_env.scrubbed()` in the vault root, reading committed objects only. Prints JSON to stdout.

Usage: py -3.14 scripts/mc_cl1223_settling_residual.py [--seed N ...] [--fresh N] [--no-replay]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import register_schema as RS  # noqa: E402
from adaptive_apex.governance.console import utf8_stdio  # noqa: E402
from adaptive_apex.governance.id_registry import FAULT_LOG_SITE, _cells, _parse_table_site  # noqa: E402
from adaptive_apex.governance.red_routing import _STRUCK_SPAN, row_reads_open  # noqa: E402
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

R24 = {
    "red": ["P1 settled, no declaration", "P2 Residual names a settled row", "P3 Residual names no row",
            "P4 declaration only in struck text", "P5a Residual: see CL-n", "P5b Residual: TBD"],
    "green": ["T1 Residual: none", "T2a Residual names an OPEN row", "T2b Residual names a row logged OPEN in the commit",
              "T3 a settled row edited", "T4 an OPEN row edited, still OPEN", "T5 P1 under allow"],
    "same_path": "every plant and twin is one Status-cell edit of the register at VAULT_BASE, passed with that "
                 "register to register_schema.regressions exactly as tools/safe_commit.py passes HEAD and the commit",
    "seeds": {"fixed": [1223, 20261218], "fresh": "--fresh N, a number that is not a fixed seed, recorded with the run"},
    "PREREG": "68220be6", "LABELS": "d6d26d91",
    "VAULT_BASE": "626689f2b279144a43e222077dba81c8f7ca0905",
    "BASE_MODULE": "d6d26d91",
    "R_C_N": 50,
}
CHECK = "settled-residual-undeclared"
REG = "05-build/open-items.md"
SETTLINGS = ROOT / "research" / "cl946" / "cl1223_settlings.txt"
# The pre-registered grammar, restated here on purpose (an independent reading, used only to count R-a's exemptions).
_DECL = re.compile(r"Residual:\s*(none|CL-\d+(?:\s*,\s*CL-\d+)*)(?=$|[\s.,;:)\]*_])")


def _git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(vault_root()), env=git_env.scrubbed(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def _show(rev: str) -> str:
    return _git("show", f"{rev}:{REG}")


def _rows(text: str) -> dict:
    out = {}
    for i in _parse_table_site(text, FAULT_LOG_SITE):
        if i.qualified.startswith("CL-") and i.qualified not in out:
            out[i.qualified] = i
    return out


def _set_status(text: str, qid: str, status: str, add_after: str = "") -> str:
    """`text` with row `qid`'s Status cell replaced; `add_after` (a whole row line) inserted after it."""
    lines = text.split("\n")
    row = _rows(text)[qid]
    k = row.line - 1
    cells = _cells(lines[k])
    cells[FAULT_LOG_SITE.header.index("Status")] = status
    cr = "\r" if lines[k].endswith("\r") else ""
    lines[k] = "| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |" + cr
    if add_after:
        lines.insert(k + 1, add_after + cr)
    return "\n".join(lines)


def _new_row_line(text: str, like: str, new_id: str) -> str:
    cells = _cells(text.split("\n")[_rows(text)[like].line - 1])
    cells[FAULT_LOG_SITE.id_column] = new_id
    cells[FAULT_LOG_SITE.header.index("Status")] = "OPEN (gate twin: logged in the settling commit)"
    return "| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |"


def _check_lines(lines: list) -> list:
    return [ln for ln in lines if CHECK in ln]


def _refused_rows(lines: list) -> set:
    return {m.group(1) for ln in _check_lines(lines) for m in [re.search(r"row (CL-\d+)", ln)] if m}


def _settled(status_text: str) -> bool:
    return not _STRUCK_SPAN.sub("", status_text).strip().lstrip("*_ ").upper().startswith("OPEN")


def plants(seed: int, base: str) -> dict:
    rows = _rows(base)
    rng = random.Random(seed)
    open_ids = sorted((q for q, r in rows.items() if r.shape_ok and row_reads_open(r)), key=lambda q: int(q[3:]))
    settled_ids = sorted((q for q, r in rows.items() if r.shape_ok and not row_reads_open(r)), key=lambda q: int(q[3:]))
    x, y = rng.sample(open_ids, 2)
    z = rng.choice(settled_ids)
    new_id = f"CL-{max(int(q[3:]) for q in rows) + 1}"
    fx = "FIXED 2026-12-18 (gate plant, CL-1223)"
    cases = {
        "P1": (_set_status(base, x, fx), (), True),
        "P2": (_set_status(base, x, f"{fx}. Residual: {z}"), (), True),
        "P3": (_set_status(base, x, f"{fx}. Residual: CL-9999999"), (), True),
        "P4": (_set_status(base, x, f"{fx}. ~~Residual: none~~"), (), True),
        "P5a": (_set_status(base, x, f"{fx}. Residual: see {y}"), (), True),
        "P5b": (_set_status(base, x, f"{fx}. Residual: TBD"), (), True),
        "T1": (_set_status(base, x, f"{fx}. Residual: none."), (), False),
        "T2a": (_set_status(base, x, f"{fx}. Residual: {y}"), (), False),
        "T2b": (_set_status(base, x, f"{fx}. Residual: {new_id}", _new_row_line(base, x, new_id)), (), False),
        "T3": (_set_status(base, z, _STRUCK_SPAN.sub("", rows[z].cell("Status")) + " (gate edit)"), (), False),
        "T4": (_set_status(base, x, "OPEN (gate edit)"), (), False),
        "T5": (_set_status(base, x, fx), (x,), False),
    }
    out = {"seed": seed, "x": x, "y": y, "z": z, "cases": {}, "ok": True}
    for name, (new, allow, must_refuse) in cases.items():
        lines = RS.regressions(base, new, allow=allow)
        refused = bool(_check_lines(lines)) if name == "T3" else x in _refused_rows(lines)
        ok = refused == must_refuse and (must_refuse or not _check_lines(lines))
        out["cases"][name] = {"ok": ok, "refused": refused, "lines": _check_lines(lines)[:2]}
        out["ok"] &= ok
    return out


def _base_module():
    src = subprocess.run(["git", "show", f"{R24['BASE_MODULE']}:adaptive_apex/governance/register_schema.py"],
                         cwd=str(ROOT), env=git_env.scrubbed(), capture_output=True, check=True).stdout.decode("utf-8")
    mod = types.ModuleType("register_schema_base")
    exec(compile(src, "register_schema_base", "exec"), mod.__dict__)
    return mod


def replay(seed: int) -> dict:
    base_mod = _base_module()
    by_commit: dict = {}
    for ln in SETTLINGS.read_text(encoding="utf-8").splitlines():
        p = ln.split("\t")
        if len(p) >= 4 and p[2].startswith("CL-"):
            by_commit.setdefault(p[1], set()).add(p[2])
    full = {}
    for ln in _git("log", "--first-parent", "--since=2026-11-01", "--format=%H %P", "--", REG).splitlines():
        parts = ln.split()
        if len(parts) >= 2:
            full[parts[0]] = parts[1]
    res = {"commits": len(by_commit), "transitions": sum(len(v) for v in by_commit.values()),
           "Ra_missed": [], "Ra_extra": [], "Ra_exempt": 0, "Rb_refused": [], "Rd_diff": [], "Rc_refused": [],
           "Rc_n": 0}
    short_to_full = {k[:8]: k for k in full}
    for short, rows_set in sorted(by_commit.items()):
        c = short_to_full[short]
        ptxt, ctxt = _show(full[c]), _show(c)
        crow = _rows(ctxt)
        exempt = {q for q in rows_set if _DECL.search(_STRUCK_SPAN.sub("", crow[q].cell("Status")))}
        res["Ra_exempt"] += len(exempt)
        lines = RS.regressions(ptxt, ctxt)
        got = _refused_rows(lines)
        res["Ra_missed"] += [f"{short}:{q}" for q in sorted(rows_set - exempt - got)]
        res["Ra_extra"] += [f"{short}:{q}" for q in sorted(got - (rows_set - exempt))]
        if [ln for ln in lines if CHECK not in ln] != base_mod.regressions(ptxt, ctxt):
            res["Rd_diff"].append(short)
        declared = ctxt
        for q in sorted(rows_set):
            declared = _set_status(declared, q, crow[q].cell("Status") + " Residual: none")
        res["Rb_refused"] += [f"{short}:{q}" for q in sorted(_refused_rows(RS.regressions(ptxt, declared)))]
    others = sorted(c for c in full if c[:8] not in by_commit)
    for c in random.Random(seed).sample(others, min(R24["R_C_N"], len(others))):
        ptxt, ctxt = _show(full[c]), _show(c)
        lines = RS.regressions(ptxt, ctxt)
        res["Rc_n"] += 1
        res["Rc_refused"] += [f"{c[:8]}:{ln[:120]}" for ln in _check_lines(lines)]
        if [ln for ln in lines if CHECK not in ln] != base_mod.regressions(ptxt, ctxt):
            res["Rd_diff"].append(c[:8])
    res["ok"] = not (res["Ra_missed"] or res["Ra_extra"] or res["Rb_refused"] or res["Rc_refused"] or res["Rd_diff"])
    for k in ("Ra_missed", "Ra_extra", "Rb_refused", "Rc_refused", "Rd_diff"):
        res[k + "_n"] = len(res[k])
        res[k] = res[k][:10]
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--fresh", type=int)
    ap.add_argument("--no-replay", action="store_true")
    a = ap.parse_args()
    utf8_stdio()
    if a.fresh is not None and a.fresh in R24["seeds"]["fixed"]:
        print(f"--fresh {a.fresh} is a fixed seed; a fresh seed must differ", file=sys.stderr)
        return 2
    seeds = a.seed or list(R24["seeds"]["fixed"]) + ([a.fresh] if a.fresh is not None else [])
    base = _show(R24["VAULT_BASE"])
    out = {"R24": {k: R24[k] for k in ("PREREG", "LABELS", "VAULT_BASE", "BASE_MODULE")}, "seeds": [],
           "fresh": a.fresh}
    for s in seeds:
        out["seeds"].append(plants(s, base))
    if not a.no_replay:
        out["replay"] = replay(seeds[0])
    ok = all(s["ok"] for s in out["seeds"]) and (a.no_replay or out["replay"]["ok"])
    out["verdict"] = "GREEN" if ok else "RED"
    print(json.dumps(out, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
