from __future__ import annotations

import yaml
from pathlib import Path


def load_config(path: str = "config/system.yaml") -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(p, "r") as f:
        return yaml.safe_load(f)