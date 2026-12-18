"""Sport : programme hebdomadaire (table program_exercises), objectifs, état du mode sport, fin de séance."""
import json, datetime, os, re
import db, api, crud
from api import ApiError

DAYS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
CLASSES = ("course", "musculation")

# (jour 0=lundi, séance, nom, détail, séries, reps, durée_s, repos_s, consigne, type, compte_pour)
# type : sets (séries × reps) | countdown (minuteur) | countup (chrono simple) | interval | rest
W = "Échauffement : corde à sauter"
def _s(d, ses, name, sets, reps, rest, cnt="musculation", dur=0, note=""):
    return (d, ses, name, "%d × %s" % (sets, reps), sets, reps, dur, rest, note, "sets", cnt, None)
def _w(d, ses):
    return (d, ses, W, "5 min", 0, "", 300, 0, "", "countdown", "", None)

SEED = [
    _w(0, "Jambes"),
    _s(0, "Jambes", "Goblet squat (haltère)", 4, "10", 90),
    _s(0, "Jambes", "Fentes bulgares (haltères)", 3, "10 / jambe", 90),
    _s(0, "Jambes", "Soulevé de terre jambes tendues (haltères)", 3, "10", 90),
    _s(0, "Jambes", "Leg extension", 3, "12", 60),
    _s(0, "Jambes", "Leg curl", 3, "12", 60),
    _s(0, "Jambes", "Mollets debout (haltères)", 3, "15", 45),
    _w(1, "Pecs / triceps"),
    _s(1, "Pecs / triceps", "Développé couché (barre)", 4, "8-10", 120),
    _s(1, "Pecs / triceps", "Développé incliné (haltères)", 3, "10", 90),
    _s(1, "Pecs / triceps", "Butterfly (machine)", 3, "12", 60),
    _s(1, "Pecs / triceps", "Barre au front (barre EZ)", 3, "10", 90),
    _s(1, "Pecs / triceps", "Extension triceps à la poulie haute", 3, "12", 60),
    _s(1, "Pecs / triceps", "Dips entre deux bancs", 3, "max", 60),
    (2, "Course : fractionné VMA", "Échauffement en footing", "20 min", 0, "", 1200, 0, "Allure facile", "countdown", "course", None),
    (2, "Course : fractionné VMA", "2 blocs de 10 × 30/30", "30 s vite / 30 s trot", 0, "", 0, 0, "3 min de trot entre les blocs", "interval", "course",
     json.dumps({"work": 30, "easy": 30, "reps": 10, "blocks": 2, "block_rest": 180})),
    (2, "Course : fractionné VMA", "Retour au calme", "10 min", 0, "", 600, 0, "Allure très lente", "countdown", "course", None),
    _w(3, "Dos / biceps"),
    _s(3, "Dos / biceps", "Tirage vertical (poulie haute)", 4, "10", 90),
    _s(3, "Dos / biceps", "Rowing haltère un bras", 3, "10 / bras", 90),
    _s(3, "Dos / biceps", "Rowing buste penché (barre EZ)", 3, "10", 90),
    _s(3, "Dos / biceps", "Pull-over (haltère)", 3, "12", 60),
    _s(3, "Dos / biceps", "Curl barre EZ", 3, "10", 60),
    _s(3, "Dos / biceps", "Curl marteau (haltères)", 3, "12", 60),
    (4, "Épaules + footing", "Footing (avant ou après la séance)", "30-40 min", 0, "", 0, 0, "Allure où tu peux parler", "countup", "course", None),
    _s(4, "Épaules + footing", "Développé épaules assis (haltères)", 4, "8-10", 90),
    _s(4, "Épaules + footing", "Élévations latérales", 3, "12-15", 60),
    _s(4, "Épaules + footing", "Oiseau (buste penché)", 3, "12", 60),
    _s(4, "Épaules + footing", "Rowing menton (barre EZ, prise large)", 3, "10", 60),
    _s(4, "Épaules + footing", "Haussements d'épaules (haltères)", 3, "12", 60),
    _s(4, "Épaules + footing", "Gainage planche", 3, "45 s", 45, dur=45),
    (5, "Repos", "Repos complet ou marche", "", 0, "", 0, 0, "", "rest", "", None),
    (6, "Course : sortie longue", "Sortie longue", "60-75 min", 0, "", 0, 0, "Allure facile, +10 % max par semaine", "countup", "course", None),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS program_exercises(
  id INTEGER PRIMARY KEY, day INTEGER NOT NULL, session TEXT NOT NULL, pos INTEGER NOT NULL, name TEXT NOT NULL,
  detail TEXT, sets INTEGER DEFAULT 0, reps TEXT, dur_s INTEGER DEFAULT 0, rest_s INTEGER DEFAULT 0,
  note TEXT, kind TEXT DEFAULT 'sets', counts TEXT DEFAULT '', extra TEXT);
CREATE TABLE IF NOT EXISTS sport_loads(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, exercise TEXT NOT NULL, kg REAL NOT NULL);
CREATE INDEX IF NOT EXISTS ix_loads ON sport_loads(exercise, ts);
"""

def seed(c):
    """Une seule fois : programme et deux objectifs hebdomadaires (modifiables ensuite)."""
    if c.execute("SELECT value FROM config WHERE key='sport_seeded'").fetchone():
        return
    if not c.execute("SELECT 1 FROM program_exercises LIMIT 1").fetchone():
        pos = {}
        for r in SEED:
            pos[(r[0], r[1])] = pos.get((r[0], r[1]), 0) + 1
            c.execute("INSERT INTO program_exercises(day,session,pos,name,detail,sets,reps,dur_s,rest_s,note,kind,counts,extra) "
                      "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", (r[0], r[1], pos[(r[0], r[1])]) + r[2:])
    for name, act, tgt in (("Course", "course", 3), ("Musculation à la maison", "musculation", 4)):
        if not c.execute("SELECT 1 FROM goals WHERE metric_or_action=? AND kind='events'", (act,)).fetchone():
            c.execute("INSERT INTO goals(name,kind,target,period,metric_or_action) VALUES(?,?,?,?,?)", (name, "events", tgt, "week", act))
    c.execute("INSERT OR REPLACE INTO config(key,value) VALUES('sport_seeded','1')")
    c.commit()

# ---------- reconnaissance d'une phrase de sport (« j'ai fait ma séance jambes ») ----------
_RUN = ("footing", "jogging", "fractionn", "vma", "sortie longue", "trail")
_RUN_EXACT = ("run", "courir", "couru", "cours", "course")      # « courses » (au pluriel) = les achats, exclu
_MUSC = ("muscu", "jambe", "triceps", "biceps", "epaule", "squat", "fente", "gym", "halter", "abdo")
_MUSC_EXACT = ("pec", "pecs", "dos", "dips", "pompes", "traction", "tractions")

def sport_class(text):
    """'course' ou 'musculation' si la phrase parle de l'un des deux, sinon None."""
    n = db.norm(text)
    toks = n.split()
    if any(n.find(p) >= 0 if " " in p else any(t.startswith(p) for t in toks) for p in _RUN) or any(t in _RUN_EXACT for t in toks):
        return "course"
    if any(any(t.startswith(p) for t in toks) for p in _MUSC) or any(t in _MUSC_EXACT for t in toks):
        return "musculation"
    return None

# ---------- programme ----------
STATIC_EX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "ex")

