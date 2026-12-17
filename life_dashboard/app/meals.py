"""Journal des repas : table meals ; le total du jour alimente les mesures `calories` et `protein`.
Aucune suppression côté voix ; la correction passe par DELETE /api/meals/<id> (jeton)."""
import datetime
import db, api, crud
from api import ApiError, today, now

MOMENTS = ("petit-déjeuner", "déjeuner", "collation", "dîner")

SCHEMA = """
CREATE TABLE IF NOT EXISTS meals(
  id INTEGER PRIMARY KEY, day TEXT NOT NULL, moment TEXT NOT NULL, description TEXT NOT NULL,
  kcal REAL NOT NULL, protein REAL, carbs REAL, fat REAL, estimated INTEGER DEFAULT 1, ts TEXT);
CREATE INDEX IF NOT EXISTS ix_meals_day ON meals(day);
"""

def _f(x):
    s = ("%.1f" % x).rstrip("0").rstrip(".")
    return s.replace(".", ",")

def moment_of(text, hour=None):
    n = db.norm(text or "")
    if n:
        if "petit" in n or "matin" in n or n.startswith("pdj"): return MOMENTS[0]
        if "dejeuner" in n or "midi" in n: return MOMENTS[1]
        if "diner" in n or "soir" in n: return MOMENTS[3]
        if "collation" in n or "gouter" in n or "snack" in n or "encas" in n: return MOMENTS[2]
        raise ApiError(400, "moment : petit-déjeuner, déjeuner, collation ou dîner")
    h = now().hour if hour is None else hour
    return MOMENTS[0] if h < 10 else MOMENTS[1] if h < 15 else MOMENTS[2] if h < 18 else MOMENTS[3]

def _opt(b, k, hi):
    v = b.get(k)
    if v is None or str(v).strip() == "": return None
    try: x = float(str(v).replace(",", "."))
    except ValueError: raise ApiError(400, "champ '%s' : nombre attendu" % k)
    if not 0 <= x <= hi: raise ApiError(400, "champ '%s' : valeur entre 0 et %g attendue" % (k, hi))
    return x

def _bool(v, default=True):
    if v is None or v == "": return default
    return str(v).strip().lower() in ("1", "true", "oui", "vrai", "yes")

def goals(c):
    def g(k, d):
        r = c.execute("SELECT value FROM config WHERE key=?", (k,)).fetchone()
        try: return float(r[0]) if r and r[0] not in (None, "") else d
        except ValueError: return d
    return {"kcal": g("calories_goal", 2000.0), "protein": g("protein_goal_g", 0.0)}

def totals(c, day):
    r = c.execute("SELECT COUNT(*), COALESCE(SUM(kcal),0), SUM(protein), COALESCE(SUM(carbs),0), COALESCE(SUM(fat),0) FROM meals WHERE day=?", (day,)).fetchone()
    return {"n": r[0], "kcal": r[1], "protein": r[2] or 0.0, "has_protein": r[2] is not None, "carbs": r[3], "fat": r[4]}

def sync(c, day):
    """Met à jour les mesures calories / protein du jour d'après le journal."""
    t = totals(c, day)
    if not t["n"]:
        return t
    crud._put_metric(c, {"kind": "calories", "value": t["kcal"], "day": day, "source": "meals"})
    if t["has_protein"]:
        crud._put_metric(c, {"kind": "protein", "value": t["protein"], "day": day, "source": "meals"})
    return t

def listing(c, day):
    order = {m: i for i, m in enumerate(MOMENTS)}
    rows = [dict(r) for r in c.execute("SELECT * FROM meals WHERE day=? ORDER BY id", (day,))]
    return sorted(rows, key=lambda r: (order.get(r["moment"], 9), r["id"]))

