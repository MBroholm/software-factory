"""Canonical executor identities; never accepts Engine options."""

import hashlib
import json
import uuid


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


def identifier(value):
    try:
        if not isinstance(value, str) or str(uuid.UUID(value)) != value:
            raise ValueError()
    except (ValueError, TypeError, AttributeError):
        raise ValueError("canonical UUID required") from None
    return value


def configuration_hash(reference, configuration, deadline):
    return digest(
        {
            "execution": {
                k: v for k, v in reference.items() if k != "configuration_hash"
            },
            "configuration": configuration,
            "deadline": deadline,
        }
    )