def slug(name):
    """« Goblet squat (haltère) » -> goblet-squat (nom de l'illustration static/ex/<slug>.jpg)."""
    return "-".join(db.norm(re.sub(r"\(.*?\)", " ", name or "")).split())

# exercices qui réutilisent l'illustration d'un autre (nom normalisé -> nom du fichier)
IMG_ALIAS = {"echauffement-corde-a-sauter": "corde-a-sauter", "echauffement-en-footing": "footing", "retour-au-calme": "footing",
             "sortie-longue": "footing", "2-blocs-de-10-30-30": "fractionne"}

def img_for(name):
    """Illustration (JPEG 800 px, static/ex/) ; None si absente : l'affichage garde alors un pictogramme de secours."""
    s = slug(name)
    s = IMG_ALIAS.get(s, s)
    return "static/ex/%s.jpg" % s if s and os.path.exists(os.path.join(STATIC_EX, s + ".jpg")) else None

def _ex(r):
    d = dict(r)
    d["extra"] = json.loads(d["extra"]) if d.get("extra") else None
    return d

def sessions(c):
    """Séances de la semaine : [{day, session, items:[…]}], dans l'ordre des jours."""
    out, idx = [], {}
    for r in c.execute("SELECT * FROM program_exercises ORDER BY day, pos, id"):
        k = (r["day"], r["session"])
        if k not in idx:
            idx[k] = {"day": r["day"], "day_name": DAYS[r["day"]] if 0 <= r["day"] < 7 else "", "session": r["session"], "items": []}
            out.append(idx[k])
        e = _ex(r)
        e["img"] = img_for(e["name"])
        if e["kind"] == "sets":
            lk = c.execute("SELECT kg, est FROM sport_loads WHERE exercise=? ORDER BY ts DESC, id DESC LIMIT 1", (e["name"],)).fetchone()
            e["last_kg"] = lk[0] if lk else None
            e["last_est"] = bool(lk[1]) if lk else False
        idx[k]["items"].append(e)
    return out

