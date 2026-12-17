"""Note du jour : moyenne pondérée, transparente et réglable (voir /reglages)."""
import json, datetime
import api, crud

LABELS = {"sleep": "Sommeil", "goals": "Objectifs", "tasks": "Tâches", "regularity": "Régularité"}
WKEY = {"sleep": "w_sleep", "goals": "w_goals", "tasks": "w_tasks", "regularity": "w_regularity"}
EXPLAIN = {
    "sleep": "durée de la nuit divisée par l'objectif de sommeil (plafonnée à 100 %)",
    "goals": "progression moyenne des objectifs actifs sur leur période",
    "tasks": "tâches faites aujourd'hui sur (faites + encore à faire)",
    "regularity": "jours des 7 derniers jours avec au moins une action ou une mesure notée",
}

def _f(c, k, d):
    r = c.execute("SELECT value FROM config WHERE key=?", (k,)).fetchone()
    try: return float(r[0]) if r and r[0] != "" else d
    except ValueError: return d

def compute(c):
    t = api.today(); td = t.isoformat()
    comp = {}
    r = c.execute("SELECT value FROM metrics WHERE kind='sleep_h' AND day=?", (td,)).fetchone()
    goal = _f(c, "sleep_goal_h", 8) or 8
    comp["sleep"] = min(1.0, r[0] / goal) if r else None
    gs = [crud._goal(c, g) for g in c.execute("SELECT * FROM goals WHERE active=1")]
    comp["goals"] = (sum(min(1.0, g["progress"]["pct"] / 100.0) for g in gs) / len(gs)) if gs else None
    done = c.execute("SELECT COUNT(*) FROM tasks WHERE status='done' AND substr(done_at,1,10)=?", (td,)).fetchone()[0]
    opened = len([x for x in crud._list(c, "tasks", {"scope": "today"}) if x["status"] == "todo"])
    comp["tasks"] = (done / float(done + opened)) if (done + opened) else None
    since = (t - datetime.timedelta(days=6)).isoformat()
    days = set(x[0] for x in c.execute("SELECT DISTINCT substr(ts,1,10) FROM events WHERE substr(ts,1,10)>=?", (since,)))
    days |= set(x[0] for x in c.execute("SELECT DISTINCT day FROM metrics WHERE day>=?", (since,)))
    comp["regularity"] = len(days) / 7.0
    items, num, den = {}, 0.0, 0.0
    for k in LABELS:
        w = max(0.0, _f(c, WKEY[k], 0))
        items[k] = {"label": LABELS[k], "value": comp[k], "weight": w, "how": EXPLAIN[k]}
        if comp[k] is not None and w > 0:
            num += w * comp[k]; den += w
    real = any(comp[k] is not None for k in ("sleep", "goals", "tasks"))
    score = round(10.0 * num / den, 1) if (den > 0 and real) else None
    return {"day": td, "score": score, "components": items}

def record(c):
    """Calcule la note et ne l'écrit en base que si elle a changé (ménage la carte SD)."""
    r = compute(c)
    if r["score"] is None:
        return r, None
    th, td = _f(c, "streak_min_score", 6), r["day"]
    prev, run = api.today() - datetime.timedelta(days=1), 0
    rows = {x[0]: x[1] for x in c.execute("SELECT day, score FROM daily_scores WHERE day<?  ORDER BY day DESC LIMIT 60", (td,))}
    while rows.get(prev.isoformat()) is not None and rows[prev.isoformat()] >= th:
        run += 1; prev -= datetime.timedelta(days=1)
    streak = run + (1 if r["score"] >= th else 0)
    old = c.execute("SELECT score, streak FROM daily_scores WHERE day=?", (td,)).fetchone()
    if not old or old[0] != r["score"] or old[1] != streak:
        c.execute("INSERT OR REPLACE INTO daily_scores(day,score,detail,streak) VALUES(?,?,?,?)",
                  (td, r["score"], json.dumps({k: v["value"] for k, v in r["components"].items()}), streak))
        c.commit()
    return r, streak
