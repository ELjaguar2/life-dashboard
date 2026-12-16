import os, json, secrets, datetime, hmac, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import db, api, crud

PORT = int(os.environ.get("LD_PORT", "8099"))
OPTIONS = "/data/options.json"
INGRESS_IP = "172.30.32.2"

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

def detect_tz():
    tok = os.environ.get("SUPERVISOR_TOKEN")
    name = os.environ.get("TZ") or "Europe/Paris"
    if tok:
        try:
            rq = urllib.request.Request("http://supervisor/core/api/config",
                                        headers={"Authorization": "Bearer " + tok})
            name = json.load(urllib.request.urlopen(rq, timeout=5)).get("time_zone") or name
        except Exception:
            pass
    api.set_tz(name)
    return name

TOKEN = ""

PAGE = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="60"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Life Dashboard</title><style>
body{margin:0;padding:24px;background:#0f1b3d;color:#fff;font-family:"Helvetica Neue",Helvetica,Arial,sans-serif}
h1{font-weight:200;font-size:40px}p{font-size:22px;opacity:.85}</style></head><body>
<h1>Life Dashboard</h1><p>%(message)s</p></body></html>"""

class H(BaseHTTPRequestHandler):
    server_version = "LD/0.3"
    def log_message(self, *a):
        pass
    def _send(self, code, body, ctype="application/json"):
        b = (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(b)
    def _authorized(self):
        if self.client_address[0] == INGRESS_IP:
            return True
        h = self.headers.get("Authorization", "")
        return h.startswith("Bearer ") and hmac.compare_digest(h[7:], TOKEN)
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 100000:
            raise api.ApiError(413, "corps trop gros")
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except ValueError:
            raise api.ApiError(400, "JSON invalide")
    def _route(self, method):
        u = urlparse(self.path)
        path = u.path.rstrip("/") or "/"
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if path == "/health":
            return self._send(200, {"ok": True})
        if path == "/" and method == "GET":
            c = db.connect()
            try:
                return self._send(200, PAGE % {"message": api.summary(c)["message"]}, "text/html")
            finally:
                c.close()
        if not path.startswith("/api/"):
            return self._send(404, {"error": "introuvable"})
        if not self._authorized():
            return self._send(401, {"error": "jeton manquant ou invalide"})
        c = db.connect()
        try:
            r = self._dispatch(c, method, path[5:], q)
            return self._send(200, r)
        except api.ApiError as e:
            return self._send(e.code, {"error": e.msg})
        finally:
            c.close()
    def _dispatch(self, c, method, p, q):
        if p == "events" and method == "POST": return api.add_event(c, self._body())
        if p == "events" and method == "GET": return api.list_events(c, q)
        if p.startswith("events/") and method == "DELETE": return api.delete_event(c, int(p[7:]))
        if p == "last" and method == "GET": return api.last_time(c, q)
        if p == "alias" and method == "POST": return api.add_alias(c, self._body())
        if p == "summary" and method == "GET": return api.summary(c)
        r = crud.handle(c, method, p.split("/"), q, self._body)
        if r is not None: return r
        raise api.ApiError(404, "route inconnue : %s %s" % (method, p))
    def do_GET(self): self._route("GET")
    def do_POST(self): self._route("POST")
    def do_PATCH(self): self._route("PATCH")
    def do_PUT(self): self._route("PUT")
    def do_DELETE(self): self._route("DELETE")

if __name__ == "__main__":
    db.init()
    TOKEN = get_token()
    detect_tz()
    ThreadingHTTPServer.daemon_threads = True
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
