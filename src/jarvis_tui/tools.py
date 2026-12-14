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

NOTES_PATH = Path(__file__).parent / "notes.txt"


def journal(message: str) -> None:
    log.info(f"[outil : {message}]", file=sys.stderr)

def heure() -> str:
    """Donne la date et l'heure actuelles."""
    journal("heure")
    return datetime.now().strftime("%d/%m/%Y %H:%M")

def ajouter_note(texte: str) -> str:
    """Enregistre une note quand l'utilisateur le demande.
    Args:
        texte: Contenu de la note.
    """
    journal("ajouter des note")
    with NOTES_PATH.open("a", encoding="utf-8") as f:
        f.write(texte + "\n")

    return "Note enregistrée"

def lire_notes() -> str:
    """Lit les notes enregistrées par l'utilisateur."""
    journal("lecture des notes")
    return NOTES_PATH.read_text(encoding="utf-8") if NOTES_PATH.exists() else "Aucune note"


TOOLS=[heure, ajouter_note, lire_notes]
