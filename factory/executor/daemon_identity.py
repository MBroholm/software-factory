"""Bind rootless daemon sessions to a kernel process lifetime, not a random file.

Preparation reads SO_PEERCRED on the actual Unix endpoint. The executor checks
the captured process through its read-only host proc mount on every identity
check. Restart, PID reuse or missing evidence closes admission without systemd.
"""

import os
from pathlib import Path
import socket
import stat
import struct
from .identity import digest
from .registry import Held


def process_identity(pid, proc_root):
    if type(pid) is not int or pid <= 1:
        raise Held("exact daemon process required")
    root = Path(proc_root) / str(pid)

    def ticks():
        value = (root / "stat").read_text()
        return int(value[value.rfind(")") + 2 :].split()[19])

    first = ticks()
    comm = (root / "comm").read_text().strip()
    if comm != "dockerd" or first <= 0 or ticks() != first:
        raise Held("stable rootless daemon process unavailable")
    return {"pid": pid, "start_ticks": first, "comm": comm}


def capture(socket_path, daemon_id, *, proc_root="/proc"):
    path = Path(socket_path)
    if not path.is_absolute() or ".." in path.parts or path.is_symlink():
        raise Held("fixed daemon socket required")
    st = path.stat()
    if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid():
        raise Held("owned rootless socket required")
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    connection.settimeout(2)
    try:
        connection.connect(str(path))
        pid, uid, gid = struct.unpack(
            "3i", connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
        )
        if uid != os.getuid():
            raise Held("rootless daemon peer owner mismatch")
        process = process_identity(pid, proc_root)
    finally:
        connection.close()
    body = {
        "version": 2,
        "daemon_id": daemon_id,
        "boot_id": (Path(proc_root) / "sys/kernel/random/boot_id").read_text().strip(),
        "process": process,
    }
    return {**body, "daemon_session": digest(body)}


def verify(marker, daemon_id, boot_id, *, proc_root="/host/proc"):
    if (
        not isinstance(marker, dict)
        or set(marker)
        != {"version", "daemon_id", "daemon_session", "boot_id", "process"}
        or type(marker["version"]) is not int
        or marker["version"] != 2
        or marker["daemon_id"] != daemon_id
        or marker["boot_id"] != boot_id
    ):
        raise Held("kernel-bound daemon session required")
    process = marker["process"]
    if not isinstance(process, dict) or set(process) != {"pid", "start_ticks", "comm"}:
        raise Held("exact daemon process evidence required")
    if (
        type(process["start_ticks"]) is not int
        or process_identity(process["pid"], proc_root) != process
    ):
        raise Held("daemon process lifetime changed")
    body = {key: value for key, value in marker.items() if key != "daemon_session"}
    if marker["daemon_session"] != digest(body):
        raise Held("daemon session fingerprint mismatch")
    return marker["daemon_session"]
