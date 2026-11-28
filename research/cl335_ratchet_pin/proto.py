"""CL-335 break test of option E (prototype, not landed): the ratchet reads the
vault AT A PINNED COMMIT through git, so its verdict is a function of the repo
commit alone. Compared on the same worlds with the status quo (the live vault
working copy, `build_index()`).

Run from the repo root: py -3.14 <this> [--live]. Writes nothing outside a
temp folder it removes. research/R-CL335-ratchet-vault-pin.md section 5.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, ".")
from adaptive_apex.governance import id_registry as IR


def build_index_at(vault: Path, commit: str):
    """Option E's reader: every declared site's register as committed at
    `commit`, parsed by the same functions `build_index` uses."""
    out = []
    for site in IR.ISSUANCE_SITES:
        rel = "/".join(IR.BUILD_DIR + (site.register,))
        r = subprocess.run(["git", "-C", str(vault), "show", f"{commit}:{rel}"],
                           capture_output=True)
        if r.returncode != 0:
            raise IR.RegisterShapeChanged(
                f"{rel} is not readable at vault commit {commit!r}: "
                f"{r.stderr.decode(errors='replace').strip()[:120]}")
        text = r.stdout.decode("utf-8", errors="replace")
        out.extend(IR._parse_table_site(text, site) if site.kind == "table"
                   else IR._parse_heading_site(text, site))
    return IR.Index(tuple(out))


def undisposed(index, disposition):
    return sorted(i.local for i in index.issuances
                  if i.prefix == "CL" and i.is_active and i.local not in disposition)


def verdicts(index, disposition, literal):
    n = len(undisposed(index, disposition))
    planted = dict(disposition); planted.pop("37", None)
    n_pl = len(undisposed(index, planted))
    return {"n": n, "shrink": n <= literal, "planted": n_pl == literal + 1}


def _git(v, *a):
    subprocess.run(["git", "-C", str(v), *a], check=True, capture_output=True)


def planted_world(tmp: Path):
    """A real git vault: the live register as committed, plus one planted
    door row we can add uncommitted or committed."""
    real = Path(os.path.expanduser("~/Documents/AMOS-vault"))
    v = tmp / "vault"
    for site in IR.ISSUANCE_SITES:
        rel = Path(*IR.BUILD_DIR, site.register)
        (v / rel).parent.mkdir(parents=True, exist_ok=True)
        blob = subprocess.run(["git", "-C", str(real), "show", f"HEAD:{rel.as_posix()}"],
                              capture_output=True, check=True).stdout
        (v / rel).write_bytes(blob)
    _git(v, "init", "-q"); _git(v, "add", "-A")
    _git(v, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "pin")
    pin = subprocess.run(["git", "-C", str(v), "rev-parse", "HEAD"], capture_output=True,
                         text=True, check=True).stdout.strip()
    return v, pin


def add_door_row(v: Path, cl: int):
    p = v / "05-build" / "open-items.md"
    t = p.read_text(encoding="utf-8")
    src = [l for l in t.split("\n") if l.startswith("| **CL-336** |")][0]
    row = src.replace("| **CL-336** |", f"| **CL-{cl}** |", 1)
    t = t.replace(src, src + "\n" + row, 1)
    p.write_text(t, encoding="utf-8")


def main():
    disp = dict(IR.CL_DISPOSITION)
    tmp = Path(tempfile.mkdtemp(prefix="p335_"))
    res = {}
    try:
        v, pin = planted_world(tmp)
        lit = len(undisposed(IR.build_index(v), disp))       # the literal, measured at the pin
        base_live, base_e = verdicts(IR.build_index(v), disp, lit), verdicts(build_index_at(v, pin), disp, lit)
        res["P0_measured_at_pin"] = {"live": base_live, "E": base_e}
        # P1: a peer's door row on the vault WORKING COPY, uncommitted
        add_door_row(v, 990)
        res["P1_uncommitted_peer_row"] = {"live": verdicts(IR.build_index(v), disp, lit),
                                          "E": verdicts(build_index_at(v, pin), disp, lit)}
        # P5 (the gap): the same row COMMITTED after the pin
        _git(v, "add", "-A"); _git(v, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "row")
        res["P5_row_committed_after_pin"] = {"E": verdicts(build_index_at(v, pin), disp, lit),
                                             "E_at_new_head": verdicts(build_index_at(v, "HEAD"), disp, lit)}
        # P2: a fold undone - a disposition for an id present at the pin removed
        some = next(k for k in sorted(disp) if k in set(i.local for i in build_index_at(v, pin).issuances if i.prefix == "CL" and i.is_active))
        undone = dict(disp); undone.pop(some)
        res["P2_fold_undone"] = {"E": verdicts(build_index_at(v, pin), undone, lit), "removed": some}
        # P4: a disposition ADDED for an id open at the pin, literal not lowered
        open_ids = undisposed(build_index_at(v, pin), disp)
        added = dict(disp); added[open_ids[0]] = "CR-PLANTED"
        res["P4_literal_left_stale_high"] = {"E": verdicts(build_index_at(v, pin), added, lit), "added": open_ids[0]}
        # P3: a pin the vault does not have
        try:
            build_index_at(v, "0" * 40); res["P3_unknown_pin"] = "READ (wrong)"
        except IR.RegisterShapeChanged as e:
            res["P3_unknown_pin"] = "REFUSED: " + str(e)[:100]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if "--live" in sys.argv:
        real = Path(os.path.expanduser("~/Documents/AMOS-vault"))
        vh = subprocess.run(["git", "-C", str(real), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        import importlib.util
        spec = importlib.util.spec_from_file_location("t1r", "tests/test_one_register.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        lit = m.UNFOLDED_CL_BASELINE
        res["LIVE"] = {"repo_literal": lit, "vault_head": vh,
                       "status_quo_working_copy": verdicts(IR.build_index(), disp, lit),
                       "E_pinned_vault_head": verdicts(build_index_at(real, vh), disp, lit)}
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
