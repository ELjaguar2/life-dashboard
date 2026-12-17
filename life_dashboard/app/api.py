import json, datetime, sqlite3
import db

TZ = None

def set_tz(name):
    global TZ
    try:
        from zoneinfo import ZoneInfo
        TZ = ZoneInfo(name)
    except Exception:
        TZ = None

def now():
    return datetime.datetime.now(TZ).replace(tzinfo=None, microsecond=0)

def today():
    return now().date()

def _plural(n, word):
    return "%d %s%s" % (n, word, "s" if n > 1 else "")

def ago_fr(d):
    """d : date. Retourne 'aujourd'hui', 'hier', 'il y a N jours'."""
    n = (today() - d).days
    if n <= 0: return "aujourd'hui"
    if n == 1: return "hier"
    return "il y a %s" % _plural(n, "jour")

def date_fr(d):
    mois = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
    jours = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
    return "%s %d %s" % (jours[d.weekday()], d.day, mois[d.month - 1])

class ApiError(Exception):
    def __init__(self, code, msg):
        Exception.__init__(self, msg); self.code = code; self.msg = msg

def _parse_ts(v):
    if not v:
        return now().isoformat()
    v = str(v).strip()
    try:
        if len(v) == 10:
            return datetime.datetime.strptime(v, "%Y-%m-%d").replace(hour=12).isoformat()
        return datetime.datetime.fromisoformat(v).isoformat()
    except ValueError:
        raise ApiError(400, "date invalide : %s (format AAAA-MM-JJ ou AAAA-MM-JJTHH:MM)" % v)

# ---------- événements ----------
def add_event(c, b):
    raw = (b.get("action") or "").strip()
    if not raw:
        raise ApiError(400, "champ 'action' obligatoire")
    import sport
    cls = sport.sport_class(raw)                       # « séance jambes », « je reviens de courir » → objectif sportif
    canon = cls or db.resolve_action(c, raw)
    new = canon is None
    action = canon or db.keywords(raw) or db.norm(raw)
    if cls and not b.get("note") and db.keywords(raw) != cls:
        b = dict(b); b["note"] = raw.strip()[:200]
    if canon and not cls and db.keywords(raw) != db.keywords(canon):          # apprend l'alias
        c.execute("INSERT OR IGNORE INTO aliases(alias, action) VALUES(?,?)", (db.keywords(raw), canon))
    ts = _parse_ts(b.get("date") or b.get("ts"))
    val = b.get("value")
    cur = c.execute("INSERT INTO events(ts,category,action,note,value,source) VALUES(?,?,?,?,?,?)",
                    (ts, b.get("category"), action, b.get("note"), val, b.get("source") or "api"))
    c.commit()
    d = datetime.datetime.fromisoformat(ts).date()
    msg = "C'est noté : %s (%s)." % (action, ago_fr(d) if d != today() else "aujourd'hui")
    return {"ok": True, "id": cur.lastrowid, "action": action, "new_action": new, "ts": ts, "message": msg}

def list_events(c, q):
    lim = min(int(q.get("limit", 50)), 200)
    sql, args = "SELECT * FROM events", []
    if q.get("action"):
        a = db.resolve_action(c, q["action"]) or db.keywords(q["action"]) or db.norm(q["action"])
        sql += " WHERE action=?"; args.append(a)
    rows = c.execute(sql + " ORDER BY ts DESC LIMIT ?", args + [lim]).fetchall()
    return {"events": [dict(r) for r in rows]}

def delete_event(c, eid):
    c.execute("DELETE FROM events WHERE id=?", (eid,)); c.commit()
    return {"ok": True}

def last_time(c, q):
    text = (q.get("q") or q.get("action") or "").strip()
    if not text:
        raise ApiError(400, "paramètre 'q' obligatoire")
    action = db.resolve_action(c, text)
    if not action:
        return {"found": False, "message": "Je n'ai aucune trace de « %s »." % text}
    r = c.execute("SELECT ts, note FROM events WHERE action=? ORDER BY ts DESC LIMIT 1", (action,)).fetchone()
    if not r:
        return {"found": False, "action": action,
                "message": "Je connais « %s » mais je ne l'ai encore jamais noté." % action}
    d = datetime.datetime.fromisoformat(r["ts"]).date()
    n = (today() - d).days
    msg = "Dernière fois pour « %s » : %s, %s." % (action, date_fr(d), ago_fr(d))
    return {"found": True, "action": action, "ts": r["ts"], "days_ago": n, "message": msg}

