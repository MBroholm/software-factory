"""Read the current Compose deployment metadata from its owner-private volume."""

import json
import os
from pathlib import Path
import subprocess


def metadata_path():
    docker = ["docker", "--context", "factory-isolated"]

    def read(args):
        return subprocess.check_output(
            docker + args, text=True, timeout=15, stderr=subprocess.PIPE
        )

    context = json.loads(read(["context", "inspect", "factory-isolated"]))[0]
    info = json.loads(read(["info", "--format", "{{json .SecurityOptions}}"]))
    if (
        context["Endpoints"]["docker"]["Host"]
        != f"unix:///run/user/{os.getuid()}/docker.sock"
        or "name=rootless" not in info
    ):
        raise ValueError("Dedicated local rootless Engine required")
    project = os.environ.get("COMPOSE_PROJECT_NAME", "software-factory")
    volume = json.loads(read(["volume", "inspect", project + "-settings"]))[0]
    if volume.get("Labels", {}).get("com.docker.compose.project") != project:
        raise ValueError("Unexpected settings volume")
    path = Path(volume["Mountpoint"]) / "current.json"
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError("Real private settings path required")
    if path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
        raise ValueError("Owner-private settings required")
    value = json.loads(path.read_bytes())
    if value["project"] != project or value["root"] != str(path.parent):
        raise ValueError("Volume/project identity changed")
    return path
