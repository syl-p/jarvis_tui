from pathlib import Path

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Header, MarkdownViewer, Footer


class DocumentScreen(Screen):
    CSS = """
        DocumentScreen { layout: vertical; }
        MarkdownViewer { height: 1fr; }
        """
    BINDINGS = [("escape", "app.pop_screen", "Retour")]

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path

    def compose(self) -> ComposeResult:
        yield Header()
        yield MarkdownViewer(show_table_of_contents=True)
        yield Footer()

    async def on_mount(self) -> None:
        await self.query_one(MarkdownViewer).go(self.path)
