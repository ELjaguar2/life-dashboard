"""Lecture (seule) de l'état de HA via le Supervisor : météo."""
import os, json, time, urllib.request
import db

_cache = {}

def _get(path):
    tok = os.environ.get("SUPERVISOR_TOKEN")
    if not tok:
        return None
    rq = urllib.request.Request("http://supervisor/core/api/" + path, headers={"Authorization": "Bearer " + tok})
    try:
        return json.load(urllib.request.urlopen(rq, timeout=4))
    except Exception:
        return None

COND = {"sunny": ("Ensoleillé", "☀"), "clear-night": ("Nuit claire", "☾"), "cloudy": ("Nuageux", "☁"),
        "partlycloudy": ("Éclaircies", "⛅"), "rainy": ("Pluie", "☂"), "pouring": ("Fortes pluies", "☂"),
        "snowy": ("Neige", "❄"), "snowy-rainy": ("Neige fondue", "❄"), "fog": ("Brouillard", "≋"),
        "windy": ("Venteux", "≈"), "windy-variant": ("Venteux", "≈"), "lightning": ("Orage", "ϟ"),
        "lightning-rainy": ("Orage", "ϟ"), "hail": ("Grêle", "❄"), "exceptional": ("Exceptionnel", "!")}

def _entity(conn):
    r = conn.execute("SELECT value FROM config WHERE key='weather_entity'").fetchone()
    if r and r[0]:
        return r[0]
    hit = _cache.get("found")
    if hit and time.time() - hit[0] < 3600:
        return hit[1]
    ent = ""
    for s in _get("states") or []:
        if s.get("entity_id", "").startswith("weather."):
            ent = s["entity_id"]; break
    _cache["found"] = (time.time(), ent)
    return ent

def weather(conn):
    hit = _cache.get("w")
    if hit and time.time() - hit[0] < 120:
        return hit[1]
    ent, out = _entity(conn), None
    if ent:
        st = _get("states/" + ent)
        if st and st.get("state") not in ("unavailable", "unknown"):
            a = st.get("attributes", {})
            label, icon = COND.get(st["state"], (st["state"], "·"))
            out = {"temp": a.get("temperature"), "unit": a.get("temperature_unit", "°C"),
                   "label": label, "icon": icon, "humidity": a.get("humidity")}
    _cache["w"] = (time.time(), out)
    return out

def call_service(domain, service, data, timeout=90):
    """Appelle un service HA avec réponse (usage, pas de modification de config)."""
    tok = os.environ.get("SUPERVISOR_TOKEN")
    if not tok:
        raise RuntimeError("pas de jeton Supervisor")
    rq = urllib.request.Request("http://supervisor/core/api/services/%s/%s?return_response" % (domain, service),
                                data=json.dumps(data).encode("utf-8"),
                                headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(rq, timeout=timeout))

def find_entity(conn, key, prefix):
    r = conn.execute("SELECT value FROM config WHERE key=?", (key,)).fetchone()
    if r and r[0]:
        return r[0]
    for s in _get("states") or []:
        if s.get("entity_id", "").startswith(prefix):
            return s["entity_id"]
    return ""
