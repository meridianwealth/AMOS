"""K17 MEMBERSHIP — which fault rows may hold the external protocol reference's class (F27 / CL-834).

K17 is the class of the rows `config/protocol_reference.yaml`'s items name under `faults:`, and
`tests/test_protocol_lens.py` `test_k17_is_a_class_twinned_and_the_nine_reference_rows_moved_to_it` pins exactly
that. The fault door checks it at intake (`fault_intake.validate`, `check_k17_issued`); its replay gate checks it
too, and a script may not import the door (HC-39d), so the one reader lives here.

Pure apart from reading the reference file; no clock.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parents[2]
K17 = "K17"
PROTOCOL_REFERENCE_REL = "config/protocol_reference.yaml"


def k17_named(repo: Path = REPO) -> set:
    """The fault rows the reference's items name under `faults:` - the only rows K17 may hold. Unreadable reads
    as none, so K17 is refused (fail-safe)."""
    try:
        import yaml
        with open(Path(repo) / PROTOCOL_REFERENCE_REL, encoding="utf-8") as fh:
            ref = yaml.safe_load(fh.read())
        return {str(f) for it in (ref or {}).get("items") or () for f in (it.get("faults") or ())}
    except Exception:                                   # noqa: BLE001 - fail-safe: no K17 admitted
        return set()


def k17_admitted(klass: str, cl_id: Optional[str], repo: Path = REPO, named: Optional[set] = None) -> bool:
    """True unless `klass` is K17 and the reference does not name `cl_id`."""
    if (klass or "").strip() != K17:
        return True
    return (cl_id or "") in (named if named is not None else k17_named(repo))


def k17_words(cl_id: Optional[str]) -> str:
    return (f"K17 is the external protocol reference's class, held by the rows {PROTOCOL_REFERENCE_REL}'s "
            f"`faults:` mapping names, and it does not name {cl_id or 'this new row'} "
            "(tests/test_protocol_lens.py pins it). Log it K00:design, or another class; move it to K17 "
            "only in the commit that adds it to the reference's mapping (CL-834)")
