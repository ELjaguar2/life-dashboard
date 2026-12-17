"""Routes « voix » : créations, cochage par texte et mesures, avec un champ `message` lisible tel quel par Jarvis.
Chemins fixes (/api/voice/...). Aucune suppression, aucune modification en masse. Les erreurs « métier »
(introuvable, ambigu, doublon) renvoient HTTP 200 avec ok=false pour que Home Assistant lise le message."""
import re, difflib, datetime
import db, api, crud
from api import ApiError, today, now

MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
PER = {"day": ("par jour", "jour"), "week": ("par semaine", "semaine"), "month": ("par mois", "mois")}
PERIOD_WORDS = {"jour": "day", "jours": "day", "journalier": "day", "day": "day", "semaine": "week", "hebdo": "week", "week": "week",
                "mois": "month", "mensuel": "month", "month": "month"}

def nf(x, d=1):
    s = ("%." + str(d) + "f") % x
    if d: s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")

def hfr(h):
    m = int(round((h - int(h)) * 60)); hh = int(h)
    if m == 60: hh, m = hh + 1, 0
    return "%d h %02d" % (hh, m) if m else "%d h" % hh

def dfr(iso):
    d = datetime.date(int(iso[0:4]), int(iso[5:7]), int(iso[8:10]))
    return "%d %s" % (d.day, MOIS[d.month - 1]) if d.year == today().year else "%d %s %d" % (d.day, MOIS[d.month - 1], d.year)

def _s(b, k, maxlen=200):
    v = b.get(k)
    return str(v).strip()[:maxlen] if v is not None and str(v).strip() else ""

def _num(b, k, lo, hi):
    try: x = float(str(b.get(k)).replace(",", "."))
    except (TypeError, ValueError): raise ApiError(400, "champ '%s' : nombre attendu" % k)
    if not lo <= x <= hi: raise ApiError(400, "champ '%s' : valeur entre %g et %g attendue" % (k, lo, hi))
    return x

def _date(b):
    d = _s(b, "date")
    if not d: return today().isoformat()
    if not crud.DATE_RE.match(d): raise ApiError(400, "date : format AAAA-MM-JJ")
    return d

def fail(msg, **kw):
    r = {"ok": False, "message": msg}; r.update(kw); return r

# ---------- recherche tolérante par texte ----------
_FILL = set("coche cocher coches coché termine terminer termine fini finis finir fais faire fait valide valider barre barrer rayer raye passe mets mettre "
            "etape tache mission ok svp stp jarvis peux tu peut me mon ma mes".split())

def _kw(s):
    k = [w for w in db.keywords(s).split() if w not in _FILL]
    return " ".join(k) or db.keywords(s)

def _score(q, label):
    kq, kl = _kw(q), _kw(label)
    if not kq or not kl: return 0.0
    tq, tl = set(kq.split()), set(kl.split())
    if kq == kl: return 2.0
    if tq <= tl or tl <= tq: return 1.0 + len(tq & tl) / float(len(tq | tl))
    ratio = difflib.SequenceMatcher(None, kq, kl).ratio()
    close = sum(1 for w in tq if difflib.get_close_matches(w, list(tl), n=1, cutoff=0.8))
    return max(ratio, 0.5 * close / len(tq) + 0.3 * ratio) if ratio >= 0.55 or close else ratio * 0.5

def best(q, items):
    """items : [(clé, libellé)]. Retourne ('one', clé) | ('many', [libellés]) | ('none', None)."""
    sc = sorted([(_score(q, lab), k, lab) for k, lab in items], key=lambda x: -x[0])
    good = [x for x in sc if x[0] >= 0.6]
    if not good: return "none", None
    if len(good) == 1 or good[0][0] - good[1][0] >= 0.25: return "one", good[0][1]
    return "many", [x[2] for x in good[:4]]

def _ask(cands):
    return "Plusieurs correspondances : %s. Laquelle ?" % ", ".join("« %s »" % x for x in cands)

# ---------- créations ----------
def task(c, b):
    title = _s(b, "title", 300)
    if not title: raise ApiError(400, "champ 'title' obligatoire")
    due = _s(b, "due")
    if due and not crud.DATE_RE.match(due): raise ApiError(400, "due : format AAAA-MM-JJ")
    pid, pname, created = None, _s(b, "project"), False
    if pname:
        k, r = best(pname, [(p["id"], p["name"]) for p in c.execute("SELECT id, name FROM projects WHERE status='active'")])
        if k == "many": return fail(_ask(r), candidates=r)
        if k == "one": pid = r
        else:
            pid = crud._insert(c, "projects", {"name": pname, "last_progress": now().isoformat()}); created = True
        pname = c.execute("SELECT name FROM projects WHERE id=?", (pid,)).fetchone()[0]
    tid = crud._insert(c, "tasks", {"title": title, "due": due or None, "project_id": pid}); c.commit()
    msg = "Tâche ajoutée : %s" % title + (", pour le %s" % dfr(due) if due else "") + (
        ", dans le projet %s%s" % (pname, " (nouveau projet créé)" if created else "") if pname else "") + "."
    return {"ok": True, "message": msg, "id": tid, "project_id": pid}

