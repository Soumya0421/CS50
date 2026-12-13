import argparse, sys
from pathlib import Path
from db import GameDatabase
from ui import TerritoryWarsApp
from ui_config import DEFAULT_CONFIG

def _base_dir():
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent

def main():
    base = _base_dir()
    parser = argparse.ArgumentParser(description="Territory Wars: Conquest — Hand-inked turn-based strategy game")
    parser.add_argument("--db", default=str(base / "territory_wars.db"), help="Path to SQLite database file.")
    parser.add_argument("--settings", default=str(base / "settings.json"), help="Path to local settings JSON file.")
    parser.add_argument("--host", default=None, help="Optional host URL (e.g. http://192.168.1.5:8765) to bypass UDP discovery.")
    parser.add_argument("--port", type=int, default=8765, help="Local FastAPI HTTP port for hosting (default: 8765).")
    parser.add_argument("--udp-port", type=int, default=8766, help="UDP broadcast port for LAN discovery (default: 8766).")
    parser.add_argument("--width", type=int, default=DEFAULT_CONFIG.window.width, help="Initial window width.")
    parser.add_argument("--height", type=int, default=DEFAULT_CONFIG.window.height, help="Initial window height.")
    parser.add_argument("--fullscreen", action="store_true", help="Launch in fullscreen mode.")
    parser.add_argument("--fps", type=int, default=DEFAULT_CONFIG.window.fps, help="Target frames per second.")
    args = parser.parse_args()
    config = DEFAULT_CONFIG.replace(window=DEFAULT_CONFIG.window.replace(width=args.width, height=args.height, fullscreen=args.fullscreen, fps=args.fps))
    db = GameDatabase(db_path=args.db, settings_path=args.settings, http_port=args.port, udp_port=args.udp_port, host_url=args.host)
    try: TerritoryWarsApp(db=db, config=config).run()
    finally: db.close()
    return 0

if __name__ == "__main__": sys.exit(main())