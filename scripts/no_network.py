"""pytest plugin the gate loads: the offline suite must stay offline.

Any socket connection to a public address fails the run, even if the code
under test swallows the error. Loopback and private addresses are allowed, so
the test Postgres and the in-process test server keep working. Not applied to
`-m live` runs, which exist to reach the real sources.
"""

from __future__ import annotations

import ipaddress
import socket

_attempts: list[str] = []
_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex


def _is_public(sock: socket.socket, address) -> bool:
    if sock.family not in (socket.AF_INET, socket.AF_INET6):
        return False
    host = address[0] if isinstance(address, tuple) else str(address)
    if host == "localhost":
        return False
    try:
        ip = ipaddress.ip_address(host.split("%")[0])
    except ValueError:
        return True
    return not (ip.is_loopback or ip.is_private or ip.is_link_local)


def _refuse(address) -> None:
    _attempts.append(str(address))
    raise ConnectionRefusedError(f"the offline suite tried to reach {address}")


def _connect(self, address):
    if _is_public(self, address):
        _refuse(address)
    return _real_connect(self, address)


def _connect_ex(self, address):
    if _is_public(self, address):
        _refuse(address)
    return _real_connect_ex(self, address)


def pytest_configure(config):
    if "live" in (config.getoption("-m") or ""):
        return
    socket.socket.connect = _connect
    socket.socket.connect_ex = _connect_ex


def pytest_terminal_summary(terminalreporter):
    if _attempts:
        terminalreporter.section("network access in the offline suite")
        for address in sorted(set(_attempts)):
            terminalreporter.line(f"  tried to reach {address}")


def pytest_sessionfinish(session, exitstatus):
    if _attempts and exitstatus == 0:
        session.exitstatus = 1
