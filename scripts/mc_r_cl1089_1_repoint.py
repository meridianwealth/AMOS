"""Gate for R-CL1089-1 (F203 / CL-1089, session A2): may mc_cl406's I4 and mc_cl413's S7 be re-pointed to CL-1047's
verified row tokens? Pre-registered in `research/R-CL1089-1-gate-repoint-cl1047.md` section 5 (commit aedf72fa) BEFORE
this file existed. It reads both gates' frozen inputs through their OWN functions, changes neither gate, prints to
stdout and writes nothing.

    py -3.14 scripts/mc_r_cl1089_1_repoint.py
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import mc_cl406_adopt_negation as G406                     # noqa: E402
import mc_cl413_partial_scope as G413                      # noqa: E402
from adaptive_apex.governance import adopt_authority as D1  # noqa: E402
from adaptive_apex.governance import ruling_record as RR    # noqa: E402

R24 = {
    "red": ["K2: one unverified token gained under the re-pointed I4 reads RED"],
    "green": ["K1: the shipped ledger delta equals the re-pointed RATIFIED_DELTA exactly",
              "K3: every listed token is a ruling of his at its addendum", "K4: S7's adopt delta equals S6's sitting delta"],
    "same_path": "G406.arm_ledger() and G413.run()",
    "seeds": {"fixed": [1089], "fresh": "none"},
}
TOKENS53 = ["CL-01", "CL-02", "CL-03", "CL-105", "CL-131", "CL-140", "CL-143", "CL-244", "CL-253", "CL-254", "CL-26",
            "CL-265", "CL-266", "CL-267", "CL-268", "CL-270", "CL-273", "CL-279", "CL-282", "CL-284", "CL-298",
            "CL-301", "CL-308", "CL-310", "CL-314", "CL-317", "CL-318", "CL-320", "CL-322", "CL-326", "CL-328",
            "CL-330", "CL-334", "CL-335", "CL-341", "CL-342", "CL-343", "CL-346", "CL-347", "CL-364", "CL-367",
            "CL-368", "CL-380", "CL-381", "CL-382", "CL-384", "CL-398", "CL-402", "CL-403", "CL-45", "CL-51",
            "CL-65", "CL-72"]
ADDENDA61 = [619, 620, 621, 622, 623, 624, 633, 642, 643, 718, 723, 724, 728, 729, 734, 737, 751, 759, 765, 767,
             768, 779, 783, 792, 799, 807, 808, 809, 810, 813, 814, 815, 816, 819, 820, 821, 822, 830, 831, 834, 837,
             838, 839, 841, 845, 851, 852, 854, 863, 864, 868, 870, 873, 874, 876, 882, 884, 886, 914, 920, 922]
REPOINTED = {"ids_only_D0": [], "ids_only_D1": sorted(["R-CL-15", "R-ECON-1"] + TOKENS53), "ids_moved": [],
             "addenda_changed": ADDENDA61}


def delta(leg: dict) -> dict:
    return {k: sorted(leg[k]) for k in REPOINTED}


class Mutant:
    """The shipped module with ONE unverified token gained in `ruled_index`."""
    def __init__(self, mod):
        self._mod, self._INDEX_CACHE = mod, {}

    def ruled_index(self, text):
        b, by_id, by_add = self._mod.ruled_index(text)
        by_id = dict(by_id)
        any_r = next(iter(by_id.values()))
        by_id["CL-99999"] = type(any_r)(*[getattr(any_r, f) for f in any_r.__dataclass_fields__]) \
            if hasattr(any_r, "__dataclass_fields__") else any_r
        return b, by_id, by_add


def main() -> int:
    D0 = G406.load_head()
    leg = G406.arm_ledger(D0, D1)
    k1 = delta(leg) == {k: sorted(v) for k, v in REPOINTED.items()}
    print("K1 delta:", {k: (len(v) if isinstance(v, list) else v) for k, v in delta(leg).items()}, k1)
    k2 = delta(G406.arm_ledger(D0, Mutant(D1))) != {k: sorted(v) for k, v in REPOINTED.items()}
    print("K2 mutant (CL-99999) differs from the re-pointed delta:", k2)

    import subprocess
    led = subprocess.run(["git", "show", f"{G406.PRE_FOLD}:MILESTONE_LEDGER.md"], cwd=str(REPO),
                         capture_output=True).stdout.decode("utf-8", errors="replace")
    D1._INDEX_CACHE.clear()
    _b, by_id, _a = D1.ruled_index(led)
    rr = RR.ruled_rows(led)
    bad = [t for t in TOKENS53 if t != "CL-314" and not (t in rr and t in by_id and rr[t].addendum == by_id[t].addendum)]
    seg314 = by_id["CL-314"].segment if "CL-314" in by_id else ""
    k3 = not bad and "CL-314" in by_id and by_id["CL-314"].addendum == 792 and "okay fix accepted" in seg314
    print("K3 tokens verified:", k3, "unverified:", bad)

    res = G413.run([1089], 20)
    text = G413.git_show(f"{G413.PRE_FOLD}:MILESTONE_LEDGER.md")
    with G413.arm("OLD"):
        old_adopt, _old_add = G413.adopt_index(text)
    want_r = sorted({i for (_n, i) in G413.LABELS if i.startswith("R-")} - set(old_adopt))
    ad, sit = res["adopt"], res["sitting"]
    k4 = (sorted(ad["gained_ids"]) == sorted(set(want_r) | set(sit["gained"]))
          and sorted(ad["changed_ids"]) == sorted(sit["moved"])
          and sorted(ad["gained_addenda"]) == [619, 620, 622, 623, 820]
          and sit["gained"] == ["CL-02", "CL-03", "CL-26"] and sit["moved"] == ["CL-335"])
    print("K4 S7 bound to S6:", k4, "| adopt gained", ad["gained_ids"], "changed", ad["changed_ids"],
          "addenda", ad["gained_addenda"], "| sitting gained", sit["gained"], "moved", sit["moved"], "| want_r", want_r)
    ok = k1 and k2 and k3 and k4
    print("GREEN: re-point A holds and still kills a wrong gain" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
