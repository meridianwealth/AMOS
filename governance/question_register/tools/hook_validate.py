#!/usr/bin/env python3
"""PostToolUse hook: validate answer files whenever the agent writes one.
Exit 2 feeds validation errors back to the agent so it must fix them."""
import json, subprocess, sys
from pathlib import Path
try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)
p = str(data.get("tool_input", {}).get("file_path", "")).replace("\\", "/")
if "question_register/answers/" in p and p.endswith(".jsonl"):
    validator = Path(__file__).resolve().parent / "validate_answers.py"
    r = subprocess.run([sys.executable, str(validator), p], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout + r.stderr, file=sys.stderr)
        sys.exit(2)
sys.exit(0)
