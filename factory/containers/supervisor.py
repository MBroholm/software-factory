"""Trusted PID 1. Standard library only; never import task modules as root.

The controller mounts root-owned immutable context and a protected receipt
channel. Payload UID/GID are fixed at 2000, with empty capabilities and fresh
environment. Agent networking must be installed before launch (T031).
"""

import argparse
import ctypes
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import time
import uuid

MAX_BODY = 256 * 1024


def canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def boot_identity():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def validate_context(value):
    required = {
        "version",
        "execution",
        "deadline",
        "stage_deadline",
        "maximum_duration",
        "stage_monotonic_deadline",
        "useful_monotonic_deadline",
        "boot_id",
        "profile_hash",
        "output_bytes",
        "command",
        "environment",
    }
    if (
        not isinstance(value, dict)
        or set(value) - required - {"stdin", "cwd", "network_policy"}
        or required - set(value)
    ):
        raise ValueError("exact protected context required")
    if (
        type(value["version"]) != int
        or value["version"] != 1
        or len(canonical(value).encode()) > MAX_BODY
    ):
        raise ValueError("protected context version/ceiling")
    ref = value["execution"]
    if not isinstance(ref, dict) or set(ref) != {
        "job_id",
        "attempt_id",
        "deployment_id",
        "generation",
        "stage",
        "configuration_hash",
    }:
        raise ValueError("execution identity required")
    for key in ("job_id", "attempt_id", "deployment_id"):
        if not isinstance(ref[key], str) or str(uuid.UUID(ref[key])) != ref[key]:
            raise ValueError("canonical execution UUID required")
    if (
        type(ref["generation"]) != int
        or ref["generation"] < 1
        or ref["stage"] not in ("agent", "verification")
    ):
        raise ValueError("fixed stage/generation required")
    for hash in (ref["configuration_hash"], value["profile_hash"]):
        if not isinstance(hash, str) or not re.fullmatch("[a-f0-9]{64}", hash):
            raise ValueError("protected configuration hashes required")
    for name in (
        "deadline",
        "stage_deadline",
        "maximum_duration",
        "stage_monotonic_deadline",
        "useful_monotonic_deadline",
    ):
        if (
            type(value[name]) not in (int, float)
            or not math.isfinite(value[name])
            or value[name] <= 0
        ):
            raise ValueError("finite original budgets required")
    if (
        value["maximum_duration"] > 1790
        or value["stage_deadline"] > value["deadline"] - 10
        or value["stage_monotonic_deadline"] > value["useful_monotonic_deadline"]
    ):
        raise ValueError("stage cannot extend original budget")
    if not isinstance(value["boot_id"], str) or not 1 <= len(value["boot_id"]) <= 160:
        raise ValueError("host boot identity required")
    if (
        type(value["output_bytes"]) != int
        or not 0 < value["output_bytes"] <= 64 * 1024 * 1024
    ):
        raise ValueError("bounded private output required")
    argv = value["command"]
    if (
        not isinstance(argv, list)
        or not 0 < len(argv) <= 100
        or any(
            not isinstance(a, str) or not a or "\0" in a or len(a) > 131072
            for a in argv
        )
        or not argv[0].startswith("/")
        or ".." in Path(argv[0]).parts
    ):
        raise ValueError("reviewed absolute executable required")
    if value.get("cwd", "/workspace") != "/workspace" and not re.fullmatch(
        r"/workspace/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+", value["cwd"]
    ):
        raise ValueError("task-relative working directory required")
    if ".." in Path(value.get("cwd", "/workspace")).parts:
        raise ValueError("working directory traversal")
    if "stdin" in value and (
        not isinstance(value["stdin"], str) or len(value["stdin"].encode()) > 131072
    ):
        raise ValueError("bounded task input required")
    if ref["stage"] == "verification" and "network_policy" in value:
        raise ValueError("verification cannot receive network access")
    payload_environment(value)
    return value


