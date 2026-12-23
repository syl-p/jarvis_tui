from pathlib import Path

from jarvis_tui.tui.document_screen import DocumentScreen
from textual import on
from textual.widgets import DirectoryTree


class Sidebar(DirectoryTree):
    def __init__(self, path: str, id: str | None) -> None:
        self._id = id
        super().__init__(path, id=id)

    async def on_directory_tree_file_selected(
        self, event: DirectoryTree.FileSelected
    ) -> None:
        if event.path.is_file() and event.path.suffix.lower() == ".md":
            await self.app.push_screen(DocumentScreen(event.path))
