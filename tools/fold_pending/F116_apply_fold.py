r"""F116 fold (2026-10-28, session adaptive-apex-oneclick-prod-7a): mark CL-405 FIXED on the vault fault log and
open register row L89 `CR-RECEIPT-CHAIN-WATCH` directly after L88.

    py -3.14 tools/fold_pending/F116_apply_fold.py <addendum N> [--in FILE] [--stdout] [--write]

`--in` reads another version of the register (the vault HEAD's, for a HEAD-plus-mine blob); `--stdout` prints the
built text instead of writing the vault. Proves every other line byte-identical and refuses on any mismatch (the
L09 rule); builds the whole text before the open and replaces durably (F52).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import register_shape as RS            # noqa: E402
from adaptive_apex.governance import ruling_record as RR             # noqa: E402
from adaptive_apex.governance.vault_path import vault_root           # noqa: E402

STATUS_COL = 9
ROW = "CL-405"
ITEM = ("A chain that stopped taking receipts told nobody; the posture word was not the refusal, "
        "so no rule could read it")


def new_row(n: int) -> str:
    return (
        "| L89 | DONE | CR-RECEIPT-CHAIN-WATCH | " + ITEM + " | engineering | "
        f"BUILT 2026-10-28 (addendum {n}). `adaptive_apex/reporting/receipts.py`: the anchor sync's decision extracted "
        "into a pure `_plan_anchor` (`_sync_anchor` executes it), `verify_bytes`, and `append_readiness`, which reads "
        "whether the next append would be refused and why (TAMPERED, TORN, BEHIND, DIVERGED, UNDECODABLE, LOCKED) "
        "and writes nothing; `adaptive_apex/alerts/rules.py` `receipt_chain` pages P1 while it refuses, keyed on the "
        "cause and the chain's bytes, naming the operator act, and the digest prints the chain's word daily; "
        "`tools/receipt_anchor.py` status prints the same reading. Research `research/R-CL405-receipt-chain-watch.md`. "
        "LEFTOVERS: - live only once a release carrying it is adopted — `LIMIT — adoption is Hussain's act (F109)` "
        "- the tester still discards the backfill's return — `LIMIT — the alert reads the chain itself` "
        "- tier P1, not P0 — `PROVISIONAL R-CL405-1` "
        "| nothing blocks it | 2 | governance | M14 | `tests/test_cl405_receipt_chain_watch.py` (17) | "
        "`scripts/mc_cl405_receipt_chain_watch.py` GREEN (4 seeds x 1,000 worlds, the real append as oracle: "
        "readiness 0 disagreements, the row's rule 953 on the fixed seeds; 5 of 5 plants RED, twin GREEN; "
        "pre-registration with two dated amendments; records under the gate's own name in artifacts) "
        f"| addendum {n} |")


def apply(text: str, n: int) -> str:
    if len(ITEM) > 120:
        raise SystemExit(f"Item is {len(ITEM)} chars, over ITEM_MAX_CHARS")
    lines = text.split("\n")
    out = list(lines)
    if any(l.startswith("| L89 ") for l in lines):
        raise SystemExit("an L89 row exists already — refusing")
    i, line = RR.find_row(text, ROW)
    c = RR.row_cells(line)
    if len(c) != 10:
        raise SystemExit(f"{ROW}: {len(c)} cells")
    if c[STATUS_COL].strip() != "OPEN |":
        raise SystemExit(f"{ROW}: Status cell is {c[STATUS_COL].strip()!r}, not 'OPEN |' — already marked? refusing")
    c[STATUS_COL] = (f"~~OPEN~~ FIXED 2026-10-28 (addendum {n}), folded onto L89 `CR-RECEIPT-CHAIN-WATCH`: "
                     f"`receipts.append_readiness` reads the append's own decision and `alerts/rules.py` "
                     f"`receipt_chain` pages P1 while it would refuse |")
    out[i] = " | ".join(c)
    j = [k for k, l in enumerate(out) if l.startswith("| L88 ")]
    if len(j) != 1:
        raise SystemExit(f"L88 found {len(j)} times — refusing")
    out.insert(j[0] + 1, new_row(n))
    built = "\n".join(out)
    # proof: every pre-existing line but CL-405's is byte-identical, in order
    rest_old = [l for k, l in enumerate(lines) if k != i]
    rest_new = [l for k, l in enumerate(out) if k not in (i if i < j[0] + 1 else i + 1, j[0] + 1)]
    assert rest_old == rest_new, "a line other than CL-405's changed"
    ca, cb = RR.row_cells(lines[i]), RR.row_cells(out[i if i < j[0] + 1 else i + 1])
    assert ca[:STATUS_COL] == cb[:STATUS_COL], "only CL-405's Status cell changes"
    rep = RS.diagnose(built)
    if rep.verdict != RS.SOUND:
        raise SystemExit(f"after the edit the register would be {rep.verdict}: {rep.cause}")
    return built


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("addendum", type=int)
    ap.add_argument("--in", dest="src")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    path = vault_root() / RR.OPEN_ITEMS_REL
    text = Path(a.src or path).read_bytes().decode("utf-8")
    built = apply(text, a.addendum)
    if a.stdout:
        sys.stdout.buffer.write(built.encode("utf-8"))
        return 0
    print(ROW, "->", RR.row_cells(RR.find_row(built, ROW)[1])[STATUS_COL][:120])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(str(path), built.encode("utf-8"))          # temp, flush, replace (F52)
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
