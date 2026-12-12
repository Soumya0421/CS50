# Territory Wars: Conquest (Python + Pygame + SQLite)

A full Python rewrite of **Territory Wars: Conquest** — a hand-inked, parchment-map turn-based strategy game featuring a **Pygame** UI, **SQLite (WAL mode)** database connections for multiplayer lobbies, live game sync, chat, settings, and match history, plus a **pure-Python procedural medieval ambient soundtrack**.

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

## Multiplayer via SQL

By default, the game connects to `territory_wars.db` in the project directory using SQLite WAL mode (`PRAGMA journal_mode=WAL`).

- **Local / multi-window multiplayer**: Launch two or more instances of `python main.py`. Create a match in one window to get a 6-character share code (e.g. `K7P-4M2`), then join with that code in another window.
- **Shared-folder LAN multiplayer**: Point all players to a shared `.db` path:
  ```bash
  python main.py --db /path/to/shared/territory_wars.db
  ```

## Controls & Hotkeys

- **Click** one of your territories, then an adjacent tile to **claim** (empty), **march** (friendly), or **attack** (enemy).
- **E** — End turn
- **M** — Mute / unmute procedural music
- **C** — Toggle Council Chat (global & private whispers)
- **H** — Open How to Play
- **F** — Toggle fullscreen
- **Esc** — Clear selection / close overlays

## Project Structure

- `main.py` — CLI entry point (`--db`, `--width`, `--height`)
- `ui.py` — Complete Pygame UI (parchment texture renderer, all 8 screens, 12×12 board, deceptive Oracle panel, Council Chat drawer, spinning d20 combat overlay, victory screen, settings)
- `icons.py` — Hand-inked vector icons, terrain art, chess/warband silhouettes, and fort badges
- `game_rules.py` — Deterministic map generator (Highlands, Archipelago, Fortress, Wildwood), energy economy, combat d20 rules, and turn resolution
- `ai.py` — AI commanders (Aggressive, Defensive, Economic, Mixed; Novice/Skilled/Cunning) and battle taunts
- `oracle.py` — The deceptive Oracle advisor with inflated scores and false omens
- `db.py` — SQLite schema & queries (`matches`, `match_players`, `chat_messages`, `settings`, `match_history`)
- `audio.py` — Pure-Python medieval drone, harp pluck, and war-drum synthesizer
