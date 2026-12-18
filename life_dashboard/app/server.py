import os, json, secrets, datetime, hmac, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import db, api, crud, views, render, score, ai, sport, sportpage, voice, meals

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
    _tvflag = False
    _ck = None
    def _tv(self, q):
        """Mode télé (sans « Saisie rapide ») : ?tv=1 (méthode principale, ?tv=0 pour forcer l'inverse),
        puis cookie mémorisé, puis secours : appareil Android sans « Mobile » (WebView Google TV)."""
        t = q.get("tv")
        if t in ("0", "1"):
            self._ck = "ld_tv=1; Max-Age=31536000; Path=/" if t == "1" else "ld_tv=; Max-Age=0; Path=/"
            return t == "1"
        if "ld_tv=1" in (self.headers.get("Cookie") or ""):
            return True
        ua = self.headers.get("User-Agent") or ""
        return "Android" in ua and "Mobile" not in ua
    def _send(self, code, body, ctype="application/json"):
        b = (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-cache")
        if self._ck: self.send_header("Set-Cookie", self._ck)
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
        self._tvflag = self._tv(q)
        if path == "/health":
            return self._send(200, {"ok": True})
        if method == "GET" and path in ("/", "/saisie", "/reglages", "/sport"):
            return self._page(path, q)
        if method == "GET" and path.startswith("/static/"):
            return self._static(path[8:])
        if method == "POST" and path.startswith("/do/sport/"):
            return self._sport(path[10:])
        if method == "POST" and path.startswith("/do/"):
            return self._action(path[4:])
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
    def _static(self, fn):
        """Illustrations d'exercices (JPEG générés par l'utilisateur avec un outil d'IA) : fichiers publics, cache 24 h."""
        import re
        p = os.path.join(os.path.dirname(sport.STATIC_EX), fn) if re.match(r"^(ex/[a-z0-9-]+|course-3d)\.jpg$", fn) else ""
        if not p or not os.path.isfile(p):
            return self._send(404, {"error": "introuvable"})
        b = open(p, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(b)
    MSG = {"task": "Tâche faite, bravo !", "event": "C'est noté.", "metric": "Mesure enregistrée.",
           "demo": "Mode démo : rien n'a été enregistré.", "demo_on": "Mode démo activé.", "demo_off": "Mode démo désactivé.",
           "err": "Saisie non valide.", "cfg": "Réglages enregistrés."}
    def _redirect(self, to):
        if self._tvflag and "tv=" not in to:
            to += ("&" if "?" in to else "?") + "tv=1"
        self.send_response(303); self.send_header("Location", to); self.send_header("Content-Length", "0")
        self.end_headers()
    def _page(self, path, q):
        c = db.connect()
        try:
            v = views.get(c, det=(path == "/"), tv=self._tvflag); msg = self.MSG.get(q.get("m", ""), "")
            if path == "/" and q.get("frag"):
                return self._send(200, render.fragment(v), "text/html")
            if path == "/":
                if not v["demo"]: ai.maybe_generate()
                return self._send(200, render.dashboard(v, msg), "text/html")
            if path == "/sport":
                return self._send(200, sportpage.page(c, v, self._tv(q)), "text/html")
            if path == "/reglages":
                cfg = {r[0]: r[1] for r in c.execute("SELECT key,value FROM config WHERE key!='api_token'")}
                return self._send(200, render.reglages(v, score.compute(c), cfg, msg), "text/html")
            acts, seen = [], set()
            for r in c.execute("SELECT action, name FROM recurring WHERE active=1 ORDER BY every_days"):
                acts.append((r[0], r[1])); seen.add(r[0])
            for r in c.execute("SELECT action FROM events GROUP BY action ORDER BY COUNT(*) DESC LIMIT 12"):
                if r[0] not in seen and len(acts) < 12: acts.append((r[0], r[0].capitalize()))
            if v["demo"] and not acts:
                acts = [("changer les draps", "Draps"), ("sport", "Sport"), ("aspirateur", "Aspirateur"), ("plantes", "Plantes")]
            lw = v["weight"]["last"] if v["weight"]["last"] else None
            return self._send(200, render.saisie(v, acts, lw, msg), "text/html")
        finally:
            c.close()
    def _sport(self, what):
        c = db.connect()
        try:
            b = self._body()
            if what == "state":
                set_ok = isinstance(b, dict) and b.get("phase") in ("run", "recap")
                sport.set_state(c, b if set_ok else None)
                return self._send(200, {"ok": True})
            if what == "abort":
                sport.set_state(c, None); return self._send(200, {"ok": True})
            if what == "finish":
                return self._send(200, sport.finish(c, b, views.is_demo(c)))
            return self._send(404, {"error": "introuvable"})
        except (api.ApiError, ValueError, TypeError) as e:
            return self._send(400, {"error": str(e)})
        finally:
            c.close()
    def _action(self, what):
        n = int(self.headers.get("Content-Length") or 0)
        form = {k: v[0] for k, v in parse_qs(self.rfile.read(min(n, 5000)).decode("utf-8", "replace")).items()}
        c = db.connect()
        try:
            if what == "config":
                ok = {"w_sleep", "w_goals", "w_tasks", "w_regularity", "sleep_goal_h", "calories_goal", "streak_min_score", "ai_auto"}
                try:
                    for k, val in form.items():
                        if k in ok:
                            x = float(val.replace(",", "."))
                            if x < 0 or x > (100 if k.startswith("w_") else 100000): raise ValueError
                            if k == "ai_auto": x = 1 if x else 0
                            c.execute("INSERT OR REPLACE INTO config(key,value) VALUES(?,?)", (k, ("%g" % x)))
                    c.commit()
                except ValueError:
                    return self._redirect("../reglages?m=err")
                return self._redirect("../reglages?m=cfg")
            if what == "demo":
                on = form.get("state") == "on"
                c.execute("INSERT OR REPLACE INTO config(key,value) VALUES('demo',?)", ("1" if on else "0",)); c.commit()
                return self._redirect("../?m=" + ("demo_on" if on else "demo_off"))
            back = "../saisie" if what in ("event", "metric") else "../"
            if views.is_demo(c):
                return self._redirect(back + "?m=demo")
            try:
                if what.startswith("task/") and what.endswith("/done"):
                    crud.handle(c, "POST", ["tasks", what.split("/")[1], "done"], {}, lambda: {}); code = "task"
                elif what == "event":
                    b = {"action": form.get("action", ""), "source": "dashboard"}
                    api.add_event(c, b); code = "event"
                elif what == "metric":
                    b = {"kind": form.get("kind"), "value": form.get("value") or None, "source": "dashboard"}
                    if form.get("bed"): b["bed"], b["wake"] = form.get("bed"), form.get("wake")
                    if form.get("add") and b["value"] is not None and b["kind"] == "calories":
                        meals.add(c, {"description": "Calories ajoutées", "kcal": b["value"]})
                    else:
                        if form.get("add") and b["value"] is not None:
                            old = c.execute("SELECT value FROM metrics WHERE kind=? AND day=?", (b["kind"], api.today().isoformat())).fetchone()
                            b["value"] = float(b["value"]) + (old[0] if old else 0)
                        crud._put_metric(c, b)
                    code = "metric"
                else:
                    code = "err"
            except (api.ApiError, ValueError):
                code = "err"
            return self._redirect(back + "?m=" + code)
        finally:
            c.close()
    def _dispatch(self, c, method, p, q):
        if p == "events" and method == "POST": return api.add_event(c, self._body())
        if p == "events" and method == "GET": return api.list_events(c, q)
        if p.startswith("events/") and method == "DELETE": return api.delete_event(c, int(p[7:]))
        if p == "last" and method == "GET": return api.last_time(c, q)
        if p == "alias" and method == "POST": return api.add_alias(c, self._body())
        if p == "summary" and method == "GET": return api.summary(c)
        if p == "score" and method == "GET": return score.record(c)[0]
        if p == "suggestions" and method == "GET": return ai.status(c)
        if p == "suggestions/refresh" and method == "POST":
            slot = ai.slot_due(c) or ("pm" if api.now().hour >= 12 else "am")
            if ai.calls_today(c) >= ai.MAX_PER_DAY: raise api.ApiError(429, "plafond de %d appels IA par jour atteint" % ai.MAX_PER_DAY)
            res, err = ai.generate(slot)
            if err: raise api.ApiError(502, err)
            return {"ok": True, "slot": slot, "suggestions": res, "calls_today": ai.calls_today(c)}
        r = voice.handle(c, method, p.split("/"), q, self._body)
        if r is not None: return r
        r = meals.handle(c, method, p.split("/"), q, self._body)
        if r is not None: return r
        r = sport.handle(c, method, p.split("/"), q, self._body)
        if r is not None: return r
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
