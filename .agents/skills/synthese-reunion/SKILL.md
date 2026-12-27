---
name: synthese-reunion
description: Transforme la transcription d'une réunion enregistrée en compte-rendu structuré, sans inventer de décisions ni de responsables.
when_to_use: Use when the user asks to synthétiser une réunion enregistrée, un compte-rendu de réunion, une transcription ou des notes de réunion.
---

# Synthèse de réunion

## Source

- La source est une **transcription** : texte collé dans la conversation, ou fichier `.md`, `.txt` ou `.srt` consulté via le `lecteur`.
- Si l'utilisateur fournit un fichier audio, explique que la transcription vocale n'est pas encore disponible et demande la transcription. Ne prétends jamais avoir écouté ou compris un enregistrement audio.

## Méthode

1. Lis toute la transcription avant de rédiger.
2. Ne rapporte que ce qui est dit : aucune décision, aucun responsable, aucune échéance inventés. En cas de doute, écris « non précisé » ou signale le passage ambigu.
3. Rédige en français, sans emoji ni exclamation, en appellant l'utilisateur « Monsieur ».
4. Structure exacte du corps. `write_note` ajoute déjà le titre `#`, commence donc par `##` :

```markdown
## Décisions
- une par ligne, telle qu'énoncée

## Actions
- action | responsable | échéance (« non précisé » si absent)

## Questions ouvertes
- points non tranchés

## À vérifier
- passages inaudibles, contradictoires ou ambigus
```

5. Enregistre avec `write_note` (titre : `Compte-rendu — <sujet> — <date>`), puis confirme simplement le chemin du fichier. Ne marque aucune action comme accomplie.
