from pathlib import Path
import jarvis_tui.tools as outils


def test_write_note(tmp_path, monkeypatch):
    monkeypatch.setattr(outils, "NOTES_DIR", tmp_path)
    chemin = Path(outils.write_note("Café !", "Acheter du café"))
    assert chemin.suffix == ".md"
    assert "café" in chemin.name
    assert chemin.read_text(encoding="utf-8").startswith("# Café !")


def test_search(tmp_path, monkeypatch):
    monkeypatch.setattr(outils, "NOTES_DIR", tmp_path)
    outils.write_note("Courses", "café et thé")
    assert "café" in outils.search_notes("café")


def test_refuse_traversee(tmp_path, monkeypatch):
    monkeypatch.setattr(outils, "NOTES_DIR", tmp_path)
    assert "refusé" in outils.read_note("../main.py")
