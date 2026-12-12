"""Bounded, inert task snapshots. Never execute Git/config or archive hooks."""

import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import posixpath
import shutil
import stat
import tarfile
import tempfile
from collections import deque
from .identity import canonical

MAX_BYTES = 64 * 1024 * 1024
MAX_FILES = 10000


def safe_path(value):
    if not isinstance(value, str) or not value or len(value.encode()) > 4096:
        raise ValueError("invalid task path")
    path = PurePosixPath(value)
    if (
        value == "."
        or path.is_absolute()
        or str(path) != value
        or any(p in (".git", "..", ".") for p in path.parts)
        or "\\" in value
        or any(ord(c) < 32 or ord(c) == 127 for c in value)
    ):
        raise ValueError("unsafe task path")
    return value


def safe_link(name, target):
    if (
        not isinstance(target, str)
        or not target
        or len(target.encode()) > 4096
        or target.startswith("/")
        or "\\" in target
    ):
        raise ValueError("unsafe task symlink")
    if any(ord(c) < 32 or ord(c) == 127 for c in target):
        raise ValueError("unsafe task symlink")
    combined = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
    safe_path(combined)


def limits(max_bytes, max_files):
    if (
        type(max_bytes) != int
        or not 0 < max_bytes <= MAX_BYTES
        or type(max_files) != int
        or not 0 < max_files <= MAX_FILES
    ):
        raise ValueError("invalid transfer limits")


def _manifest(entries):
    result = []
    names = set(entries)
    for name, (mode, kind, content) in sorted(entries.items()):
        safe_path(name)
        for parent in PurePosixPath(name).parents:
            if str(parent) in names and entries[str(parent)][1] != "directory":
                raise ValueError("archive ancestor is not a directory")
        item = {"path": name, "mode": mode, "kind": kind}
        if kind == "file":
            item["sha256"] = hashlib.sha256(content).hexdigest()
        elif kind == "symlink":
            safe_link(name, content)
            item["target"] = content
        result.append(item)
    # Resolve components in filesystem order. Collapsing a/.. before expanding
    # a symlink changes its meaning and can hide a root escape. Never follow an
    # actual link on the host while validating this graph.
    for name, (_, kind, target) in entries.items():
        if kind != "symlink":
            continue
        pending = deque([*PurePosixPath(name).parent.parts, *target.split("/")])
        resolved = []
        expansions = 0
        while pending:
            part = pending.popleft()
            if part in ("", "."):
                continue
            if part == "..":
                if not resolved:
                    raise ValueError("resolved task symlink escapes root")
                resolved.pop()
                continue
            if part == ".git":
                raise ValueError("task symlink references Git metadata")
            resolved.append(part)
            prefix = "/".join(resolved)
            entry = entries.get(prefix)
            if entry and entry[1] == "symlink":
                expansions += 1
                if expansions > 40:
                    raise ValueError("cyclic or excessive task symlink chain")
                resolved.pop()
                pending.extendleft(reversed(entry[2].split("/")))
    return result


