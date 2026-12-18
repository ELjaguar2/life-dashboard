"""HTML/CSS côté serveur. Contraintes iOS 9 : pas de grid, de flexbox, de gap, de var(), de JS.
Style HUD « Jarvis » : fond nuit, cyan lumineux, jauges et courbes en SVG inline."""
from html import escape as E
import datetime, math
import sport

MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()

CY, GR, AM = "#35e0ff", "#4be0a0", "#ffbe5c"

CSS = """
*{-webkit-box-sizing:border-box;box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:#02060f;background:-webkit-radial-gradient(50% 0%,ellipse farthest-corner,#0b2147 0%,#050d22 45%,#02060f 100%);
 background:radial-gradient(ellipse farthest-corner at 50% 0%,#0b2147 0%,#050d22 45%,#02060f 100%);background-attachment:fixed;
 color:#dff4ff;font-family:"Avenir Next","Helvetica Neue","Segoe UI",Helvetica,Arial,sans-serif;font-weight:300;font-size:20px;line-height:1.35;
 -webkit-text-size-adjust:100%;-webkit-tap-highlight-color:rgba(0,0,0,0)}
a{color:#35e0ff;text-decoration:none}
.wrap{padding:14px 18px 30px 18px;max-width:1900px;margin:0 auto}
.head{position:relative;overflow:hidden;padding:4px 6px 14px 6px;border-bottom:1px solid rgba(53,224,255,.35);margin-bottom:16px;
 -webkit-box-shadow:0 8px 14px -12px rgba(53,224,255,.7);box-shadow:0 8px 14px -12px rgba(53,224,255,.7)}
.orb{float:left;position:relative;width:78px;height:78px;margin:0 22px 0 0}
.orb i{position:absolute;display:block;border-radius:50%}
.orb .o1{top:0;left:0;width:78px;height:78px;border:2px solid rgba(53,224,255,.25);border-top-color:#35e0ff;border-bottom-color:#35e0ff;
 -webkit-animation:spin 14s linear infinite;animation:spin 14s linear infinite}
.orb .o2{top:11px;left:11px;width:56px;height:56px;border:1px dashed rgba(53,224,255,.6);
 -webkit-animation:spinr 22s linear infinite;animation:spinr 22s linear infinite}
.orb .o3{top:25px;left:25px;width:28px;height:28px;background:#bff6ff;
 -webkit-box-shadow:0 0 14px 4px rgba(53,224,255,.9),0 0 34px 10px rgba(53,224,255,.45);box-shadow:0 0 14px 4px rgba(53,224,255,.9),0 0 34px 10px rgba(53,224,255,.45);
 -webkit-animation:pulse 4s ease-in-out infinite;animation:pulse 4s ease-in-out infinite}
.clock{float:left;font-size:76px;font-weight:100;line-height:1;letter-spacing:4px;color:#fff;
 text-shadow:0 0 10px rgba(53,224,255,.9),0 0 30px rgba(53,224,255,.5)}
.date{float:left;margin:10px 0 0 24px;font-size:24px;font-weight:200;letter-spacing:3px;text-transform:uppercase;color:#9fdcf5}
.date small{display:block;margin-top:4px;font-size:13px;letter-spacing:5px;color:#35e0ff;text-shadow:0 0 8px rgba(53,224,255,.8)}
.meteo{float:right;text-align:right;font-size:20px;font-weight:200;letter-spacing:2px;text-transform:uppercase;color:#9fdcf5}
.meteo b{font-size:46px;font-weight:100;color:#fff;letter-spacing:0;text-shadow:0 0 14px rgba(53,224,255,.7)}
.nav{float:right;margin:8px 0 0 20px;font-size:15px;letter-spacing:3px;text-transform:uppercase}
.nav a,.btn{display:inline-block;border:1px solid rgba(53,224,255,.7);padding:9px 18px;color:#35e0ff;background:rgba(53,224,255,.08);
 -webkit-box-shadow:0 0 12px rgba(53,224,255,.3);box-shadow:0 0 12px rgba(53,224,255,.3);text-shadow:0 0 8px rgba(53,224,255,.7)}
.cols{-webkit-column-count:3;-moz-column-count:3;column-count:3;-webkit-column-gap:16px;column-gap:16px}
.card{position:relative;display:inline-block;width:100%;margin:0 0 16px 0;padding:16px 20px 18px 20px;vertical-align:top;
 -webkit-column-break-inside:avoid;page-break-inside:avoid;break-inside:avoid;
 background:#06142e;background:rgba(6,20,46,.82);border:1px solid rgba(53,224,255,.28);border-radius:2px;
 -webkit-box-shadow:0 0 18px rgba(53,224,255,.12),0 0 26px rgba(53,224,255,.05) inset;box-shadow:0 0 18px rgba(53,224,255,.12),0 0 26px rgba(53,224,255,.05) inset}
.card:before,.card:after{content:"";position:absolute;width:18px;height:18px;border:2px solid #7ff0ff}
.card:before{top:-2px;left:-2px;border-right:0;border-bottom:0}
.card:after{bottom:-2px;right:-2px;border-left:0;border-top:0}
.card h2{margin:0 0 10px 0;font-size:14px;font-weight:400;letter-spacing:5px;text-transform:uppercase;color:#35e0ff;text-shadow:0 0 8px rgba(53,224,255,.8)}
.card h2:before{content:"";display:inline-block;width:7px;height:7px;margin:0 10px 1px 0;background:#35e0ff;-webkit-box-shadow:0 0 8px #35e0ff;box-shadow:0 0 8px #35e0ff}
.hero{width:100%;padding-top:34px;padding-bottom:20px}
.g3{float:left;width:33.33%;padding:0 10px;text-align:center}
.g3 .cap{margin-top:10px;font-size:14px;letter-spacing:4px;text-transform:uppercase;color:#35e0ff;text-shadow:0 0 8px rgba(53,224,255,.8)}
.g3 .sub{margin-top:2px}
.clr{clear:both;height:0;overflow:hidden}
.gbox{position:relative;max-width:290px;margin:0 auto}
.gsq{padding-bottom:100%}
.gbox svg{position:absolute;top:0;left:0;width:100%;height:100%}
.gtxt{position:absolute;left:0;right:0;top:50%;-webkit-transform:translateY(-50%);transform:translateY(-50%);text-align:center}
.gnum{font-size:68px;font-weight:100;line-height:1;color:#fff;text-shadow:0 0 12px rgba(53,224,255,.8),0 0 30px rgba(53,224,255,.4)}
.gnum small{font-size:24px;font-weight:200;color:#8fc6e0;text-shadow:none}
.glab{margin-top:6px;font-size:13px;letter-spacing:3px;text-transform:uppercase;color:#8fc6e0}
.spin1,.spin2{position:absolute;border-radius:50%}
.spin1{top:-4%;left:-4%;width:108%;height:108%;border:1px dashed rgba(53,224,255,.38);-webkit-animation:spin 60s linear infinite;animation:spin 60s linear infinite}
.spin2{top:-7%;left:-7%;width:114%;height:114%;border:2px solid rgba(53,224,255,0);border-top-color:rgba(53,224,255,.55);border-left-color:rgba(53,224,255,.2);
 -webkit-animation:spinr 26s linear infinite;animation:spinr 26s linear infinite}
.mini{float:left;width:33.33%;padding:6px 6px 8px 6px;text-align:center}
.mini .gnum{font-size:24px;text-shadow:0 0 8px rgba(53,224,255,.8)}
.mini .nm{margin-top:5px;font-size:14px;letter-spacing:1px;color:#cfeaf7;line-height:1.2}
.big{font-size:60px;font-weight:100;line-height:1.1;color:#fff;text-shadow:0 0 12px rgba(53,224,255,.75),0 0 28px rgba(53,224,255,.35)}
.big small{font-size:24px;font-weight:200;color:#8fc6e0;text-shadow:none}
.sub{color:#8fc6e0;font-size:17px;letter-spacing:1px}
.row{margin:9px 0;overflow:hidden}
.row .l{float:left;max-width:68%}
.row .r{float:right;color:#8fc6e0;letter-spacing:1px}
.pbar{height:6px;margin:6px 0 4px 0;background:rgba(53,224,255,.14);overflow:hidden}
.pfill{height:100%;background:#35e0ff;-webkit-box-shadow:0 0 10px #35e0ff;box-shadow:0 0 10px #35e0ff}
.pfill.ok{background:#4be0a0;-webkit-box-shadow:0 0 10px #4be0a0;box-shadow:0 0 10px #4be0a0}
.cbox{position:relative;width:100%;margin-top:8px}
.csq{padding-bottom:30%}
.cbox svg{position:absolute;top:0;left:0;width:100%;height:100%}
.labs{font-size:0;white-space:nowrap;margin-top:2px}
.labs span{display:inline-block;font-size:12px;letter-spacing:1px;overflow:hidden;text-align:center;color:#5f93b3}
.task{display:block;width:100%;margin:7px 0;padding:12px 14px;text-align:left;font-size:20px;font-weight:300;color:#e8f6ff;font-family:inherit;
 background:rgba(53,224,255,.06);border:1px solid rgba(53,224,255,.4);border-left:3px solid #35e0ff;border-radius:2px;-webkit-appearance:none}
.task i{font-style:normal;color:#35e0ff;margin-right:10px;text-shadow:0 0 8px #35e0ff}
.late{color:#ffbe5c;text-shadow:0 0 8px rgba(255,190,92,.5)}
.dots{font-size:22px;letter-spacing:6px;color:#35e0ff;text-shadow:0 0 8px rgba(53,224,255,.9)}
.dots .off{color:rgba(53,224,255,.2);text-shadow:none}
.sug{margin:10px 0;padding-left:14px;border-left:2px solid #35e0ff;color:#d6ecff;-webkit-box-shadow:-6px 0 10px -8px #35e0ff;box-shadow:-6px 0 10px -8px #35e0ff}
.demo{background:#ffbe5c;color:#1a1200;padding:10px 16px;font-size:16px;letter-spacing:1px;overflow:hidden}
.demo form{float:right;margin:0}
.demo button{font-size:15px;padding:4px 14px;border-radius:2px;border:1px solid #1a1200;background:#fff3d6;color:#1a1200}
.foot{clear:both;padding:6px 10px;color:#3f6a88;font-size:13px;letter-spacing:2px;text-transform:uppercase}
.foot form{display:inline}
.foot button{background:none;border:0;color:#3f6a88;font-size:13px;letter-spacing:2px;text-transform:uppercase;text-decoration:underline;font-family:inherit}
.msg{background:rgba(75,224,160,.12);border:1px solid #4be0a0;color:#bff5dc;padding:10px 16px;margin-bottom:14px}
.k{display:inline-block;width:49%;margin:0 0 8px 0;vertical-align:top}
.k button,.in{width:98%;display:block;margin:0 auto;font-size:23px;font-weight:300;padding:20px 8px;border-radius:2px;font-family:inherit;color:#e8f6ff;
 background:rgba(53,224,255,.08);border:1px solid rgba(53,224,255,.6);-webkit-appearance:none}
.in{background:rgba(255,255,255,.05);text-align:center;margin:6px 0}
.go{width:100%;font-size:22px;letter-spacing:3px;text-transform:uppercase;padding:18px;border-radius:2px;border:1px solid #35e0ff;background:rgba(53,224,255,.22);color:#fff;font-family:inherit;margin-top:6px;
 -webkit-appearance:none;-webkit-box-shadow:0 0 14px rgba(53,224,255,.4);box-shadow:0 0 14px rgba(53,224,255,.4)}
.card{-webkit-transition:opacity .4s;transition:opacity .4s;cursor:pointer}
.card:focus,.task:focus,.btn:focus,.nav a:focus,a:focus,button:focus,.go:focus,.in:focus{outline:none;border-color:#fff;
 -webkit-box-shadow:0 0 0 2px #35e0ff,0 0 26px rgba(53,224,255,.9);box-shadow:0 0 0 2px #35e0ff,0 0 26px rgba(53,224,255,.9)}
.card:focus{background:rgba(10,36,78,.9)}
.head,.foot,.msg{-webkit-transition:opacity .4s;transition:opacity .4s}
.dim .card,.dim .head,.dim .foot,.dim .msg{opacity:.12}
#bd{display:none;position:fixed;left:0;top:0;right:0;bottom:0;z-index:40;background:rgba(2,6,15,0);-webkit-transition:background .4s;transition:background .4s}
#bd.on{background:rgba(2,6,15,.55)}
#ov{display:none;position:fixed;left:3%;top:3%;width:94%;height:94%;z-index:50;background:#06142e;border:1px solid #35e0ff;-webkit-transform-origin:0 0;transform-origin:0 0;
 -webkit-box-shadow:0 0 30px rgba(53,224,255,.55),0 0 70px rgba(53,224,255,.25),0 0 40px rgba(53,224,255,.08) inset;box-shadow:0 0 30px rgba(53,224,255,.55),0 0 70px rgba(53,224,255,.25),0 0 40px rgba(53,224,255,.08) inset}
#ov.mv{-webkit-transition:-webkit-transform .4s cubic-bezier(.22,.8,.24,1);transition:transform .4s cubic-bezier(.22,.8,.24,1)}
#ov:before,#ov:after{content:"";position:absolute;width:30px;height:30px;border:3px solid #7ff0ff}
#ov:before{top:-3px;left:-3px;border-right:0;border-bottom:0}
#ov:after{bottom:-3px;right:-3px;border-left:0;border-top:0}
#ob{position:absolute;left:0;top:0;right:0;bottom:0;overflow:auto;-webkit-overflow-scrolling:touch;padding:26px 36px 36px 36px;opacity:0;-webkit-transition:opacity .25s;transition:opacity .25s;outline:none}
#ov.sh #ob{opacity:1}
.oh{overflow:hidden;margin-bottom:12px}
.oh h2{float:left;margin:8px 0 0 0;font-size:22px;font-weight:400;letter-spacing:6px;text-transform:uppercase;color:#35e0ff;text-shadow:0 0 10px rgba(53,224,255,.8)}
.oh .btn{float:right;font-size:18px}
#ob h3{margin:22px 0 6px 0;font-size:15px;font-weight:400;letter-spacing:4px;text-transform:uppercase;color:#35e0ff;border-bottom:1px solid rgba(53,224,255,.25);padding-bottom:4px}
.xw{position:relative;margin:0 0 14px 0;padding:12px 16px 4px 16px;border:1px solid rgba(53,224,255,.55);background:rgba(53,224,255,.05);
 -webkit-box-shadow:0 0 18px rgba(53,224,255,.2),inset 0 0 22px rgba(53,224,255,.08);box-shadow:0 0 18px rgba(53,224,255,.2),inset 0 0 22px rgba(53,224,255,.08)}
.xwh{overflow:hidden;margin:0 0 10px 0}
.xwt{float:left;font-size:30px;font-weight:200;color:#fff;text-shadow:0 0 12px rgba(53,224,255,.7)}
.xwn{float:right;margin-top:10px;font-size:15px;letter-spacing:4px;text-transform:uppercase;color:#8fc6e0}
.xt{float:left;width:13.2%;margin:0 .9% 10px 0;text-align:center}
.xi{border:1px solid rgba(53,224,255,.25)}
.xi img{display:block;width:100%;height:auto;-webkit-mix-blend-mode:screen;mix-blend-mode:screen}
.xno{padding-bottom:100%}
.xnm{margin-top:5px;height:2.3em;overflow:hidden;font-size:16px;line-height:1.15;color:#e8f6ff}
.xd{font-size:16px;color:#35e0ff}
.sth{float:left;width:11vh;height:11vh;margin:0 1vh .4vh 0;-webkit-mix-blend-mode:screen;mix-blend-mode:screen}
.shp .c3{display:block;width:100%;border:1px solid rgba(53,224,255,.4)}
.stat{display:inline-block;width:24%;vertical-align:top;margin:0 0 14px 0}
.sv{font-size:44px;font-weight:100;color:#fff;line-height:1.1;text-shadow:0 0 12px rgba(53,224,255,.7)}
.sv.am{color:#ffbe5c}.sv.gr{color:#4be0a0}
.sl{font-size:13px;letter-spacing:3px;text-transform:uppercase;color:#8fc6e0}
.am{color:#ffbe5c}.gr{color:#4be0a0}.cy{color:#35e0ff}
.cbox.wide .csq{padding-bottom:15%}
.vide{margin:4px 0 2px 0;padding:14px 16px;border:1px dashed rgba(53,224,255,.45);background:rgba(53,224,255,.04)}
.vide .vt{font-size:1.05em;letter-spacing:1px;color:#cfeaf7;text-shadow:0 0 8px rgba(53,224,255,.45)}
.vide .vs{margin-top:8px;font-size:.85em;color:#8fc6e0}
.vide .vs i{font-style:normal;color:#35e0ff;text-shadow:0 0 8px rgba(53,224,255,.6)}
.big2{margin:14px 0;font-size:1.1em}
#ob .row{font-size:1.02em;margin:10px 0}
#ob .row .l{max-width:62%}
@media (prefers-reduced-motion:reduce){#ov.mv,#ob,#bd,.card,.head,.foot{-webkit-transition:none;transition:none}.spin1,.spin2,.orb i{-webkit-animation:none;animation:none}}
@-webkit-keyframes spin{from{-webkit-transform:rotate(0deg)}to{-webkit-transform:rotate(360deg)}}
@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
@-webkit-keyframes spinr{from{-webkit-transform:rotate(360deg)}to{-webkit-transform:rotate(0deg)}}
@keyframes spinr{from{transform:rotate(360deg)}to{transform:rotate(0deg)}}
@-webkit-keyframes pulse{0%,100%{opacity:.65}50%{opacity:1}}
@keyframes pulse{0%,100%{opacity:.65}50%{opacity:1}}
@media (max-width:1100px){.cols{-webkit-column-count:2;column-count:2}.clock{font-size:60px}.gnum{font-size:54px}}
@media (max-width:640px){.cols{-webkit-column-count:1;column-count:1}.meteo,.nav{float:none;text-align:left;clear:both;margin:8px 0 0 0}.date{margin-top:8px}
 .g3{float:none;width:100%;padding:8px 0}}
@media (min-width:1500px){#ob{padding:34px 48px 40px 48px}.sv{font-size:60px}.sl{font-size:16px}#ob h3{font-size:18px}.oh h2{font-size:30px}.oh .btn{font-size:22px}body{font-size:24px}.big{font-size:72px}.clock{font-size:96px}.gnum{font-size:84px}.gbox{max-width:340px}
 .orb{width:96px;height:96px}.orb .o1{width:96px;height:96px}.orb .o2{top:14px;left:14px;width:68px;height:68px}.orb .o3{top:31px;left:31px;width:34px;height:34px}
 .sub{font-size:20px}.card h2{font-size:16px}.mini .gnum{font-size:30px}.mini .nm{font-size:17px}.task{font-size:23px}}
"""