def payload_environment(context):
    supplied = context["environment"]
    if not isinstance(supplied, dict) or len(supplied) > 32:
        raise ValueError("bounded reviewed environment required")
    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": "/home/payload",
        "LANG": "C.UTF-8",
    }
    for key, value in supplied.items():
        if (
            not isinstance(key, str)
            or not re.fullmatch("[A-Z][A-Z0-9_]{0,63}", key)
            or key
            in ("PATH", "HOME", "LD_PRELOAD", "LD_LIBRARY_PATH", "ENV", "BASH_ENV")
            or key.startswith("LD_")
            or key.endswith("_KEY")
            or re.search("TOKEN|SECRET|PASSWORD|AUTH|CREDENTIAL", key)
            or not isinstance(value, str)
            or "\0" in value
            or len(value) > 8192
        ):
            raise ValueError("unapproved payload environment")
        if key == "CODEX_HOME" and value != "/home/payload/.codex":
            raise ValueError("fresh coding home required")
        if key == "FACTORY_JOB_CAPABILITY" and not re.fullmatch(
            "[A-Za-z0-9_-]{43}", value
        ):
            raise ValueError("job capability format")
        env[key] = value
    return env


class Deadline:
    def __init__(
        self, context, *, wall=time.time, monotonic=time.monotonic, boot_id=None
    ):
        validate_context(context)
        self.wall = wall
        self.monotonic = monotonic
        self.context = context
        if context["boot_id"] != (boot_id or boot_identity()):
            raise ValueError("original host boot changed")
        self.wall_start = wall()
        self.mono_start = monotonic()
        self.end = (
            min(
                context["stage_monotonic_deadline"],
                context["useful_monotonic_deadline"],
                self.mono_start + context["maximum_duration"],
                self.mono_start + context["stage_deadline"] - self.wall_start,
                self.mono_start + context["deadline"] - 10 - self.wall_start,
            )
            - 0.1
        )
        if self.end <= self.mono_start:
            raise ValueError("original useful deadline expired")

    def reason(self):
        elapsed = self.monotonic() - self.mono_start
        if elapsed < 0 or abs((self.wall() - self.wall_start) - elapsed) > 1:
            return "clock_uncertainty"
        if (
            self.monotonic() >= self.end
            or self.wall() >= self.context["stage_deadline"]
            or self.wall() >= self.context["deadline"] - 10
        ):
            return "deadline"
        return None


def private_json(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as source:
        st = os.fstat(source.fileno())
        if (
            not stat.S_ISREG(st.st_mode)
            or st.st_uid != os.geteuid()
            or st.st_mode & 0o077
            or st.st_size > MAX_BODY
        ):
            raise ValueError("protected root-owned context required")

        def pairs(items):
            value = {}
            for k, v in items:
                if k in value:
                    raise ValueError("duplicate protected key")
                value[k] = v
            return value

        def invalid(value):
            raise ValueError("nonfinite protected number")

        return json.loads(
            source.read(MAX_BODY + 1), object_pairs_hook=pairs, parse_constant=invalid
        )


def exclusive_json(path, value):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write(canonical(value).encode())
        output.flush()
        os.fsync(output.fileno())


def prctl(option, arg=0):
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [
        ctypes.c_int,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.c_ulong,
    ]
    if libc.prctl(option, arg, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "required process control failed")


def drop_network_admin():
    # Drop NET_ADMIN (12) from parent effective/permitted/inheritable and
    # bounding sets after installing the immutable namespace rules.
    prctl(24, 12)

    class Header(ctypes.Structure):
        _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]

    class Data(ctypes.Structure):
        _fields_ = [
            ("effective", ctypes.c_uint32),
            ("permitted", ctypes.c_uint32),
            ("inheritable", ctypes.c_uint32),
        ]

    header = Header(0x20080522, 0)
    data = (Data * 2)()
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.capget(ctypes.byref(header), ctypes.byref(data)) != 0:
        raise OSError("capability inspection failed")
    for field in ("effective", "permitted", "inheritable"):
        setattr(data[0], field, getattr(data[0], field) & ~(1 << 12))
    if libc.capset(ctypes.byref(header), ctypes.byref(data)) != 0:
        raise OSError("network capability removal failed")
    status = {
        line.split(":", 1)[0]: line.split(":", 1)[1].strip()
        for line in Path("/proc/self/status").read_text().splitlines()
        if ":" in line
    }
    if any(
        int(status[k], 16) & (1 << 12)
        for k in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb")
    ):
        raise ValueError("network administration retained")


