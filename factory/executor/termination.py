"""Independent cgroup-v2 evidence for an exact execution hierarchy.

Only a recorded kernel `populated 0` observation proves the complete subtree
empty. Missing paths, lost descriptors and parent exit alone retain a hold.
See docs.kernel.org/admin-guide/cgroup-v2.html#un-populated-notification.
"""

import ctypes
import json
import os
from pathlib import Path, PurePosixPath
import re
import select
import threading
import time
from .identity import canonical, digest
from .registry import Held, Conflict


def fs_magic(fd):
    buffer = ctypes.create_string_buffer(256)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.fstatfs(fd, ctypes.byref(buffer)) != 0:
        raise OSError(ctypes.get_errno(), "kernel filesystem identity unavailable")
    return ctypes.c_long.from_buffer(buffer).value


class LinuxKernelReader:
    def __init__(self, proc_root="/host/proc", cgroup_root="/host/cgroup"):
        self.proc = Path(proc_root)
        self.root = Path(cgroup_root)
        self.fds = []
        try:
            for path, magic in ((self.proc, 0x9FA0), (self.root, 0x63677270)):
                if not path.is_absolute() or path.is_symlink():
                    raise Held("fixed kernel filesystem mounts required")
                fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                self.fds.append(fd)
                if fs_magic(fd) != magic:
                    raise Held("real proc/cgroup-v2 mounts required")
        except Exception:
            self.close()
            raise

    def _process(self, pid):
        folder = self.proc / str(pid)
        stat = (folder / "stat").read_text()
        fields = stat[stat.rfind(")") + 2 :].split()
        ticks = int(fields[19])
        lines = (folder / "cgroup").read_text().splitlines()
        if len(lines) != 1 or not lines[0].startswith("0::/"):
            raise Held("unified host cgroup view required")
        relative = lines[0][4:]
        parts = PurePosixPath(relative).parts
        if (
            not parts
            or any(p in ("..", ".") for p in parts)
            or relative.startswith("/")
            or str(PurePosixPath(relative)) != relative
        ):
            raise Held("host cgroup namespace/path mapping unavailable")
        return ticks, relative

    def capture(self, pid, container):
        if type(pid) != int or pid <= 1 or not re.fullmatch("[a-f0-9]{64}", container):
            raise Held("exact live init identity required")
        ticks, relative = self._process(pid)
        if PurePosixPath(relative).name not in (
            container,
            "docker-" + container + ".scope",
        ):
            raise Held("cgroup does not bind exact container ID")
        path = self.root / relative
        group = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        events = None
        try:
            if fs_magic(group) != 0x63677270:
                raise Held("kernel cgroup hierarchy required")
            events = os.open("cgroup.events", os.O_RDONLY | os.O_NOFOLLOW, dir_fd=group)
            st = os.fstat(group)
            event_stat = os.fstat(events)
            if self._process(pid) != (ticks, relative):
                raise Held("init/cgroup identity changed during capture")
            metadata = {
                "pid": pid,
                "start_ticks": ticks,
                "cgroup_path": relative,
                "cgroup_device": st.st_dev,
                "cgroup_inode": st.st_ino,
                "events_inode": event_stat.st_ino,
            }

            class Handle:
                closed = False

                def read(self):
                    if self.closed:
                        raise OSError("closed kernel evidence")
                    current = os.fstat(group)
                    if (current.st_dev, current.st_ino) != (
                        st.st_dev,
                        st.st_ino,
                    ) or os.fstat(events).st_ino != event_stat.st_ino:
                        raise Held("kernel cgroup identity changed")
                    os.lseek(events, 0, os.SEEK_SET)
                    raw = os.read(events, 4097)
                    if len(raw) > 4096:
                        raise Held("kernel event ceiling")
                    values = {}
                    for line in raw.decode("ascii").splitlines():
                        key, value = line.split()
                        if key in values:
                            raise Held("duplicate kernel event")
                        values[key] = int(value)
                    if values.get("populated") not in (0, 1):
                        raise Held("kernel population evidence unavailable")
                    return {
                        "populated": values["populated"],
                        "raw_sha256": digest(raw.decode("ascii")),
                    }

                def wait(self):
                    poll = select.poll()
                    poll.register(events, select.POLLPRI | select.POLLERR)
                    poll.poll(100)

                def close(self):
                    if not self.closed:
                        self.closed = True
                        os.close(events)
                        os.close(group)

            handle = Handle()
            if handle.read()["populated"] != 1:
                handle.close()
                raise Held("live execution hierarchy required at capture")
            return metadata, handle
        except Exception:
            if events is not None:
                try:
                    os.close(events)
                except OSError:
                    pass
            try:
                os.close(group)
            except OSError:
                pass
            raise

    def close(self):
        for fd in self.fds:
            try:
                os.close(fd)
            except OSError:
                pass
        self.fds = []