DASH_CSS = open(__import__("os").path.join(__import__("os").path.dirname(__file__), "dash.css"), encoding="utf-8").read()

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

def vide(titre, phrase=None):
    """État vide dans le style Jarvis : message + exemple de phrase à dire à Jarvis."""
    return ('<div class="vide"><div class="vt">%s</div>%s</div>' % (E(titre),
            ('<div class="vs">Dis à Jarvis : <i>« %s »</i></div>' % E(phrase)) if phrase else ""))

VIDE = {
    "objectifs": ("Aucun autre objectif pour l'instant", "Ajoute un objectif : lire trois fois par semaine"),
    "recurrences": ("Rien à refaire pour l'instant", "Rappelle-moi d'arroser les plantes tous les 5 jours"),
    "missions": ("Aucune mission pour l'instant", "Crée une mission “ranger le garage” avec trois étapes"),
    "projets": ("Aucun projet à relancer pour l'instant", "Ajoute un projet “refaire le site web”"),
}

def short(name):
    """Libellé court pour les cartes du tableau de bord (le nom complet reste dans la section agrandie)."""
    n = (name or "").strip()
    return "Muscu" if n.lower().startswith("musculation") else n

def more(n, unit=""):
    """Ligne « +N » quand une carte du tableau de bord (sans défilement) n'affiche que les premières lignes."""
    return ('<div class="mo" data-n="%d">+%d%s</div>' % (n, n, unit)) if n > 0 else ""

