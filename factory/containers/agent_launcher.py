"""Unprivileged task launcher; fixed CLI/model and ephemeral coding home.

No login/refresh, repository config, host home, provider fallback or Git is
needed. Gateway destination comes from the protected supervisor command argv.
"""

import ipaddress
import json
import os
from pathlib import Path
import re
import sys


def command(address, port):
    ip = ipaddress.IPv4Address(address)
    if str(ip) != address or not ip.is_private or ip.is_loopback or ip.is_unspecified:
        raise ValueError("private gateway required")
    if type(port) != int or not 1024 <= port <= 65535:
        raise ValueError("fixed gateway port required")
    settings = {
        "model_provider": "factory-gateway",
        "model_reasoning_effort": "low",
        "web_search": "disabled",
        "approval_policy": "never",
        "model_providers.factory-gateway.name": "Factory job gateway",
        "model_providers.factory-gateway.base_url": f"http://{ip}:{port}/v1",
        "model_providers.factory-gateway.wire_api": "responses",
        "model_providers.factory-gateway.requires_openai_auth": False,
        "model_providers.factory-gateway.env_key": "FACTORY_JOB_CAPABILITY",
        "model_providers.factory-gateway.request_max_retries": 0,
        "model_providers.factory-gateway.stream_max_retries": 0,
    }
    argv = [
        "/usr/local/bin/codex",
        "--no-daemon",
        "exec",
        "--ignore-user-config",
        "--ignore-rules",
        "--ephemeral",
        "--skip-git-repo-check",
        "--sandbox",
        "danger-full-access",
        "--model",
        "gpt-6.1-sol",
        "--cd",
        "/workspace",
        "--output-schema",
        "/opt/factory/agent-result.json",
        "--output-last-message",
        "/output/agent-result.json",
        "--json",
    ]
    for key, value in settings.items():
        argv += ["-c", key + "=" + json.dumps(value)]
    return [*argv, "-"]


def main():
    if len(sys.argv) != 3 or os.getuid() != 2000 or os.getgid() != 2000:
        raise ValueError("fixed unprivileged invocation required")
    argv = command(sys.argv[1], int(sys.argv[2]))
    token = os.environ.get("FACTORY_JOB_CAPABILITY", "")
    if not re.fullmatch("[A-Za-z0-9_-]{43}", token):
        raise ValueError("job capability required")
    home = Path("/home/payload/.codex")
    home.mkdir(mode=0o700)  # must be fresh; never reuse login/config
    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": "/home/payload",
        "CODEX_HOME": str(home),
        "LANG": "C.UTF-8",
        "FACTORY_JOB_CAPABILITY": token,
    }
    os.execve(argv[0], argv, env)


if __name__ == "__main__":
    main()