def today_session(c, day=None):
    d = api.today().weekday() if day is None else day
    for s in sessions(c):
        if s["day"] == d:
            return s
    return None

def sport_goals(c):
    out = []
    for act in CLASSES:
        g = c.execute("SELECT * FROM goals WHERE kind='events' AND metric_or_action=? AND active=1 ORDER BY id LIMIT 1", (act,)).fetchone()
        if g:
            g = crud._goal(c, g)
            out.append({"name": g["name"], "action": act, "target": g["target"], "value": g["progress"]["value"] or 0, "pct": g["progress"]["pct"]})
    return out

def summary(c):
    s = today_session(c)
    st = get_state(c)
    return {"session": s["session"] if s else "Repos", "rest": (not s) or all(i["kind"] == "rest" for i in s["items"]),
            "n": len([i for i in s["items"] if i["kind"] != "rest"]) if s else 0,
            "goals": sport_goals(c), "running": bool(st),
            "img": next((img_for(i["name"]) for i in (s["items"] if s else []) if i["kind"] != "rest" and img_for(i["name"])
                        and not i["name"].lower().startswith(("échauffement", "echauffement"))), None)}

# ---------- état du mode sport (côté serveur, survit au rechargement) ----------
def get_state(c):
    r = c.execute("SELECT value FROM config WHERE key='sport_state'").fetchone()
    try: return json.loads(r[0]) if r and r[0] else None
    except ValueError: return None

def set_state(c, st):
    if st is None:
        c.execute("DELETE FROM config WHERE key='sport_state'")
    else:
        c.execute("INSERT OR REPLACE INTO config(key,value) VALUES('sport_state',?)", (json.dumps(st, ensure_ascii=False),))
    c.commit()

def finish(c, b, demo=False):
    """Fin de séance : un événement par type d'effort réellement fait + charges ; efface l'état."""
    classes = [x for x in (b.get("classes") or []) if x in CLASSES]
    dur = max(0, int(b.get("duration_s") or 0))
    sets = max(0, int(b.get("sets_done") or 0))
    ses = str(b.get("session") or "Séance")[:80]
    note = "%s · %d min%s" % (ses, int(round(dur / 60.0)), (" · %d séries" % sets) if sets else "")
    res = {"ok": True, "message": "", "goals": []}
    if demo:
        set_state(c, None)
        res["message"] = "Mode démo : rien n'a été enregistré."
        return res
    for cl in classes:
        api.add_event(c, {"action": cl, "note": note, "value": round(dur / 60.0, 1), "category": "sport", "source": "sport"})
    now = api.now().isoformat()
    for name, kg in (b.get("loads") or {}).items():
        try: kg = float(kg)
        except (TypeError, ValueError): continue
        if kg > 0:
            c.execute("INSERT INTO sport_loads(ts,exercise,kg) VALUES(?,?,?)", (now, str(name)[:120], kg))
    c.commit(); set_state(c, None)
    res["goals"] = [g for g in sport_goals(c) if g["action"] in classes]
    res["message"] = ("Séance enregistrée : %s." % ", ".join("%s %d/%d cette semaine" % (g["name"].lower(), g["value"], g["target"]) for g in res["goals"])
                      ) if res["goals"] else "Rien à compter dans cette séance (aucun exercice terminé)."
    return res

