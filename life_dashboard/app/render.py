"""HTML/CSS côté serveur. Contraintes iOS 9 : pas de grid, de flexbox, de gap, de var(), de JS."""
from html import escape as E
import datetime

MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()

CSS = """
*{-webkit-box-sizing:border-box;box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:#050b1c;background:-webkit-linear-gradient(top,#050b1c 0%,#0a1633 100%);background:linear-gradient(to bottom,#050b1c 0%,#0a1633 100%);
 background-attachment:fixed;color:#e8f4ff;font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;font-size:20px;line-height:1.35;
 -webkit-text-size-adjust:100%;-webkit-tap-highlight-color:rgba(0,0,0,0)}
a{color:#35e0ff;text-decoration:none}
.wrap{padding:14px 14px 30px 14px;max-width:1900px;margin:0 auto}
.head{overflow:hidden;padding:4px 10px 12px 10px;border-bottom:1px solid rgba(53,224,255,.25);margin-bottom:14px}
.clock{float:left;font-size:72px;font-weight:100;line-height:1;letter-spacing:-2px;color:#fff;text-shadow:0 0 18px rgba(53,224,255,.45)}
.date{float:left;margin:16px 0 0 20px;font-size:26px;font-weight:300;color:#bfe9ff}
.meteo{float:right;text-align:right;font-size:24px;font-weight:300}
.meteo b{font-size:44px;font-weight:200;color:#fff}
.nav{float:right;margin:6px 0 0 18px;font-size:18px}
.nav a,.btn{display:inline-block;border:1px solid rgba(53,224,255,.6);border-radius:8px;padding:8px 16px;color:#35e0ff;background:rgba(53,224,255,.08)}
.cols{-webkit-column-count:3;-moz-column-count:3;column-count:3;-webkit-column-gap:14px;column-gap:14px}
.card{display:inline-block;width:100%;margin:0 0 14px 0;padding:14px 18px 16px 18px;vertical-align:top;
 -webkit-column-break-inside:avoid;page-break-inside:avoid;break-inside:avoid;
 background:rgba(10,28,60,.78);border:1px solid rgba(53,224,255,.3);border-radius:12px;
 -webkit-box-shadow:0 0 22px rgba(53,224,255,.08) inset;box-shadow:0 0 22px rgba(53,224,255,.08) inset}
.card h2{margin:0 0 8px 0;font-size:15px;font-weight:400;letter-spacing:3px;text-transform:uppercase;color:#35e0ff}
.big{font-size:54px;font-weight:200;line-height:1.1;color:#fff}
.big small{font-size:24px;color:#8fb6d6;font-weight:300}
.sub{color:#8fb6d6;font-size:18px}
.row{margin:8px 0;overflow:hidden}
.row .l{float:left;max-width:68%}
.row .r{float:right;color:#8fb6d6}
.pbar{height:14px;margin:5px 0 2px 0;background:rgba(255,255,255,.12);border-radius:7px;overflow:hidden}
.pfill{height:100%;background:#35e0ff;border-radius:7px}
.pfill.ok{background:#4be0a0}
.bars{height:60px;font-size:0;white-space:nowrap;margin-top:8px}
.bar{display:inline-block;vertical-align:bottom;background:#35e0ff;border-radius:3px 3px 0 0}
.bar.none{background:rgba(255,255,255,.14)}
.labs{font-size:0;white-space:nowrap}
.labs span{display:inline-block;font-size:13px;overflow:hidden;text-align:center;color:#6d94b4}
.task{display:block;width:100%;margin:6px 0;padding:12px 14px;text-align:left;font-size:21px;color:#e8f4ff;font-family:inherit;
 background:rgba(53,224,255,.07);border:1px solid rgba(53,224,255,.35);border-radius:10px;-webkit-appearance:none}
.task i{font-style:normal;color:#35e0ff;margin-right:10px}
.late{color:#ffbe5c}
.dots{font-size:30px;letter-spacing:4px;color:#35e0ff}
.dots .off{color:rgba(255,255,255,.2)}
.sug{margin:8px 0;padding-left:14px;border-left:3px solid #35e0ff;color:#d6ecff}
.demo{background:#ffbe5c;color:#1a1200;padding:10px 16px;font-size:18px;overflow:hidden}
.demo form{float:right;margin:0}
.demo button{font-size:16px;padding:4px 14px;border-radius:6px;border:1px solid #1a1200;background:#fff3d6;color:#1a1200}
.foot{clear:both;padding:6px 10px;color:#4f7391;font-size:14px}
.foot form{display:inline}
.foot button{background:none;border:0;color:#4f7391;font-size:14px;text-decoration:underline;font-family:inherit}
.msg{background:rgba(75,224,160,.15);border:1px solid #4be0a0;color:#bff5dc;padding:10px 16px;margin-bottom:14px;border-radius:10px}
.k{display:inline-block;width:49%;margin:0 0 8px 0;vertical-align:top}
.k button,.in{width:98%;display:block;margin:0 auto;font-size:24px;padding:20px 8px;border-radius:12px;font-family:inherit;color:#e8f4ff;
 background:rgba(53,224,255,.1);border:1px solid rgba(53,224,255,.55);-webkit-appearance:none}
.in{background:rgba(255,255,255,.07);text-align:center;margin:6px 0}
.go{width:100%;font-size:24px;padding:18px;border-radius:12px;border:1px solid #35e0ff;background:rgba(53,224,255,.25);color:#fff;font-family:inherit;margin-top:6px;-webkit-appearance:none}
@media (max-width:1100px){.cols{-webkit-column-count:2;column-count:2}.clock{font-size:60px}}
@media (max-width:640px){.cols{-webkit-column-count:1;column-count:1}.meteo,.nav{float:none;text-align:left;clear:both;margin:8px 0 0 0}.date{margin-top:8px}}
@media (min-width:1500px){body{font-size:24px}.big{font-size:64px}.clock{font-size:90px}}
"""

