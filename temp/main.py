"""Entry point for Territory Wars: Conquest (Python + Pygame + SQLite)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from db import GameDatabase
from ui import TerritoryWarsApp


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Territory Wars: Conquest — Hand-inked turn-based strategy game (Pygame + SQLite)"
    )
    parser.add_argument(
        "--db",
        default=str(Path(__file__).resolve().parent / "territory_wars.db"),
        help="Path to the SQLite database file (share this file across instances for multiplayer).",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=1200,
        help="Initial window width in pixels (default: 1200).",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=820,
        help="Initial window height in pixels (default: 820).",
    )
    args = parser.parse_args()

    db = GameDatabase(args.db)
    try:
        app = TerritoryWarsApp(db=db, width=args.width, height=args.height)
        app.run()
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
