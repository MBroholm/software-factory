"""Trusted bounded kernel quota check, run only on an allocated empty slot.

Only EDQUOT is quota evidence. ENOSPC, EFBIG, a short write or reaching the
requested ceiling are failures. This helper never enables quotas or mounts.
"""

import errno
import json
import os
import resource
import sys


def probe(directory, limit):
    if type(limit) != int or not 1024 <= limit <= 64 * 1024 * 1024:
        raise ValueError("bounded quota probe required")
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    name = ".factory-quota-probe"
    written = 0
    proven = False
    resource.setrlimit(resource.RLIMIT_FSIZE, (limit + 65536, limit + 65536))
    try:
        fd = os.open(
            name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=descriptor,
        )
        try:
            while written <= limit:
                size = min(65536, limit + 65536 - written)
                chunk = os.urandom(size)
                try:
                    count = os.write(fd, chunk)
                    if count != size:
                        break
                    written += count
                    # Keep 64 KiB write/short-write semantics, but avoid one
                    # filesystem transaction per block on loop-backed btrfs.
                    # Every MiB (and the final over-limit block) is forced to
                    # disk, so deferred quota errors still have to be EDQUOT.
                    if written % 1048576 == 0 or written > limit:
                        os.fsync(fd)
                except OSError as error:
                    if error.errno == errno.EDQUOT and written <= limit:
                        proven = True
                    break
        finally:
            os.close(fd)
    finally:
        try:
            os.unlink(name, dir_fd=descriptor)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    if not proven:
        raise ValueError("per-workspace kernel quota not proven")
    return {"quota_denial": "EDQUOT", "written_bytes": written, "limit_bytes": limit}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3:
            raise ValueError("private quota probe arguments required")
        result = probe(sys.argv[1], int(sys.argv[2]))
        print(json.dumps(result))
    except Exception:
        print('{"quota_denial":null}')
        raise SystemExit(2)
