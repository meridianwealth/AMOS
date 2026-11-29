"""Extract the section numbers ARCH-06 actually defines, into an artifact.

    python scripts/extract_arch_sections.py --vault <path> [--emit]

Open item raised by MILESTONE_LEDGER.md addendum 33: a reference to
"§46.5 §1.4" was written, cited from itself through four documents, and reached  [CITATION-QUOTE]
a RATIFIED amendment. No such clause exists. The real rule was §46.3, and it
forbids what the phantom one was cited to permit.

**The output is a manifest, not code**, written to `artifacts/` for the same
reason the milestone dependency map is: `01-architecture/` is vault reference,
and a second copy of it inside the package would drift.

Sections are recognised two ways, because ARCH-06 uses two conventions:
  * **top-level** from the filename — `S46-probability-...md` defines §46
  * **sub-sections** from body headings — `46.5 PASS CRITERIA` defines §46.5
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

OUT_PATH = REPO_ROOT / "artifacts" / "gate" / "arch_sections.json"
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402
DEFAULT_VAULT = vault_root()            # F100: the one resolver

FILE_SECTION = re.compile(r"^S(\d{1,2})[-_]")
BODY_SECTION = re.compile(r"^(\d{1,2}(?:\.\d{1,2})+)\s+[A-Z]")


def extract(arch_dir: Path) -> dict:
    top, sub = set(), set()
    files = sorted(glob.glob(str(arch_dir / "*.md")))
    for path in files:
        name = os.path.basename(path)
        m = FILE_SECTION.match(name)
        if m:
            top.add(str(int(m.group(1))))
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        for line in text.split("\n"):
            b = BODY_SECTION.match(line.strip())
            if b:
                sub.add(b.group(1))
                top.add(b.group(1).split(".")[0])
    return {"top_level": sorted(top, key=int),
            "sub_sections": sorted(sub, key=lambda s: [int(x)
                                                       for x in s.split(".")]),
            "source_files": len(files)}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    ap.add_argument("--emit", action="store_true")
    args = ap.parse_args()

    arch = args.vault / "01-architecture"
    if not arch.is_dir():
        print(f"architecture not found at {arch} — pass --vault")
        return 2

    data = extract(arch)
    print(f"files          : {data['source_files']}")
    print(f"top-level      : {len(data['top_level'])}  "
          f"{', '.join('§' + s for s in data['top_level'][:14])}...")
    print(f"sub-sections   : {len(data['sub_sections'])}  "
          f"{', '.join('§' + s for s in data['sub_sections'])}")

    if not args.emit:
        print("\nreport only — pass --emit to write the manifest")
        return 0

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, indent=2, sort_keys=True),
                        encoding="utf-8")
    print(f"\nwrote {OUT_PATH.relative_to(REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
