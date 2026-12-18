# Life Dashboard

Add-on Home Assistant : une **mémoire de vie** (SQLite) et un **dashboard** pour un vieil iPad (iOS 9) et une TV Google TV,
relié à Jarvis (agent Claude du pipeline Assist de HA).

- Dashboard : `http://<ip-du-pi>:8099/` (rafraîchi toutes les 60 s ; HTML/CSS seulement, compatible iOS 9)
- Saisie rapide : `/saisie` · Réglages : `/reglages` · API : `/api/*` (jeton obligatoire)
- Aussi disponible dans le panneau latéral de HA (ingress).

## Installation

1. Dépôt GitHub privé `ELjaguar2/life-dashboard` : un `git push` déclenche GitHub Actions, qui construit l'image arm64
   `ghcr.io/eljaguar2/life-dashboard-aarch64` (publique).
2. Copier l'add-on dans le dossier des add-ons locaux du Pi (`/addons/life_dashboard`, soit `/local_apps/life_dashboard` en SSH) :

   ```
   tar -C life_dashboard -cf - config.yaml Dockerfile app | ssh -i ~/.ssh/ha_pi root@<ip> 'tar -C /local_apps/life_dashboard -xf -'
   ha store reload
   ha addons install local_life_dashboard      # première fois ; ensuite : ha addons update local_life_dashboard
   ```
3. Ne **jamais** construire l'image sur le Pi (RAM insuffisante). Vérifier `free -m` avant de déployer.
4. Option `api_token` de l'add-on : jeton de l'API. Vide, l'add-on en génère un et le garde en base.
   Le jeton ne va ni dans le dépôt ni dans les réponses (côté HA : `secrets.yaml`, clé `ld_auth`, valeur `Bearer <jeton>`).
5. Config HA associée (dossier `ha_config/`) : `rest_commands.yaml` (inclus par `rest_command:`) et les trois scripts
   `ld_*` à ajouter à `scripts.yaml`. Le bloc de prompt de Jarvis est dans `docs/prompt_memoire_de_vie.md`.

Développement local : `LD_PORT=8199 LD_DB=C:/chemin/test.db python life_dashboard/app/server.py`
(la base de test doit être hors du dépôt et ne doit pas utiliser `/tmp`).

## Architecture

```
life_dashboard/
  config.yaml, Dockerfile
  app/
    server.py   serveur HTTP (bibliothèque standard, aucune dépendance), routage, jeton
    db.py       schéma SQLite, migrations, résolution des synonymes d'actions
    api.py      événements, « dernière fois », résumé du jour
    crud.py     tâches, projets, objectifs, récurrences, missions, métriques, config
    score.py    note du jour et série
    ai.py       suggestions IA (2 appels par jour maximum, via l'entité AI Task de HA)
    ha.py       lecture seule de HA (météo) via le Supervisor
    views.py, render.py   pages HTML
ha_config/      ce qui est ajouté à HA (rest_command, scripts)
tools/ha_ws.py  outil websocket HA
docs/           prompt de Jarvis, pistes (capteurs, MCP)
```

Mémoire : environ 31 Mo. Python standard uniquement, pas de framework.

## Schéma de la base (`/data/life.db`, mode WAL)

| Table | Rôle |
|---|---|
| `events` | journal : `ts`, `category`, `action` (forme canonique), `note`, `value`, `source` |
| `aliases` | synonymes → action canonique (appris automatiquement) |
| `recurring` | actions à répéter tous les N jours (alerte « en retard ») |
| `metrics` | une valeur par jour et par type (`sleep_h`, `weight`, `calories`, pas…), clé `(day, kind)` |
| `goals` | objectifs (sur des événements ou des métriques, par période) |
| `projects`, `tasks` | projets (avec `url`, dernière avancée) et tâches |
| `missions`, `mission_steps` | missions découpées en étapes, avancement en % |
| `daily_scores` | note du jour, détail et série |
| `suggestions` | suggestions IA du jour (créneaux `am` / `pm`) |
| `program_exercises` | programme hebdomadaire : `day` (0 = lundi), `session`, `pos`, `name`, `detail`, `sets`, `reps`, `dur_s`, `rest_s`, `note`, `kind` (`sets`, `countdown`, `countup`, `interval`, `rest`), `counts` (`course` / `musculation`), `extra` (JSON des intervalles) |
| `sport_loads` | charge (kg) utilisée par exercice, pour suivre la progression |
| `config` | réglages (démo, objectifs, poids de la note, entité météo/AI Task…) |