def mission(c, b):
    name = _s(b, "name", 200)
    if not name: raise ApiError(400, "champ 'name' obligatoire")
    steps = b.get("steps") or []
    if isinstance(steps, str): steps = [x.strip() for x in re.split(r"[;\n]", steps)]
    steps = [str(x).strip()[:200] for x in steps if str(x).strip()][:30]
    mid = crud._insert(c, "missions", {"name": name}); ids = []
    for lab in steps:
        ids.append(c.execute("INSERT INTO mission_steps(mission_id,label) VALUES(?,?)", (mid, lab)).lastrowid)
    c.commit()
    n = len(steps)
    return {"ok": True, "id": mid, "step_ids": ids, "message": "Mission créée : %s, %s." % (name, ("%d étape%s" % (n, "s" if n > 1 else "")) if n else "sans étape pour l'instant")}

def goal(c, b):
    name, tgt = _s(b, "name", 200), _num(b, "target", 0.01, 1000000)
    pw = db.norm(_s(b, "period")).split()
    per = PERIOD_WORDS.get(pw[-1] if pw else "week")
    if not per: raise ApiError(400, "period : jour, semaine ou mois")
    act = _s(b, "action")
    if not name or not act: raise ApiError(400, "champs 'name' et 'action' obligatoires")
    canon = db.resolve_action(c, act) or db.keywords(act) or db.norm(act)
    gid = crud._insert(c, "goals", {"name": name, "kind": "events", "target": tgt, "period": per, "metric_or_action": canon}); c.commit()
    return {"ok": True, "id": gid, "message": "Objectif créé : %s, %s fois %s." % (name, nf(tgt, 0 if tgt == int(tgt) else 1), PER[per][0])}

def recurring(c, b):
    act = _s(b, "action")
    try: every = int(float(str(b.get("every_days")).replace(",", ".")))
    except (TypeError, ValueError): raise ApiError(400, "champ 'every_days' : entier attendu")
    if not act or not 1 <= every <= 365: raise ApiError(400, "'action' et 'every_days' (1 à 365) obligatoires")
    canon = db.resolve_action(c, act) or db.keywords(act) or db.norm(act)
    name = _s(b, "name") or canon.capitalize()
    if c.execute("SELECT 1 FROM recurring WHERE action=?", (canon,)).fetchone():
        return fail("« %s » est déjà une tâche récurrente." % name)
    rid = crud._insert(c, "recurring", {"name": name, "action": canon, "every_days": every}); c.commit()
    return {"ok": True, "id": rid, "message": "C'est noté : « %s » est à refaire tous les %s." % (name, ("%d jours" % every) if every > 1 else "jours")}

def project(c, b):
    name = _s(b, "name", 200)
    if not name: raise ApiError(400, "champ 'name' obligatoire")
    url = _s(b, "url", 300)
    if url and not re.match(r"^https?://", url): raise ApiError(400, "url : doit commencer par http:// ou https://")
    for p in c.execute("SELECT name FROM projects WHERE status='active'"):
        if db.keywords(p["name"]) == db.keywords(name):
            return fail("Le projet « %s » existe déjà." % p["name"])
    vals = {"name": name, "last_progress": now().isoformat()}
    if url: vals["url"] = url
    pid = crud._insert(c, "projects", vals); c.commit()
    return {"ok": True, "id": pid, "message": "Projet créé : %s." % name}

# ---------- cochage par texte ----------
def task_done(c, b):
    q = _s(b, "q")
    if not q: raise ApiError(400, "champ 'q' obligatoire")
    k, r = best(q, [(t["id"], t["title"]) for t in c.execute("SELECT id, title FROM tasks WHERE status='todo'")])
    if k == "none": return fail("Je ne trouve aucune tâche ouverte qui ressemble à « %s »." % q)
    if k == "many": return fail(_ask(r), candidates=r)
    t = crud._get(c, "tasks", r)
    crud._update(c, "tasks", r, {"status": "done", "done_at": now().isoformat()}); crud._touch_project(c, r); c.commit()
    left = c.execute("SELECT COUNT(*) FROM tasks WHERE status='todo'").fetchone()[0]
    return {"ok": True, "id": r, "message": "Tâche terminée : %s. %s." % (t["title"], "Il en reste %d" % left if left else "Plus aucune tâche à faire")}

