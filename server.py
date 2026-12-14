#!/usr/bin/env python3
"""KhetSense server — Python standard library only, no dependencies.
Run: python3 server.py  ->  http://localhost:8002
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from khetsense import advise

ROOT = Path(__file__).parent
SNAP = json.loads((ROOT / "data/kalimati_snapshot.json").read_text())
PREV = json.loads((ROOT / "data/kalimati_2026-12-11_partial.json").read_text())

def series_for(item):
    """Real series only: yesterday's published minimum -> today's minimum.
    Items without a yesterday value get a 1-point series and the engine
    honestly says no trend can be judged yet."""
    prev = PREV["items_min_only"].get(item["name"])
    return [prev, item["min"]] if prev is not None else [item["min"]]

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def send_json(self, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/":
            body = (ROOT / "static/index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        elif u.path == "/api/prices":
            self.send_json({"date": SNAP["date"], "prev_date": PREV["date"],
                            "source": SNAP["source"], "source_name": SNAP["source_name"],
                            "items": SNAP["items"]})
        elif u.path == "/api/advise":
            name = q.get("name", [""])[0]
            item = next((i for i in SNAP["items"] if i["name"] == name), None)
            if not item:
                self.send_json({"error": "unknown crop"}); return
            def num(key):
                try: return float(q[key][0])
                except Exception: return None
            out = advise(name, series_for(item), item["avg"],
                         num("local"), num("qty"), num("km"))
            out.update({"unit": item["unit"], "min": item["min"], "max": item["max"],
                        "date": SNAP["date"], "prev_date": PREV["date"]})
            self.send_json(out)
        else:
            self.send_response(404); self.end_headers()

if __name__ == "__main__":
    print("KhetSense at http://localhost:8002  (prices:", SNAP["date"], ")")
    ThreadingHTTPServer(("127.0.0.1", 8002), H).serve_forever()
