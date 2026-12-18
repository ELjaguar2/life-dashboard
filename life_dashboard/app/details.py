"""Vues détaillées des cartes (affichées en plein écran par le script du dashboard). HTML seulement."""
import re
import json, datetime
from html import escape as E
import api, crud, score, sport, meals
from render import num, hm, jours, curve, pbar, mini, vide, VIDE, CY, GR, AM

MOIS_C = "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()
JOURS_C = "lun. mar. mer. jeu. ven. sam. dim.".split()

def _d(s):
    return datetime.date(int(s[0:4]), int(s[5:7]), int(s[8:10]))

def dfr(s):
    d = _d(s)
    return "%s %d %s" % (JOURS_C[d.weekday()], d.day, MOIS_C[d.month - 1])

def stat(big, label, cls=""):
    return '<div class="stat"><div class="sv %s">%s</div><div class="sl">%s</div></div>' % (cls, big, E(label))

def kv(l, r, cls=""):
    return '<div class="row"><span class="l %s">%s</span><span class="r">%s</span></div>' % (cls, l, r)

def h3(t):
    return "<h3>%s</h3>" % E(t)

def empty(t="Pas encore de données."):
    return '<div class="sub">%s</div>' % E(t)

def series(c, kind, days):
    t = api.today()
    got = {r[0]: r[1] for r in c.execute("SELECT day, value FROM metrics WHERE kind=? AND day>=?",
           (kind, (t - datetime.timedelta(days=days - 1)).isoformat()))}
    ds = [t - datetime.timedelta(days=days - 1 - i) for i in range(days)]
    return [got.get(d.isoformat()) for d in ds], ds

def lab30(ds):
    return [str(d.day) if i % 5 == 0 or i == len(ds) - 1 else "" for i, d in enumerate(ds)]

def labw(ds):
    return ["lmmjvsd"[d.weekday()].upper() for d in ds]

def avg(vs):
    vs = [v for v in vs if v is not None]
    return sum(vs) / len(vs) if vs else None


# ---------- sections ----------
def resume(c, v):
    sc = score.compute(c); s = v.get("score"); ca = v["calories"]
    gp = [min(100, g["progress"]["pct"]) for g in v["goals"]]
    h = stat(num(s["value"]) + " / 10" if s else "–", "Note du jour") + stat("%d jour%s" % ((s["streak"] or 0), "s" if (s["streak"] or 0) > 1 else "") if s else "–", "Série en cours")
    h += stat("%s / %s" % (num(ca["value"], 0), num(ca["goal"], 0)), "Calories") + stat("%d %%" % (sum(gp) / len(gp)) if gp else "–", "Objectifs (moyenne)")
    h += h3("Comment la note est calculée")
    for k, it in sc["components"].items():
        val = "pas de donnée aujourd'hui" if it["value"] is None else "%d %%" % round(it["value"] * 100)
        h += kv("%s <span class=\"sub\">(poids %d)</span>" % (E(it["label"]), int(it["weight"])), val)
        h += pbar(0 if it["value"] is None else it["value"] * 100) + '<div class="sub" style="margin-bottom:8px">%s</div>' % E(it["how"])
    h += '<div style="margin-top:10px"><a class="btn" href="reglages">Régler les poids de la note</a></div>'
    return h + h3("Série : 14 derniers jours") + serie(c, v)

