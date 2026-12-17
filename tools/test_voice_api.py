"""Tests des routes /api/voice/* : python tools/test_voice_api.py  (serveur local sur LD_PORT=8199 avec une base de test vide)."""
import json, os, sqlite3, sys, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
DB = sys.argv[1]
tok = sqlite3.connect(DB).execute("select value from config where key='api_token'").fetchone()[0]
def call(p, b=None, m="POST"):
    rq = urllib.request.Request("http://127.0.0.1:8199/api/voice/" + p, method=m, data=json.dumps(b or {}).encode("utf-8"),
                                headers={"Content-Type": "application/json", "Authorization": "Bearer " + tok})
    try: return json.load(urllib.request.urlopen(rq))
    except urllib.error.HTTPError as e: return {"http": e.code, **json.load(e)}
def ok(cond, what):
    print(("OK   " if cond else "ECHEC"), what); 
    if not cond: sys.exit(1)

r = call("task", {"title": "Appeler le plombier", "due": "2026-12-20", "project": "Maison"}); ok(r["ok"] and r["id"] and "nouveau projet" in r["message"], "tâche + projet créé : " + r["message"])
r2 = call("task", {"title": "Acheter des ampoules", "project": "maison"}); ok(r2["ok"] and r2["project_id"] == r["project_id"] and "nouveau" not in r2["message"], "projet retrouvé : " + r2["message"])
call("task", {"title": "Appeler la mairie"})
r = call("task-done", {"q": "coche appeler"}); ok(not r["ok"] and len(r["candidates"]) == 2, "ambiguïté : " + r["message"])
r = call("task-done", {"q": "appeler le plombier"}); ok(r["ok"] and "plombier" in r["message"], "cochage par texte : " + r["message"])
r = call("task-done", {"q": "peindre le plafond"}); ok(not r["ok"], "introuvable : " + r["message"])
r = call("task-done", {"q": "ampoule"}); ok(r["ok"], "mot approchant : " + r["message"])
r = call("mission", {"name": "Ranger le garage", "steps": ["Trier les cartons", "Jeter les gravats", "Passer l'aspirateur"]}); ok(r["ok"] and len(r["step_ids"]) == 3, "mission : " + r["message"])
r = call("step-done", {"q": "j'ai fini l'aspirateur"}); ok(r["ok"] and "1 sur 3" in r["message"], "étape par texte : " + r["message"])
r = call("step-done", {"q": "jeter gravats", "mission": "garage"}); ok(r["ok"] and "2 sur 3" in r["message"], "étape + mission : " + r["message"])
r = call("step-done", {"q": "trier cartons"}); ok(r["ok"] and "terminée, bravo" in r["message"], "mission terminée : " + r["message"])
r = call("step-done", {"q": "trier cartons"}); ok(not r["ok"], "plus de mission en cours : " + r["message"])
r = call("sleep", {"bed": "23:30", "wake": "7:00"}); ok(r["ok"] and r["hours"] == 7.5, "sommeil après minuit : " + r["message"])
r = call("sleep", {"bed": "23h30", "wake": "7h", "date": "2026-12-10"}); ok(r["ok"] and r["hours"] == 7.5, "formats 23h30 / 7h")
r = call("sleep", {"bed": "01:00", "wake": "09:00"}); ok(r["ok"] and r["hours"] == 8.0, "sommeil sans minuit : " + r["message"])
r = call("sleep", {"bed": "07:00", "wake": "06:00"}); ok(not r["ok"], "nuit absurde refusée : " + r["message"])
r = call("sleep", {"bed": "25:00", "wake": "6:00"}); ok(r.get("http") == 400, "heure invalide = 400")
r = call("calories", {"kcal": 450}); r = call("calories", {"kcal": 600}); ok(r["total"] == 1050 and "1050" in r["message"], "calories cumulées : " + r["message"])
r = call("weight", {"kg": "72,4", "date": "2026-12-01"}); r = call("weight", {"kg": 72.1}); ok("−0,3" in r["message"], "poids + écart : " + r["message"])
r = call("weight", {"kg": 7}); ok(r.get("http") == 400, "poids absurde = 400")
r = call("goal", {"name": "Lecture", "target": 3, "period": "par semaine", "action": "lire"}); ok(r["ok"] and "3 fois par semaine" in r["message"], "objectif : " + r["message"])
r = call("recurring", {"action": "arroser les plantes", "every_days": 5}); ok(r["ok"], "récurrence : " + r["message"])
r = call("recurring", {"action": "arroser les plantes", "every_days": 5}); ok(not r["ok"], "doublon récurrence : " + r["message"])
r = call("project", {"name": "Refaire le site web", "url": "https://example.com"}); ok(r["ok"], "projet : " + r["message"])
r = call("project", {"name": "refaire le site web"}); ok(not r["ok"], "doublon projet : " + r["message"])
r = call("project", {"name": "X", "url": "javascript:alert(1)"}); ok(r.get("http") == 400, "url refusée")
r = call("task", {"title": "x"}, "DELETE"); ok(r.get("http") in (404, 405), "aucune route DELETE sur /voice")

# ---- journal des repas (0.8.0) ----
def get(p):
    rq = urllib.request.Request("http://127.0.0.1:8199/api/" + p, headers={"Authorization": "Bearer " + tok})
    return json.load(urllib.request.urlopen(rq))
def delete(p):
    rq = urllib.request.Request("http://127.0.0.1:8199/api/" + p, method="DELETE", headers={"Authorization": "Bearer " + tok})
    return json.load(urllib.request.urlopen(rq))
D = "2026-12-12"
r = call("meal", {"description": "chocolat chaud", "moment": "petit-déjeuner", "kcal": 220, "protein": 8, "carbs": 30, "fat": 8, "date": D}); ok(r["ok"] and r["total_kcal"] == 220, "repas 1 : " + r["message"])
r = call("meal", {"description": "pizza 4 fromages entière", "moment": "déjeuner", "kcal": 1050, "protein": 45, "carbs": 110, "fat": 45, "date": D}); ok(r["total_kcal"] == 1270 and r["total_protein"] == 53, "repas 2 : " + r["message"])
r = call("meal", {"description": "fruit", "kcal": 80, "moment": "goûter", "date": D}); ok(r["ok"] and r["total_kcal"] == 1350 and "collation" in r["message"], "synonyme goûter : " + r["message"])
r = call("meal", {"description": "x", "kcal": 80, "moment": "brunch", "date": D}); ok(r.get("http") == 400, "moment inconnu = 400")
r = call("meal", {"description": "x", "kcal": -5, "date": D}); ok(r.get("http") == 400, "kcal négatif = 400")
r = call("meal", {"kcal": 50}); ok(r.get("http") == 400, "description obligatoire")
m = get("metrics?days=400&kind=calories"); ok(any(x["day"] == D and x["value"] == 1350 for x in m["metrics"]), "mesure calories = somme des repas")
m = get("metrics?days=400&kind=protein"); ok(any(x["day"] == D and x["value"] == 53 for x in m["metrics"]), "mesure protein = somme des repas")
g = get("meals?date=" + D); ok(len(g["meals"]) == 3 and g["meals"][0]["moment"] == "petit-déjeuner" and g["meals"][2]["moment"] == "collation", "liste triée par moment")
r = delete("meals/%d" % g["meals"][2]["id"]); g = get("meals?date=" + D); ok(g["total"]["kcal"] == 1270, "suppression (jeton) resynchronise")
r = call("calories", {"kcal": 100, "date": D}); ok(r["total"] == 1370, "calories vocales = repas : " + r["message"])
print("OK TOUT")
