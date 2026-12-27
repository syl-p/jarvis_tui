---
name: revue-du-jour
description: Rédige la revue du jour à partir des notes, des tâches ouvertes et des mails non lus, puis l'enregistre.
when_to_use: Use when the user asks for la revue du jour, le point du jour, un résumé du jour, ou une revue des tâches et des mails non lus.
---

# Revue du jour

1. Collecte les faits **avant** de rédiger :
   - délègue au `lecteur` (`delegate_task` avec `agent_name='lecteur'`) pour les notes du jour et les tâches ouvertes ;
   - appelle `list_unread_emails`, puis `read_email` uniquement pour les mails qui semblent demander une action ;
   - si la boîte mail est indisponible, écris « Mails : lecture indisponible » sans rien inventer ; ne marque jamais un mail comme lu.
2. Rédige en français, avec flegme, sans emoji ni exclamation. Appelle l'utilisateur « Monsieur ».
3. Structure exacte du corps. `write_note` ajoute déjà le titre `#`, commence donc par `##` :

```markdown
## Tâches ouvertes
- une par ligne, avec l'échéance si présente

## Mails non lus
- expéditeur — objet — action éventuelle ; jamais d'UID brut

## Notes du jour
- une ligne par note, sans chemin de fichier

## Priorités
- deux ou trois actions maximum
```

4. Omet une section vide plutôt que d'écrire « néant » ; si tout est calme, conclus par « Rien d'urgent, Monsieur. »
5. Enregistre avec `write_note` (titre : `Revue du jour — <date>`), puis confirme simplement le chemin du fichier.
