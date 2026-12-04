"""Gate for R-CL995-1 (F35 / CL-995, session A2): may the CL-132 gate excuse a labelled row the shipped reader asks
as a REPAIR? RUN 2: pre-registered in `research/R-CL995-1-misshaped-at-pin.md` section 7 (commit 9419a383) BEFORE
this file existed; run 1 (`scripts/mc_r_cl995_1_misshape_excusal.py`) is kept unamended. A'' uses a GFM table-grammar
oracle written here.

Scorers S (today's `score`), A (naive: excuse every row the reader names misshaped) and A' (excuse only a row the
gate's OWN split finds misshaped AND the reader's `UNREADABLE-fault-log` item names), over the SHIPPED reader and
two mutants (M1 `name_everything`, M2 `misshape_silently`), on each label set's PINNED inputs. Deterministic: no
seed, the inputs are the two pinned sets. Reads the vault's git and the ledger; prints to stdout; writes nothing.

    py -3.14 scripts/mc_r_cl995_1_run2.py
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import mc_cl132_sitting_route as G                       # noqa: E402
from adaptive_apex.alerts import rulings as RL           # noqa: E402

R24 = {
    "red": ["G2: M1 name_everything under A' hides rows on both sets",
            "G3: M2 misshape_silently under A' hides LS1:CL-76",
            "G4: the shipped reader under S hides exactly LS1:CL-76 (today's RED)"],
    "green": ["G1: the shipped reader under A' hides nothing and lists exactly CL-15, CL-76, CL-77 on LS1; LS2 as S"],
    "same_path": "score_set()",
    "seeds": {"fixed": [995], "fresh": "none: nothing is sampled (declared, unused)"},
}
UNREADABLE = "UNREADABLE-fault-log"
WIDTH = 10


PIPE = re.compile("(?<!" + re.escape(chr(92)) + ")" + re.escape("|"))     # a pipe not escaped by a backslash (GFM)


def raw_rows(vault: str) -> list:
    return [ln for ln in (Path(vault) / "05-build" / "open-items.md").read_text(encoding="utf-8").splitlines()
            if ln.startswith("| **CL-")]


def gate_misshaped(vault: str) -> set:
    """The gate's OWN reading (run 2): a row whose cells, split by the GFM table grammar, are not the header's 10."""
    return {ln.split("|")[1].strip(" *") for ln in raw_rows(vault)
            if len(PIPE.split(ln.strip().strip("|"))) != WIDTH}


def reader_items(name: str, vault: str, repo: str) -> list:
    items = RL._fault_log_items(vault, {}, repo)
    if name == "SHIPPED":
        return items
    if name == "M1":
        ids = [ln.split("|")[1].strip(" *") for ln in raw_rows(vault)]
        return [RL.Item(id=UNREADABLE, source="fault_log", title="all", waits_on="repair the rows: "
                        + ", ".join(ids), tier=9)]
    if name == "M2":
        return [i for i in items if i.id != UNREADABLE]
    raise ValueError(name)


def score_set(pin: dict, reader: str, scorer: str) -> dict:
    items = reader_items(reader, pin["vault"], pin["repo"])
    queued = {i.id for i in items}
    named = set()
    for i in items:
        if i.id == UNREADABLE:
            named |= set(re.findall(r"\bCL-\d+\b", i.waits_on))
    own = gate_misshaped(pin["vault"])
    listed = set()
    for k in pin["truth"]:
        if scorer == "A" and k in named:
            listed.add(k)
        elif scorer == "A''" and k in named and k in own:
            listed.add(k)
    truth = {k: v for k, v in pin["truth"].items() if k not in listed}
    hidden = sorted(k for k, t in truth.items() if t == "queued" and k not in queued)
    asked = sorted(k for k, t in truth.items() if t != "queued" and k in queued)
    return {"n": len(truth), "hidden": hidden, "asked_wrongly": asked, "listed": sorted(listed)}


def main() -> int:
    pins = {p["id"]: p for p in G.pinned_sets(RL.DEFAULT_VAULT, str(REPO), Path(tempfile.mkdtemp(prefix="r995_")))}
    bad = [k for k, p in pins.items() if "unmeasured" in p]
    if bad:
        print("UNMEASURED:", {k: pins[k]["unmeasured"] for k in bad})
        return 1
    res = {(r, s, k): score_set(pins[k], r, s) for r in ("SHIPPED", "M1", "M2") for s in ("S", "A", "A''")
           for k in ("LS1", "LS2")}
    for key, v in res.items():
        print(*key, f"n={v['n']} hidden={v['hidden'][:6]}{'...' if len(v['hidden']) > 6 else ''} "
                    f"asked_wrongly={v['asked_wrongly'][:6]} listed={v['listed']}")
    g1 = (res[("SHIPPED", "A''", "LS1")]["hidden"] == [] and res[("SHIPPED", "A''", "LS1")]["asked_wrongly"] == []
          and res[("SHIPPED", "A''", "LS1")]["listed"] == ["CL-15", "CL-76", "CL-77"]
          and res[("SHIPPED", "A''", "LS2")] == res[("SHIPPED", "S", "LS2")])
    g2_break = res[("M1", "A", "LS1")]["hidden"] == []
    g2 = bool(res[("M1", "A''", "LS1")]["hidden"]) and bool(res[("M1", "A''", "LS2")]["hidden"]) and g2_break
    g3 = "CL-76" in res[("M2", "A''", "LS1")]["hidden"]
    g4 = res[("SHIPPED", "S", "LS1")]["hidden"] == ["CL-76"]
    print(f"G1 {g1}  G2 {g2} (naive A hides nothing under M1 on LS1: {g2_break})  G3 {g3}  G4 {g4}")
    ok = g1 and g2 and g3 and g4
    print("GREEN: A'' excuses only what the gate and the reader both read as a repair" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
