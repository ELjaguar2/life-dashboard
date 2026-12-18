"""Illustrations d'exercices : python tools/test_ex_images.py (sans serveur). Chaque image est un vrai JPEG < 150 Ko, et chaque exercice du programme par défaut en a une."""
import os, sys, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "life_dashboard", "app"))
import sport
d = sport.STATIC_EX; n = 0
for f in glob.glob(os.path.join(d, "*")):
    b = open(f, "rb").read(); n += 1
    assert f.endswith(".jpg") and b[:3] == b"\xff\xd8\xff", "pas un JPEG : " + f
    assert len(b) < 150 * 1024, "trop lourde : " + f
assert n >= 27, n
for nm in ("Goblet squat (haltère)", "Échauffement : corde à sauter", "Retour au calme", "2 blocs de 10 × 30/30", "Sortie longue", "Gainage planche", "Footing (avant ou après la séance)"):
    assert sport.img_for(nm), nm
assert sport.img_for("Exercice inconnu") is None
print("OK IMAGES (%d)" % n)
