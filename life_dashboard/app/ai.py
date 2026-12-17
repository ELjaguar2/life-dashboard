"""Suggestions IA : au plus 2 appels par jour, via l'entité AI Task de HA (la clé API reste dans HA)."""
import json, threading, datetime
import db, api, crud, ha, score

MAX_PER_DAY = 2
_busy = threading.Lock()

def _cfg(c, k, d=""):
    r = c.execute("SELECT value FROM config WHERE key=?", (k,)).fetchone()
    return r[0] if r and r[0] is not None else d

def calls_today(c):
    v = _cfg(c, "ai_calls")
    day, _, n = v.partition(":")
    return int(n) if day == api.today().isoformat() and n.isdigit() else 0

def _bump(c):
    c.execute("INSERT OR REPLACE INTO config(key,value) VALUES('ai_calls',?)",
              ("%s:%d" % (api.today().isoformat(), calls_today(c) + 1),))
    c.commit()

def slot_due(c):
    h, td = api.now().hour, api.today().isoformat()
    have = set(r[0] for r in c.execute("SELECT slot FROM suggestions WHERE day=?", (td,)))
    if h >= 17 and "pm" not in have: return "pm"
    if 6 <= h < 17 and "am" not in have: return "am"
    return None

def has_data(c):
    since = (api.today() - datetime.timedelta(days=7)).isoformat()
    return bool(c.execute("SELECT 1 FROM metrics WHERE day>=? LIMIT 1", (since,)).fetchone()
                or c.execute("SELECT 1 FROM events WHERE substr(ts,1,10)>=? LIMIT 1", (since,)).fetchone()
                or c.execute("SELECT 1 FROM goals WHERE active=1 LIMIT 1").fetchone()
                or c.execute("SELECT 1 FROM tasks WHERE status='todo' LIMIT 1").fetchone())

def compact(c):
    """Résumé compact (quelques centaines de caractères) envoyé au modèle."""
    t = api.today()
    since = (t - datetime.timedelta(days=6)).isoformat()
    sleep = [round(r[1], 1) for r in c.execute("SELECT day, value FROM metrics WHERE kind='sleep_h' AND day>=? ORDER BY day", (since,))]
    beds = []
    for r in c.execute("SELECT extra FROM metrics WHERE kind='sleep_h' AND day>=? AND extra IS NOT NULL", (since,)):
        try: beds.append(json.loads(r[0]).get("bed"))
        except ValueError: pass
    w = c.execute("SELECT value FROM metrics WHERE kind='weight' ORDER BY day DESC LIMIT 1").fetchone()
    sc = score.compute(c)
    rec = [crud._recurring(c, r) for r in c.execute("SELECT * FROM recurring WHERE active=1")]
    late = sorted([r for r in rec if r["days_late"] is not None and r["days_late"] >= 0], key=lambda r: -r["days_late"])[:3]
    dorm = sorted([p for p in (crud._project(c, p) for p in c.execute("SELECT * FROM projects WHERE status='active'"))
                   if (p["days_since_progress"] or 0) >= 7], key=lambda p: -(p["days_since_progress"] or 0))[:3]
    return {"date": t.isoformat(), "jour": "lundi mardi mercredi jeudi vendredi samedi dimanche".split()[t.weekday()],
            "sommeil_7j_heures": sleep, "couchers": [b for b in beds if b], "objectif_sommeil_h": score._f(c, "sleep_goal_h", 8),
            "poids_kg": w[0] if w else None, "note_du_jour": sc["score"],
            "objectifs": [{"nom": g["name"], "pct": g["progress"]["pct"]} for g in
                          (crud._goal(c, g) for g in c.execute("SELECT * FROM goals WHERE active=1 LIMIT 6"))],
            "taches_a_faire": [r[0] for r in c.execute("SELECT title FROM tasks WHERE status='todo' LIMIT 5")],
            "recurrentes_en_retard": [{"nom": r["name"], "jours_depuis": r["days_since"]} for r in late],
            "projets_en_sommeil": [{"nom": p["name"], "jours": p["days_since_progress"]} for p in dorm]}

