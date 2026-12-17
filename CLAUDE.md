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
9. Aucun secret dans le dépôt ni dans les réponses. Dashboard : ES5/HTML/CSS seulement (pas de grid, flex, gap, var(), JS) ; lint dans l'historique (grep).

## Captures
Les mettre dans `G:\Mon Drive\Jarvis captures`. **Ce lecteur n'existe pas toujours sur le PC** (absent le 2026-12-17) : dans ce cas, ne rien créer et envoyer les images avec SendUserFile.

## Déploiement (procédure éprouvée)
1. Modifier `life_dashboard/` (incrémenter `version` dans `config.yaml`), tester en local (serveur sur `LD_PORT`, `LD_DB` temporaire avec chemin `C:/…`, pas `/tmp`).
2. `git push` → GitHub Actions construit l'image arm64 (base via miroir ECR : Docker Hub renvoyait 401). Suivre avec `gh run watch` (gh : `C:\Program Files\GitHub CLI`).
3. Vérifier la RAM, puis `tar -C life_dashboard -cf - config.yaml Dockerfile app | ssh -i ~/.ssh/ha_pi root@192.168.1.31 'tar -C /local_apps/life_dashboard -xf -'`, `ha store reload`, `ha addons update local_life_dashboard`.
- **Jamais de build sur le Pi** (a planté le Pi). Le CLI `ha` n'a pas de sous-commande `options` : passer par l'API Supervisor. Pas de python dans le terminal SSH.
- Sauvegardes existantes : `f52643bc` (avant projet), `29c25d2a` (avant Phase 2). Copie locale de la première dans `backups/` (ignoré par git). Fichiers `*.bak-phase2` dans `/homeassistant`.

## État (2026-12-17)
- **Faites** : Phase 0 (accès, état des lieux, sauvegarde), 1 (add-on + SQLite), 2 (API REST, jeton, scripts `ld_noter_evenement` / `ld_derniere_fois` / `ld_resume_journee` exposés à Assist, testés en texte sur Jarvis), 3 (dashboard iOS9, saisie rapide, mode démo), 4 (note du jour réglable, série, suggestions IA). Add-on en **0.5.0**, ~31 Mo de RAM.
- Config HA ajoutée par nous : `rest_commands.yaml`, 3 scripts `ld_*` dans `scripts.yaml`, ligne `rest_command:`. Le bloc de prompt `docs/prompt_memoire_de_vie.md` est géré par l'agent TV.
- **Mode démo activé par défaut** : l'utilisateur le coupe d'un clic (bandeau orange). Base réelle vide.
- **Reste à tester (par l'utilisateur)** : rendu sur le vrai iPad (ce soir), dashboard dans le panneau de l'appli Jarvis sur la TV (ingress), scripts `ld_*` à la **voix**, génération IA du soir (≥17 h, 1 appel restant le 2026-12-17), météo (l'utilisateur ajoute l'intégration ; l'add-on la détecte seul, ou `weather_entity` dans `/api/config`).

## Prochaine étape : Phase 5
1. Import quotidien des capteurs HA (sommeil, poids, pas) s'ils existent ; aucun aujourd'hui, saisie manuelle. Proposer avant d'activer.
2. `docs/` : piste d'un serveur MCP (à documenter seulement, ne pas implémenter) : lecture/écriture de la base par Claude, aide mails, relances de projets.
3. `README.md` en français : installation, schéma, API, sauvegarde/restauration.
4. **Mesurer la RAM réelle de l'add-on après 24 h** (`ha addons stats local_life_dashboard`) et la rapporter.
Attendre d'abord les retours de l'utilisateur sur l'iPad/TV avant de corriger le rendu.
