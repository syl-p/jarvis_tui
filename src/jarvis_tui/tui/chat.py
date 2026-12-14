import asyncio

from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Header, Input, Static, Footer

class ChatApp(App):
    TITLE="JARVIS"
    SUB_TITLE = "Ton assistant créatif."
    BINDINGS = [("ctrl+q", "quit", "Quitter")]
    CSS = """
    Screen { layout: vertical; }
    #conversation {
        height: 1fr;
        padding: 0 1;
    }
    .message {
        padding: 0 1;
    }
    .message.agent {
        background: $secondary 15%;
        padding: 0 1;
        margin: 1 12 1 0;
    }
    .message.user {
        background: $primary 15%;
        padding: 0 1;
        margin: 1 0 1 12;
    }
    .message.error {
        background: $error 15%;
    }
    .loading { color: $text 60%; }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        # yield Static("Bonjour 👋")
        yield VerticalScroll(id="conversation")
        yield Input(placeholder="Écrivez votre message…", id="prompt")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#prompt", Input).focus()

    @on(Input.Submitted, "#prompt")
    def send_message(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        if not text:
            return
        event.input.value = ""
        self.show_message(text, classes="user")
        self.get_response(text)

    def show_message(self, text: str, classes: str = "") -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        conversation.mount(Static(text, classes=f"message {classes}"))
        conversation.anchor()

    @work(exclusive=True)
    async def get_response(self, text: str) -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        loading =  Static("⏳ Je réfléchis…", classes="loading")
        prompt = self.query_one("#prompt", Input)

        prompt.disabled = True
        conversation.mount(loading)
        conversation.anchor()

        try:
            await asyncio.sleep(2)
            self.show_message("Voilà votre réponse...", "agent")
        except Exception as error:
            self.show_message(f"⚠️ {error}", classes="error")
        finally:
            if loading.is_mounted:
                loading.remove()
            prompt.disabled = False
            prompt.focus()

app = ChatApp()

if __name__ == "__main__":
    app.run()
