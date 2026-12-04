"""Private literal owner inputs; generated runtime settings live in volumes."""
import json
import os
from pathlib import Path
import re
import stat

OWNER_KEYS={'FACTORY_GITHUB_ORCHESTRATOR_FILE','FACTORY_GITHUB_GIT_FILE','FACTORY_CHATGPT_AUTH_FILE','FACTORY_CONTROL_TABLE_ID','FACTORY_RUNNER_CREDENTIAL_ID','FACTORY_GEMINI_CREDENTIAL_ID'}

def _regular_private(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Setup files must not use symlinks')
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(path, flags)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_size > 65536):
            raise ValueError('Bounded owner-only setup file required')
        raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError('Setup file exceeded its bound')
        return raw.decode('utf-8')


def _literal_settings(text, allowed=None):
    result = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        match = re.fullmatch(r'([A-Z][A-Z0-9_]*)=(.*)', line)
        if not match or (allowed is not None and match[1] not in allowed) or match[1] in result:
            raise ValueError('Unknown or duplicate owner setup setting')
        value = match[2].strip()
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except ValueError:
                raise ValueError('Use a literal quoted setup value') from None
        elif value.startswith("'"):
            if not value.endswith("'") or len(value) < 2:
                raise ValueError('Use a literal quoted setup value')
            value = value[1:-1]
        if not isinstance(value, str) or any(c in value for c in '\r\n\x00$'):
            raise ValueError('Use literal setup values; environment expansion is unsupported')
        result[match[1]] = value
    return result


def owner_settings(path):
    return _literal_settings(_regular_private(path),OWNER_KEYS)


def compose_environment(path):
    return _literal_settings(_regular_private(path))


def input_path(settings, key, default, *, repository):
    value = settings.get(key) or str(default)
    path = Path(value).expanduser()
    return path if path.is_absolute() else Path(repository) / path


def env_text(values):
    """Quote generated values for Compose; never evaluate shell substitutions."""
    lines = []
    for key, value in values.items():
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*', key) or not isinstance(value, str) or any(c in value for c in '\r\n\x00$'):
            raise ValueError('Literal generated Compose setting required')
        lines.append(key + '=' + json.dumps(value, ensure_ascii=False))
    return '\n'.join(lines) + '\n'
