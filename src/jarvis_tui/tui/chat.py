import asyncio

from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Header, Input, Static, Footer, Markdown

from jarvis_tui.agent import build_agent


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

    def __init__(self) -> None:
        super().__init__()
        self.agent = build_agent()
        self.history = []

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

    def show_message(self, text: str, with_markdown: bool = False, classes: str = "") -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        if with_markdown:
            conversation.mount(Markdown(text, classes=classes))
        else:
            conversation.mount(Static(text, classes=f"message {classes}"))
        conversation.anchor()

    @work(exclusive=True)
    async def get_response(self, text: str) -> None:
        conversation = self.query_one("#conversation", VerticalScroll)
        loading =  Static("⏳ Je réfléchis…", classes="loading")
        prompt = self.query_one("#prompt", Input)

        prompt.disabled = True
        await conversation.mount(loading)
        conversation.anchor()

        try:
            response = await self.agent.run(text, message_history=self.history)
            self.history = response.all_messages()
            self.show_message(response.output, with_markdown=True, classes="agent")
        except Exception as error:
            self.show_message(f"⚠️ {error}", classes="error")
        finally:
            if loading.is_mounted:
                await loading.remove()
            prompt.disabled = False
            prompt.focus()
            conversation.anchor()

app = ChatApp()

if __name__ == "__main__":
    app.run()
