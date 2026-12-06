import os

# The planner makes the decisions; workers do focused, cheaper jobs.
PLANNER_MODEL = os.getenv("CLAW_PLANNER_MODEL", "claude-opus-5-5")
WORKER_MODEL = os.getenv("CLAW_WORKER_MODEL", "claude-sonnet-5-5")

# If a safety classifier declines, the API retries on a suitable model in the same call.
FALLBACK = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