## API REST

En-tête `Authorization: Bearer <jeton>` (ou le jeton nu). Réponses en JSON ; erreurs : `{"error": …}` avec le code HTTP.

| Méthode et route | Effet |
|---|---|
| `POST /api/events` | note une action `{action, note?, value?, date?, category?, source?}` (date AAAA-MM-JJ ou ISO) |
| `GET /api/events?action=&limit=` · `DELETE /api/events/<id>` | liste / supprime |
| `GET /api/last?q=…` | dernière fois qu'une chose a été faite (synonymes et fautes tolérés) |
| `POST /api/alias` | `{alias, action}` |
| `GET /api/summary` | résumé du jour (champ `message` prêt à être lu) |
| `GET /api/score` | note du jour et série |
| `GET /api/suggestions` · `POST /api/suggestions/refresh` | suggestions IA (plafond de 2 appels par jour) |
| `GET/POST /api/{tasks,projects,goals,recurring,missions}` · `GET/PATCH/DELETE …/<id>` | CRUD (`?status=` pour filtrer) |
| `POST /api/tasks/<id>/done` · `/undo` | terminer / rouvrir une tâche |
| `POST /api/projects/<id>/progress` | marque une avancée |
| `POST /api/missions/<id>/steps` · `POST /api/steps/<id>/done` · `/undo` · `DELETE /api/steps/<id>` | étapes de mission |
| `GET /api/metrics?days=&kind=` · `POST /api/metrics` · `DELETE /api/metrics/<jour>/<type>` | métriques |
| `GET /api/program` · `POST /api/program` · `PATCH/DELETE /api/program/<id>` | programme sportif (modifiable) |
| `GET /api/sport` · `GET/DELETE /api/sport/state` | séance du jour, objectifs sportifs, état du mode sport |
| `POST /api/voice/task` `{title, due?, project?}` · `mission` `{name, steps?[]}` · `goal` `{name, target, period, action}` · `recurring` `{action, every_days, name?}` · `project` `{name, url?}` | créations pour la voix : réponse `{ok, message, id…}` (`message` lisible tel quel) |
| `POST /api/voice/task-done` `{q}` · `step-done` `{q, mission?}` | cochage par texte (tolérant) ; ambiguïté : `ok=false` + `candidates` |
| `POST /api/voice/sleep` `{bed, wake, date?}` · `weight` `{kg, date?}` · `calories` `{kcal, date?}` | mesures (sommeil calculé, nuit à cheval sur minuit ; calories **cumulées** sur le jour) |
| `GET/PATCH /api/config` | réglages |
| `GET /health` | sans jeton |

## Sport