def card(title, body, cls="", cid=None, det=None):
    """Carte HUD. Avec cid : focalisable (D-pad) et ouvrable en vue détaillée (.det, masquée par défaut)."""
    tt, _, ts = title.partition("|")             # « Titre long|Court » : titre court dans le petit panneau
    title = tt
    h2 = E(tt) if not ts else '<span class="lg">%s</span><span class="sh">%s</span>' % (E(tt), E(ts))
    if not cid:
        return '<div class="card %s"><h2>%s</h2>%s</div>' % (cls, h2, body)
    return ('<div class="card %s" id="c-%s" data-k="%s" data-t="%s" tabindex="0" role="button"><h2>%s</h2><div class="sum">%s</div>'
            '<div class="det" style="display:none">%s</div></div>') % (cls, cid, cid, E(title, True), h2, body, det or "")

def pbar(pct, cls=""):
    return '<div class="pbar"><div class="pfill %s" style="width:%d%%"></div></div>' % (cls, max(0, min(100, int(pct))))

_C = 2 * math.pi * 45

def ring(pct, color=CY):
    """Jauge circulaire SVG : piste, halo, arc, graduations."""
    p = max(0.0, min(100.0, float(pct or 0))); d = _C * p / 100.0
    arc = ('<circle cx="50" cy="50" r="45" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" %s '
           'stroke-dasharray="%.1f %.1f" transform="rotate(-90 50 50)"/>')
    glow = arc % (color, "9", 'stroke-opacity=".28"', d, _C)
    main = arc % (color, "3.6", "", d, _C)
    return ('<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="45" fill="none" stroke="%s" stroke-opacity=".16" stroke-width="3.6"/>'
            '<circle cx="50" cy="50" r="48.6" fill="none" stroke="%s" stroke-opacity=".5" stroke-width="1.6" stroke-dasharray="0.7 4.3"/>'
            '%s%s</svg>') % (color, color, glow if p > 0 else "", main if p > 0 else "")