def num(x, d=1):
    if x is None: return "–"
    s = ("%." + str(d) + "f") % x
    if d: s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")

def hm(h):
    if h is None: return "–"
    m = int(round((h - int(h)) * 60))
    if m == 60: h, m = h + 1, 0
    return "%d h %02d" % (int(h), m)

def jours(n):
    if n is None: return "jamais fait"
    return "aujourd'hui" if n <= 0 else ("hier" if n == 1 else "il y a %d jours" % n)

def card(title, body):
    return '<div class="card"><h2>%s</h2>%s</div>' % (E(title), body)

def pbar(pct, cls=""):
    return '<div class="pbar"><div class="pfill %s" style="width:%d%%"></div></div>' % (cls, max(0, min(100, int(pct))))

def spark(values, labels, goal=None):
    vs = [v for v in values if v is not None]
    if not vs: return '<div class="sub">Pas encore de mesures</div>'
    hi = max(vs + ([goal] if goal else [])); lo = min(vs)
    lo = lo - (hi - lo) * 0.6 if hi > lo else lo * 0.5
    n = len(values); w = 100.0 / n; bw = "width:%.2f%%;margin-right:%.2f%%" % (w * 0.82, w * 0.18)
    bars = "".join('<div class="bar%s" style="%s;height:%dpx"></div>' % (
        "" if v is not None else " none", bw,
        6 if v is None else 10 + int(46.0 * (v - lo) / (hi - lo if hi > lo else 1))) for v in values)
    labs = "".join('<span style="%s">%s</span>' % (bw, E(l)) for l in labels)
    return '<div class="bars">%s</div><div class="labs">%s</div>' % (bars, labs)

def head(v, nav):
    n = v["now"]; w = v.get("weather")
    if w:
        t = "%s°" % num(w["temp"], 0) if w.get("temp") is not None else ""
        meteo = '<div class="meteo"><b>%s %s</b><br>%s</div>' % (E(w["icon"]), E(t), E(w["label"]))
    else:
        meteo = '<div class="meteo"><span class="sub">Météo : aucune entité HA</span></div>'
    return ('<div class="head"><div class="clock">%02d:%02d</div><div class="date">%s %d %s</div>%s%s</div>'
            % (n.hour, n.minute, JOURS[n.weekday()].capitalize(), n.day, MOIS[n.month - 1], nav, meteo))

def page(title, body, refresh=30):
    return ('<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">'
            '<meta http-equiv="refresh" content="%d"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="apple-mobile-web-app-capable" content="yes"><title>%s</title><style>%s</style></head>'
            '<body>%s</body></html>' % (refresh, E(title), CSS, body))