def nutrition(c, v):
    ca = v["calories"]; ds_, kv_, pv_ = meals.week(c, 7)
    kc = [x for x in kv_ if x]; a = avg(kc); reste = ca["goal"] - ca["value"]
    pg = ca.get("protein_goal") or 0
    h = stat(num(ca["value"], 0), "Aujourd'hui (kcal)") + stat(num(ca["goal"], 0), "Objectif") + stat(num(abs(reste), 0), "Restant" if reste >= 0 else "Au-dessus", "" if reste >= 0 else "am")
    h += stat(num(a, 0) if a else "–", "Moyenne 7 jours (kcal)")
    h += pbar(100.0 * ca["value"] / ca["goal"] if ca["goal"] else 0, "ok" if ca["value"] <= ca["goal"] else "")
    if pg:
        pa = avg([x for x in pv_ if x])
        h += stat("%s / %s g" % (num(ca["protein"], 0), num(pg, 0)), "Protéines aujourd'hui") + stat(num(pa, 0) + " g" if pa else "–", "Moyenne 7 jours (protéines)")
        h += pbar(100.0 * ca["protein"] / pg, "ok")
    h += h3("Repas du jour")
    if not ca.get("meals"):
        h += empty("Aucun repas noté aujourd'hui. Dis par exemple : « Jarvis, j'ai mangé une pizza ce midi. »")
    cur = None
    for m in ca.get("meals", []):
        if m["moment"] != cur:
            cur = m["moment"]; h += '<div class="sub" style="margin-top:8px">%s</div>' % E(cur.capitalize())
        mac = []
        if m.get("protein") is not None: mac.append("%s g P" % num(m["protein"], 0))
        if m.get("carbs") is not None: mac.append("%s g G" % num(m["carbs"], 0))
        if m.get("fat") is not None: mac.append("%s g L" % num(m["fat"], 0))
        h += kv(E(m["description"]) + (' <span class="sub">%s</span>' % " · ".join(mac) if mac else ""),
                "%s%s kcal" % ("~" if m.get("estimated") else "", num(m["kcal"], 0)))
    h += h3("Calories sur 7 jours") + curve(kv_, labw([_d(d) for d in ds_]), ca["goal"], "dn", True)
    if pg:
        h += h3("Protéines sur 7 jours") + curve(pv_, labw([_d(d) for d in ds_]), pg, "dp", True)
    for d, k, p in zip(reversed(ds_), reversed(kv_), reversed(pv_)):
        h += kv(dfr(d), "–" if k is None else "%s kcal%s" % (num(k, 0), "" if p is None else " · %s g P" % num(p, 0)))
    return h

def sommeil(c, v):
    vals, ds = series(c, "sleep_h", 30); goal = v["sleep"]["goal"]
    a7, a30 = avg(vals[-7:]), avg(vals)
    h = stat(hm(v["sleep"]["last"]), "Dernière nuit") + stat(hm(a7) if a7 else "–", "Moyenne 7 jours") + stat(hm(a30) if a30 else "–", "Moyenne 30 jours") + stat(hm(goal), "Objectif")
    h += h3("30 derniers jours") + curve(vals, lab30(ds), goal, "ds", True)
    h += h3("Heures de coucher et de lever")
    rows = c.execute("SELECT day, value, extra FROM metrics WHERE kind='sleep_h' ORDER BY day DESC LIMIT 10").fetchall()
    if not rows: return h + empty()
    for r in rows:
        ex = {}
        try: ex = json.loads(r["extra"]) if r["extra"] else {}
        except ValueError: pass
        h += kv(dfr(r["day"]), "%s · couché %s · levé %s" % (hm(r["value"]), E(ex.get("bed") or "–"), E(ex.get("wake") or "–")))
    return h

def poids(c, v):
    vals, ds = series(c, "weight", 30); vs = [x for x in vals if x is not None]
    if not vs:
        return empty("Pas encore de pesée. Ajoute-la dans « Saisie rapide » ou dis-la à Jarvis.")
    d30 = vs[-1] - vs[0] if len(vs) > 1 else None
    h = stat(num(vs[-1]) + " kg", "Dernière pesée") + stat(num(avg(vs)) + " kg", "Moyenne 30 jours") + stat(num(min(vs)) + " / " + num(max(vs)), "Min / max (kg)")
    h += stat(("–" if d30 is None else "%s%s kg" % ("+" if d30 > 0 else "−", num(abs(d30)))), "Variation sur la période")
    h += h3("30 derniers jours") + curve(vals, lab30(ds), None, "dw", True)
    return h

