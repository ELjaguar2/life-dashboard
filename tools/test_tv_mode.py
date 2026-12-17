"""Mode télé (0.8.1) : python tools/test_tv_mode.py  (serveur local sur LD_PORT=8199, base de test avec une tâche ouverte)."""
import http.client, sys
sys.stdout.reconfigure(encoding="utf-8")
def get(path, ua="Mozilla/5.0 (iPad; CPU OS 9_3 like Mac OS X) AppleWebKit/601.1", cookie=None, method="GET"):
    h = http.client.HTTPConnection("127.0.0.1", 8199); hd = {"User-Agent": ua}
    if cookie: hd["Cookie"] = cookie
    h.request(method, path, headers=hd); r = h.getresponse(); body = r.read().decode("utf-8")
    return r, body
def ok(c, w):
    print(("OK   " if c else "ECHEC"), w)
    if not c: sys.exit(1)
TV = "Mozilla/5.0 (Linux; Android 12; Google TV Streamer Build/STT1; wv) AppleWebKit/537.36 Chrome/120 Safari/537.36"
PHONE = "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"
S = "Saisie rapide"
r, b = get("/"); ok(S in b, "iPad : bouton présent")
r, b = get("/", ua=TV); ok(S not in b, "Android sans Mobile (secours) : bouton absent")
r, b = get("/", ua=PHONE); ok(S in b, "téléphone Android (Mobile) : bouton présent")
r, b = get("/?tv=1"); ok(S not in b and "ld_tv=1" in (r.getheader("Set-Cookie") or ""), "?tv=1 sur iPad : bouton absent + cookie")
r, b = get("/?tv=1"); ok('action="do/task/' in b and "done?tv=1" in b, "formulaires de tâches gardent tv=1")
r, b = get("/?frag=1&tv=1"); ok(S not in b, "rafraîchissement ?frag=1&tv=1 : bouton absent")
r, b = get("/?frag=1"); ok(S in b, "rafraîchissement sans tv sur iPad : bouton présent")
r, b = get("/", cookie="ld_tv=1"); ok(S not in b, "cookie mémorisé : bouton absent")
r, b = get("/?tv=0", ua=TV, cookie="ld_tv=1"); ok(S in b and "Max-Age=0" in (r.getheader("Set-Cookie") or ""), "?tv=0 force l'affichage et efface le cookie")
r, b = get("/saisie?tv=1"); ok(r.status == 200 and "Poids" in b, "/saisie reste accessible directement")
r, b = get("/do/task/999999/done?tv=1", method="POST"); ok(r.status == 303 and "tv=1" in r.getheader("Location"), "redirection après action garde tv=1 : " + r.getheader("Location"))
r, b = get("/do/task/999999/done", ua=TV, method="POST"); ok("tv=1" in r.getheader("Location"), "idem via détection Android")
print("OK TOUT")
