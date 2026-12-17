# Life Dashboard : add-on Home Assistant (SQLite + dashboard)

Réponds en français. Projet : mémoire de vie (SQLite) + dashboard pour un vieil iPad (iOS 9) et une TV Google TV,
branché à Jarvis (agent Claude du pipeline Assist de HA).

## Matériel et adresses
- **Pi** : Raspberry Pi 4, HAOS 18.5, HA Core 2026.11.2 (pas de mise à jour : réseau cloisonné, choix assumé). **902 Mo de RAM, ~300 Mo dispo.**
- IP `192.168.1.31`. HA sur le **port 80** (pas 8123). SSH (add-on officiel « Terminal & SSH ») : port 22, utilisateur **root**.
- **Add-on** `local_life_dashboard` (dossier Pi `/local_apps/life_dashboard` = `/addons/…`), port **8099** : `http://192.168.1.31:8099/` (dashboard), `/saisie`, `/reglages`, `/api/*` (jeton).
- Image : `ghcr.io/eljaguar2/life-dashboard-aarch64` (publique). Dépôt GitHub **privé** `ELjaguar2/life-dashboard`.
- Pipeline Jarvis : id `01ma08q11z8gyqj6d0ppcadk55`, agent `conversation.salon_claude`, AI Task `ai_task.salon_jarvis`.
- TV / iPad : page existante `/local/ipad.html` (HA `www/`), **ne pas la modifier** (elle contient un jeton en dur). Le Chromecast « Salon » est vu en 192.168.1.12 (à confirmer comme étant la TV).
- **Fichiers secrets (jamais leur contenu)** : PC `~/.ssh/ha_pi` (clé SSH), PC `~/.ha_token_claude` (jeton HA longue durée dédié), Pi `/homeassistant/secrets.yaml` clé `ld_auth` (jeton API de l'add-on), jeton aussi dans les options de l'add-on.

## Règles absolues
1. **Jamais `ha core check`** ni rien qui lance une 2e instance de HA (ça a déjà fait planter le Pi deux fois : RAM).
2. **Ne rien toucher à HA** (config, scripts, intégrations, restart) sans demander. Appeler un service en usage (ex. AI Task) est permis.
3. **Une seule session sur HA à la fois** (un autre agent « TV » travaille aussi dessus) : dire clairement « j'ai fini avec HA » quand terminé.
4. **Pas de sauvegarde complète sans prévenir** l'utilisateur. Une seule à la fois.
5. **Vérifier la RAM du Pi avant toute écriture/déploiement** (`free -m`, abandonner sous ~200 Mo disponibles).
6. **Pas d'appel Groq sans accord** de l'utilisateur.
7. **IA : 2 appels par jour maximum** (plafond dans `ai.py`). Ne pas les gaspiller en tests.
8. **RAM du PC très juste** : pas de commandes longues en parallèle, une à la fois, pas de tâche de fond. Chrome headless ponctuel seulement (`C:\Program Files\Google\Chrome\Application\chrome.exe`), jamais fermer le Chrome de l'utilisateur.
9. Aucun secret dans le dépôt ni dans les réponses. Dashboard : HTML/CSS pour la mise en page (pas de grid, flex, gap, var()). **JavaScript autorisé (règle du 2026-12-17) s'il est en ES5 strict** : `var`, `XMLHttpRequest`, `setInterval`, pas de flèches, `let`/`const`, `fetch`, `Promise`, `classList`, compatible iOS 9 (comme `/sport`), **avec un fonctionnement de secours sans JS** (le HTML serveur reste complet et lisible ; `<noscript>` meta refresh ; si le script ne démarre pas, rechargement après 45 s). Lint : `grep -E "flex|grid|var\(|[^-]gap|clip-path" life_dashboard/app/render.py` ne doit rien trouver (hors docstring) ; côté JS : `grep -E "=>|\blet |\bconst |fetch\(|Promise|classList" ` ne doit rien trouver.

## Captures
Dossier : `S:\Jarvis captures` (le Google Drive du PC est le lecteur **S:**, sans dossier « Mon Drive » ; en Git Bash : `/s/Jarvis captures`). Le créer s'il manque ; si S: est absent, ne rien créer et envoyer les images avec SendUserFile.
Après chaque étape visuelle : une capture à **1920 px** et une à **1250 px** (largeur du panneau TV), nommées `<étape>-1920.png` / `<étape>-1250.png`.
Chrome headless : `--headless=new --user-data-dir=<dossier temporaire> --hide-scrollbars --virtual-time-budget=3000 --window-size=L,H --screenshot=…`, une capture à la fois (il se ferme seul). Arrêter après usage le serveur local lancé pour tester (par son PID).

## Déploiement (procédure éprouvée)
1. Modifier `life_dashboard/` (incrémenter `version` dans `config.yaml`), tester en local (serveur sur `LD_PORT`, `LD_DB` temporaire avec chemin `C:/…`, pas `/tmp`).
2. `git push` → GitHub Actions construit l'image arm64 (base via miroir ECR : Docker Hub renvoyait 401). Suivre avec `gh run watch` (gh : `C:\Program Files\GitHub CLI`).
3. Vérifier la RAM, puis `tar -C life_dashboard -cf - config.yaml Dockerfile app | ssh -i ~/.ssh/ha_pi root@192.168.1.31 'tar -C /local_apps/life_dashboard -xf -'`, `ha store reload`, `ha addons update local_life_dashboard`.
- **Jamais de build sur le Pi** (a planté le Pi). Le CLI `ha` n'a pas de sous-commande `options` : passer par l'API Supervisor. Pas de python dans le terminal SSH.
- Sauvegardes existantes : `f52643bc` (avant projet), `29c25d2a` (avant Phase 2). Copie locale de la première dans `backups/` (ignoré par git). Fichiers `*.bak-phase2` dans `/homeassistant`.

## État (2026-12-17)
- **Faites** : Phases 0 à 5 (accès, add-on + SQLite, API REST + scripts Assist, dashboard iOS9, note du jour réglable + série + suggestions IA, README, `docs/capteurs.md` et `docs/mcp.md` en pistes seulement).
- **Phase 5 / capteurs** : décision de l'utilisateur : **aucun capteur, saisie manuelle** (voix + `/saisie`). `docs/capteurs.md` reste une piste, **ne pas l'implémenter**.
- **Refonte visuelle HUD « Jarvis » (v0.6.0, dans `render.py`, committée, PAS déployée sur le Pi)** : fond nuit, cyan lumineux, cartes à repères d'angle, jauges circulaires SVG (note du jour, calories, objectifs), courbes SVG (sommeil, poids), anneaux qui tournent (`-webkit-animation`). Captures dans `S:\Jarvis captures` (`refonte-hud-1920.png`, `refonte-hud-1250.png`). Add-on en production : **0.7.2** (HUD, mode sport, sections toujours présentes avec états vides, rafraîchissement XHR).
- **Dashboard 0.7.2 (DÉPLOYÉE le 2026-12-17, add-on seul)** : rafraîchissement par XHR sans rechargement (`GET /?frag=1`, module `dashjs.py`) qui garde focus (`data-k`) et défilement, remplace seulement les cartes modifiées ; aucune mise à jour dans les 10 s après une touche/toucher, ni quand une section est ouverte. **Sections qui s'agrandissent** (`details.py` pour les vues détaillées, `dashjs.py` pour la transition) : ids `resume, sport, nutrition, sommeil, poids, serie, objectifs, taches, recurrences, missions, projets, suggestions` (les 12 cartes existent toujours ; vides, elles affichent un état vide avec une phrase d'exemple pour Jarvis ; `openSection` ne renvoie `false` que pour un id inconnu). Ouverture : OK/Entrée sur la carte, toucher, `/#id` (au chargement et sur hashchange), `window.openSection('id')` ; fermeture : Retour/Échap/Backspace, toucher dehors, bouton, `window.closeSection()`. Tâches cochables en XHR (formulaires `do/task/N/done`). `:focus` bien visible (TV). Tests : `tools/test_dashboard_dom.js` et `tools/test_dashboard_idle.js` (jsdom : `npm install jsdom` dans un dossier temporaire, serveur local sur `LD_PORT=8199` avec `tools/seed_test_db.py`), `tools/test_sport_js.js`. Captures `s071-*`.
- **Sport (v0.7.0, DÉPLOYÉE sur le Pi le 2026-12-17, add-on seul, sans redémarrage de HA)** : objectifs Course 3/sem. et Musculation 4/sem. (table `goals`), programme hebdomadaire en base (`program_exercises`, API `/api/program`), comptage automatique des phrases de sport dans `POST /api/events` (`sport.sport_class`), carte « Séance du jour » sur le dashboard, page **`/sport`** (mode sport, JS ES5, état serveur `do/sport/state`, fin de séance `do/sport/finish`). Testé : logique JS sous Node (chronos, repos, pause, intervalles, fin de séance), API et comptage en local, captures `sport-*-1920/1250.png` dans `S:\Jarvis captures`. **Pas encore vu sur le vrai iPad** (son audio : le bip n'est activé qu'après un premier toucher ; le flash marche toujours).
- **Suggestions IA** : désormais **désactivées par défaut** (`ai_auto=0`, réglable dans `/reglages`) : aucun appel automatique à l'affichage tant que l'utilisateur n'a pas dit oui (l'agent TV modifie les instructions de l'agent Claude). Le bouton manuel `POST /api/suggestions/refresh` reste soumis au plafond de 2 appels/jour. Testé avec une réponse simulée (`generate`, `_parse`, plafond, rendu hors démo), sans appel à HA. L'entité AI Task est celle de `ai_task_entity` (vide = 1re entité `ai_task.*` trouvée ; Jarvis : `ai_task.salon_jarvis`).
- **TV** : l'appli Jarvis ouvre le dashboard (:8099) en plein écran ; D-pad = flèches + Entrée (focus spatial de la WebView). Elle gère `[section:id]` (appelle `openSection(id)` sinon `#id`).
- Config HA ajoutée par nous : `rest_commands.yaml`, 3 scripts `ld_*` dans `scripts.yaml`, ligne `rest_command:`. Le bloc de prompt `docs/prompt_memoire_de_vie.md` est géré par l'agent TV.
- **Mode démo désactivé** le 2026-12-17 (base réelle : objectifs et programme sport ; le bouton « Mode démo » du pied de page le réactive).
- **RAM** (mesure du 2026-12-17 matin, uptime de l'add-on non vérifié) : add-on ≈ **17 Mo** ; Pi : 288 Mo disponibles sur 902.
- **À surveiller : swap du Pi** : 511 Mo (début de journée) → 512 Mo → **545 Mo** après la 0.7.1 → 506 Mo avant / **547 Mo** après la 0.7.2, sur 1024 Mo (2026-12-17) ; RAM disponible 262 à 308 Mo (273 avant / 302 après la 0.7.2). Le swap monte d'environ 40 Mo à chaque mise à jour de l'add-on puis redescend un peu. Pas dû à l'add-on (~17 Mo). **Relever `free -m` (disponible + swap) avant ET après chaque déploiement, noter ici l'évolution, et prévenir l'utilisateur si le swap dépasse ~700 Mo ou si le disponible passe sous 250 Mo (ne pas déployer)**.
- **Reste à tester (par l'utilisateur)** : rendu sur le vrai iPad, dashboard dans le panneau de la TV (ingress), scripts `ld_*` à la voix, météo (l'add-on détecte l'entité seul, ou `weather_entity` dans `/api/config`).

- **Voix (0.7.3, DÉPLOYÉE le 2026-12-17 ; swap 510 → 544 Mo, dispo 283 → 293 Mo)** : routes `/api/voice/*` (`voice.py`, tests `tools/test_voice_api.py`) : créations avec `message` + ids, cochage par texte (tâche, étape), sommeil depuis coucher/lever, calories cumulées, poids. Les 10 `rest_command` `ld_voice_*` (`ha_config/rest_commands.yaml`) sont APPLIQUÉES à HA (2026-12-17, `.bak-voice` sur le Pi, reload fait). Les ids de test de la session Jarvis : c'est moi qui les supprime sur sa liste.
- **Décisions de l'utilisateur (2026-12-17)** : la session Jarvis écrit les scripts Assist ; MOI j'écris les `rest_command` dédiées (chemins fixes, jeton `!secret ld_auth`, `.bak`, `rest_command.reload`, RAM vérifiée, pas de redémarrage de HA ni `ha core check`), après déploiement de la 0.7.3 et accord. Pas de commande générique, aucune suppression ni modification en masse accessible à Claude. **Aucun accès à l'API (ni chemin de jeton) pour la session Jarvis** : elle m'envoie la liste des ids de test qu'elle a créés et c'est moi qui les supprime. Prévenir la session Jarvis avant et après toute écriture dans HA, puis lui envoyer nom, champs et exemple de chaque commande et dire « fini avec HA ».

## Prochaine étape
0. **Voix** : attendre la liste d'ids de test de la session Jarvis et les supprimer (DELETE API).
1. **Déploiement de la v0.7.0** (refonte HUD 0.6.0 + `ai_auto` + mode sport), après accord de l'utilisateur : seulement après accord de l'utilisateur (procédure ci-dessus : RAM/swap, `git push`, build Actions, tar + `ha store reload` + `ha addons update`).
2. Retours de l'utilisateur sur le rendu iPad/TV, puis ajustements visuels (une capture 1920 + 1250 à chaque étape).
3. Quand l'utilisateur le décide : activer `ai_auto` et vérifier une génération réelle (1 appel).
4. Re-mesurer la RAM de l'add-on après 24 h (`ha addons stats local_life_dashboard`).