def payload_identity():
    # Executed only in the child of the PID-1 guard below, before exec.
    prctl(38, 1)  # PR_SET_NO_NEW_PRIVS
    prctl(47, 4)  # PR_CAP_AMBIENT_CLEAR_ALL
    last = int(Path("/proc/sys/kernel/cap_last_cap").read_text())
    if not 0 <= last <= 63:
        raise ValueError("unsupported capability set")
    for cap in range(last + 1):
        prctl(24, cap)  # PR_CAPBSET_DROP (requires initial SETPCAP)
    os.setgroups([])
    os.setgid(2000)
    os.setuid(2000)

    class Header(ctypes.Structure):
        _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]

    class Data(ctypes.Structure):
        _fields_ = [
            ("effective", ctypes.c_uint32),
            ("permitted", ctypes.c_uint32),
            ("inheritable", ctypes.c_uint32),
        ]

    header = Header(0x20080522, 0)
    data = (Data * 2)()
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.capset(ctypes.byref(header), ctypes.byref(data)) != 0:
        raise OSError(ctypes.get_errno(), "payload capability drop failed")
    status = {
        line.split(":", 1)[0]: line.split(":", 1)[1].strip()
        for line in Path("/proc/self/status").read_text().splitlines()
        if ":" in line
    }
    if (
        os.getuid() != 2000
        or os.getgid() != 2000
        or status.get("NoNewPrivs") != "1"
        or any(
            int(status[k], 16)
            for k in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb")
        )
    ):
        raise ValueError("payload identity/capabilities not empty")


def descendants():
    return [
        int(name) for name in os.listdir("/proc") if name.isdecimal() and int(name) > 1
    ]


def reap(child):
    while True:
        try:
            pid, status = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            return
        if not pid:
            return
        if child is not None and pid == child.pid:
            child.returncode = os.waitstatus_to_exitcode(status)


