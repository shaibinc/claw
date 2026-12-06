"""Long-term memory shared by all agents: a small JSON file of facts and preferences."""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

from anthropic import beta_tool

MEMORY_FILE = Path(os.getenv("CLAW_MEMORY", Path.home() / ".claw" / "memory.json"))


def _load() -> list[dict]:
    return json.loads(MEMORY_FILE.read_text()) if MEMORY_FILE.exists() else []


def all_facts() -> str:
    facts = _load()
    return "\n".join(f"- {f['fact']}" for f in facts) or "(nothing saved yet)"


@beta_tool
def remember(fact: str) -> str:
    """Save a lasting fact or preference about the user or their work, so future runs can use it.
    Save only things that will still be true next week.

    Args:
        fact: One short sentence, for example "Prefers posts under 200 words".
    """
    facts = _load()
    if any(f["fact"].lower() == fact.lower() for f in facts):
        return "Already saved."
    facts.append({"fact": fact, "saved": date.today().isoformat()})
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    MEMORY_FILE.write_text(json.dumps(facts, indent=2))
    return "Saved."
