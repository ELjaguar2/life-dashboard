import os, sys, random, datetime
sys.path.insert(0, ".")
import db, api, crud, sport
db.init(); api.set_tz("Europe/Paris"); c = db.connect(); random.seed(4)
c.execute("INSERT OR REPLACE INTO config(key,value) VALUES('demo','0')")
t = api.today()
for i in range(30, -1, -1):
    d = (t - datetime.timedelta(days=i)).isoformat()
    if i % 6 != 3:
        bed = "%02d:%02d" % (22 + random.choice([0, 1]), random.choice([0, 15, 30, 45])); h = round(6 + random.random() * 2.4, 1)
        crud._put_metric(c, {"kind": "sleep_h", "value": h, "day": d, "bed": bed, "wake": "06:%02d" % random.choice([10, 30, 45])})
    if i % 3 == 0: crud._put_metric(c, {"kind": "weight", "value": round(73.4 - (30 - i) * 0.04 + random.random() * .5, 1), "day": d})
    if i < 8: crud._put_metric(c, {"kind": "calories", "value": random.choice([1650, 1900, 2150, 2300, 1800, 2050]), "day": d})
for i, (a, n) in enumerate([("musculation", "Jambes · 52 min · 22 séries"), ("musculation", "Pecs / triceps · 49 min · 19 séries"), ("course", "Course : fractionné VMA · 44 min")]):
    d = (t - datetime.timedelta(days=t.weekday()) + datetime.timedelta(days=i)).isoformat()
    if d <= t.isoformat(): api.add_event(c, {"action": a, "note": n, "date": d, "category": "sport"})
for k, w in enumerate([10, 12, 12, 14]):
    c.execute("INSERT INTO sport_loads(ts,exercise,kg) VALUES(?,?,?)", ((t - datetime.timedelta(days=21 - 7 * k)).isoformat() + "T10:00:00", "Goblet squat (haltère)", w))
for k, w in enumerate([50, 55, 57.5, 60]):
    c.execute("INSERT INTO sport_loads(ts,exercise,kg) VALUES(?,?,?)", ((t - datetime.timedelta(days=21 - 7 * k)).isoformat() + "T10:00:00", "Développé couché (barre)", w))
c.execute("INSERT INTO projects(name,last_progress,url,note) VALUES('Site web','%s','https://example.com','Refaire la page d''accueil')" % (t - datetime.timedelta(days=12)).isoformat())
c.execute("INSERT INTO projects(name,last_progress) VALUES('Déclaration de revenus','%s')" % (t - datetime.timedelta(days=2)).isoformat())
for title, due, pid in [("Appeler le plombier", None, None), ("Répondre au notaire", (t - datetime.timedelta(days=2)).isoformat(), None),
                        ("Choisir le thème", None, 1), ("Rassembler les justificatifs", (t + datetime.timedelta(days=5)).isoformat(), 2), ("Préparer les courses", t.isoformat(), None)]:
    c.execute("INSERT INTO tasks(title,due,project_id) VALUES(?,?,?)", (title, due, pid))
for name, act, ev in [("Draps", "changer draps", 7), ("Salle de bain", "salle de bain", 7), ("Plantes", "arroser plantes", 5)]:
    c.execute("INSERT INTO recurring(name,action,every_days) VALUES(?,?,?)", (name, act, ev))
api.add_event(c, {"action": "changer draps", "date": (t - datetime.timedelta(days=16)).isoformat()})
api.add_event(c, {"action": "arroser plantes", "date": (t - datetime.timedelta(days=9)).isoformat()})
c.execute("INSERT INTO missions(name) VALUES('Ranger le garage')"); mid = c.execute("select max(id) from missions").fetchone()[0]
for k, lab in enumerate(["Trier les cartons", "Jeter les gravats", "Monter les étagères", "Ranger les outils", "Balayer", "Étiqueter"]):
    c.execute("INSERT INTO mission_steps(mission_id,label,done,done_at) VALUES(?,?,?,?)", (mid, lab, 1 if k < 4 else 0, (t - datetime.timedelta(days=9 - 2 * k)).isoformat() + "T18:00:00" if k < 4 else None))
c.commit()
print("seed ok")
