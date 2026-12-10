"""Fault ids issued to NOBODY — the one record, read by the door and by its readers.

Moved here from `adaptive_apex/governance/fault_intake.py` on 2026-12-10 (F27 / CL-1262, session A10), which
re-exports it unchanged (`fault_intake.WITHDRAWN_FAULT_IDS` still works). Why it moved: the external-findings
reader (`external_intake`) must read the withdrawn ids, and nothing under `adaptive_apex/` or `scripts/` may
import the door (HC-39d, `tests/test_fault_intake.py::test_nothing_unattended_can_call_the_door`). A withdrawal
is now entered HERE.

CNA Rules v4.0 §4.5.3.5 (*"CNAs MUST reject unused or unpublished CVE IDs"*): a withdrawn id stays withdrawn,
with its reason. Keys are BARE strings, as `CL_DISPOSITION`'s are.

CL-124..CL-127: the residue of the wave-1 id BLOCK scheme (addendum 614 — *"CL-128 and CL-129 were logged in the
id BLOCK the wave-1 sessions agreed (CL-125+ for -86 and -29) ... The block scheme was wrong"*). CL-128 and CL-129
were published before the scheme was abolished, so the four ids below them were issued to no row and cannot be
renumbered into. Verified 2026-10-07 by grep of both trees: CL-124 and CL-126/127 appear in no file; CL-125
appears only struck, in `research/R-F11-regime-modules.md`, re-pointed to the issued CL-123.
"""
from __future__ import annotations

from typing import Dict

WITHDRAWN_FAULT_IDS: Dict[str, str] = {
    "124": "wave-1 id block residue (addendum 614); never issued to a row",
    "125": "wave-1 id block residue (addendum 614); pre-agreed for a fault "
           "that was issued CL-123 instead (research/R-F11-regime-modules.md)",
    "126": "wave-1 id block residue (addendum 614); never issued to a row",
    "127": "wave-1 id block residue (addendum 614); never issued to a row",
    "1048": "WITHDRAWN 2026-12-03 (session A2 for A6, F203): a duplicate of CL-1047 "
            "(A2, F203), the same defect (the ruled-id reader takes an id out of "
            "addendum 1542's 'Not ruled' sentence), logged the same hour; never "
            "committed (amos-assistant's word)",
}
