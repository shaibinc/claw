"""The planner agent: breaks a goal into steps and hands each one to a specialist."""

from __future__ import annotations

from dataclasses import dataclass, field

import anthropic
from anthropic import beta_tool

from . import workers
from .config import FALLBACK, PLANNER_MODEL
from .memory import all_facts, remember

PLANNER = """You are the planner in a small team of agents. You never write the final text yourself.
Your team:
- research_agent: finds current facts with sources
- writer_agent: writes from a brief and research notes
- reviewer_agent: checks a draft and returns APPROVED or a list of fixes

How to work:
1. Turn the user's goal into a clear brief (audience, format, length, rules).
2. Research first when the goal needs facts that may have changed.
3. Write, then review. If the reviewer asks for changes, send the fixes back to the writer.
   Stop after 2 review rounds even if small issues remain, and say what is left.
4. Use remember for lasting preferences the user states (tone, length, topics to avoid).
Finish with the final text, then one line on what each agent did.

What you know about the user:
{memory}"""


@dataclass
class Trace:
    steps: list[str] = field(default_factory=list)

    def log(self, line: str) -> None:
        self.steps.append(line)
        print(f"  · {line}", flush=True)


def build_tools(trace: Trace) -> list:
    # The notes are kept here so the writer and reviewer always see the same research.
    notes: dict[str, str] = {"text": ""}

    @beta_tool
    def research_agent(topic: str) -> str:
        """Ask the research agent to find current facts, with sources, on a topic.

        Args:
            topic: What to research, as specific as possible.
        """
        trace.log(f"research_agent: {topic}")
        notes["text"] = workers.research(topic)
        return notes["text"]

    @beta_tool
    def writer_agent(brief: str, fixes: str = "") -> str:
        """Ask the writer agent for a draft. Pass the reviewer's fixes when asking for a revision.

        Args:
            brief: Audience, format, length and rules for the text.
            fixes: Numbered fixes from the reviewer, empty for a first draft.
        """
        trace.log("writer_agent: " + ("revision" if fixes else "first draft"))
        full = brief + (f"\n\nApply these fixes from review:\n{fixes}" if fixes else "")
        return workers.write(full, notes["text"])

    @beta_tool
    def reviewer_agent(brief: str, draft: str) -> str:
        """Ask the reviewer agent to check a draft against the brief and the research notes.

        Args:
            brief: The same brief the writer received.
            draft: The draft to check.
        """
        verdict = workers.review(brief, notes["text"], draft)
        trace.log("reviewer_agent: " + verdict.splitlines()[0][:60])
        return verdict

    return [research_agent, writer_agent, reviewer_agent, remember]


def run(goal: str) -> tuple[str, Trace]:
    trace = Trace()
    client = anthropic.Anthropic()
    runner = client.beta.messages.tool_runner(
        model=PLANNER_MODEL,
        max_tokens=16000,
        system=PLANNER.format(memory=all_facts()),
        tools=build_tools(trace),
        messages=[{"role": "user", "content": goal}],
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},
        max_iterations=15,
        **FALLBACK,
    )
    final = runner.until_done()
    if final.stop_reason == "refusal":
        return "The planner declined this request.", trace
    return "".join(b.text for b in final.content if b.type == "text").strip(), trace
