"""The release gate's suite runs with the NETWORK DENIED (CL-370, F22; R-CL244-12).

Found re-verifying the R-CL244-12 break test, 2026-10-23: base and candidate
ran in one environment by every fingerprint (interpreter, packages, data and
artifacts byte for byte), yet `tests/test_index_membership.py` read RED at
base and GREEN at candidate. It fetches a public web page, and the base side
got HTTP 429 Too Many Requests. The network is an input no fingerprint holds,
so a regression gate comparing two sides over it compares two worlds: in one
order a harmless reverse flip, in the other a false regression a same-run
retry under the same rate limit is likely to keep.

`install()` arms an audit hook (PEP 578) refusing every `socket.connect` to an
address that is not loopback, with `PermissionError`. A network-dependent test
then fails the SAME way on both sides and is in the blind spot, by name,
never a flip. Loopback stays open: tests that start a local server keep
working. Armed by the gate, never by the tree under test: `suite_compare`
writes this module's source as a pytest plugin and loads it with `-p` on both
sides, so an older base cannot lack it. An ordinary suite run is unchanged. An audit hook cannot be removed: arm it only
in a process that should never reach the network again.
"""
from __future__ import annotations

import ipaddress
import socket
import sys

ENV = "AMOS_SUITE_NO_NETWORK"
_armed = [False]


def _loopback(address) -> bool:
    if isinstance(address, (str, bytes)):          # an AF_UNIX path
        return True
    if not isinstance(address, tuple) or not address:
        return False
    host = address[0]
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    if host in ("localhost", ""):
        return True
    try:
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        try:
            return all(ipaddress.ip_address(ai[4][0]).is_loopback
                       for ai in socket.getaddrinfo(host, None))
        except OSError:
            return False


def _hook(event, args):
    if event in ("socket.connect", "socket.sendto") and len(args) >= 2:
        if not _loopback(args[1]):
            raise PermissionError(f"network denied in the release gate's suite ({ENV}): {args[1]!r}")
    elif event == "socket.getaddrinfo" and args:
        host = args[0]
        if isinstance(host, bytes):
            host = host.decode("ascii", "replace")
        if host not in (None, "", "localhost"):
            try:
                if not ipaddress.ip_address(str(host).split("%")[0]).is_loopback:
                    raise PermissionError(f"network denied in the release gate's suite ({ENV}): {host!r}")
            except ValueError:
                raise PermissionError(f"network denied in the release gate's suite ({ENV}): {host!r}")


def install() -> bool:
    """Arm the hook once per process. Returns True when armed by this call."""
    if _armed[0]:
        return False
    sys.addaudithook(_hook)
    _armed[0] = True
    return True
