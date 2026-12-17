"""Construit le modèle de données de la page (réel ou démo)."""
import json, datetime
import db, api, crud, ha, score, ai, sport, details, meals

def _cfg(c, k, d=None):
    r = c.execute("SELECT value FROM config WHERE key=?", (k,)).fetchone()
    return r[0] if r and r[0] != "" else d

def is_demo(c):
    return _cfg(c, "demo", "0") == "1"

def _series(c, kind, days):
    t = api.today()
    got = {r[0]: r[1] for r in c.execute("SELECT day, value FROM metrics WHERE kind=? AND day>=?",
           (kind, (t - datetime.timedelta(days=days - 1)).isoformat()))}
    ds = [t - datetime.timedelta(days=days - 1 - i) for i in range(days)]
    return [got.get(d.isoformat()) for d in ds], ["lmmjvsd"[d.weekday()].upper() for d in ds]

def build(c):
    t, tn = api.today(), api.now()
    sl, sl_lab = _series(c, "sleep_h", 7)
    row = c.execute("SELECT value, extra FROM metrics WHERE kind='sleep_h' AND day=?", (t.isoformat(),)).fetchone()
    ex = {}
    try: ex = json.loads(row["extra"]) if row and row["extra"] else {}
    except ValueError: pass
    sleep = {"last": row["value"] if row else None, "bed": ex.get("bed"), "wake": ex.get("wake"),
             "series": sl, "labels": sl_lab, "goal": float(_cfg(c, "sleep_goal_h", 8))}
    wv, wl = _series(c, "weight", 14)
    wl_all = [v for v in wv if v is not None]
    lastw = c.execute("SELECT value FROM metrics WHERE kind='weight' ORDER BY day DESC LIMIT 1").fetchone()
    old = c.execute("SELECT value FROM metrics WHERE kind='weight' AND day<=? ORDER BY day DESC LIMIT 1",
                    ((t - datetime.timedelta(days=7)).isoformat(),)).fetchone()
    weight = {"last": lastw[0] if lastw else None, "series": wv, "labels": wl,
              "delta7": (lastw[0] - old[0]) if (lastw and old) else None}
    cal = c.execute("SELECT value FROM metrics WHERE kind='calories' AND day=?", (t.isoformat(),)).fetchone()
    mt, mg = meals.totals(c, t.isoformat()), meals.goals(c)
    calories = {"value": cal[0] if cal else 0, "goal": float(_cfg(c, "calories_goal", 2000)),
                "protein": mt["protein"], "protein_goal": mg["protein"], "meals": meals.listing(c, t.isoformat())}
    goals = [crud._goal(c, g) for g in c.execute("SELECT * FROM goals WHERE active=1 ORDER BY id LIMIT 8")]
    tasks = [dict(r) for r in crud._list(c, "tasks", {"scope": "today"}) if r["status"] == "todo"]
    done = c.execute("SELECT COUNT(*) FROM tasks WHERE status='done' AND substr(done_at,1,10)=?", (t.isoformat(),)).fetchone()[0]
    rec = [crud._recurring(c, r) for r in c.execute("SELECT * FROM recurring WHERE active=1")]
    overdue = sorted([r for r in rec if r["days_late"] is not None and r["days_late"] >= 0], key=lambda r: -r["days_late"])[:6]
    missions = [crud._mission(c, m) for m in c.execute("SELECT * FROM missions WHERE status='active' ORDER BY id LIMIT 4")]
    dormant = sorted([p for p in (crud._project(c, p) for p in c.execute("SELECT * FROM projects WHERE status='active'"))
                      if (p["days_since_progress"] or 0) >= 7], key=lambda p: -(p["days_since_progress"] or 0))[:3]
    sc, streak = score.record(c)
    sug = ai.latest(c)
    return {"demo": False, "now": tn, "weather": ha.weather(c), "sleep": sleep, "weight": weight,
            "calories": calories, "goals": goals, "tasks": tasks, "done_today": done, "overdue": overdue,
            "missions": missions, "dormant": dormant, "suggestions": sug, "sport": sport.summary(c),
            "score": {"value": sc["score"], "streak": streak, "window": int(_cfg(c, "streak_window", 7))} if sc["score"] is not None else None}

def demo(c):
    tn = api.now()
    return {"demo": True, "now": tn,
            "weather": {"temp": 11, "unit": "°C", "label": "Éclaircies", "icon": "⛅", "humidity": 78},
            "sleep": {"last": 7.4, "bed": "23:20", "wake": "06:45", "goal": 8.0,
                      "series": [6.2, 7.0, 5.8, 7.9, 8.1, 6.9, 7.4], "labels": list("JVSDLMM")},
            "weight": {"last": 72.4, "delta7": -0.6, "labels": list("LMMJVSDLMMJVSD"),
                       "series": [73.4, 73.2, 73.3, 73.1, 73.0, 72.9, 73.0, 72.8, 72.9, 72.7, 72.6, 72.7, 72.5, 72.4]},
            "calories": {"value": 1480, "goal": 2100, "protein": 82, "protein_goal": 110, "meals": [
                {"moment": "petit-déjeuner", "description": "Flocons d'avoine, banane", "kcal": 420, "protein": 16, "estimated": 1},
                {"moment": "déjeuner", "description": "Poulet, riz, brocolis", "kcal": 760, "protein": 46, "estimated": 1},
                {"moment": "collation", "description": "Yaourt grec et noix", "kcal": 300, "protein": 20, "estimated": 1}]},
            "sport": dict(sport.summary(c), goals=[
                {"name": "Course", "action": "course", "target": 3, "value": 1, "pct": 33},
                {"name": "Musculation à la maison", "action": "musculation", "target": 4, "value": 3, "pct": 75}]),
            "goals": [{"name": "Course", "action": "course", "target": 3, "progress": {"value": 1, "pct": 33}},
                      {"name": "Musculation à la maison", "action": "musculation", "target": 4, "progress": {"value": 3, "pct": 75}},
                      {"name": "Marche (pas)", "target": 70000, "progress": {"value": 48200, "pct": 69}},
                      {"name": "Coucher avant 23 h", "target": 5, "progress": {"value": 4, "pct": 80}}],
            "tasks": [{"id": 0, "title": "Appeler le plombier", "due": None},
                      {"id": 0, "title": "Répondre au mail du notaire", "due": tn.date().isoformat()},
                      {"id": 0, "title": "Préparer les courses", "due": None}],
            "done_today": 2,
            "overdue": [{"name": "Draps", "days_since": 16}, {"name": "Salle de bain", "days_since": 11},
                        {"name": "Plantes", "days_since": 9}],
            "missions": [{"name": "Ranger le garage", "progress": {"done": 4, "total": 6, "pct": 67}},
                         {"name": "Trier les papiers", "progress": {"done": 1, "total": 5, "pct": 20}}],
            "dormant": [{"name": "Site web", "days_since_progress": 12, "url": "https://example.com"}],
            "suggestions": ["Une nuit un peu plus longue ce soir : coucher vers 23 h, vous êtes sur une bonne lancée.",
                            "Les draps attendent depuis 16 jours : un petit créneau ce week-end ?",
                            "Le projet « Site web » dort depuis 12 jours : dix minutes suffiraient pour le relancer."],
            "score": {"value": 7.5, "streak": 6, "window": 7}}

def get(c, det=False, tv=False):
    v = demo(c) if is_demo(c) else build(c)
    v["tv"] = tv
    if det: v["det"] = details.build(c, v)
    return v
