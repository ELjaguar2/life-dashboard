"""Prépare les illustrations d'exercices (images générées par l'utilisateur avec un outil d'IA, usage personnel).
Usage : python tools/make_ex_images.py <dossier des PNG numérotés> [image_corde_a_sauter]
Redimensionne à 800 px (carré), JPEG progressif, < 150 Ko, dans life_dashboard/app/static/ex/<nom>.jpg (iOS 9 : pas de WebP)."""
import io, os, sys
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "life_dashboard", "app", "static", "ex")
NAMES = {1: "goblet-squat", 2: "fentes-bulgares", 3: "souleve-de-terre-jambes-tendues", 4: "leg-extension", 5: "leg-curl", 6: "mollets-debout",
         7: "developpe-couche", 8: "developpe-incline", 9: "butterfly", 10: "barre-au-front", 11: "extension-triceps-a-la-poulie-haute",
         12: "dips-entre-deux-bancs", 13: "footing", 14: "fractionne", 15: "tirage-vertical", 16: "rowing-haltere-un-bras",
         17: "rowing-buste-penche", 18: "pull-over", 19: "curl-barre-ez", 20: "curl-marteau", 21: "developpe-epaules-assis",
         22: "elevations-laterales", 23: "oiseau", 24: "rowing-menton", 25: "haussements-d-epaules", 26: "gainage-planche"}

def save(im, name, side=800, limit=150 * 1024):
    os.makedirs(OUT, exist_ok=True)
    im = im.convert("RGB").resize((side, side), Image.LANCZOS)
    for q in (84, 78, 72, 66, 60, 52):
        b = io.BytesIO(); im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
        if b.tell() <= limit: break
    open(os.path.join(OUT, name + ".jpg"), "wb").write(b.getvalue())
    print("%-42s q%d %6.1f Ko" % (name, q, b.tell() / 1024.0))

if __name__ == "__main__":
    src = sys.argv[1]
    for f in sorted(os.listdir(src)):
        if f.lower().endswith(".png") and f[:2].isdigit() and int(f[:2]) in NAMES:
            save(Image.open(os.path.join(src, f)), NAMES[int(f[:2])])
    if len(sys.argv) > 2:
        save(Image.open(sys.argv[2]), "corde-a-sauter")
