"""Command line: python -m claw "your goal" """

import sys

import anthropic
from dotenv import load_dotenv

load_dotenv()

from .planner import run  # noqa: E402


def main() -> None:
    goal = " ".join(sys.argv[1:]).strip()
    if not goal:
        sys.exit('Usage: python -m claw "Write a LinkedIn post about ..."')
    print("Planning...", flush=True)
    try:
        text, _ = run(goal)
    except anthropic.AuthenticationError:
        sys.exit("No credentials. Run `ant auth login` or set ANTHROPIC_API_KEY in .env.")
    except anthropic.RateLimitError:
        sys.exit("Rate limited. Try again in a minute.")
    except anthropic.APIStatusError as e:
        sys.exit(f"API error {e.status_code}: {e.message}")
    print("\n" + text)


if __name__ == "__main__":
    main()