# ---------- routes API (jeton) ----------
_COLS = ("day", "session", "pos", "name", "detail", "sets", "reps", "dur_s", "rest_s", "note", "kind", "counts")

def _row(b, partial):
    v = {}
    for k in _COLS:
        if k in b:
            v[k] = b[k]
    if not partial and not (v.get("name") and v.get("session") is not None and "day" in v):
        raise ApiError(400, "'day' (0 = lundi), 'session' et 'name' obligatoires")
    if "day" in v and (not isinstance(v["day"], int) or not 0 <= v["day"] <= 6): raise ApiError(400, "day : 0 (lundi) à 6 (dimanche)")
    if "kind" in v and v["kind"] not in ("sets", "countdown", "countup", "interval", "rest"): raise ApiError(400, "kind invalide")
    if "counts" in v and v["counts"] not in ("", "musculation", "course"): raise ApiError(400, "counts : musculation ou course")
    for k in ("sets", "dur_s", "rest_s", "pos"):
        if k in v:
            try: v[k] = int(v[k])
            except (TypeError, ValueError): raise ApiError(400, "%s : entier attendu" % k)
    if "extra" in b: v["extra"] = json.dumps(b["extra"]) if b["extra"] else None
    return v

def handle(c, method, parts, q, body):
    if parts[0] == "program":
        rid = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        if method == "GET" and rid is None:
            return {"sessions": sessions(c)}
        if method == "POST" and rid is None:
            v = _row(body(), False)
            if "pos" not in v:
                v["pos"] = (c.execute("SELECT COALESCE(MAX(pos),0) FROM program_exercises WHERE day=? AND session=?", (v["day"], v["session"])).fetchone()[0]) + 1
            cur = c.execute("INSERT INTO program_exercises(%s) VALUES(%s)" % (",".join(v), ",".join("?" * len(v))), list(v.values()))
            c.commit(); return {"ok": True, "id": cur.lastrowid}
        if method in ("PATCH", "PUT") and rid:
            v = _row(body(), True)
            if not v: raise ApiError(400, "rien à modifier")
            c.execute("UPDATE program_exercises SET %s WHERE id=?" % ",".join("%s=?" % k for k in v), list(v.values()) + [rid])
            c.commit(); return {"ok": True}
        if method == "DELETE" and rid:
            c.execute("DELETE FROM program_exercises WHERE id=?", (rid,)); c.commit(); return {"ok": True}
    if parts[0] == "sport" and parts[1:] == ["loads"]:
        if method == "GET":
            sql, a = "SELECT id, ts, exercise, kg, est FROM sport_loads", []
            if q.get("exercise"): sql += " WHERE exercise=?"; a.append(q["exercise"])
            return {"loads": [dict(r) for r in c.execute(sql + " ORDER BY ts DESC, id DESC LIMIT 200", a)]}
        if method == "POST":
            b = body(); name = str(b.get("exercise") or "").strip()[:120]
            if not c.execute("SELECT 1 FROM program_exercises WHERE name=?", (name,)).fetchone():
                raise ApiError(400, "exercice inconnu : le nom doit être celui du programme (GET /api/program)")
            try: kg = float(str(b.get("kg")).replace(",", "."))
            except ValueError: raise ApiError(400, "kg : nombre attendu")
            if not 0 < kg <= 500: raise ApiError(400, "kg : entre 0 et 500")
            ts = api._parse_ts(b.get("date"))
            est = 1 if str(b.get("estimated", "")).lower() in ("1", "true", "oui") else 0
            cur = c.execute("INSERT INTO sport_loads(ts,exercise,kg,est) VALUES(?,?,?,?)", (ts, name, kg, est)); c.commit()
            return {"ok": True, "id": cur.lastrowid}
    if parts[0] == "sport":
        if len(parts) == 1 and method == "GET":
            return summary(c)
        if parts[1:] == ["state"]:
            if method == "GET": return {"state": get_state(c)}
            if method == "DELETE": set_state(c, None); return {"ok": True}
    return None