def inventory(root, *, max_bytes=MAX_BYTES, max_files=MAX_FILES):
    limits(max_bytes, max_files)
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("real task directory required")
    entries = {}
    total = 0
    def unreadable(error):
        raise error

    # fwalk supplies stable parent directory descriptors. Open file leaves with
    # NOFOLLOW and compare inode metadata to reject replacement during reading.
    for folder, dirs, files, fd in os.fwalk(root, follow_symlinks=False, onerror=unreadable):
        for leaf in sorted(dirs + files):
            name = (Path(folder) / leaf).relative_to(root).as_posix()
            safe_path(name)
            st = os.stat(leaf, dir_fd=fd, follow_symlinks=False)
            if st.st_mode & 0o7000:
                raise ValueError("special permission bits rejected")
            if stat.S_ISDIR(st.st_mode):
                item = (0o755, "directory", None)
            elif stat.S_ISLNK(st.st_mode):
                target = os.readlink(leaf, dir_fd=fd)
                safe_link(name, target)
                item = (0o777, "symlink", target)
                total += len(target.encode())
            elif stat.S_ISREG(st.st_mode):
                if st.st_nlink != 1 or st.st_size > max_bytes - total:
                    raise ValueError("hardlink or oversized task file")
                handle = os.open(leaf, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
                with os.fdopen(handle, "rb") as source:
                    actual = os.fstat(source.fileno())
                    if (actual.st_dev, actual.st_ino) != (st.st_dev, st.st_ino):
                        raise ValueError("task file changed")
                    content = source.read(max_bytes - total + 1)
                if len(content) != st.st_size:
                    raise ValueError("task file changed or too large")
                total += len(content)
                item = (0o755 if st.st_mode & 0o111 else 0o644, "file", content)
            else:
                raise ValueError("special task file rejected")
            entries[name] = item
            if len(entries) > max_files or total > max_bytes:
                raise ValueError("task snapshot limit exceeded")
    return entries, _manifest(entries)


def export_bundle(root, *, max_bytes=MAX_BYTES, max_files=MAX_FILES):
    entries, manifest = inventory(root, max_bytes=max_bytes, max_files=max_files)
    return _export_entries(entries, manifest, max_bytes=max_bytes)


def _export_entries(entries, manifest, *, max_bytes):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, (mode, kind, content) in sorted(entries.items()):
            info = tarfile.TarInfo(name)
            info.mode = mode
            if kind == "file":
                info.size = len(content)
                archive.addfile(info, io.BytesIO(content))
            else:
                info.type = tarfile.DIRTYPE if kind == "directory" else tarfile.SYMTYPE
                if kind == "symlink":
                    info.linkname = content
                archive.addfile(info)
            if output.tell() > max_bytes:
                raise ValueError("bundle limit exceeded")
    data = output.getvalue()
    if len(data) > max_bytes:
        raise ValueError("bundle limit exceeded")
    return data, {
        "manifest": manifest,
        "bundle_sha256": hashlib.sha256(data).hexdigest(),
        "byte_count": len(data),
        "file_count": len(entries),
    }


def stage_bundle(data, receipt, context):
    """Wrap validated task entries with trusted context, without host extraction.

    Materialize implicit parent entries just as import/export did. The job store
    still validates and durably accepts this bundle before workspace preparation.
    """
    task = validate_bundle(data, receipt)
    entries = {
        "task": (0o755, "directory", None),
        "context.json": (0o644, "file", canonical(context).encode()),
    }
    for name, entry in task.items():
        entries["task/" + name] = entry
        for parent in PurePosixPath(name).parents:
            if str(parent) != ".":
                entries.setdefault("task/" + str(parent), (0o755, "directory", None))
    if len(entries) > MAX_FILES:
        raise ValueError("task snapshot limit exceeded")
    manifest = _manifest(entries)
    return _export_entries(entries, manifest, max_bytes=MAX_BYTES)


def validate_bundle(data, receipt, *, max_bytes=MAX_BYTES, max_files=MAX_FILES):
    limits(max_bytes, max_files)
    if not isinstance(data, bytes) or len(data) > max_bytes:
        raise ValueError("bundle limit exceeded")
    if set(receipt) != {"manifest", "bundle_sha256", "byte_count", "file_count"}:
        raise ValueError("invalid artifact receipt")
    if (
        type(receipt["byte_count"]) != int
        or receipt["byte_count"] != len(data)
        or hashlib.sha256(data).hexdigest() != receipt["bundle_sha256"]
        or type(receipt["file_count"]) != int
        or not 0 <= receipt["file_count"] <= max_files
    ):
        raise ValueError("bundle digest/count mismatch")
    entries = {}
    total = 0
    # tarfile transparently consumes GNU/PAX extension headers. Inspect physical
    # records first so those extensions and trailing hidden archives are refused.
    offset = 0
    while offset < len(data):
        header = data[offset : offset + 512]
        if len(header) != 512:
            raise ValueError("truncated archive header")
        if header == bytes(512):
            if len(data) - offset < 1024 or any(data[offset:]):
                raise ValueError("invalid archive terminator")
            break
        if header[156:157] not in (b"0", b"\0", b"2", b"5"):
            raise ValueError("unsupported archive extension/type")
        try:
            size = int(header[124:136].strip(b"\0 ") or b"0", 8)
        except ValueError as exc:
            raise ValueError("invalid archive size") from exc
        if size < 0 or size > max_bytes:
            raise ValueError("oversized archive entry")
        offset += 512 + ((size + 511) // 512) * 512
    else:
        raise ValueError("missing archive terminator")
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
            for item in archive:
                name = safe_path(item.name)
                if name in entries or item.pax_headers or item.mode & 0o7000:
                    raise ValueError("duplicate/extended/privileged archive entry")
                if item.isfile():
                    if item.mode not in (0o644, 0o755) or item.size > max_bytes - total:
                        raise ValueError("invalid file mode/size")
                    stream = archive.extractfile(item)
                    content = stream.read(max_bytes - total + 1)
                    if len(content) != item.size:
                        raise ValueError("truncated task file")
                    entry = (item.mode, "file", content)
                    total += len(content)
                elif item.issym():
                    if item.mode != 0o777 or item.size:
                        raise ValueError("invalid symlink mode/size")
                    safe_link(name, item.linkname)
                    entry = (item.mode, "symlink", item.linkname)
                    total += len(item.linkname.encode())
                elif item.isdir():
                    if item.mode != 0o755 or item.size:
                        raise ValueError("invalid directory mode/size")
                    entry = (item.mode, "directory", None)
                else:
                    raise ValueError("unsupported archive entry")
                entries[name] = entry
                if len(entries) > max_files or total > max_bytes:
                    raise ValueError("artifact expanded limit exceeded")
    except (tarfile.TarError, EOFError, OSError) as exc:
        raise ValueError("invalid uncompressed task archive") from exc
    manifest = _manifest(entries)
    if len(entries) != receipt["file_count"] or canonical(manifest) != canonical(
        receipt["manifest"]
    ):
        raise ValueError("artifact manifest mismatch")
    return entries


def import_bundle(
    data, receipt, destination, *, max_bytes=MAX_BYTES, max_files=MAX_FILES
):
    entries = validate_bundle(data, receipt, max_bytes=max_bytes, max_files=max_files)
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise ValueError("refuse task import overwrite")
    parent = destination.parent
    if any(p.is_symlink() for p in (parent, *parent.parents)) or not parent.is_dir():
        raise ValueError("trusted nonsymlink import parent required")
    staging = Path(tempfile.mkdtemp(prefix=".task-import-", dir=parent))
    try:
        # All regular files/directories first; symlinks cannot redirect writes.
        for name, (mode, kind, content) in sorted(entries.items()):
            if kind == "symlink":
                continue
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
            if kind == "directory":
                path.mkdir(exist_ok=True, mode=mode)
            else:
                with path.open("xb") as output:
                    output.write(content)
                path.chmod(mode)
        for name, (_, kind, content) in sorted(entries.items()):
            if kind == "symlink":
                path = staging / name
                path.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
                path.symlink_to(content)
        # mkdir's mode is filtered by the trusted process's private umask.
        # Task directories must remain traversable after ownership handoff.
        # Keep the staging root private; normalize only real descendant directories.
        for folder, _, _ in os.walk(staging, topdown=False, followlinks=False):
            if Path(folder) != staging:
                Path(folder).chmod(0o755)
        if destination.exists():
            raise ValueError("import destination appeared")
        staging.rename(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return _manifest(entries)
