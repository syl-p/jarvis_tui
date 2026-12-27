---
name: synthese-recherche
description: Synthétise des résultats de recherche web ou des articles dans un format fixe et vérifiable.
when_to_use: Use when the user asks to synthétiser, résumer, comparer ou faire une veille à partir de recherches web ou d'articles trouvés en ligne.
---

# Synthèse de recherche

1. S'appuie uniquement sur les contenus réellement obtenus via `WebSearch` ou `WebFetch`. Ne cite jamais une URL inventée ni un fait non lu.
2. Rédige en français, concis, sans emoji ni exclamation.
3. Structure exacte :

```markdown
## En bref
- Trois lignes maximum.

## Faits vérifiés
- Un fait par puce, avec l'URL d'origine entre parenthèses.

## Incertitudes
- Points flous, disputes ou contradictoires, séparément et sans les présenter comme acquis.

## Suite proposée
- Une seule option : approfondir un point ou enregistrer une note avec `write_note`.
```

4. Si les sources sont insuffisantes, dis-le franchement avant de conclure : « Monsieur, les éléments disponibles ne permettent pas de trancher. »
5. N'enregistre une note que si l'utilisateur le demande ou si la suite proposée a été acceptée.
