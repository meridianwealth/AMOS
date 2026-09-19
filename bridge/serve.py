#!/usr/bin/env python3
"""bridge/serve.py — the one HTTP surface. Stdlib only, local only.

Serves (127.0.0.1:8787, charter law 7 — no external calls, no telemetry):
  GET  /            -> ui/apex_v107.html
  GET  /<static>    -> files under ui/ (path-traversal refused)
  GET  /vault/<note>-> a vault note, verbatim, read-only (CR-029, 2026-09-18)
  GET  /l.json      -> state/L.json (404 while absent; the UI then keeps its
                       embedded fixture and Settings->Posture says so)
  POST /input       -> validate against contract/inputs.schema.json, append
                       one line to state/inputs.jsonl (append-only, law 6),
                       reply {id, state:"queued", client_id}. The id WRITTEN
                       is the bridge's (inp-NNNN from the ledger's own row
                       count, under a lock) — CR-032 (2026-09-19, A12/B-073):
                       the page's minted id was derived from the receipt
                       CHAIN's count, a different register.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from check_contract import _validate  # noqa: E402  — the same stdlib validator

UI_DIR = os.path.join(ROOT, "ui")
UI_INDEX = "apex_v107.html"
STATE_DIR = os.environ.get("APEX_STATE_DIR",
                           os.path.join(ROOT, "state"))
#: APEX_STATE_DIR: verification gates point the bridge at a FROZEN copy
#: of state/ so a mid-run emit cannot race the assertions (CR-022).
L_PATH = os.path.join(STATE_DIR, "L.json")
INPUTS_SCHEMA = os.path.join(ROOT, "contract", "inputs.schema.json")
INPUTS_LEDGER = os.path.join(STATE_DIR, "inputs.jsonl")
#: CR-029 (signed 2026-09-18): the governance vault, READ ONLY. Served under
#: GET /vault/<note>.md so the constitution page can show a section body
#: verbatim; nothing here writes it. Local-only binding scopes who can read.
VAULT_ROOT = os.environ.get("APEX_VAULT_ROOT",
                            os.path.join(os.path.expanduser("~"),
                                         "Documents", "AMOS-vault"))

BIND = ("127.0.0.1", int(os.environ.get("APEX_BRIDGE_PORT", "8787")))

#: CR-032: id assignment reads the ledger's row count and appends under ONE
#: lock, so two concurrent signatures (ThreadingHTTPServer) never share an
#: id. The count is the ledger's non-empty lines; a torn tail refuses first.
_LEDGER_LOCK = threading.Lock()


def assign_input_id(n_rows: int) -> str:
    """inp-NNNN, four digits, from the ledger's own row count (design
    receipt_schema: id "inp-xxxx")."""
    return "inp-%04d" % (n_rows + 1)

#: Test hooks (Session PW / CR-022, PROPOSED): POST /__shutdown stops the
#: server — ONLY when APEX_TEST_HOOKS=1 in the environment, so the drill
#: can kill its own bridge instance; a production bridge never carries the
#: endpoint. Local-only binding already scopes who can reach it.
TEST_HOOKS = os.environ.get("APEX_TEST_HOOKS") == "1"

MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript",
        ".css": "text/css", ".json": "application/json",
        ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon"}


class Bridge(BaseHTTPRequestHandler):
    server_version = "ApexBridge/1"

    def log_message(self, fmt, *args):  # quiet: no telemetry, minimal stdout
        sys.stdout.write("%s %s\n" % (self.command, self.path))

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj).encode("utf-8"), "application/json")

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/l.json":
            if not os.path.exists(L_PATH):
                self._json(404, {"error": "state/L.json not emitted yet"})
                return
            self._send(200, open(L_PATH, "rb").read(), "application/json")
            return
        if path.startswith("/vault/"):
            # CR-029: read-only body route. .md under the vault root only;
            # traversal refused; never a write.
            from urllib.parse import unquote
            rel = unquote(path[len("/vault/"):])
            root = os.path.realpath(VAULT_ROOT)
            full = os.path.realpath(os.path.join(root, rel))
            if not full.startswith(root + os.sep) or not full.endswith(".md"):
                self._json(403, {"error": "outside the vault, or not a note"})
                return
            if not os.path.isfile(full):
                self._json(404, {"error": "note not found"})
                return
            self._send(200, open(full, "rb").read(),
                       "text/markdown; charset=utf-8")
            return
        if path == "/page-keys.json":
            pk = os.path.join(STATE_DIR, "page_keys.json")
            if not os.path.exists(pk):
                self._json(404, {"error": "run scripts/liveness_map.py "
                                          "--emit-map first"})
                return
            self._send(200, open(pk, "rb").read(), "application/json")
            return
        if path == "/liveness_overlay.js":
            ov = os.path.join(ROOT, "bridge", "liveness_overlay.js")
            self._send(200, open(ov, "rb").read(), "text/javascript")
            return
        if path in ("/", ""):
            # Serve the oracle DECORATED at response time — the ui/ file on
            # disk stays byte-identical (the design side's artifact; the
            # sweep and extractor read the pristine file). The overlay dot
            # derives page liveness from /l.json — emitted fields only.
            html = open(os.path.join(UI_DIR, UI_INDEX), "rb").read()
            tag = b'<script src="/liveness_overlay.js"></script>'
            if b"</body>" in html:
                html = html.replace(b"</body>", tag + b"</body>", 1)
            else:
                html += tag
            self._send(200, html, "text/html; charset=utf-8")
            return
        rel = path.lstrip("/")
        full = os.path.realpath(os.path.join(UI_DIR, rel))
        if not full.startswith(os.path.realpath(UI_DIR) + os.sep) \
                and full != os.path.realpath(os.path.join(UI_DIR, UI_INDEX)):
            self._json(403, {"error": "outside ui/"})
            return
        if not os.path.isfile(full):
            self._json(404, {"error": "not found"})
            return
        ext = os.path.splitext(full)[1].lower()
        self._send(200, open(full, "rb").read(),
                   MIME.get(ext, "application/octet-stream"))

    def do_POST(self) -> None:
        if TEST_HOOKS and self.path.split("?", 1)[0] == "/__shutdown":
            self._json(200, {"state": "shutting down (test hook)"})
            import threading
            threading.Thread(target=self.server.shutdown,
                             daemon=True).start()
            return
        if self.path.split("?", 1)[0] != "/input":
            self._json(404, {"error": "POST /input only"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            record = json.loads(self.rfile.read(length))
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"error": "body is not valid JSON"})
            return
        schema = json.load(open(INPUTS_SCHEMA, encoding="utf-8"))
        problems = _validate(record, schema, "input")
        if problems:
            self._json(422, {"error": "input record refused",
                             "problems": problems[:10]})
            return
        os.makedirs(STATE_DIR, exist_ok=True)
        client_id = record.get("id")
        with _LEDGER_LOCK:
            # MX-07 integrity scan on the ledger before it grows (owed
            # finding, adversarial replay 2026-09-15): a torn or non-JSON
            # tail line is DISCLOSED and the append refused — appending
            # after garbage would bury the tamper under fresh rows. Repair
            # is an operator act; the bridge never rewrites the ledger.
            tail = []
            try:
                with open(INPUTS_LEDGER, encoding="utf-8") as fh:
                    tail = [l for l in fh.read().split("\n") if l != ""]
                if tail:
                    json.loads(tail[-1])
            except FileNotFoundError:
                pass
            except (json.JSONDecodeError, OSError):
                self._json(503, {"error": "INTEGRITY: inputs ledger tail "
                                          "does not parse — append refused, "
                                          "operator repair required"})
                return
            # CR-032: the ledger's id, not the page's. Assigned under the
            # same lock as the append so concurrent POSTs stay distinct.
            record["id"] = assign_input_id(len(tail))
            with open(INPUTS_LEDGER, "a", encoding="utf-8",
                      newline="\n") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._json(200, {"id": record["id"], "state": "queued",
                         "client_id": client_id})


def main() -> None:
    if not os.path.exists(INPUTS_SCHEMA):
        sys.exit("FAIL: contract/inputs.schema.json missing — run "
                 "scripts/extract_contract.py first")
    httpd = ThreadingHTTPServer(BIND, Bridge)
    print(f"bridge on http://{BIND[0]}:{BIND[1]} — ui/ + /l.json + /input "
          f"(started {time.strftime('%H:%M:%S')})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
