import json, socket
from pathlib import Path
import requests
from server import EmbeddedHostServer

DEFAULT_SETTINGS = {"tone": "Parchment", "grain": 50, "still": False, "vol": 60, "tl": 75, "pace": 750}

def format_code(code):
    clean = code.replace("-", "").upper()[:6]
    return f"{clean[:3]}-{clean[3:]}" if len(clean) > 3 else clean

def discover_host(code, udp_port=8766, timeout=1.2):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(timeout)
    try:
        sock.sendto(f"TW_FIND:{code}".encode("utf-8"), ("255.255.255.255", udp_port))
        data, addr = sock.recvfrom(256)
        msg = data.decode("utf-8", errors="ignore").strip()
        if msg.startswith("TW_HERE:"): return f"http://{addr[0]}:{msg.split(':', 1)[1]}"
    except OSError:
        return None
    finally:
        sock.close()
    return None

class GameDatabase:
    def __init__(self, db_path="territory_wars.db", settings_path="settings.json", http_port=8765, udp_port=8766, host_url=None, req_timeout=3.0):
        self.db_path, self.settings_path, self.http_port, self.udp_port, self.req_timeout = db_path, Path(settings_path).expanduser(), http_port, udp_port, req_timeout
        self.base_url, self._server, self._session = host_url, None, requests.Session()

    def _ensure_host_server(self):
        if self._server is None: self._server = EmbeddedHostServer(self.db_path, self.http_port, self.udp_port); self._server.start()
        self.base_url = f"http://127.0.0.1:{self.http_port}"

    def close(self):
        self._session.close()

    def load_settings(self):
        settings = dict(DEFAULT_SETTINGS)
        if self.settings_path.exists():
            try: settings.update(json.loads(self.settings_path.read_text(encoding="utf-8")))
            except Exception: pass
        return settings

    def save_settings(self, settings):
        try: self.settings_path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
        except Exception: pass

    def create_match(self, size, host_id, host_name, style="Mixed", iq=2, map_type="Random"):
        self._ensure_host_server()
        res = self._session.post(f"{self.base_url}/match", json={"size": size, "host_id": host_id, "host_name": host_name, "style": style, "iq": iq, "map_type": map_type}, timeout=self.req_timeout).json()
        if "error" in res: raise RuntimeError(res["error"])
        return res["code"]

    def join_match(self, code, player_id, player_name):
        clean = code.replace("-", "").upper().strip()
        if len(clean) < 6: return False, "Codes have six characters."
        url = self.base_url or discover_host(clean, self.udp_port) or f"http://127.0.0.1:{self.http_port}"
        try:
            res = self._session.post(f"{url}/match/{clean}/join", json={"player_id": player_id, "player_name": player_name}, timeout=self.req_timeout).json()
            if res.get("ok"): self.base_url = url; return True, ""
            return False, res.get("err", "Could not join match.")
        except Exception:
            return False, "No host found on your network for that code."

    def leave_match(self, code, player_id):
        if not code or not self.base_url: return
        try: self._session.post(f"{self.base_url}/match/{code}/leave", json={"player_id": player_id}, timeout=self.req_timeout)
        except Exception: pass

    def get_match(self, code):
        if not code or not self.base_url: return None
        try: return self._session.get(f"{self.base_url}/match/{code}", timeout=self.req_timeout).json()
        except Exception: return None

    def start_match(self, code, game_state):
        if not code or not self.base_url: return
        self._session.post(f"{self.base_url}/match/{code}/start", json=game_state, timeout=self.req_timeout)

    def save_game_state(self, code, game_state):
        if not code or not self.base_url: return
        res = self._session.post(f"{self.base_url}/match/{code}/state", json=game_state, timeout=self.req_timeout).json()
        if "v" in res: game_state["v"] = res["v"]

    def post_chat(self, code, sender_id, sender_name, recipient_id, message):
        if not code or not self.base_url or not message.strip(): return
        try: self._session.post(f"{self.base_url}/match/{code}/chat", json={"sender_id": sender_id, "sender_name": sender_name, "recipient_id": recipient_id, "message": message}, timeout=self.req_timeout)
        except Exception: pass

    def get_chat(self, code, viewer_id, limit=80):
        if not code or not self.base_url: return []
        try: return self._session.get(f"{self.base_url}/match/{code}/chat", params={"viewer_id": viewer_id, "limit": limit}, timeout=self.req_timeout).json()
        except Exception: return []