class CgroupProbe:
    def __init__(self, registry, *, reader=None):
        self.registry = registry
        self.reader = reader or LinuxKernelReader()
        self.active = {}
        self.lock = threading.Lock()

    def _history(self, kind, id):
        with self.registry.transaction() as db:
            row = db.execute(
                "SELECT body FROM events WHERE kind=? AND identity=? ORDER BY seq DESC LIMIT 1",
                (kind, id),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def _record(self, kind, id, value):
        with self.registry.transaction() as db:
            db.execute(
                "INSERT INTO events(kind,identity,body) VALUES (?,?,?)",
                (kind, id, canonical(value)),
            )

    def capture(self, job, inspection):
        id = job["execution"]["job_id"]
        current = self.registry.get(id)
        if (
            current["execution"] != job["execution"]
            or current["container_id"] != inspection["id"]
            or inspection["execution"] != job["execution"]
            or not inspection["running"]
            or job["boot_id"] != self.registry.boot_id
        ):
            raise Held("exact registered live hierarchy required")
        with self.lock:
            if id in self.active:
                return self.active[id]["receipt"]
            metadata, handle = self.reader.capture(
                inspection["raw"]["State"]["Pid"], inspection["id"]
            )
            capture = {
                "execution": job["execution"],
                "container_id": inspection["id"],
                "daemon_id": job["daemon_id"],
                "daemon_session": job["daemon_session"],
                "boot_id": job["boot_id"],
                "kernel": metadata,
            }
            prior = self._history("namespace_capture", id)
            if prior and prior != capture:
                handle.close()
                raise Conflict("immutable execution hierarchy changed")
            if not prior:
                self._record("namespace_capture", id, capture)
            receipt = {
                "job_id": id,
                "container_id": inspection["id"],
                "configuration_hash": job["execution"]["configuration_hash"],
                "namespace_held": True,
                "sha256": digest(capture),
            }
            stop = threading.Event()

            def monitor():
                try:
                    while not stop.is_set():
                        evidence = handle.read()
                        if evidence["populated"] == 0:
                            self._record(
                                "namespace_termination",
                                id,
                                {
                                    "capture_hash": digest(capture),
                                    "execution": job["execution"],
                                    "container_id": inspection["id"],
                                    "boot_id": job["boot_id"],
                                    "kernel_observation": evidence,
                                    "observed_monotonic": self.registry.monotonic(),
                                },
                            )
                            return
                        if hasattr(handle, "wait"):
                            handle.wait()
                        else:
                            stop.wait(0.01)
                except Exception:
                    # Removal/offline/read errors are not an empty observation.
                    return
                finally:
                    handle.close()

            thread = threading.Thread(
                target=monitor, daemon=True, name="factory-cgroup-observer"
            )
            self.active[id] = {
                "receipt": receipt,
                "stop": stop,
                "thread": thread,
                "handle": handle,
            }
            thread.start()
            return receipt

    def terminated(self, job, inspection):
        if (
            inspection["execution"] != job["execution"]
            or inspection["id"] != job["container_id"]
            or inspection["running"]
            or inspection["raw"]["State"].get("Pid") != 0
            or job["boot_id"] != self.registry.boot_id
        ):
            return None
        id = job["execution"]["job_id"]
        capture = self._history("namespace_capture", id)
        proof = self._history("namespace_termination", id)
        if not capture or not proof:
            return None
        if (
            capture["execution"] != job["execution"]
            or capture["container_id"] != inspection["id"]
            or capture["daemon_id"] != job["daemon_id"]
            or capture["daemon_session"] != job["daemon_session"]
            or proof["capture_hash"] != digest(capture)
            or proof["execution"] != job["execution"]
            or proof["container_id"] != inspection["id"]
            or proof["boot_id"] != job["boot_id"]
            or proof["kernel_observation"]["populated"] != 0
        ):
            return None
        return {
            "job_id": id,
            "container_id": inspection["id"],
            "configuration_hash": job["execution"]["configuration_hash"],
            "namespace_terminated": True,
            "sha256": digest(proof),
        }

    def close(self):
        with self.lock:
            for entry in self.active.values():
                entry["stop"].set()
            for entry in self.active.values():
                entry["thread"].join(timeout=1)
                entry["handle"].close()
            self.active.clear()
        if hasattr(self.reader, "close"):
            self.reader.close()