def gauge(pct, big, small, label, color=CY, spin=False):
    """Jauge circulaire : grand chiffre au centre, légende sous le cercle (bloc .g3)."""
    sp = '<div class="spin1"></div><div class="spin2"></div>' if spin else ""
    return ('<div class="g3"><div class="gbox">%s<div class="gsq"></div>%s<div class="gtxt"><div class="gnum">%s%s</div></div></div>'
            '<div class="cap">%s</div></div>') % (sp, ring(pct, color), big, (" <small>%s</small>" % small) if small else "",
                                                  E(label) if "|" not in label else '<span class="lg">%s</span><span class="sh">%s</span>' % tuple(E(x) for x in label.split("|", 1)))

def mini(pct, big, name, color=CY, w=None):
    return ('<div class="mini"%s><div class="gbox" style="max-width:112px" data-m="1"><div class="gsq"></div>%s<div class="gtxt"><div class="gnum">%s</div></div></div>'
            '<div class="nm">%s</div></div>') % ((' style="width:%.2f%%"' % w) if w else "", ring(pct, color), big, E(name))

def curve(values, labels, goal=None, uid="c", wide=False):
    """Courbe SVG (zone + trait + dernier point) ; une cellule de largeur égale par jour."""
    vs = [v for v in values if v is not None]
    if not vs: return '<div class="sub">Pas encore de mesures</div>'
    hi = max(vs + ([goal] if goal else [])); lo = min(vs + ([goal] if goal else []))
    if hi - lo < 1e-6: hi, lo = hi + 1, lo - 1
    pad = (hi - lo) * 0.15; hi += pad; lo -= pad
    W, H, n = (600.0 if wide else 300.0), 90.0, len(values)
    xy = [((i + .5) * W / n, H - 8 - (H - 16) * (v - lo) / (hi - lo)) for i, v in enumerate(values) if v is not None]
    pts = " ".join("%.1f,%.1f" % p for p in xy)
    lines = "".join('<line x1="0" x2="%d" y1="%d" y2="%d" stroke="%s" stroke-opacity=".12"/>' % (W, y, y, CY) for y in (20, 45, 70))
    gl = ""
    if goal is not None:
        gy = H - 8 - (H - 16) * (goal - lo) / (hi - lo)
        gl = '<line x1="0" x2="%d" y1="%.1f" y2="%.1f" stroke="%s" stroke-opacity=".7" stroke-dasharray="4 4"/>' % (W, gy, gy, GR)
    area = ""
    if len(xy) > 1:
        area = ('<polygon points="%s %.1f,%d %.1f,%d" fill="url(#%s)"/>' % (pts, xy[-1][0], H, xy[0][0], H, uid))
    line = ('<polyline points="%s" fill="none" stroke="%s" stroke-opacity=".3" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"/>'
            '<polyline points="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>') % (pts, CY, pts, CY) if len(xy) > 1 else ""
    dots = "".join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#02060f" stroke="%s" stroke-width="1.6"/>' % (x, y, CY) for x, y in xy[:-1])
    lx, ly = xy[-1]
    last = ('<circle cx="%.1f" cy="%.1f" r="9" fill="%s" fill-opacity=".25"/><circle cx="%.1f" cy="%.1f" r="4" fill="#fff"/>') % (lx, ly, CY, lx, ly)
    svg = ('<svg viewBox="0 0 %d 90"><defs><linearGradient id="%s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s" stop-opacity=".35"/>'
           '<stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient></defs>%s%s%s%s%s%s</svg>') % (int(W), uid, CY, CY, lines, gl, area, line, dots, last)
    cw = "width:%.3f%%" % (100.0 / n)
    labs = "".join('<span style="%s">%s</span>' % (cw, E(l)) for l in labels)
    return '<div class="cbox%s"><div class="csq"></div>%s</div><div class="labs">%s</div>' % (" wide" if wide else "", svg, labs)

