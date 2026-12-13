import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

LATEST = "/tmp/latest_gps.json"
LOG = "/tmp/android_gps.jsonl"


def save_atomic(obj):
    tmp = f"{LATEST}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, LATEST)


def to_f(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        return float(v)
    except ValueError:
        return None


class Handler(BaseHTTPRequestHandler):
    def handle_any(self, method):
        u = urlparse(self.path)
        qs = {k: v[0] for k, v in parse_qs(u.query).items() if v}
        n = int(self.headers.get("Content-Length", 0) or 0)
        body = {}
        if n > 0:
            raw = self.rfile.read(n).decode("utf-8", errors="replace")
            try:
                d = json.loads(raw)
                body = d if isinstance(d, dict) else {"raw": d}
            except Exception:
                pq = parse_qs(raw)
                body = {k: v[0] for k, v in pq.items() if v} if pq else {"raw": raw}

        m = {**body, **qs}
        lat = to_f(m.get("lat") or m.get("latitude"))
        lon = to_f(m.get("lon") or m.get("lng") or m.get("longitude"))
        spd = to_f(m.get("spd") or m.get("speed"))
        alt = to_f(m.get("alt") or m.get("altitude"))

        rec = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "lat": lat,
            "lon": lon,
            "alt": alt,
            "speed": spd,
            "source": "android",
            "method": method,
            "raw_payload": m,
        }
        save_atomic(rec)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        print(f"[{method}] lat={lat} lon={lon} spd={spd} alt={alt}", flush=True)
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def do_GET(self):
        self.handle_any("GET")

    def do_POST(self):
        self.handle_any("POST")

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    print("Listening on 0.0.0.0:8765...", flush=True)
    HTTPServer(("0.0.0.0", 8765), Handler).serve_forever()