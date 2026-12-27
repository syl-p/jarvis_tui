"""Tests simples des outils de tâches, sur un fichier temporaire."""
from jarvis_tui import tools


def _tasks_file(monkeypatch, tmp_path, content=""):
    path = tmp_path / "tasks.md"
    path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(tools, "TASKS_FILE", path)
    return path


def test_add_and_list(monkeypatch, tmp_path):
    _tasks_file(monkeypatch, tmp_path)
    assert tools.add_task("Acheter du café") == "- [ ] Acheter du café"
    assert tools.list_tasks() == "- [ ] Acheter du café"


def test_complete_task(monkeypatch, tmp_path):
    path = _tasks_file(
        monkeypatch, tmp_path, "- [ ] Acheter du café\n- [ ] Appeler le patron\n"
    )
    assert "Terminée" in tools.complete_task("café")
    assert "- [x] Acheter du café" in path.read_text(encoding="utf-8")
    assert tools.list_tasks() == "- [ ] Appeler le patron"


def test_complete_unknown(monkeypatch, tmp_path):
    path = _tasks_file(monkeypatch, tmp_path, "- [ ] Acheter du café\n")
    assert "Aucune tâche ouverte" in tools.complete_task("dentiste")
    assert path.read_text(encoding="utf-8") == "- [ ] Acheter du café\n"


def test_complete_ambiguous(monkeypatch, tmp_path):
    path = _tasks_file(monkeypatch, tmp_path, "- [ ] Café matin\n- [ ] Café soir\n")
    assert "ambiguë" in tools.complete_task("café")
    assert path.read_text(encoding="utf-8") == "- [ ] Café matin\n- [ ] Café soir\n"


def test_complete_empty(monkeypatch, tmp_path):
    path = _tasks_file(monkeypatch, tmp_path, "- [ ] Café\n")
    assert tools.complete_task("   ") == "Précisez une tâche."
    assert path.read_text(encoding="utf-8") == "- [ ] Café\n"


def test_complete_without_file(monkeypatch, tmp_path):
    monkeypatch.setattr(tools, "TASKS_FILE", tmp_path / "absent.md")
    assert tools.complete_task("café") == "Aucune tâche."
    assert tools.list_tasks() == "Aucune tâche."
