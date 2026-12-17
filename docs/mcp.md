# Piste : serveur MCP pour la mémoire de vie (à documenter seulement)

Idée : exposer la base à Claude (Claude Code, Claude Desktop, ou Jarvis) comme outils MCP, au lieu de passer par les seuls
scripts HA. Rien n'est implémenté.

## Architecture envisagée
Un petit serveur MCP (HTTP streamable), **client de l'API REST existante** : il ne touche jamais SQLite directement,
donc toutes les règles (synonymes, plafonds IA, validation) restent dans l'add-on. Il peut tourner :
- sur le PC, en stdio, avec l'URL et le jeton de l'API en variables d'environnement (usage ponctuel), ou
- en 2e processus de l'add-on, port dédié, jeton propre (usage permanent ; ~15 Mo de RAM en plus, à mesurer).

## Outils candidats
| Outil | Route REST |
|---|---|
| `noter_evenement`, `derniere_fois`, `resume_journee` | `/api/events`, `/api/last`, `/api/summary` |
| `lister_taches`, `ajouter_tache`, `terminer_tache` | `/api/tasks` |
| `lister_projets`, `marquer_avancee` | `/api/projects`, `…/progress` |
| `lire_metriques`, `saisir_metrique` | `/api/metrics` |
| `lire_objectifs`, `lire_missions` | `/api/goals`, `/api/missions` |

## Cas d'usage visés
- **Aide aux mails** : Claude lit les mails (connecteur Gmail) et crée tâches/relances (`ajouter_tache`, avec échéance).
- **Relances de projets** : « quels projets n'ont pas avancé depuis 14 jours ? » (`days_since_progress`), puis rédaction d'un plan.
- **Bilan** hebdomadaire : lecture des événements, métriques et notes du jour sur 7 jours.

## Garde-fous
- Jeton distinct, révocable ; outils d'écriture limités (pas de `DELETE` ni de modification de `config`).
- Pas d'appel IA déclenché par le serveur (le plafond de 2 par jour reste réservé aux suggestions).
- Données personnelles : ne jamais les envoyer à un service tiers sans accord.
