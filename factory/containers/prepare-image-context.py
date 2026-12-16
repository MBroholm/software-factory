"""Build an explicit credential-free context from reviewed source and local assets.

Dependencies resolve from the existing uv cache with the runner hash lock.
Network acquisition of OS packages is a separate bounded, designated-daemon step.
"""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="fetch only hash-locked Python dependencies",
    )
    parser.add_argument("--output", required=True)
    parser.add_argument("--codex-bin", required=True)
    args = parser.parse_args()
    out = Path(args.output).absolute()
    if out.exists():
        raise ValueError("fresh context directory required")
    out.mkdir(mode=0o700, parents=True)
    for folder in (
        "vendor/codex",
        "vendor/python",
        "vendor/debs",
        "vendor/runner-debs",
        "source/factory",
        "runtime",
    ):
        (out / folder).mkdir(parents=True, exist_ok=True)
    pins = json.loads((ROOT / "factory/containers/versions.json").read_text())[
        "cli_artifacts"
    ]
    for name in ("codex", "codex-code-mode-host", "codex-exec-server"):
        source = Path(args.codex_bin) / name
        if source.is_symlink() or not source.is_file():
            raise ValueError("explicit real pinned CLI artifacts required")
        if hashlib.sha256(source.read_bytes()).hexdigest() != pins[name]:
            raise ValueError("CLI artifact checksum differs from pin")
        shutil.copyfile(source, out / "vendor/codex" / name)
        (out / "vendor/codex" / name).chmod(0o755)
    with tempfile.TemporaryDirectory(prefix="factory-cli-version-") as home:
        version = (
            subprocess.check_output(
                [str(out / "vendor/codex/codex"), "--version"],
                env={"PATH": "/usr/bin:/bin", "HOME": home, "CODEX_HOME": home},
                timeout=10,
            )
            .decode()
            .strip()
        )
    if version != "codex-cli 0.172.0":
        raise ValueError("reviewed CLI version required")
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--python",
            "3.12",
            *([] if args.fetch else ["--offline"]),
            "--require-hashes",
            "--target",
            str(out / "vendor/python"),
            "-r",
            str(ROOT / "factory/runner/requirements.lock"),
        ],
        check=True,
        timeout=120,
    )
    for package in (
        "executor",
        "prompts",
        "gateway",
        "verification",
        "runner/factory_runner",
        "scripts",
        "setup",
        "workflows",
    ):
        for source in (ROOT / "factory" / package).rglob("*"):
            if (
                not source.is_file()
                or source.suffix not in (".py", ".json", ".cjs", ".md")
                or set(source.parts) & {"tests", "__pycache__", "build", "dist"}
            ):
                continue
            target = (
                out
                / "source/factory"
                / package
                / source.relative_to(ROOT / "factory" / package)
            )
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    for name in ("supervisor.py", "network_filter.py", "agent_launcher.py"):
        shutil.copyfile(ROOT / "factory/containers" / name, out / "runtime" / name)
    shutil.copyfile(
        ROOT / "factory/runner/schemas/agent-result.json",
        out / "runtime/agent-result.json",
    )
    for name in ("agent", "verifier", "gateway", "runner"):
        source = ROOT / "factory/containers" / (name + ".Dockerfile")
        if source.exists():
            shutil.copyfile(source, out / (name + ".Dockerfile"))
    manifest = {
        str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(out.rglob("*"))
        if p.is_file()
    }
    (out / "manifest.json").write_text(
        json.dumps({"version": 1, "files": manifest}, sort_keys=True, indent=2) + "\n"
    )
    print(json.dumps({"context": str(out), "files": len(manifest), "cli": version}))


if __name__ == "__main__":
    main()
