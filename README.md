# Jarvis TUI

Un assistant personnel inspiré de J.A.R.V.I.S. (Iron Man) : une interface
terminal [Textual](https://textual.textualize.io/) reliée à un agent
[Pydantic AI](https://ai.pydantic.dev/) qui tourne sur un modèle local via
[Ollama](https://ollama.com/).

L'agent répond en français avec le flegme d'un majordome britannique et
dispose de quelques outils : heure courante, notes, tablatures de guitare/basse
et enregistrement d'exercices. Il peut aussi chercher sur le web (DuckDuckGo).

## Prérequis

- Python ≥ 3.14
- [uv](https://docs.astral.sh/uv/) pour la gestion des dépendances
- [Ollama](https://ollama.com/) lancé en local avec le modèle choisi

```bash
ollama serve          # si le service n'est pas déjà lancé
ollama pull qwen3:4b  # ou un autre modèle, à reporter dans .env
```

## Installation

```bash
uv sync
cp .env.example .env
```

## Configuration

Toute la configuration passe par un fichier `.env` à la racine (ignoré par
Git, modèle fourni dans `.env.example`) :

| Variable | Défaut | Rôle |
|---|---|---|
| `LLM_MODEL` | `qwen3:4b` | Nom du modèle Ollama |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434/v1` | Endpoint de l'API Ollama |
| `JARVIS_INSTRUCTIONS` | *(vide)* | Instructions système de l'agent, sur plusieurs lignes. Vide = aucun prompt système |

Les instructions sont lues au démarrage par `build_agent()` ; il n'y a pas de
texte en dur dans le code. Pour changer la personnalité de l'agent, éditez
uniquement `.env`.

## Lancement

### TUI

```bash
uv run python -m jarvis_tui.tui.chat
```

Raccourcis clavier :

| Touche | Action |
|---|---|
| `Entrée` | Envoyer le message |
| `Échap` | Annuler la réponse en cours |
| `Ctrl+Q` | Quitter |

La TUI affiche la réponse en streaming, affiche la réflexion du modèle dans un
bloc séparé (atténué/italique) quand il y en a une, indique l'état courant
(réflexion, réponse, appel d'outil) et conserve l'historique de la conversation
tant que l'application reste ouverte.

### Interface web

`main.py` construit l'agent et l'expose via `Agent.to_web()` (application
Starlette) :

```bash
uv run uvicorn main:app --reload
```

Puis ouvrez <http://127.0.0.1:8000>.

> `uv run jarvis-tui` (point d'entrée déclaré dans `pyproject.toml`) n'est
> encore qu'un placeholder qui affiche un message.

## Bibliothèques principales

| Bibliothèque | Usage |
|---|---|
| `pydantic-ai` (+ provider Ollama) | Agent, outils, instructions, mémoire |
| `pydantic-ai-harness[skills]` | Chargement de skills à la demande |
| `textual` | Interface terminal |
| `ddgs` / `duckduckgo` | Recherche web locale |
| `logfire` | Observabilité et traces de l'agent |
| `python-dotenv` | Lecture du fichier `.env` |

## Structure

```
main.py                     # Agent exposé en web (Starlette)
src/jarvis_tui/
├── agent.py                # build_agent() : modèle, instructions, capacités
├── tools.py                # Outils Python (heure, notes, tablature…)
├── notes.txt               # Notes enregistrées par l'utilisateur
└── tui/chat.py             # Application Textual (chat en streaming)
.agents/skills/             # Skills chargés à la demande par l'agent
TUTORIEL_TUI.md             # Tutoriel pas à pas du projet
```

## Outils de l'agent

| Outil | Description |
|---|---|
| `heure` | Date et heure actuelles |
| `ajouter_note` / `lire_notes` | Écrire et relire des notes |
| `dessiner_tablature` | Tablature guitare ou basse à partir de `corde:case` |
| `enregistrer_exercice` | Sauvegarde un exercice validé dans `exercices/` |

## Développement

Rechargement à chaud de la TUI :

```bash
uv add --dev textual-dev
uv run textual run --dev src/jarvis_tui/tui/chat.py
```

## Dépannage

| Symptôme | Piste |
|---|---|
| `ModuleNotFoundError: jarvis_tui` | Lancer depuis la racine du dépôt, puis `uv sync` |
| Connexion refusée sur `11434` | Ollama n'est pas lancé (`ollama serve`) ou `OLLAMA_BASE_URL` est incorrect |
| Réponses lentes | qwen3 « réfléchit » ; réduire le raisonnement ou choisir un modèle plus petit |
