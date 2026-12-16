import os, json, secrets, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import db

PORT = 8099
OPTIONS = "/data/options.json"

def get_token():
    c = db.connect()
    try:
        opt = ""
        if os.path.exists(OPTIONS):
            opt = json.load(open(OPTIONS)).get("api_token") or ""
        if opt:
            return opt
        r = c.execute("SELECT value FROM config WHERE key='api_token'").fetchone()
        if r:
            return r[0]
        t = secrets.token_urlsafe(24)
        c.execute("INSERT INTO config(key,value) VALUES('api_token',?)", (t,))
        c.commit()
        return t
    finally:
        c.close()

PAGE = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="60"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Life Dashboard</title><style>
body{margin:0;padding:24px;background:#0f1b3d;color:#fff;font-family:"Helvetica Neue",Helvetica,Arial,sans-serif}
h1{font-weight:200;font-size:40px}p{font-size:22px;opacity:.85}</style></head><body>
<h1>Life Dashboard</h1><p>Base prête : %(events)d événements, %(tasks)d tâches.</p>
<p>%(now)s</p></body></html>"""

class H(BaseHTTPRequestHandler):
    server_version = "LD/0.1"
    def log_message(self, *a):  # pas de log par requête (RAM / SD)
        pass
    def _send(self, code, body, ctype):
        b = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"
        if path == "/health":
            return self._send(200, json.dumps({"ok": True}), "application/json")
        if path == "/":
            c = db.connect()
            n = {t: c.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("events", "tasks")}
            c.close()
            n["now"] = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
            return self._send(200, PAGE % n, "text/html")
        self._send(404, "not found", "text/plain")

if __name__ == "__main__":
    db.init()
    get_token()
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