def sportd(c, v):
    t = api.today(); mon = t - datetime.timedelta(days=t.weekday())
    done = {}
    for r in c.execute("SELECT substr(ts,1,10) d, action FROM events WHERE action IN ('course','musculation') AND substr(ts,1,10)>=?", (mon.isoformat(),)):
        done.setdefault(r["d"], set()).add(r["action"])
    sess = {s["day"]: s for s in sport.sessions(c)}
    sp = v.get("sport") or {}
    t0 = sess.get(t.weekday())
    h = ""
    if t0 and any(it["kind"] != "rest" for it in t0["items"]):
        tiles = "".join('<div class="xt"><div class="xi">%s</div><div class="xnm">%s</div><div class="xd">%s</div></div>' % (
            ('<img src="%s" alt="">' % it["img"]) if it.get("img") else '<div class="xno"></div>',
            E(re.sub(r"\s*\(.*?\)", "", it["name"]).replace("Échauffement : ", "Échauff. ")), E(it["detail"] or ""))
            for it in t0["items"] if it["kind"] != "rest")
        h += ('<div class="xw"><div class="xwh"><span class="xwt">%s</span><span class="xwn">%d exercice%s</span></div>%s<div class="clr"></div>'
              '<div style="margin:2px 0 8px 0"><a class="btn" href="sport">%s</a></div></div>') % (
            E(t0["session"]), sp.get("n", 0), "s" if sp.get("n", 0) > 1 else "", tiles, "Reprendre la séance" if sp.get("running") else "Lancer le mode sport")
    else:
        h += '<div class="xw"><div class="xwh"><span class="xwt">Repos</span><span class="xwn">Aujourd&#39;hui</span></div><div class="sub">Récupération : repos complet ou marche.</div></div>'
    h += "".join(stat("%d / %d" % (g["value"], g["target"]), g["name"], "gr" if g["pct"] >= 100 else "") for g in sp.get("goals", []))
    h += h3("Cette semaine")
    for i in range(7):
        d = mon + datetime.timedelta(days=i); s = sess.get(i)
        name = s["session"] if s else "Repos"
        cl = set(it["counts"] for it in (s["items"] if s else []) if it["counts"])
        ok = bool(cl & done.get(d.isoformat(), set()))
        if not cl: st, cls = "repos", ""
        elif ok: st, cls = "✓ faite", "gr"
        elif d == t: st, cls = "aujourd'hui", "cy"
        elif d < t: st, cls = "non faite", "am"
        else: st, cls = "à venir", ""
        h += kv("%s · %s" % (JOURS_C[i], E(name)), '<span class="%s">%s</span>' % (cls, st), "cy" if d == t else "")
    h += h3("Progression des charges")
    rows = c.execute("SELECT exercise, kg, ts FROM sport_loads ORDER BY ts, id").fetchall()
    by = {}
    for r in rows:
        by.setdefault(r["exercise"], []).append((r["ts"][:10], r["kg"]))
    if not by: return h + empty("Les charges notées en mode sport apparaîtront ici.")
    for name, lst in sorted(by.items(), key=lambda kv_: kv_[1][-1][0], reverse=True)[:14]:
        last = [x[1] for x in lst[-5:]]; dl = last[-1] - last[0]
        h += kv(E(name), "%s kg%s" % (" → ".join(num(x) for x in last), "" if len(last) < 2 else ' <span class="%s">(%s%s)</span>' % ("gr" if dl > 0 else "", "+" if dl > 0 else ("−" if dl < 0 else ""), num(abs(dl)) if dl else "=")))
    return h

def taches(c, v):
    t = api.today().isoformat()
    rows = c.execute("SELECT t.id, t.title, t.due, p.name pn FROM tasks t LEFT JOIN projects p ON p.id=t.project_id WHERE t.status='todo' "
                     "ORDER BY p.name IS NULL, p.name, t.due IS NULL, t.due, t.id").fetchall()
    late = [r for r in rows if r["due"] and r["due"][:10] < t]
    h = stat(str(len(rows)), "À faire") + stat(str(len(late)), "En retard", "am" if late else "") + stat(str(v["done_today"]), "Faites aujourd'hui", "gr")
    if not rows:
        rows = [dict(id=x["id"], title=x["title"], due=x.get("due"), pn=None) for x in v["tasks"]]
    if not rows: return h + empty("Aucune tâche en attente.")
    cur = object(); 
    for r in rows:
        if r["pn"] != cur:
            cur = r["pn"]; h += h3(cur or "Sans projet")
        due = ""
        if r["due"]:
            dd = r["due"][:10]; due = '<span class="%s"> · %s</span>' % ("am" if dd < t else "", "en retard : " + dfr(dd) if dd < t else ("aujourd'hui" if dd == t else dfr(dd)))
        h += ('<form method="post" action="do/task/%d/done%s"><button class="task" type="submit" data-k="t%d"><i>○</i>%s%s</button></form>' % (r["id"], "?tv=1" if v.get("tv") else "", r["id"], E(r["title"]), due))
    return h

def recurrences(c, v):
    rec = sorted([crud._recurring(c, r) for r in c.execute("SELECT * FROM recurring WHERE active=1")], key=lambda r: -(r["days_late"] if r["days_late"] is not None else 9999))
    if not rec: return vide("Aucune tâche récurrente pour l'instant", VIDE["recurrences"][1])
    h = ""
    for r in rec:
        late = r["days_late"] is None or r["days_late"] >= 0
        last = "jamais fait" if r["days_since"] is None else "dernière fois : %s (%s)" % (dfr(r["last_ts"][:10]), jours(r["days_since"]))
        h += kv(E(r["name"]), "%s · tous les %d j" % (last, r["every_days"]), "am" if late else "")
    return h