def demo_banner(v):
    if not v["demo"]: return ""
    return ('<div class="demo">MODE DÉMO : données fictives, rien n\'est enregistré.'
            '<form method="post" action="do/demo"><input type="hidden" name="state" value="off">'
            '<button type="submit">Quitter la démo</button></form></div>')

def dashboard(v, msg=""):
    c = []
    s, w, ca = v["sleep"], v["weight"], v["calories"]
    c.append(card("Sommeil", '<div class="big">%s</div><div class="sub">%s</div>%s' % (
        hm(s["last"]), ("couché %s · levé %s · objectif %s" % (E(s["bed"]), E(s["wake"]), hm(s["goal"]))) if s["bed"]
        else "objectif %s" % hm(s["goal"]), spark(s["series"], s["labels"], s["goal"]))))
    d = w["delta7"]
    trend = "" if d is None else "%s%s kg sur 7 jours" % ("+" if d > 0 else "−", num(abs(d)))
    c.append(card("Poids", '<div class="big">%s <small>kg</small></div><div class="sub">%s</div>%s' % (
        num(w["last"]), trend, spark(w["series"], w["labels"]))))
    pc = 100.0 * ca["value"] / ca["goal"] if ca["goal"] else 0
    c.append(card("Calories", '<div class="big">%s <small>/ %s</small></div>%s' % (
        num(ca["value"], 0), num(ca["goal"], 0), pbar(pc, "ok" if pc <= 100 else ""))))
    if v["score"]:
        sc = v["score"]; win = sc["window"]; k = min(sc["streak"] or 0, win)
        dots = "".join('<span%s>●</span>' % ("" if i < k else ' class="off"') for i in range(win))
        c.append(card("Ma journée", '<div class="big">%s <small>/ 10</small></div><div class="sub">Jour %d sur %d · <a href="reglages">comment ?</a></div><div class="dots">%s</div>' % (
            num(sc["value"]), k, win, dots)))
    if v["goals"]:
        c.append(card("Objectifs", "".join('<div class="row"><span class="l">%s</span><span class="r">%s / %s</span></div>%s' % (
            E(g["name"]), num(g["progress"]["value"] or 0, 0), num(g["target"], 0),
            pbar(g["progress"]["pct"], "ok" if g["progress"]["pct"] >= 100 else "")) for g in v["goals"])))
    t = v["tasks"]
    tb = "".join('<form method="post" action="do/task/%d/done"><button class="task" type="submit"><i>○</i>%s</button></form>' % (
        x["id"], E(x["title"])) for x in t) or '<div class="sub">Rien à faire pour le moment</div>'
    c.append(card("Tâches du jour · %d faite%s" % (v["done_today"], "s" if v["done_today"] > 1 else ""), tb))
    if v["overdue"]:
        c.append(card("À refaire", "".join('<div class="row"><span class="l late">%s</span><span class="r">%s</span></div>' % (
            E(o["name"]), jours(o["days_since"])) for o in v["overdue"])))
    if v["missions"]:
        c.append(card("Missions maison", "".join('<div class="row"><span class="l">%s</span><span class="r">%d / %d</span></div>%s' % (
            E(m["name"]), m["progress"]["done"], m["progress"]["total"], pbar(m["progress"]["pct"])) for m in v["missions"])))
    if v["dormant"]:
        c.append(card("Projets à relancer", "".join('<div class="row"><span class="l">%s</span><span class="r">%s</span></div>' % (
            ('<a href="%s">%s</a>' % (E(p["url"], True), E(p["name"]))) if p.get("url") else E(p["name"]),
            "%d j" % p["days_since_progress"]) for p in v["dormant"])))
    c.append(card("Suggestions", "".join('<div class="sug">%s</div>' % E(x) for x in v["suggestions"])
                  or '<div class="sub">Les suggestions arrivent une à deux fois par jour.</div>'))
    nav = '<div class="nav"><a href="saisie">Saisie rapide</a></div>'
    flash = '<div class="msg">%s</div>' % E(msg) if msg else ""
    foot = ('<div class="foot">Mis à jour à %02d:%02d:%02d%s</div>' % (
        v["now"].hour, v["now"].minute, v["now"].second,
        ' · <a href="reglages">Réglages</a>' + ("" if v["demo"] else ' · <form method="post" action="do/demo"><input type="hidden" name="state" value="on"><button type="submit">Mode démo</button></form>')))
    return page("Life Dashboard", demo_banner(v) + '<div class="wrap">' + head(v, nav) + flash + '<div class="cols">' + "".join(c) + "</div>" + foot + "</div>")

