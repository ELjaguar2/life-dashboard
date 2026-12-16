import re, json, datetime
import db
from api import ApiError, now, today, _plural

TABLES = {
    "tasks": ("title", "status", "due", "project_id", "done_at"),
    "projects": ("name", "status", "last_progress", "note", "url"),
    "goals": ("name", "kind", "target", "period", "metric_or_action", "active"),
    "recurring": ("name", "action", "every_days", "category", "active"),
    "missions": ("name", "status"),
}
REQUIRED = {"tasks": ("title",), "projects": ("name",),
            "goals": ("name", "kind", "target", "period", "metric_or_action"),
            "recurring": ("name", "action", "every_days"), "missions": ("name",)}
GOAL_KINDS = ("events", "metric_sum", "metric_avg", "metric_last")
PERIODS = ("day", "week", "month")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KIND_RE = re.compile(r"^[a-z][a-z0-9_]{0,29}$")

def _int(v, what="id"):
    try:
        return int(v)
    except (TypeError, ValueError):
        raise ApiError(400, "%s invalide" % what)

def _clean(table, b, partial):
    out = {}
    for k in TABLES[table]:
        if k in b:
            out[k] = b[k]
    if not partial:
        for k in REQUIRED[table]:
            if out.get(k) in (None, ""):
                raise ApiError(400, "champ '%s' obligatoire" % k)
    if "status" in out and table == "tasks" and out["status"] not in ("todo", "done"):
        raise ApiError(400, "status : todo ou done")
    if "status" in out and table == "projects" and out["status"] not in ("active", "paused", "done"):
        raise ApiError(400, "status : active, paused ou done")
    if "status" in out and table == "missions" and out["status"] not in ("active", "done"):
        raise ApiError(400, "status : active ou done")
    if out.get("due") and not DATE_RE.match(str(out["due"])):
        raise ApiError(400, "due : format AAAA-MM-JJ")
    if out.get("url") and not re.match(r"^https?://", str(out["url"])):
        raise ApiError(400, "url : doit commencer par http:// ou https://")
    if "kind" in out and out["kind"] not in GOAL_KINDS:
        raise ApiError(400, "kind : %s" % ", ".join(GOAL_KINDS))
    if "period" in out and out["period"] not in PERIODS:
        raise ApiError(400, "period : %s" % ", ".join(PERIODS))
    for k in ("target", "every_days"):
        if k in out:
            try: out[k] = float(out[k]) if k == "target" else int(out[k])
            except (TypeError, ValueError): raise ApiError(400, "%s : nombre attendu" % k)
    for k in ("active",):
        if k in out: out[k] = 1 if out[k] in (1, True, "1", "true") else 0
    if out.get("title") is not None: out["title"] = str(out["title"])[:300]
    return out

def _insert(c, table, vals):
    cols = list(vals)
    cur = c.execute("INSERT INTO %s(%s) VALUES(%s)" % (table, ",".join(cols), ",".join("?" * len(cols))),
                    [vals[k] for k in cols])
    return cur.lastrowid

def _update(c, table, rid, vals):
    if not vals:
        raise ApiError(400, "rien à modifier")
    c.execute("UPDATE %s SET %s WHERE id=?" % (table, ",".join("%s=?" % k for k in vals)),
              list(vals.values()) + [rid])
    if c.execute("SELECT changes()").fetchone()[0] == 0:
        raise ApiError(404, "introuvable")

def _get(c, table, rid):
    r = c.execute("SELECT * FROM %s WHERE id=?" % table, (rid,)).fetchone()
    if not r:
        raise ApiError(404, "introuvable")
    return dict(r)

# ---------- enrichissements ----------
def _days_since(ts):
    return (today() - datetime.datetime.fromisoformat(ts).date()).days if ts else None

def period_start(period):
    d = today()
    if period == "week": d = d - datetime.timedelta(days=d.weekday())
    elif period == "month": d = d.replace(day=1)
    return d.isoformat()

def goal_progress(c, g):
    start, k, m = period_start(g["period"]), g["kind"], g["metric_or_action"]
    if k == "events":
        v = c.execute("SELECT COUNT(*) FROM events WHERE action=? AND substr(ts,1,10)>=?", (m, start)).fetchone()[0]
    elif k == "metric_sum":
        v = c.execute("SELECT COALESCE(SUM(value),0) FROM metrics WHERE kind=? AND day>=?", (m, start)).fetchone()[0]
    elif k == "metric_avg":
        v = c.execute("SELECT AVG(value) FROM metrics WHERE kind=? AND day>=?", (m, start)).fetchone()[0]
    else:
        r = c.execute("SELECT value FROM metrics WHERE kind=? ORDER BY day DESC LIMIT 1", (m,)).fetchone()
        v = r[0] if r else None
    pct = 0 if (v is None or not g["target"]) else min(100, int(round(100.0 * v / g["target"])))
    return {"value": v, "pct": pct, "since": start}