def missions(c, v):
    ms = [crud._mission(c, m) for m in c.execute("SELECT * FROM missions WHERE status='active' ORDER BY id")]
    if not ms: return vide(*VIDE["missions"])
    h = ""
    for m in ms:
        p = m["progress"]; h += h3("%s · %d / %d" % (m["name"], p["done"], p["total"])) + pbar(p["pct"])
        days = sorted(s["done_at"][:10] for s in m["steps"] if s["done_at"])
        if len(days) > 1:
            h += '<div class="sub">Étapes faites entre le %s et le %s (%d jours)</div>' % (dfr(days[0]), dfr(days[-1]), (_d(days[-1]) - _d(days[0])).days + 1)
        for s in m["steps"]:
            h += kv(("✓ " if s["done"] else "○ ") + E(s["label"]), dfr(s["done_at"][:10]) if s["done_at"] else "à faire", "" if s["done"] else "cy")
    return h

def projets(c, v):
    ps = sorted([crud._project(c, p) for p in c.execute("SELECT * FROM projects WHERE status='active'")], key=lambda p: -(p["days_since_progress"] or 0))
    if not ps: return vide("Aucun projet actif pour l'instant", VIDE["projets"][1])
    h = ""
    for p in ps:
        nm = ('<a href="%s">%s</a>' % (E(p["url"], True), E(p["name"]))) if p.get("url") else E(p["name"])
        h += kv(nm, "%s · %d tâche%s ouverte%s" % (jours(p["days_since_progress"]), p["tasks_open"], "s" if p["tasks_open"] > 1 else "", "s" if p["tasks_open"] > 1 else ""),
                "am" if (p["days_since_progress"] or 0) >= 7 else "")
        if p.get("note"): h += '<div class="sub">%s</div>' % E(p["note"])
    return h

def objectifs(c, v):
    gl = [g for g in v["goals"] if g.get("metric_or_action", g.get("action")) not in sport.CLASSES]
    if not gl: return vide(*VIDE["objectifs"])
    per = {"day": "par jour", "week": "par semaine", "month": "par mois"}
    h = ""
    for g in gl:
        h += kv(E(g["name"]), "%s / %s %s" % (num(g["progress"]["value"] or 0, 0), num(g["target"], 0), per.get(g.get("period"), ""))) + pbar(g["progress"]["pct"], "ok" if g["progress"]["pct"] >= 100 else "")
    return h

def serie(c, v):
    rows = c.execute("SELECT day, score, streak FROM daily_scores ORDER BY day DESC LIMIT 14").fetchall()
    s = v.get("score")
    h = stat("%d" % ((s["streak"] or 0) if s else 0), "Jours de suite") + stat(num(s["value"]) if s else "–", "Note du jour")
    h += '<div class="sub">Un jour compte dans la série quand sa note atteint le minimum réglé dans <a href="reglages">Réglages</a>.</div>' + h3("14 derniers jours")
    if not rows: return h + empty()
    for r in rows:
        h += kv(dfr(r["day"]), "%s / 10" % num(r["score"])) + pbar(r["score"] * 10)
    return h

def suggestions(c, v):
    r = c.execute("SELECT day, slot FROM suggestions ORDER BY day DESC, slot DESC LIMIT 1").fetchone()
    h = "".join('<div class="sug big2">%s</div>' % E(x) for x in v["suggestions"]) or empty("Les suggestions arrivent une à deux fois par jour.")
    if r: h += '<div class="sub" style="margin-top:12px">Générées le %s (%s).</div>' % (dfr(r["day"]), "matin" if r["slot"] == "am" else "soir")
    return h

BUILD = (("resume", resume), ("sport", sportd), ("nutrition", nutrition), ("sommeil", sommeil), ("poids", poids), ("serie", serie),
         ("objectifs", objectifs), ("taches", taches), ("recurrences", recurrences), ("missions", missions), ("projets", projets),
         ("suggestions", suggestions))

def build(c, v):
    out = {}
    for k, f in BUILD:
        try: out[k] = f(c, v)
        except Exception as e:                      # une vue détaillée ne doit jamais casser le dashboard
            out[k] = '<div class="sub">Détail indisponible (%s).</div>' % E(str(e)[:80])
    return out