def _meteo(v):
    w = v.get("weather")
    if w:
        t = "%s°" % num(w["temp"], 0) if w.get("temp") is not None else ""
        meteo = '<div class="meteo"><b>%s %s</b><br>%s</div>' % (E(w["icon"]), E(t), E(w["label"]))
    else:
        meteo = '<div class="meteo"><span class="sub">Météo : aucune entité HA</span></div>'
    return meteo

def head(v, nav):
    return '<div class="head"><div class="orb"><i class="o1"></i><i class="o2"></i><i class="o3"></i></div>%s</div>' % head_inner(v, nav)

def head_inner(v, nav):
    n = v["now"]; meteo = _meteo(v)
    return ('<div id="hd"><div class="clock">%02d:%02d</div><div class="date">%s %d %s<small>Life Dashboard · en ligne</small></div>%s%s</div>'
            % (n.hour, n.minute, JOURS[n.weekday()], n.day, MOIS[n.month - 1], nav.replace("<a ", '<a data-k="nav" ', 1), meteo))

def page(title, body, refresh=30, tail="", noscript_refresh=0, bodycls=""):
    """refresh > 0 : meta refresh. noscript_refresh > 0 : meta refresh seulement si JavaScript est désactivé (secours)."""
    meta = '<meta http-equiv="refresh" content="%d">' % refresh if refresh else ""
    if noscript_refresh:
        meta += '<noscript><meta http-equiv="refresh" content="%d"></noscript>' % noscript_refresh
    return ('<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">%s<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="apple-mobile-web-app-capable" content="yes"><title>%s</title><style>%s</style></head>'
            '<body%s>%s%s</body></html>' % (meta, E(title), CSS + (DASH_CSS if bodycls else ""),
                                                  (' class="%s"' % bodycls) if bodycls else "", body, tail))

