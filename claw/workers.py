"""Specialist agents. Each one has a narrow job, its own prompt and only the tools it needs."""

from __future__ import annotations

import anthropic

from .config import FALLBACK, WORKER_MODEL

client = anthropic.Anthropic()

WEB_SEARCH = {"type": "web_search_20260318", "name": "web_search", "max_uses": 5}

RESEARCHER = """You are a research agent. Find current, specific facts on the topic you are given.
Return 5 to 8 bullet points. Each bullet has one concrete fact (a number, a name, a date, a release)
and the source URL. Prefer primary sources. Say plainly when something could not be verified."""

WRITER = """You are a writing agent. Write exactly what the brief asks for, in plain, direct English.
Follow every rule in the brief. Use only facts from the research notes; never invent numbers.
Return only the finished text, with no preamble."""

REVIEWER = """You are a strict reviewing agent. Check the draft against the brief and the research notes.
Return a short verdict: APPROVED, or CHANGES NEEDED followed by a numbered list of specific fixes
(rule broken, claim not backed by the notes, weak opening, too long). Do not rewrite the draft."""


def _run(system: str, prompt: str, tools: list | None = None, effort: str = "medium") -> str:
    runner = client.beta.messages.tool_runner(
        model=WORKER_MODEL,
        max_tokens=16000,
        system=system,
        tools=tools or [],
        messages=[{"role": "user", "content": prompt}],
        thinking={"type": "adaptive"},
        output_config={"effort": effort},
        max_iterations=10,
        **FALLBACK,
    )
    final = runner.until_done()
    if final.stop_reason == "refusal":
        return "The worker declined this request."
    return "".join(b.text for b in final.content if b.type == "text").strip()


def research(topic: str) -> str:
    return _run(RESEARCHER, f"Research this topic:\n{topic}", tools=[WEB_SEARCH])


def write(brief: str, notes: str) -> str:
    return _run(WRITER, f"<brief>\n{brief}\n</brief>\n\n<research_notes>\n{notes}\n</research_notes>")


def review(brief: str, notes: str, draft: str) -> str:
    return _run(
        REVIEWER,
        f"<brief>\n{brief}\n</brief>\n\n<research_notes>\n{notes}\n</research_notes>\n\n<draft>\n{draft}\n</draft>",
        effort="high",
    )