def step_done(c, b):
    q, mq = _s(b, "q"), _s(b, "mission")
    if not q: raise ApiError(400, "champ 'q' obligatoire")
    ms = [m for m in c.execute("SELECT id, name FROM missions WHERE status='active'")]
    if mq:
        k, r = best(mq, [(m["id"], m["name"]) for m in ms])
        if k == "many": return fail(_ask(r), candidates=r)
        if k == "none": return fail("Je ne trouve aucune mission en cours qui ressemble à « %s »." % mq)
        ms = [m for m in ms if m["id"] == r]
    if not ms: return fail("Il n'y a aucune mission en cours.")
    items, mname = [], {m["id"]: m["name"] for m in ms}
    for m in ms:
        for s in c.execute("SELECT id, label FROM mission_steps WHERE mission_id=? AND done=0", (m["id"],)):
            items.append((s["id"], s["label"] + ("" if len(ms) == 1 else " (%s)" % m["name"]), m["id"]))
    k, r = best(q, [(i[0], i[1]) for i in items])
    if k == "none": return fail("Je ne trouve aucune étape ouverte qui ressemble à « %s »." % q)
    if k == "many": return fail(_ask(r), candidates=r)
    mid = [i[2] for i in items if i[0] == r][0]
    lab = c.execute("SELECT label FROM mission_steps WHERE id=?", (r,)).fetchone()[0]
    c.execute("UPDATE mission_steps SET done=1, done_at=? WHERE id=?", (now().isoformat(), r))
    crud._sync_mission(c, mid); c.commit()
    p = crud._mission(c, crud._get(c, "missions", mid))["progress"]
    msg = "Étape terminée : %s (mission %s, %d sur %d)." % (lab, mname[mid], p["done"], p["total"])
    if p["total"] and p["done"] == p["total"]: msg += " La mission est terminée, bravo !"
    return {"ok": True, "id": r, "mission_id": mid, "message": msg}

# ---------- mesures ----------
def parse_time(s):
    m = re.match(r"^\s*(\d{1,2})\s*(?:[:hH]\s*(\d{1,2})?)?\s*$", str(s or ""))
    if not m: raise ApiError(400, "heure invalide : %s (ex. 23:30, 23h30, 7h)" % s)
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    if h > 23 or mi > 59: raise ApiError(400, "heure invalide : %s" % s)
    return h, mi

def sleep(c, b):
    h1, m1 = parse_time(b.get("bed")); h2, m2 = parse_time(b.get("wake"))
    mins = (h2 * 60 + m2) - (h1 * 60 + m1)
    if mins <= 0: mins += 1440                                  # nuit à cheval sur minuit
    hours = round(mins / 60.0, 2)
    if hours > 16: return fail("Une nuit de %s, c'est beaucoup : vérifie les heures de coucher et de lever." % hfr(hours))
    bed, wake = "%02d:%02d" % (h1, m1), "%02d:%02d" % (h2, m2)
    crud._put_metric(c, {"kind": "sleep_h", "value": hours, "bed": bed, "wake": wake, "day": _date(b), "source": "voice"})
    goal_h = float((c.execute("SELECT value FROM config WHERE key='sleep_goal_h'").fetchone() or ["8"])[0] or 8)
    return {"ok": True, "hours": hours, "message": "Nuit notée : couché à %s, levé à %s, soit %s de sommeil." % (hfr(h1 + m1 / 60.0), hfr(h2 + m2 / 60.0), hfr(hours))
            + (" Objectif atteint." if hours >= goal_h else "")}

def weight(c, b):
    kg = _num(b, "kg", 20, 400); day = _date(b)
    prev = c.execute("SELECT value FROM metrics WHERE kind='weight' AND day<? ORDER BY day DESC LIMIT 1", (day,)).fetchone()
    crud._put_metric(c, {"kind": "weight", "value": kg, "day": day, "source": "voice"})
    msg = "Poids noté : %s kg." % nf(kg)
    if prev and abs(kg - prev[0]) >= 0.05:
        d = kg - prev[0]; msg += " %s%s kg depuis la dernière pesée." % ("+" if d > 0 else "−", nf(abs(d)))
    return {"ok": True, "message": msg}

def calories(c, b):
    kcal = _num(b, "kcal", 1, 10000); day = _date(b)
    old = c.execute("SELECT value FROM metrics WHERE kind='calories' AND day=?", (day,)).fetchone()
    total = (old[0] if old else 0) + kcal
    crud._put_metric(c, {"kind": "calories", "value": total, "day": day, "source": "voice"})
    goal = float((c.execute("SELECT value FROM config WHERE key='calories_goal'").fetchone() or ["2000"])[0] or 2000)
    return {"ok": True, "total": total, "message": "Ajouté : %s kcal. Total du jour : %s sur %s." % (nf(kcal, 0), nf(total, 0), nf(goal, 0))}

ROUTES = {"task": task, "mission": mission, "goal": goal, "recurring": recurring, "project": project,
          "task-done": task_done, "step-done": step_done, "sleep": sleep, "weight": weight, "calories": calories}

def handle(c, method, parts, q, body):
    if parts[0] == "voice" and len(parts) == 2 and method == "POST" and parts[1] in ROUTES:
        return ROUTES[parts[1]](c, body() or {})
    return None