def _goal(c, g):
    g = dict(g); g["progress"] = goal_progress(c, g); return g

def _mission(c, m):
    m = dict(m)
    m["steps"] = [dict(r) for r in c.execute("SELECT * FROM mission_steps WHERE mission_id=? ORDER BY id", (m["id"],))]
    n = len(m["steps"]); d = sum(1 for s in m["steps"] if s["done"])
    m["progress"] = {"done": d, "total": n, "pct": int(round(100.0 * d / n)) if n else 0}
    return m

def _sync_mission(c, mid):
    m = _mission(c, _get(c, "missions", mid))
    tot = m["progress"]["total"]
    st = "done" if tot and m["progress"]["done"] == tot else "active"
    c.execute("UPDATE missions SET status=? WHERE id=?", (st, mid))

def _recurring(c, r):
    r = dict(r)
    l = c.execute("SELECT MAX(ts) FROM events WHERE action=?", (r["action"],)).fetchone()[0]
    r["last_ts"], r["days_since"] = l, _days_since(l)
    r["days_late"] = None if l is None else r["days_since"] - r["every_days"]
    return r

def _project(c, p):
    p = dict(p); p["days_since_progress"] = _days_since(p["last_progress"])
    p["tasks_open"] = c.execute("SELECT COUNT(*) FROM tasks WHERE project_id=? AND status='todo'", (p["id"],)).fetchone()[0]
    return p

# ---------- routeur ----------
def handle(c, method, parts, q, body):
    res = parts[0]
    rid = parts[1] if len(parts) > 1 else None
    sub = parts[2] if len(parts) > 2 else None

    if res in ("tasks", "projects", "goals", "recurring", "missions"):
        if method == "GET" and rid is None:
            return {res: [_enrich(c, res, r) for r in _list(c, res, q)]}
        if method == "GET":
            return _enrich(c, res, _get(c, res, _int(rid)))
        if method == "POST" and rid is None:
            b = body()
            vals = _clean(res, b, False)
            if res == "recurring":
                vals["action"] = db.resolve_action(c, vals["action"]) or db.keywords(vals["action"]) or db.norm(vals["action"])
            if res == "goals" and vals["kind"] == "events":
                vals["metric_or_action"] = db.resolve_action(c, vals["metric_or_action"]) or db.keywords(vals["metric_or_action"])
            if res == "tasks" and vals.get("status") == "done": vals["done_at"] = now().isoformat()
            if res == "projects" and "last_progress" not in vals: vals["last_progress"] = now().isoformat()
            try:
                nid = _insert(c, res, vals)
            except Exception as e:
                raise ApiError(400, "refusé : %s" % e)
            if res == "missions":
                for lab in b.get("steps") or []:
                    c.execute("INSERT INTO mission_steps(mission_id,label) VALUES(?,?)", (nid, str(lab)[:200]))
            c.commit()
            return {"ok": True, "id": nid}
        if method in ("PATCH", "PUT") and rid and sub is None:
            i = _int(rid); b = body(); vals = _clean(res, b, True)
            if res == "tasks" and "status" in vals:
                vals["done_at"] = now().isoformat() if vals["status"] == "done" else None
            _update(c, res, i, vals)
            if res == "tasks" and vals.get("status") == "done": _touch_project(c, i)
            c.commit()
            return {"ok": True}
        if method == "DELETE" and rid:
            c.execute("DELETE FROM %s WHERE id=?" % res, (_int(rid),)); c.commit()
            return {"ok": True}
        if res == "tasks" and method == "POST" and sub in ("done", "undo"):
            i = _int(rid); done = sub == "done"
            _update(c, "tasks", i, {"status": "done" if done else "todo",
                                    "done_at": now().isoformat() if done else None})
            if done: _touch_project(c, i)
            c.commit()
            return {"ok": True}
        if res == "projects" and method == "POST" and sub == "progress":
            _update(c, "projects", _int(rid), {"last_progress": now().isoformat()}); c.commit()
            return {"ok": True}
        if res == "missions" and method == "POST" and sub == "steps":
            b = body(); lab = (b.get("label") or "").strip()
            if not lab: raise ApiError(400, "champ 'label' obligatoire")
            _get(c, "missions", _int(rid))
            cur = c.execute("INSERT INTO mission_steps(mission_id,label) VALUES(?,?)", (_int(rid), lab[:200]))
            _sync_mission(c, _int(rid)); c.commit()
            return {"ok": True, "id": cur.lastrowid}

    if res == "steps" and rid:
        i = _int(rid)
        st = c.execute("SELECT mission_id FROM mission_steps WHERE id=?", (i,)).fetchone()
        if not st: raise ApiError(404, "étape introuvable")
        if method == "POST" and sub in ("done", "undo"):
            d = sub == "done"
            c.execute("UPDATE mission_steps SET done=?, done_at=? WHERE id=?", (1 if d else 0, now().isoformat() if d else None, i))
        elif method == "DELETE":
            c.execute("DELETE FROM mission_steps WHERE id=?", (i,))
        else:
            return None
        _sync_mission(c, st[0]); c.commit()
        return {"ok": True, "mission": _mission(c, _get(c, "missions", st[0]))}

    if res == "metrics":
        if method == "GET":
            days = min(_int(q.get("days", 30), "days"), 400)
            since = (today() - datetime.timedelta(days=days)).isoformat()
            sql, args = "SELECT day,kind,value,extra,source FROM metrics WHERE day>=?", [since]
            if q.get("kind"): sql += " AND kind=?"; args.append(q["kind"])
            return {"metrics": [dict(r) for r in c.execute(sql + " ORDER BY day DESC, kind", args)]}
        if method in ("POST", "PUT"):
            return _put_metric(c, body())
        if method == "DELETE" and len(parts) == 3:
            c.execute("DELETE FROM metrics WHERE day=? AND kind=?", (parts[1], parts[2])); c.commit()
            return {"ok": True}
    if res == "config":
        if method == "GET":
            return {"config": {r[0]: r[1] for r in c.execute("SELECT key,value FROM config WHERE key!='api_token'")}}
        if method in ("POST", "PUT", "PATCH"):
            for k, v in body().items():
                if k != "api_token" and KIND_RE.match(str(k)):
                    c.execute("INSERT OR REPLACE INTO config(key,value) VALUES(?,?)", (k, str(v)))
            c.commit()
            return {"ok": True}
    return None