def add(c, b):
    desc = str(b.get("description") or "").strip()[:200]
    if not desc: raise ApiError(400, "champ 'description' obligatoire")
    kcal = _opt(b, "kcal", 10000)
    if kcal is None: raise ApiError(400, "champ 'kcal' obligatoire")
    day = str(b.get("date") or b.get("day") or today().isoformat())
    if not crud.DATE_RE.match(day): raise ApiError(400, "date : format AAAA-MM-JJ")
    moment = moment_of(b.get("moment"))
    p, g, l = _opt(b, "protein", 1000), _opt(b, "carbs", 2000), _opt(b, "fat", 1000)
    if not c.execute("SELECT 1 FROM meals WHERE day=?", (day,)).fetchone():       # calories saisies avant le journal : on les garde
        old = c.execute("SELECT value FROM metrics WHERE kind='calories' AND day=?", (day,)).fetchone()
        if old and old[0] > 0:
            c.execute("INSERT INTO meals(day,moment,description,kcal,estimated,ts) VALUES(?,?,?,?,1,?)",
                      (day, "collation", "Calories saisies avant le journal", old[0], now().isoformat()))
    cur = c.execute("INSERT INTO meals(day,moment,description,kcal,protein,carbs,fat,estimated,ts) VALUES(?,?,?,?,?,?,?,?,?)",
                    (day, moment, desc, kcal, p, g, l, 1 if _bool(b.get("estimated")) else 0, now().isoformat()))
    t = sync(c, day)
    c.commit()
    gl = goals(c)
    return {"ok": True, "id": cur.lastrowid, "moment": moment, "day": day, "total": t, "goal": gl}

def voice(c, b):
    r = add(c, b)
    t, gl = r["total"], r["goal"]
    m = c.execute("SELECT description, kcal, protein, estimated FROM meals WHERE id=?", (r["id"],)).fetchone()
    det = "%s kcal" % _f(m["kcal"]) + (", %s g de protéines" % _f(m["protein"]) if m["protein"] is not None else "")
    msg = "Repas noté (%s) : %s, %s%s." % (r["moment"], m["description"], "environ " if m["estimated"] else "", det)
    msg += " Total du jour : %s kcal sur %s" % (_f(t["kcal"]), _f(gl["kcal"]))
    if t["has_protein"]:
        msg += ", %s g de protéines%s" % (_f(t["protein"]), (" sur %s" % _f(gl["protein"])) if gl["protein"] else "")
    return {"ok": True, "id": r["id"], "total_kcal": t["kcal"], "total_protein": t["protein"], "message": msg + "."}

def week(c, days=7):
    t = today()
    ds = [(t - datetime.timedelta(days=days - 1 - i)).isoformat() for i in range(days)]
    got = {r[0]: (r[1], r[2]) for r in c.execute(
        "SELECT day, SUM(kcal), SUM(protein) FROM meals WHERE day>=? GROUP BY day", (ds[0],))}
    return ds, [got[d][0] if d in got else None for d in ds], [got[d][1] if d in got else None for d in ds]

def handle(c, method, parts, q, body):
    if parts[0] != "meals":
        return None
    if method == "GET" and len(parts) == 1:
        day = q.get("date") or today().isoformat()
        if not crud.DATE_RE.match(day): raise ApiError(400, "date : format AAAA-MM-JJ")
        return {"day": day, "meals": listing(c, day), "total": totals(c, day), "goal": goals(c)}
    if method == "POST" and len(parts) == 1:
        return add(c, body())
    if method == "DELETE" and len(parts) == 2:
        mid = crud._int(parts[1])
        r = c.execute("SELECT day FROM meals WHERE id=?", (mid,)).fetchone()
        if not r: raise ApiError(404, "repas introuvable")
        c.execute("DELETE FROM meals WHERE id=?", (mid,))
        if c.execute("SELECT 1 FROM meals WHERE day=?", (r[0],)).fetchone(): sync(c, r[0])
        else: c.execute("DELETE FROM metrics WHERE day=? AND kind IN ('calories','protein') AND source='meals'", (r[0],))
        c.commit()
        return {"ok": True}
    return None