def add_alias(c, b):
    a, t = db.keywords(b.get("alias", "")), (b.get("action") or "").strip()
    if not a or not t:
        raise ApiError(400, "'alias' et 'action' obligatoires")
    c.execute("INSERT OR REPLACE INTO aliases(alias, action) VALUES(?,?)", (a, db.resolve_action(c, t) or db.keywords(t) or db.norm(t)))
    c.commit()
    return {"ok": True}

# ---------- résumé du jour ----------
def overdue(c):
    out = []
    for r in c.execute("SELECT name, action, every_days FROM recurring WHERE active=1"):
        l = c.execute("SELECT MAX(ts) FROM events WHERE action=?", (r["action"],)).fetchone()[0]
        if l:
            late = (today() - datetime.datetime.fromisoformat(l).date()).days - r["every_days"]
            since = (today() - datetime.datetime.fromisoformat(l).date()).days
        else:
            late, since = 9999, None
        if late >= 0:
            out.append({"name": r["name"], "days_since": since, "days_late": min(late, 9999)})
    return sorted(out, key=lambda x: -x["days_late"])

def summary(c):
    d = today().isoformat()
    ev = [dict(r) for r in c.execute(
        "SELECT ts, action, note, value FROM events WHERE substr(ts,1,10)=? ORDER BY ts", (d,))]
    tasks_open = [r["title"] for r in c.execute("SELECT title FROM tasks WHERE status='todo' ORDER BY due IS NULL, due")]
    tasks_done = c.execute("SELECT COUNT(*) FROM tasks WHERE status='done' AND substr(done_at,1,10)=?", (d,)).fetchone()[0]
    met = {r["kind"]: r["value"] for r in c.execute("SELECT kind, value FROM metrics WHERE day=?", (d,))}
    late = overdue(c)
    parts = ["Aujourd'hui, %s." % date_fr(today())]
    if ev:
        cnt = {}
        for e in ev: cnt[e["action"]] = cnt.get(e["action"], 0) + 1
        parts.append("Fait : %s." % ", ".join(a if n == 1 else "%s (%d fois)" % (a, n) for a, n in cnt.items()))
    else:
        parts.append("Rien d'enregistré pour l'instant.")
    if met.get("sleep_h") is not None: parts.append("Sommeil : %s h." % ("%g" % met["sleep_h"]))
    if met.get("weight") is not None: parts.append("Poids : %s kg." % ("%g" % met["weight"]))
    if met.get("calories") is not None: parts.append("Calories : %d." % met["calories"])
    if tasks_open: parts.append("%s à faire : %s." % (_plural(len(tasks_open), "tâche"), ", ".join(tasks_open[:5])))
    if tasks_done: parts.append("%s terminée%s." % (_plural(tasks_done, "tâche"), "s" if tasks_done > 1 else ""))
    import crud
    goals = [crud._goal(c, g) for g in c.execute("SELECT * FROM goals WHERE active=1")]
    if goals: parts.append("Objectifs : %s." % ", ".join(
        "%s %s sur %s" % (g["name"], "%g" % (g["progress"]["value"] or 0), "%g" % g["target"]) for g in goals))
    miss = [crud._mission(c, m) for m in c.execute("SELECT * FROM missions WHERE status='active'")]
    if miss: parts.append("Missions : %s." % ", ".join(
        "%s à %d %%" % (m["name"], m["progress"]["pct"]) for m in miss))
    if late: parts.append("En retard : %s." % ", ".join(
        "%s (%s)" % (x["name"], "jamais fait" if x["days_since"] is None else "il y a %s" % _plural(x["days_since"], "jour"))
        for x in late[:4]))
    return {"day": d, "events": ev, "metrics": met, "tasks_open": tasks_open,
            "tasks_done_today": tasks_done, "overdue": late, "goals": goals, "missions": miss, "message": " ".join(parts)}
