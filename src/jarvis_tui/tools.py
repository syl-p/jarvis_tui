"""Les outils de Jarvis : de simples fonctions Python.

Pydantic AI lit les annotations de type et la docstring pour les décrire au modèle.
"""

import re
from datetime import datetime
import sys
from pathlib import Path
from typing import Annotated, Literal
import logging

log = logging.getLogger("outils")

PROJECT_DIR = Path(__file__).resolve().parents[2]
WORKSPACE_DIR = PROJECT_DIR / "workspace"
NOTES_DIR = WORKSPACE_DIR / "notes"
TASKS_FILE = WORKSPACE_DIR / "tasks.md"


def journal(message: str) -> None:
    log.info("[outil : %s]", message)


def date_and_time() -> str:
    """Donne la date et l'heure actuelles."""
    journal("date_and_time")
    return datetime.now().strftime("%d/%m/%Y %H:%M")


def list_notes(limit=10) -> str:
    """Liste les notes les plus récentes.
    Args:
        limit: Limite de la liste
    """
    notes = sorted(
        NOTES_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True
    )

    if not notes:
        return "Aucune note."
    return "\n".join(f"- {p.name}" for p in notes[:limit])


# Remplacé par FileSystem (search_files/grep) côté capability.
# def search_notes(query: str, limit: int = 10) -> str:
#     """Cherche un mot dans les notes et renvoie des extraits."""
#     q = query.casefold()
#     resultats = []
#     files = sorted(NOTES_DIR.glob('*.md'), reverse=True)
#     for file in files:
#         content = file.read_text(encoding="utf-8")
#         if q not in file.name.casefold() and q not in content.casefold():
#             continue
#
#         # get extract and
#         lines = [l.strip() for l in content.splitlines() if q in l.casefold()]
#         extract = " / ".join(lines[:2])[:300]
#         resultats.append(f"- {file.name} : {extract}")
#
#         if len(resultats) >= limit:
#                     break
#
#     return "\n".join(resultats) or "Aucun résultat."


def write_note(title: str, text: str) -> str:
    """Enregistre une note au format markdown.
    Args:
        title: Titre court
        text: Contenu de la note.
    """
    journal("write_note")
    slug = re.sub(r"\W+", "-", title.lower()).strip("-") or None
    path = NOTES_DIR / f"{datetime.now().strftime('%d%m%Y-%H%M%S')}-{slug}.md"
    path.write_text(f"# {title}\n\n{text}\n", encoding="utf-8")
    return str(path)

def complete_task(text: str) -> str:
    """Coche une tâche ouverte dont le libellé contient `text`."""
    journal("complete_task")
    if not TASKS_FILE.is_file():
        return "Aucune tâche."
    needle = text.strip().casefold()
    if not needle:
        return "Précisez une tâche."
    lines = TASKS_FILE.read_text(encoding="utf-8").splitlines(keepends=True)
    found = [
        i for i, line in enumerate(lines)
        if line.lstrip().startswith("- [ ]") and needle in line.casefold()
    ]
    if not found:
        return f"Aucune tâche ouverte ne contient « {text} »."
    if len(found) > 1:
        return "Tâche ambiguë : " + " | ".join(lines[i].strip() for i in found[:5])
    i = found[0]
    lines[i] = lines[i].replace("- [ ]", "- [x]", 1)
    TASKS_FILE.write_text("".join(lines), encoding="utf-8")
    return f"Terminée : {lines[i].strip()}"


# Remplacé par FileSystem (read_file) côté capability.
# def read_note(path: str) -> str:
#     """Lit une note. Accepte 'notes/truc.md' ou un chemin absolu."""
#     file_candiate = Path(path)
#     final_path = file_candiate if file_candiate.is_absolute() else PROJECT_DIR / file_candiate
#     if not final_path.resolve().is_relative_to(NOTES_DIR.resolve()):
#         return "Accès refusé : la note doit être dans notes/."
#     if not final_path.is_file():
#         return f"Introuvable : {path}"
#     return final_path.read_text(encoding="utf-8")[:8000]


def add_task(text: str, due: str | None = None) -> str:
    """Ajoute une tâche à faire."""
    task_line = f"- [ ] {text}"
    if due:
        task_line += f" (échéance : {due})"
    with TASKS_FILE.open("a", encoding="utf-8") as file:
        file.write(task_line + "\n")
    return task_line


def list_tasks() -> str:
    """Liste les tâches pas encore faites."""
    if not TASKS_FILE.exists():
        return "Aucune tâche."
    line = [
        l.strip()
        for l in TASKS_FILE.read_text(encoding="utf-8").splitlines()
        if l.strip().startswith("- [ ]")
    ]
    return "\n".join(line) or "Aucune tâche en cours."


TOOLS = [date_and_time, write_note]
