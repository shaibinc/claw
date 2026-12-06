# Claw

**A small multi-agent system: one planner, three specialists, shared memory.** You give Claw a goal. The planner turns it into a brief, sends research, writing and review to specialist agents, loops until the reviewer approves, and hands back the result with a log of who did what.

Its first job is the one I run every week: research a topic and turn it into a LinkedIn post that passes review.

<!-- TODO: terminal recording of one run -->

```text
$ python -m claw "Write a LinkedIn post on what changed for AI agents in mobile apps this month"
Planning...
  · research_agent: AI agents in mobile apps, news from the last 30 days
  · writer_agent: first draft
  · reviewer_agent: CHANGES NEEDED
  · writer_agent: revision
  · reviewer_agent: APPROVED
```

## How it works

```mermaid
flowchart TB
  U["Goal from the user"] --> P["Planner agent<br/>Claude Opus 5.5"]
  M[("Memory<br/>lasting preferences")] -.->|"read at start"| P
  P -->|"remember"| M
  P -->|"topic"| R["Research agent<br/>web search"]
  P -->|"brief + fixes"| W["Writer agent"]
  P -->|"brief + draft"| V["Reviewer agent"]
  R -->|"facts + sources"| N[("Shared research notes")]
  N --> W
  N --> V
  V -->|"APPROVED or numbered fixes"| P
  P --> O["Final text + run log"]
```

- **Planner** (`claw/planner.py`): the only agent that decides. It sees the other agents as tools, so Claude picks the order, and it stops after two review rounds.
- **Research agent:** uses Anthropic's server-side web search and returns facts with source URLs.
- **Writer agent:** writes only from the brief and the shared notes, so it can't invent numbers.
- **Reviewer agent:** checks the draft against the brief and the notes, and returns a verdict instead of a rewrite.
- **Memory** (`claw/memory.py`): preferences the user states ("keep posts under 200 words") are saved, and every later run starts with them.

## Interesting decisions

**Agents as tools.** Each specialist is a normal function the planner can call. This keeps orchestration in one place, and Claude adapts the plan: skip research for an opinion piece, or run an extra revision when the review is harsh.

**Different models for different jobs.** The planner runs on Claude Opus 5.5 at high effort because it makes the decisions. Workers run on Claude Sonnet 5.5, which is cheaper for focused tasks. Both are environment variables.

**Shared notes instead of passing text around.** The research lives in one place that the writer and reviewer both read. The planner's context stays small, and the reviewer checks claims against the same sources the writer used.

**A reviewer that can't rewrite.** When the reviewer only lists fixes, the writer stays responsible for the text and each review round stays short.

**Hard stops.** The planner caps review rounds, and every runner has `max_iterations`, so a disagreement between agents can't loop forever.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # add ANTHROPIC_API_KEY, or run `ant auth login` once instead
python -m claw "Write a LinkedIn post about lessons from shipping an AI feature to 1M users"
```

## Add an agent

1. Write a system prompt and a function in `claw/workers.py` (for example `translate()`).
2. Wrap it as a `@beta_tool` in `build_tools()` in `claw/planner.py`, with a docstring that tells the planner when to use it.
3. Add one line about it to the planner's team list.

## What's next

- A Telegram front end, so I can send Claw a goal from my phone
- More specialists: an image prompt writer and a translator
- Run on a weekly schedule and leave the draft for approval

## License

MIT
