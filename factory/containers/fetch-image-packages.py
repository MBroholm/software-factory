"""Fetch only pinned, checksum-verified OS assets on the isolated daemon."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import uuid


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--context-dir", required=True)
    parser.add_argument("--role", choices=("jobs", "runner"), default="jobs")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    root = Path(args.context_dir).absolute() / (
        "vendor/runner-debs" if args.role == "runner" else "vendor/debs"
    )
    if not root.is_dir() or any(p.is_symlink() for p in (root, *root.parents)):
        raise ValueError("real prepared context required")
    docker = ["docker", "--context", "factory-isolated"]

    def call(argv):
        return subprocess.check_output([*docker, *argv], timeout=15)

    context = json.loads(call(["context", "inspect", "factory-isolated"]))[0]
    if (
        context["Endpoints"]["docker"]["Host"]
        != f"unix:///run/user/{os.getuid()}/docker.sock"
    ):
        raise ValueError("isolated socket mismatch")
    info = json.loads(call(["info", "--format", "{{json .}}"]))
    if "name=rootless" not in info["SecurityOptions"]:
        raise ValueError("rootless target required")
    prefix = "runner-" if args.role == "runner" else ""
    packages = [
        line
        for line in (here / (prefix + "os-packages.lock")).read_text().splitlines()
        if line and not line.startswith("#")
    ]
    import re

    if any(not re.fullmatch(r"[a-z0-9+.-]+=[a-zA-Z0-9.+:~-]+", p) for p in packages):
        raise ValueError("fixed package pins required")
    expected = json.loads((here / (prefix + "os-artifacts.json")).read_text())["files"]
    if not any(root.iterdir()):
        name = "factory-image-dependencies-" + uuid.uuid4().hex
        subprocess.run(
            [
                *docker,
                "run",
                "--rm",
                "--name",
                name,
                "--memory",
                "256m",
                "--pids-limit",
                "64",
                "-v",
                str(root) + ":/bundle:Z",
                "-w",
                "/bundle",
                "docker.io/library/python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e",
                "sh",
                "-c",
                'apt-get update >/dev/null && apt-get download "$@"',
                "fetch",
                *packages,
            ],
            check=True,
            timeout=120,
            stdout=subprocess.DEVNULL,
        )
    actual = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.iterdir()
        if p.is_file() and not p.is_symlink()
    }
    if actual != expected or len(list(root.iterdir())) != len(expected):
        raise ValueError("OS bundle differs from reviewed checksums")
    print(json.dumps({"verified_os_packages": len(actual)}))


if __name__ == "__main__":
    main()
