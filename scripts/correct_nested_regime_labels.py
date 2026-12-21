"""Label the `-NESTED` trials written without a regime label, from their own judged rows (F06 / CL-1479).

    py -3.14 scripts/correct_nested_regime_labels.py --root PATH --corrected-on DATE          # dry run
    py -3.14 scripts/correct_nested_regime_labels.py --root PATH --corrected-on DATE --write  # append

The derivation and its refusals are `adaptive_apex/research/nested_label_correction.py`'s;
this script only reads the stores under `--root` and, with `--write`, appends one
`CORRECTED` row per derivable trial to `<root>/data/trials/kc4_pool.jsonl` through
`trial_registry.correct_slot`. Without `--write` it writes NOTHING. Re-running is safe:
a trial labelled already is skipped, never overwritten. `--corrected-on` is the day
written on each correction (no clock is read, S8).

Prints one JSON object: the counts, every refusal with its reason, and the first few
derivations.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.research import nested_label_correction as nlc  # noqa: E402

POOL_REL = "data/trials/kc4_pool.jsonl"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", required=True,
                    help="the repository root whose data/ holds the stores")
    ap.add_argument("--corrected-on", required=True,
                    help="the day written on each correction, YYYY-MM-DD")
    ap.add_argument("--write", action="store_true",
                    help="append the corrections; without it nothing is written")
    a = ap.parse_args(argv)
    root = Path(a.root)
    pool = root / POOL_REL
    if not pool.exists():
        print(json.dumps({"error": f"no pool at {pool}"}))
        return 2
    if a.write:
        out = nlc.apply(pool, root, corrected_on=a.corrected_on)
        print(json.dumps({"mode": "write", "written": len(out["written"]),
                          "skipped": out["skipped"], "refused": out["refused"],
                          "trials": out["written"]}, indent=1))
        return 0
    derived, refused = nlc.plan(pool, root)
    print(json.dumps({"mode": "dry-run", "derivable": len(derived),
                      "refused": [list(r) for r in refused],
                      "sample": [{"trial_id": d.trial_id, "label": d.label,
                                  "source": d.source} for d in derived[:5]]},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
