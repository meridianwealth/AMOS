import json
import os
import time
from typing import Any, Dict


STATE_PATH = os.path.join("data", "state.json")


def load_state(path: str = STATE_PATH) -> Dict[str, Any]:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(
    state: Dict[str, Any],
    path: str = STATE_PATH,
    retries: int = 5,
    delay: float = 0.2,
) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = f"{path}.tmp"

    last_err: Exception | None = None

    for attempt in range(retries):
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, sort_keys=True)
                f.flush()
                os.fsync(f.fileno())

            os.replace(tmp_path, path)
            return

        except PermissionError as e:
            last_err = e
            time.sleep(delay * (attempt + 1))

        except Exception as e:
            last_err = e
            break

        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    if last_err is not None:
        raise last_err
    raise RuntimeError(f"Failed to save state to {path}")