- **Objectifs** (table `goals`, créés une seule fois) : Course 3 sorties par semaine (`action = course`), Musculation à la maison 4 séances par semaine (`action = musculation`).
- **Comptage automatique** : `POST /api/events` reconnaît les phrases de sport (« j'ai fait ma séance jambes », « je reviens de courir », « footing »…) et les range sous `course` ou `musculation` (la phrase d'origine est gardée en note). Aucun changement n'est nécessaire côté Jarvis. « Les courses » (achats) n'est pas du sport.
- **Programme** : table `program_exercises`, remplie au premier démarrage (lundi jambes, mardi pecs/triceps, mercredi VMA, jeudi dos/biceps, vendredi épaules + footing, samedi repos, dimanche sortie longue). Modifiable par l'API.
- **Mode sport** : page `/sport` (tablette posée, très gros textes, JavaScript ES5). Chrono global, un exercice à la fois, « Série faite » lance le repos prévu (bip ou flash à la fin, +15 s, passer), minuteurs d'intervalles pour la VMA, chrono simple pour le footing et la sortie longue, charge en kg par exercice. L'état est enregistré côté serveur à chaque action : un rechargement ou une veille ne perd rien. À la fin, un événement `course` et/ou `musculation` est enregistré (un par type d'effort réellement fait : le vendredi peut compter pour les deux).
- Mode démo : la page fonctionne mais « Enregistrer » n'écrit rien.

## Dashboard : sections et rafraîchissement

- Chaque carte s'ouvre en vue détaillée (OK/Entrée au D-pad, toucher, `/#sport`, `openSection('sport')` dans la WebView ; Retour, toucher dehors ou `closeSection()` pour fermer). Ids : `resume`, `sport`, `nutrition`, `sommeil`, `poids`, `serie`, `objectifs`, `taches`, `recurrences`, `missions`, `projets`, `suggestions`.
- Le contenu se rafraîchit toutes les 30 s par XHR (`/?frag=1`), sans recharger la page, sauf dans les 10 s qui suivent une touche ou un toucher et tant qu'une section est ouverte. Sans JavaScript, la page reste lisible (meta refresh de secours).
- Tests : `tools/` (jsdom pour le DOM, Node pour le mode sport).

## Illustrations d'exercices (0.11)

Une illustration par exercice du programme (style HUD cyan, muscles travaillés en rouge, fond noir qui se fond dans le dashboard).
- **Origine et droits : ces 27 images ont été générées par l'utilisateur avec un outil d'IA, pour un usage personnel.** Elles ne sont pas libres de droits et ne sont pas destinées à être redistribuées. Aucune image tierce n'est utilisée. (Les anciens pictogrammes SVG faits maison de la 0.9.0 ont été supprimés.)
- Fichiers : `life_dashboard/app/static/ex/<nom>.jpg` (JPEG 800 × 800, moins de 150 Ko ; pas de WebP, iOS 9 ne le lit pas), servis publiquement à `/static/ex/<nom>.jpg` (cache 24 h). Le nom est celui de l'exercice sans la parenthèse, sans accents, avec des tirets (`Goblet squat (haltère)` → `goblet-squat`). Quelques exercices réutilisent l'image d'un autre (`IMG_ALIAS` dans `app/sport.py` : retour au calme, échauffement en footing et sortie longue → `footing`, fractionné → `fractionne`, échauffement corde à sauter → `corde-a-sauter`).
- Préparation : `python tools/make_ex_images.py <dossier des PNG numérotés> [image corde à sauter]` (Pillow ; redimensionne et compresse). Test : `python tools/test_ex_images.py`.
- Affichage : `/sport` (grande image à droite, boutons à gauche), carte « Séance du jour » du dashboard (vignette du premier exercice), section sport agrandie (widget « Séance du jour » avec une tuile par exercice). Un exercice sans image affiche un pictogramme de secours sur `/sport` et un carré vide dans la section.

## Sauvegarde et restauration

Tout l'état est dans `/data/life.db` (+ `-wal`, `-shm`), inclus dans les sauvegardes HA de l'add-on.
- **Sauvegarde HA** : `ha backups new --name … --addons local_life_dashboard` (une seule à la fois, prévenir avant).
- **Copie de la base** : add-on arrêté (ou via `sqlite3 life.db ".backup copie.db"`), récupérer `/data/life.db`.
- **Restauration** : `ha backups restore <slug> --addons local_life_dashboard`, ou arrêter l'add-on, remplacer `life.db`
  (supprimer les `-wal`/`-shm`), redémarrer.
- Sauvegardes existantes : `f52643bc` (avant projet), `29c25d2a` (avant Phase 2).

## Plafonds et garde-fous

- IA : 2 appels par jour maximum (`MAX_PER_DAY` dans `ai.py`), via l'entité AI Task de HA : aucune clé API dans l'add-on.
- Mode démo (activé par défaut) : données fictives affichées, la base réelle n'est pas touchée. Un clic sur le bandeau le coupe.
- L'add-on ne fait que **lire** HA (météo). Il n'écrit rien dans HA.

## Pistes

- `docs/capteurs.md` : import quotidien des capteurs HA (à activer après accord).
- `docs/mcp.md` : serveur MCP pour que Claude lise/écrive la base (documenté, non implémenté).