INSTRUCTIONS = (
    "Tu es l'assistant bienveillant de l'utilisateur. À partir du résumé JSON ci-dessous, propose exactement "
    "3 suggestions courtes (une phrase, 25 mots maximum), concrètes et réalisables aujourd'hui, en français, "
    "tutoie l'utilisateur. 1) une heure de coucher adaptée à son sommeil récent ; "
    "2) une tâche ou une récurrente à relancer ; 3) un projet en sommeil à relancer. "
    "S'il manque une donnée, propose autre chose d'utile et simple. Ton encourageant et positif : "
    "jamais de reproche, de culpabilisation, de ton médical ni de chiffre alarmant. Pas d'émojis.\n\nRésumé : ")

STRUCTURE = {"suggestions": {"description": "Les 3 suggestions, une phrase chacune", "required": True,
                             "selector": {"text": {"multiple": True}}}}

def _parse(resp):
    data = (resp.get("service_response") or {}).get("data")
    if isinstance(data, dict): data = data.get("suggestions", data)
    if isinstance(data, str):
        data = [l.strip(" -•*\t0123456789.)") for l in data.splitlines() if l.strip()]
    if not isinstance(data, list): return []
    return [str(x).strip()[:240] for x in data if str(x).strip()][:3]

def generate(slot, force=False):
    """Un appel (compté avant l'envoi, même en cas d'échec). Retourne (liste, erreur)."""
    c = db.connect()
    try:
        if calls_today(c) >= MAX_PER_DAY:
            return [], "plafond de %d appels par jour atteint" % MAX_PER_DAY
        ent = ha.find_entity(c, "ai_task_entity", "ai_task.")
        if not ent:
            return [], "aucune entité AI Task trouvée dans HA"
        payload = INSTRUCTIONS + json.dumps(compact(c), ensure_ascii=False)
        _bump(c)
        try:
            res = _parse(ha.call_service("ai_task", "generate_data",
                                         {"entity_id": ent, "task_name": "suggestions_vie",
                                          "instructions": payload, "structure": STRUCTURE}))
        except Exception as e:
            c.execute("INSERT OR REPLACE INTO config(key,value) VALUES('ai_last_error',?)", ("%s: %s" % (api.now().isoformat(), str(e)[:200]),)); c.commit()
            return [], "échec de l'appel : %s" % str(e)[:120]
        if not res:
            return [], "réponse vide ou illisible"
        c.execute("INSERT OR REPLACE INTO suggestions(day,slot,content) VALUES(?,?,?)",
                  (api.today().isoformat(), slot, json.dumps(res, ensure_ascii=False)))
        c.commit()
        return res, None
    finally:
        c.close()

def maybe_generate():
    """Déclenché à l'affichage du dashboard : un fil d'arrière-plan, jamais bloquant."""
    c = db.connect()
    try:
        if _cfg(c, "ai_auto", "0") != "1":      # désactivé par défaut : aucun appel sans accord (réglages)
            return
        slot = slot_due(c)
        if not slot or calls_today(c) >= MAX_PER_DAY or not has_data(c):
            return
    finally:
        c.close()
    if _busy.acquire(False):
        def run():
            try: generate(slot)
            finally: _busy.release()
        threading.Thread(target=run, daemon=True).start()

def latest(c):
    r = c.execute("SELECT content FROM suggestions ORDER BY day DESC, slot DESC LIMIT 1").fetchone()
    try: return json.loads(r[0]) if r else []
    except ValueError: return []

def status(c):
    return {"entity": ha.find_entity(c, "ai_task_entity", "ai_task."), "calls_today": calls_today(c),
            "max_per_day": MAX_PER_DAY, "slot_due": slot_due(c), "has_data": has_data(c),
            "last_error": _cfg(c, "ai_last_error") or None, "latest": latest(c)}
