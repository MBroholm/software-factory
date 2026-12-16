"""Image-owned coding instructions shared by execution and native verification."""
from pathlib import Path

from .identity import canonical
from .registry import Held

CODING_PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "coding-agent.md"


def coding_prompt(approved_payload):
    instructions = CODING_PROMPT.read_text(encoding="utf-8")
    if not instructions.strip():
        raise Held("nonempty coding instructions required")
    return instructions + canonical(approved_payload)