def demo_banner(v):
    if not v["demo"]: return ""
    return ('<div class="demo">MODE DÉMO : données fictives, rien n\'est enregistré.'
            '<form method="post" action="do/demo"><input type="hidden" name="state" value="off">'
            '<button type="submit">Quitter la démo</button></form></div>')

def fragment(v):
    """Contenu rafraîchi par le script : en-tête (#hd), jauges (#c-resume), cartes (#cols), pied (#ft)."""
    det = v.get("det", {}); tv = bool(v.get("tv"))
    s, w, ca = v["sleep"], v["weight"], v["calories"]
    g = []
    sc = v["score"]
    if sc:
        win = sc["window"]; k = min(sc["streak"] or 0, win)
        g.append(gauge(100.0 * k / win if win else 0, "%d" % k, "/ %d" % win, "Série", CY, True))
    else:
        g.append(gauge(0, "–", "", "Série", CY, True))
    pc = 100.0 * ca["value"] / ca["goal"] if ca["goal"] else 0
    g.append(gauge(pc, num(ca["value"], 0), "kcal", "Calories · obj. %s|Calories" % num(ca["goal"], 0), GR if pc <= 100 else AM))
    gp = [min(100, x["progress"]["pct"]) for x in v["goals"]]
    avg = sum(gp) / float(len(gp)) if gp else 0
    g.append(gauge(avg, "%d" % round(avg), "%", "Objectifs", CY))
    hero = ('<div class="card hero" id="c-resume" data-k="resume" data-t="Résumé du jour" tabindex="0" role="button"><div class="sum">%s<div class="clr"></div></div>'
            '<div class="det" style="display:none">%s</div></div>') % ("".join(g), det.get("resume", ""))
    c = []
    sp = v.get("sport")
    if sp:
        title = "Repos" if sp["rest"] else sp["session"]
        rings = "".join(mini(x["pct"], "%d/%d" % (x["value"], x["target"]), short(x["name"]), GR if x["pct"] >= 100 else CY) for x in sp["goals"])
        sub_ = "Jour de récupération : repos complet ou marche" if sp["rest"] else "%d exercice%s au programme" % (sp["n"], "s" if sp["n"] > 1 else "")
        c.append(card("Séance du jour", '<div class="lf">%s<div class="big sm">%s</div><div class="sub">%s</div></div><div class="rt">%s</div><div class="clr"></div>' % (
            ('<img class="sth" src="%s" alt="">' % sp["img"]) if sp.get("img") and not sp["rest"] else "", E(title), sub_ + (" · en cours" if sp["running"] else ""), rings), cid="sport", det=det.get("sport")))
    else:
        c.append(card("Séance du jour", '<div class="sub">Pas de programme de sport</div>', cid="sport", det=det.get("sport")))
    d = w["delta7"]
    trend = "" if d is None else "%s%s kg sur 7 jours" % ("+" if d > 0 else "−", num(abs(d)))
    c.append(card("Sommeil", '<div class="big">%s</div><div class="sub">%s</div>%s' % (
        hm(s["last"]), (("couché %s · levé %s" % (E(s["bed"]), E(s["wake"]))) if tv else ("couché %s · levé %s · objectif %s" % (E(s["bed"]), E(s["wake"]), hm(s["goal"])))) if s["bed"]
        else "objectif %s" % hm(s["goal"]), curve(s["series"], s["labels"], s["goal"], "gs", True)), cid="sommeil", det=det.get("sommeil")))
    c.append(card("Poids", '<div class="big">%s <small>kg</small></div><div class="sub">%s</div>%s' % (
        num(w["last"]), trend or "&nbsp;", curve(w["series"], w["labels"], None, "gw", True)), cid="poids", det=det.get("poids")))
    pp = 100.0 * ca["protein"] / ca["protein_goal"] if ca.get("protein_goal") else 0
    prot = ('<div class="sub">Protéines : %s / %s g</div>%s' % (num(ca["protein"], 0), num(ca["protein_goal"], 0), pbar(pp, "ok"))
            if ca.get("protein_goal") else "")
    nm_ = len(ca.get("meals", []))
    km = (1 if nm_ == 1 else 0) if tv else (1 if nm_ > 2 else 2)
    ml = "".join('<div class="row"><span class="l">%s</span><span class="r">%s kcal</span></div>' % (
        E(x["description"]), num(x["kcal"], 0)) for x in ca.get("meals", [])[:km]) + more(len(ca.get("meals", [])) - km, " repas" if km == 0 else "")
    c.append(card("Nutrition", '<div class="big">%s <small>/ %s kcal</small></div>%s%s%s' % (
        num(ca["value"], 0), num(ca["goal"], 0), pbar(pc, "ok" if pc <= 100 else ""), prot,
        ml or '<div class="sub"><span class="lg">Aucun repas noté. Dis-le à Jarvis</span><span class="sh">Aucun repas noté</span></div>'), cid="nutrition", det=det.get("nutrition")))
    c.append(card("Dernière course|Course", '<div class="lf"><div class="big">6,46 <small>km</small></div><div class="sub">29 min · 4:29 /km</div></div>'
                  '<div class="rt shp"><img class="c3" src="static/course-3d.jpg" alt=""></div><div class="clr"></div>',
                  cid="course", det='<div class="sub">Course d\'exemple (démonstration). L\'import des courses GPX et la carte animée arrivent avec le nouveau serveur.</div>'))
    gl = [x for x in v["goals"] if x.get("metric_or_action", x.get("action")) not in sport.CLASSES]
    gshow = gl if len(gl) <= 6 else gl[:5]
    c.append(card("Objectifs", ("".join(
        mini(min(100, x["progress"]["pct"]), "%d%%" % round(x["progress"]["pct"]), short(x["name"]),
             GR if x["progress"]["pct"] >= 100 else CY, 100.0 / max(len(gshow), 4)) for x in gshow) + (('<div class="mini"><div class="gnum mo2">+%d</div></div>' % (len(gl) - 5)) if len(gl) > 6 else "")
        + '<div class="clr"></div>') if gl else vide(*VIDE["objectifs"]),
        cid="objectifs", det=det.get("objectifs")))
    t = v["tasks"]
    tq = "?tv=1" if v.get("tv") else ""
    tb = "".join('<form class="it" method="post" action="do/task/%d/done%s"><button class="task" type="submit" data-k="t%d"><i>○</i>%s</button></form>' % (
        x["id"], tq, x["id"], E(x["title"])) for x in t[:6]) + more(len(t) - 6) or '<div class="sub">Rien à faire pour le moment</div>'
    c.append(card("Tâches · %d faite%s" % (v["done_today"], "s" if v["done_today"] > 1 else ""), tb, cid="taches", det=det.get("taches")))
    c.append(card("À refaire", "".join('<div class="row it"><span class="l late">%s</span><span class="r">%s</span></div>' % (
        E(o["name"]), '<span class="lg">%s</span><span class="sh">%s</span>' % (jours(o["days_since"]), ("%d j" % o["days_since"]) if o["days_since"] else "auj.")) for o in v["overdue"][:(3 if tv else 4)]) + more(len(v["overdue"]) - (3 if tv else 4)) or vide(*VIDE["recurrences"]), cid="recurrences", det=det.get("recurrences")))
    c.append(card("Missions maison|Missions", "".join('<div class="it"><div class="row"><span class="l">%s</span><span class="r">%d / %d</span></div>%s</div>' % (
        E(m["name"]), m["progress"]["done"], m["progress"]["total"], pbar(m["progress"]["pct"])) for m in v["missions"][:(2 if tv else 3)]) + more(len(v["missions"]) - (2 if tv else 3)) or vide(*VIDE["missions"]),
        cid="missions", det=det.get("missions")))
    c.append(card("Projets à relancer|Projets", "".join('<div class="row it"><span class="l">%s</span><span class="r">%s</span></div>' % (
        E(p["name"]), "%d j" % p["days_since_progress"]) for p in v["dormant"][:(3 if tv else 4)]) + more(len(v["dormant"]) - (3 if tv else 4)) or vide(*VIDE["projets"]), cid="projets", det=det.get("projets")))
    c.append(card("Suggestions", "".join('<div class="sug it">%s</div>' % E(x) for x in v["suggestions"][:(1 if tv else 2)]) + more(len(v["suggestions"]) - (1 if tv else 2))
                  or '<div class="sub">Les suggestions arrivent une à deux fois par jour.</div>', cid="suggestions", det=det.get("suggestions")))
    foot = ('<div class="foot" id="ft">Mis à jour à %02d:%02d:%02d%s</div>' % (
        v["now"].hour, v["now"].minute, v["now"].second,
        ' · <a href="reglages"%s>Réglages</a>' % (' tabindex="-1"' if tv else "") + ("" if v["demo"] else ' · <form method="post" action="do/demo"><input type="hidden" name="state" value="on"><button type="submit"%s>Mode démo</button></form>' % (' tabindex="-1"' if tv else ""))))
    nav = "" if v.get("tv") else '<div class="nav"><a href="saisie">Saisie rapide</a></div>'
    return head_inner(v, nav) + hero + '<div class="cols" id="cols">' + "".join(c) + "</div>" + foot