def run(
    context,
    *,
    receipt_root=Path("/run/factory-receipts"),
    control_root=Path("/run/factory"),
):
    # In particular, unit tests/imports on a credentialed host cannot reach
    # kill(-1), UID changes, or payload execution through this function.
    if os.getpid() != 1 or os.geteuid() != 0:
        raise ValueError("isolated root PID 1 required")
    validate_context(context)
    timer = Deadline(context)
    prctl(4, 0)  # PR_SET_DUMPABLE=0
    if context["execution"]["stage"] == "agent":
        # Fixed image-owned path; isolated Python never imports task modules.
        import runpy

        module = runpy.run_path("/opt/factory/network_filter.py")
        module["install"](context.get("network_policy"))
        drop_network_admin()
        if timer.reason():
            raise ValueError("useful budget expired during filter installation")
    elif sorted(os.listdir("/sys/class/net")) != ["lo"]:
        raise ValueError("verification network must contain loopback only")
    for directory in (receipt_root, control_root):
        st = directory.stat()
        if directory.is_symlink() or st.st_uid != 0 or st.st_mode & 0o077:
            raise ValueError("protected supervisor channels required")
    exclusive_json(
        receipt_root / "started.json",
        {"execution": context["execution"], "context_hash": digest(context)},
    )
    cancelled = [False]

    def cancel(signum, frame):
        cancelled[0] = True

    signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGINT, cancel)
    reason = None
    child = None
    started = False
    payload_code = None
    output_hash = hashlib.sha256()
    written = 0
    log_fd = os.open(
        receipt_root / "payload.log",
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
        0o600,
    )
    selector = selectors.DefaultSelector()
    try:
        while not (control_root / "start.json").exists():
            reason = "cancelled" if cancelled[0] else timer.reason()
            if reason:
                break
            time.sleep(0.02)
        if reason is None:
            ack = private_json(control_root / "start.json")
            if (
                set(ack) != {"execution", "container_id"}
                or ack["execution"] != context["execution"]
                or not isinstance(ack["container_id"], str)
                or not re.fullmatch("[a-f0-9]{64}", ack["container_id"])
            ):
                raise ValueError("exact supervisor handshake required")
            reason = "cancelled" if cancelled[0] else timer.reason()
            if reason:
                raise ValueError("useful budget exhausted before payload launch")

            def child_identity():
                if timer.reason():
                    raise ValueError("useful budget expired before exec")
                payload_identity()
                if timer.reason():
                    raise ValueError("useful budget expired during privilege drop")

            child = subprocess.Popen(
                context["command"],
                cwd=context.get("cwd", "/workspace"),
                env=payload_environment(context),
                stdin=subprocess.PIPE if context.get("stdin") else subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                close_fds=True,
                start_new_session=True,
                preexec_fn=child_identity,
            )
            started = True
            os.set_blocking(child.stdout.fileno(), False)
            selector.register(child.stdout, selectors.EVENT_READ, "output")
            pending = context.get("stdin", "").encode()
            if child.stdin is not None:
                os.set_blocking(child.stdin.fileno(), False)
                selector.register(child.stdin, selectors.EVENT_WRITE, "input")
            while True:
                reap(child)
                reason = "cancelled" if cancelled[0] else timer.reason()
                if reason:
                    break
                if child.returncode is not None:
                    payload_code = child.returncode
                    if descendants():
                        reason = "background_descendants"
                    break
                for key, mask in selector.select(0.02):
                    if key.data == "input":
                        try:
                            count = os.write(key.fileobj.fileno(), pending[:65536])
                            pending = pending[count:]
                        except BlockingIOError:
                            continue
                        except BrokenPipeError:
                            pending = b""
                        if not pending:
                            selector.unregister(key.fileobj)
                            key.fileobj.close()
                    else:
                        try:
                            data = os.read(key.fileobj.fileno(), 65536)
                        except BlockingIOError:
                            continue
                        if not data:
                            selector.unregister(key.fileobj)
                            continue
                        if written + len(data) > context["output_bytes"]:
                            reason = "output_limit"
                            break
                        if os.write(log_fd, data) != len(data):
                            raise OSError("private output short write")
                        output_hash.update(data)
                        written += len(data)
                if reason:
                    break
    except Exception:
        reason = reason or "supervisor_failure"
    finally:
        cleanup_end = min(
            time.monotonic() + 10,
            timer.end + 10,
            context["useful_monotonic_deadline"] + 10,
        )
        try:
            if descendants():
                # Cleanup time is not additional useful execution. Deadline,
                # clock and output violations are killed immediately; only an
                # early cancellation receives grace inside the useful budget.
                immediate = reason != "cancelled" or time.monotonic() >= timer.end
                os.kill(-1, signal.SIGKILL if immediate else signal.SIGTERM)
                soft_end = min(
                    time.monotonic() + (0 if immediate else 2), cleanup_end, timer.end
                )
                while time.monotonic() < soft_end:
                    reap(child)
                    if not descendants():
                        break
                    time.sleep(0.02)
                if descendants():
                    os.kill(-1, signal.SIGKILL)
            while time.monotonic() < cleanup_end:
                reap(child)
                if not descendants():
                    break
                time.sleep(0.01)
        except (ProcessLookupError, PermissionError):
            pass
        reap(child)
        terminated = not descendants()
        if child is not None:
            payload_code = child.returncode
            # All writers are stopped now; drain remaining bounded bytes without
            # ever waiting on an inherited pipe from a background descendant.
            if child.stdout and not child.stdout.closed:
                try:
                    while True:
                        data = os.read(child.stdout.fileno(), 65536)
                        if not data:
                            break
                        if written + len(data) > context["output_bytes"]:
                            reason = reason or "output_limit"
                            break
                        if os.write(log_fd, data) != len(data):
                            raise OSError("private output short write")
                        output_hash.update(data)
                        written += len(data)
                except BlockingIOError:
                    pass
                except OSError:
                    reason = reason or "output_io_failure"
                child.stdout.close()
            if child.stdin and not child.stdin.closed:
                child.stdin.close()
        selector.close()
        os.close(log_fd)
        payload_stopped_at = time.monotonic() if terminated else None
    code = (
        124
        if reason == "deadline"
        else 143
        if reason == "cancelled"
        else 125
        if reason or not terminated
        else (
            128 - payload_code
            if payload_code is not None and payload_code < 0
            else payload_code
            if payload_code is not None
            else 125
        )
    )
    receipt = {
        "version": 1,
        "job_id": context["execution"]["job_id"],
        "configuration_hash": context["execution"]["configuration_hash"],
        "context_hash": digest(context),
        "exit_code": code,
        "payload_exit_code": payload_code,
        "reason": reason or "completed",
        "started_payload": started,
        "descendants_terminated": terminated,
        "started_at": timer.wall_start,
        "finished_at": time.time(),
        "duration": time.monotonic() - timer.mono_start,
        "output_bytes": written,
        "output_sha256": output_hash.hexdigest(),
    }
    receipt["payload_stopped_at_monotonic"] = payload_stopped_at
    exclusive_json(receipt_root / "supervisor.json", receipt)
    return code, receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--context", required=True)
    parser.add_argument("--print-receipt", action="store_true")
    args = parser.parse_args()
    if args.context != "/run/factory/job.json":
        raise ValueError("fixed protected context path required")
    code, receipt = run(private_json(args.context))
    if args.print_receipt:
        print(canonical(receipt), flush=True)
    return code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print("Protected supervisor failed closed", file=__import__("sys").stderr)
        raise SystemExit(125)