def saisie(v, actions, last_weight, msg=""):
    f = lambda inner, act: '<form method="post" action="%s">%s</form>' % (act, inner)
    btns = "".join('<div class="k">%s</div>' % f('<input type="hidden" name="action" value="%s"><button type="submit">%s</button>' % (E(a, True), E(l)), "do/event") for a, l in actions)
    lw = last_weight if last_weight is not None else 70.0
    body = "<div class=\"cols\">"
    body += card("Je viens de faire…", btns + f('<input class="in" type="text" name="action" placeholder="Autre chose…"><button class="go" type="submit">Noter</button>', "do/event"))
    body += card("Poids (kg)", f('<input class="in" type="number" step="0.1" name="value" value="%s"><input type="hidden" name="kind" value="weight"><button class="go" type="submit">Enregistrer</button>' % E(("%.1f" % lw)), "do/metric"))
    body += card("Sommeil de la nuit", f('<div class="sub">Coucher</div><input class="in" type="time" name="bed" value="23:00"><div class="sub">Lever</div><input class="in" type="time" name="wake" value="07:00"><input type="hidden" name="kind" value="sleep_h"><button class="go" type="submit">Enregistrer la nuit</button>', "do/metric"))
    body += card("Calories (à ajouter)", f('<input class="in" type="number" name="value" placeholder="ex. 450"><input type="hidden" name="kind" value="calories"><input type="hidden" name="add" value="1"><button class="go" type="submit">Ajouter</button>', "do/metric"))
    body += "</div>"
    nav = '<div class="nav"><a href="./">Tableau de bord</a></div>'
    flash = '<div class="msg">%s</div>' % E(msg) if msg else ""
    return page("Saisie rapide", demo_banner(v) + '<div class="wrap">' + head(v, nav) + flash + body + "</div>", 300)

def reglages(v, sc, cfg, msg=""):
    rows = ""
    for k, it in sc["components"].items():
        val = "pas de donnée aujourd'hui" if it["value"] is None else "%d %%" % round(it["value"] * 100)
        rows += ('<div class="row"><span class="l">%s <span class="sub">(%s)</span></span><span class="r">%s</span></div>'
                 '<input class="in" type="number" min="0" max="100" name="w_%s" value="%d">'
                 '<div class="sub">%s</div>') % (E(it["label"]), val, "poids", k, int(it["weight"]), E(it["how"]))
    score = "–" if sc["score"] is None else num(sc["score"])
    f1 = ('<div class="big">%s <small>/ 10</small></div><div class="sub">Note = 10 × moyenne pondérée des critères '
          'disponibles. Un critère sans donnée est ignoré (pas de pénalité) ; poids à 0 = critère désactivé.</div>' % score)
    form = ('<form method="post" action="do/config">%s'
            '<h2 style="margin-top:14px">Objectifs et série</h2>'
            '<div class="sub">Objectif sommeil (heures)</div><input class="in" type="number" step="0.5" name="sleep_goal_h" value="%s">'
            '<div class="sub">Objectif calories par jour</div><input class="in" type="number" name="calories_goal" value="%s">'
            '<div class="sub">Note minimale pour compter un jour dans la série</div><input class="in" type="number" step="0.5" name="streak_min_score" value="%s">'
            '<button class="go" type="submit">Enregistrer</button></form>') % (
        rows, E(cfg.get("sleep_goal_h", "8")), E(cfg.get("calories_goal", "2000")), E(cfg.get("streak_min_score", "6")))
    nav = '<div class="nav"><a href="./">Tableau de bord</a></div>'
    flash = '<div class="msg">%s</div>' % E(msg) if msg else ""
    body = '<div class="cols">%s%s</div>' % (card("Note du jour", f1), card("Réglages", form))
    return page("Réglages", demo_banner(v) + '<div class="wrap">' + head(v, nav) + flash + body + "</div>", 600)
