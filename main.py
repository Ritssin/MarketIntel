"""CLI entrypoint for the Market Intelligence Agent."""

from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# Load .env from project directory regardless of CWD
load_dotenv(_ROOT / ".env")


def main() -> int:
    try:
        from agent import run
    except ImportError as e:
        print("Import error — install dependencies: pip install -r requirements.txt", file=sys.stderr)
        print(e, file=sys.stderr)
        return 1

    try:
        snapshot = run()
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    except Exception as e:  # noqa: BLE001 — top-level CLI reporting
        print(f"Agent failed: {e}", file=sys.stderr)
        return 1

    print(snapshot.market_summary)
    print()
    print(snapshot.news_summary)
    print()
    print("--- LLM briefing ---")
    print()
    print(snapshot.briefing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