def _touch_project(c, task_id):
    c.execute("UPDATE projects SET last_progress=? WHERE id=(SELECT project_id FROM tasks WHERE id=?)",
              (now().isoformat(), task_id))

def _list(c, res, q):
    sql, args, order = "SELECT * FROM %s" % res, [], " ORDER BY id"
    where = []
    if res == "tasks":
        order = " ORDER BY status DESC, due IS NULL, due, id"
        if q.get("status"): where.append("status=?"); args.append(q["status"])
        if q.get("project_id"): where.append("project_id=?"); args.append(_int(q["project_id"]))
        if q.get("scope") == "today":
            where.append("((status='todo' AND (due IS NULL OR due<=?)) OR (status='done' AND substr(done_at,1,10)=?))")
            args += [today().isoformat()] * 2
    elif res == "projects":
        if q.get("status"): where.append("status=?"); args.append(q["status"])
        order = " ORDER BY last_progress"
    elif res in ("goals", "recurring"):
        if q.get("active", "1") == "1": where.append("active=1")
    elif res == "missions" and q.get("status"):
        where.append("status=?"); args.append(q["status"])
    if where: sql += " WHERE " + " AND ".join(where)
    return c.execute(sql + order, args).fetchall()

def _enrich(c, res, r):
    return {"goals": _goal, "missions": _mission, "recurring": _recurring, "projects": _project}.get(
        res, lambda c_, x: dict(x))(c, r)

def _put_metric(c, b):
    kind = str(b.get("kind") or "")
    if not KIND_RE.match(kind): raise ApiError(400, "kind invalide (ex : sleep_h, weight, calories, steps)")
    day = b.get("day") or today().isoformat()
    if not DATE_RE.match(str(day)): raise ApiError(400, "day : format AAAA-MM-JJ")
    val, extra = b.get("value"), b.get("extra")
    bed, wake = b.get("bed"), b.get("wake")
    if bed or wake:
        extra = json.dumps({"bed": bed, "wake": wake}, ensure_ascii=False)
        if val is None and bed and wake:                       # durée à partir des horaires
            try:
                h1, m1 = [int(x) for x in str(bed).split(":")]; h2, m2 = [int(x) for x in str(wake).split(":")]
                mins = (h2 * 60 + m2) - (h1 * 60 + m1)
                val = round((mins + (1440 if mins <= 0 else 0)) / 60.0, 2)
            except ValueError:
                raise ApiError(400, "bed/wake : format HH:MM")
    if val is None: raise ApiError(400, "champ 'value' obligatoire")
    try: val = float(val)
    except (TypeError, ValueError): raise ApiError(400, "value : nombre attendu")
    c.execute("INSERT OR REPLACE INTO metrics(day,kind,value,extra,source) VALUES(?,?,?,?,?)",
              (day, kind, val, extra, b.get("source") or "api"))
    c.commit()
    return {"ok": True, "day": day, "kind": kind, "value": val}
