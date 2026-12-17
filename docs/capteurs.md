# Import quotidien des capteurs HA (proposition, non activé)

État au 2026-12-17 : aucun capteur de sommeil, de poids ou de pas dans HA. Saisie manuelle (`/saisie`, `POST /api/metrics`).

## Principe proposé
- Une fois par jour (ex. 00:10, pour la veille), l'add-on lit via le Supervisor (`/core/api/states/<entité>`, lecture seule)
  les entités associées dans `config`, puis écrit `metrics(day, kind, value, source='ha')`.
- Réglages (clés `config`) : `sensor_sleep_h`, `sensor_weight`, `sensor_steps` → un identifiant d'entité, vide = désactivé.
- Une saisie manuelle du même jour **n'est jamais écrasée** par l'import (`source='manual'` prioritaire).
- Aucun appel IA, aucune écriture dans HA. Coût : une dizaine de lignes dans `ha.py` + une tâche horaire légère.

## À décider avec l'utilisateur
1. Quels capteurs brancher (montre, balance, app HA companion : pas, sommeil) ?
2. Heure de l'import et unités (pas cumulés du jour ou de la veille ?).
3. Activer ? Tant que les clés restent vides, rien ne se passe.
