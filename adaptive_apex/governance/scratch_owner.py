"""The scratch owner record, READ ONLY (F140 / CL-731, 2026-11-16, session A9).

`scratch.make_root` writes `OWNER_FILE` into each root it makes; this module only names the file and reads it.
It is split out of `scratch.py` so a standing loop that only READS ownership (the alerts loop's disk page,
through `estate_census`) does not carry `scratch`'s writers into its closure, which `tests/test_f98_store_writes.py`
reads as the loop rewriting a store in place. `scratch` re-exports both names unchanged."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

#: The owner record inside each root.
OWNER_FILE = ".scratch-owner.json"


def owner(root) -> Optional[dict]:
    try:
        rec = json.loads((Path(root) / OWNER_FILE).read_text(encoding="utf-8"))
        return rec if isinstance(rec, dict) else None
    except (OSError, ValueError):
        return None