def dashboard(v, msg=""):
    import dashjs
    flash = '<div class="msg">%s</div>' % E(msg) if msg else ""
    frag = fragment(v)
    hd_end = frag.index('<div class="card hero"')       # l'en-tête (#hd) est rendu dans .head, le reste dans #live
    hd, rest = frag[:hd_end], frag[hd_end:]
    body = (demo_banner(v) + '<div class="wrap" id="wrap"><div class="head"><div class="orb"><i class="o1"></i><i class="o2"></i><i class="o3"></i></div>'
            + hd + '</div>' + flash + '<div id="live">' + rest + '</div></div>'
            '<div id="bd"></div><div id="ov"><div id="ob" tabindex="0"></div></div>')
    return page("Life Dashboard", body, refresh=0, tail=dashjs.SCRIPT, noscript_refresh=30, bodycls="dash tv" if v.get("tv") else "dash")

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
            '<div class="sub">Suggestions IA automatiques (2 appels par jour au plus)</div>'
            '<select class="in" name="ai_auto"><option value="0"%s>Désactivées</option><option value="1"%s>Activées</option></select>'
            '<button class="go" type="submit">Enregistrer</button></form>') % (
        rows, E(cfg.get("sleep_goal_h", "8")), E(cfg.get("calories_goal", "2000")), E(cfg.get("streak_min_score", "6")),
        "" if cfg.get("ai_auto") == "1" else " selected", " selected" if cfg.get("ai_auto") == "1" else "")
    nav = '<div class="nav"><a href="./">Tableau de bord</a></div>'
    flash = '<div class="msg">%s</div>' % E(msg) if msg else ""
    body = '<div class="cols">%s%s</div>' % (card("Note du jour", f1), card("Réglages", form))
    return page("Réglages", demo_banner(v) + '<div class="wrap">' + head(v, nav) + flash + body + "</div>", 600)
